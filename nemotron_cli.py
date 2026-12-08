#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
nemotron_cli.py
Universal CLI wrapper for NVIDIA Nemotron (OpenAI-compatible endpoint).

РОЛЬ В ПРОЕКТЕ
--------------
Nemotron на этом API — ЧИСТЫЙ текст→текст: у него НЕТ доступа к файлам и НЕ может
запускать код. Поэтому рабочее разделение такое:
  * Nemotron ПИШЕТ код (дёшево по токенам);
  * оркестратор (Claude/оператор) ИСПОЛНЯЕТ его локально и ПРОВЕРЯЕТ результат.
Чтобы модель писала по реальным интерфейсам, а не выдумывала их, нужные исходники и
образцы данных передаются ей как --context.

ПРИМЕРЫ
-------
# Простой one-shot вопрос (обратная совместимость)
python nemotron_cli.py -p "Explain quantum entanglement in 3 sentences."

# Задание из файла + реальные исходники как контекст, ответ в файл
python nemotron_cli.py -f NEMOTRON_TASK_P5E_v2.md \
    --context btdata/z103.py \
    --out btdata/_nem_answer.md

# Сгенерировать скрипт и вынуть из ответа готовый python-блок (НЕ запуская)
python nemotron_cli.py -f NEMOTRON_TASK_P5E_v2.md \
    --context btdata/z103.py \
    --extract-code btdata/p5e.py

# То же, но ещё и запустить извлечённый скрипт (включать ТОЛЬКО прочитав код глазами)
python nemotron_cli.py -f task.md --context btdata/z103.py \
    --extract-code btdata/p5e.py --run --run-cwd btdata
"""

import argparse
import os
import re
import subprocess
import sys
import time
from typing import List, Optional

try:
    from openai import OpenAI
    from openai import APITimeoutError, APIError, RateLimitError, APIConnectionError
except ImportError:  # pragma: no cover
    sys.stderr.write(
        "The `openai` package (>=1.0) is required. Install it with:\n"
        "    pip install --upgrade openai\n"
    )
    raise

# -------------------------------------------------------------------------
# Hard-coded configuration used by the Cline extension for Nemotron.
# -------------------------------------------------------------------------
MODEL_ID: str = "nvidia/nemotron-3-ultra-550b-a55b"
BASE_URL: str = "https://integrate.api.nvidia.com/v1"

# -------------------------------------------------------------------------
# Retry / timeout configuration
# -------------------------------------------------------------------------
MAX_RETRIES: int = 3
BASE_DELAY: float = 1.0        # initial delay in seconds
MAX_DELAY: float = 30.0        # cap delay at 30 seconds
REQUEST_TIMEOUT: float = 300.0  # per-request timeout (code generation can be slow)

# -------------------------------------------------------------------------
# Ключ только из окружения. Если переменной нет, читается .env рядом со скриптом
# (файл в .gitignore, в репозиторий не попадает).
# -------------------------------------------------------------------------
def _load_dotenv() -> None:
    if os.environ.get("NVIDIA_API_KEY"):
        return
    here = os.path.dirname(os.path.abspath(__file__))
    # TextEdit на macOS дописывает «.txt» — принимаем и .env.txt
    path = next((p for p in (os.path.join(here, ".env"), os.path.join(here, ".env.txt"))
                 if os.path.isfile(p)), None)
    if path is None:
        return
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            name, value = line.split("=", 1)
            name = name.strip()
            value = value.strip().strip('"').strip("'")
            if name and name not in os.environ:
                os.environ[name] = value


_load_dotenv()
API_KEY: str = os.environ.get("NVIDIA_API_KEY", "")

# Системный промпт по умолчанию, когда просим готовый код к извлечению.
_CODE_SYSTEM = (
    "You are a senior Python engineer. When asked to write a script, respond with "
    "EXACTLY ONE fenced code block ```python ...``` containing the complete runnable "
    "file and NOTHING else after it. Use only the interfaces shown in the provided "
    "CONTEXT files; do not invent APIs. Standard library plus the imports named in the "
    "task only."
)


# -------------------------------------------------------------------------
def build_client(timeout: float) -> OpenAI:
    """Create an OpenAI client pointed at the Nemotron endpoint."""
    if not API_KEY or API_KEY == "ВСТАВЬ_СЮДА_СВОЙ_КЛЮЧ":
        sys.stderr.write(
            "ERROR: No NVIDIA API key. Set the NVIDIA_API_KEY environment variable "
            "or put NVIDIA_API_KEY=... in .env next to this file.\n"
        )
        sys.exit(1)
    return OpenAI(api_key=API_KEY, base_url=BASE_URL, timeout=timeout)


def read_text(path: str) -> str:
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        return fh.read()


def build_prompt(args: argparse.Namespace) -> str:
    """Assemble the user prompt from -p / -f and any --context files."""
    parts: List[str] = []
    for cpath in (args.context or []):
        if not os.path.isfile(cpath):
            sys.stderr.write(f"ERROR: context file not found: {cpath}\n")
            sys.exit(1)
        parts.append(f"===== CONTEXT FILE: {cpath} =====\n{read_text(cpath)}\n===== END {cpath} =====")

    if args.prompt_file:
        if not os.path.isfile(args.prompt_file):
            sys.stderr.write(f"ERROR: prompt file not found: {args.prompt_file}\n")
            sys.exit(1)
        body = read_text(args.prompt_file)
    elif args.prompt:
        body = args.prompt
    else:
        sys.stderr.write("ERROR: provide a prompt via -p/--prompt or -f/--prompt-file.\n")
        sys.exit(1)

    parts.append(body)
    return "\n\n".join(parts)


def chat_completion(
    client: OpenAI,
    prompt: str,
    system: Optional[str],
    temperature: float,
    stream: bool,
    max_tokens: Optional[int],
    no_think: bool = False,
) -> str:
    """Send a chat completion with exponential-backoff retry. Returns the full answer text."""
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    params = {
        "model": MODEL_ID,
        "messages": messages,
        "temperature": temperature,
        "stream": stream,
    }
    if max_tokens:
        params["max_tokens"] = max_tokens
    if no_think:   # без длинного «рассуждения» — ответ за секунды, а не за 10+ минут
        params["extra_body"] = {"chat_template_kwargs": {"enable_thinking": False}}

    attempt = 0
    while True:
        try:
            response = client.chat.completions.create(**params)
            break
        except (APITimeoutError, APIConnectionError) as e:
            attempt += 1
            if attempt > MAX_RETRIES:
                sys.stderr.write(f"ERROR: Request failed after {MAX_RETRIES} retries: {e}\n")
                sys.exit(1)
            delay = min(BASE_DELAY * (2 ** (attempt - 1)), MAX_DELAY)
            sys.stderr.write(f"WARNING: attempt {attempt} ({type(e).__name__}). Retry in {delay:.1f}s...\n")
            time.sleep(delay)
        except RateLimitError as e:
            attempt += 1
            if attempt > MAX_RETRIES:
                sys.stderr.write(f"ERROR: Rate limit after {MAX_RETRIES} retries: {e}\n")
                sys.exit(1)
            delay = min(BASE_DELAY * (2 ** (attempt - 1)) * 2, MAX_DELAY)
            sys.stderr.write(f"WARNING: rate limit (attempt {attempt}). Retry in {delay:.1f}s...\n")
            time.sleep(delay)
        except APIError as e:
            attempt += 1
            if attempt > MAX_RETRIES:
                sys.stderr.write(f"ERROR: API error after {MAX_RETRIES} retries: {e}\n")
                sys.exit(1)
            delay = min(BASE_DELAY * (2 ** (attempt - 1)), MAX_DELAY)
            sys.stderr.write(f"WARNING: API error (attempt {attempt}): {e}. Retry in {delay:.1f}s...\n")
            time.sleep(delay)
        except Exception as e:
            sys.stderr.write(f"ERROR: Non-retryable error: {type(e).__name__}: {e}\n")
            sys.exit(1)

    chunks: List[str] = []
    if stream:
        for chunk in response:
            delta = chunk.choices[0].delta
            if delta and delta.content:
                chunks.append(delta.content)
                sys.stdout.write(delta.content)
                sys.stdout.flush()
        sys.stdout.write("\n")
    else:
        answer = response.choices[0].message.content or ""
        chunks.append(answer)
        sys.stdout.write(answer + "\n")

    return "".join(chunks)


def extract_code(answer: str) -> Optional[str]:
    """Return the contents of the first ```python (or ```) fenced block, if any."""
    m = re.search(r"```(?:python|py)?\s*\n(.*?)```", answer, re.S | re.I)
    return m.group(1).rstrip() + "\n" if m else None


def run_script(path: str, cwd: Optional[str]) -> int:
    """Execute the generated script with the current interpreter; stream its output."""
    sys.stderr.write(f"\n===== RUN: {sys.executable} {path} (cwd={cwd or os.getcwd()}) =====\n")
    proc = subprocess.run(
        [sys.executable, os.path.abspath(path)],
        cwd=cwd or None,
        capture_output=True,
        text=True,
    )
    if proc.stdout:
        sys.stdout.write(proc.stdout)
    if proc.stderr:
        sys.stderr.write("----- STDERR -----\n" + proc.stderr)
    sys.stderr.write(f"===== EXIT {proc.returncode} =====\n")
    return proc.returncode


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Call NVIDIA Nemotron from the command line (generate → save → optionally run).",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    p.add_argument("-p", "--prompt", default=None, help="User prompt text (or use -f).")
    p.add_argument("-f", "--prompt-file", default=None, help="Read the prompt from a file.")
    p.add_argument("-s", "--system", default=None, help="Optional system prompt.")
    p.add_argument("--context", nargs="+", default=None,
                   help="Files to prepend as CONTEXT (real interfaces / data samples).")
    p.add_argument("-t", "--temperature", type=float, default=0.2, help="Sampling temperature.")
    p.add_argument("--no-think", action="store_true", help="Disable reasoning (much faster).")
    p.add_argument("--max-tokens", type=int, default=None, help="Cap response length (avoid truncation).")
    p.add_argument("--timeout", type=float, default=REQUEST_TIMEOUT, help="Per-request timeout, seconds.")
    p.add_argument("--stream", action="store_true", help="Stream tokens to stdout.")
    p.add_argument("--out", default=None, help="Write the full raw answer to this file.")
    p.add_argument("--extract-code", default=None,
                   help="Write the first ```python block from the answer to this file.")
    p.add_argument("--run", action="store_true",
                   help="After --extract-code, execute the script (read the code first!).")
    p.add_argument("--run-cwd", default=None, help="Working directory for --run.")
    return p.parse_args()


def main() -> None:
    args = parse_args()

    system = args.system
    if system is None and args.extract_code:
        system = _CODE_SYSTEM

    client = build_client(args.timeout)
    prompt = build_prompt(args)
    answer = chat_completion(
        client=client,
        prompt=prompt,
        system=system,
        temperature=args.temperature,
        stream=args.stream,
        max_tokens=args.max_tokens,
        no_think=args.no_think,
    )

    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(answer)
        sys.stderr.write(f"\n[saved answer → {args.out}]\n")

    if args.extract_code:
        code = extract_code(answer)
        if not code:
            sys.stderr.write("ERROR: no ```python``` block found in the answer.\n")
            sys.exit(2)
        with open(args.extract_code, "w", encoding="utf-8") as fh:
            fh.write(code)
        sys.stderr.write(f"[saved code → {args.extract_code} ({code.count(chr(10))} lines)]\n")

        if args.run:
            rc = run_script(args.extract_code, args.run_cwd)
            sys.exit(rc)
    elif args.run:
        sys.stderr.write("ERROR: --run requires --extract-code.\n")
        sys.exit(2)


if __name__ == "__main__":
    main()
