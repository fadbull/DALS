#!/bin/bash
# Установка распределения моделей для ВСЕХ проектов:
#   ~/.claude/agents/{coder,fast-search,quick-runner}.md  — субагенты (Sonnet / Haiku)
#   ~/.claude/CLAUDE.md                                    — системная инструкция (Opus = архитектор)
# Повторный запуск безопасен: агенты перезаписываются, блок в CLAUDE.md обновляется, а не дублируется.
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$HOME/.claude/agents"
cp "$DIR"/agents/*.md "$HOME/.claude/agents/"
echo "агенты: $(ls "$DIR"/agents | tr "\n" " ")→ ~/.claude/agents/"

TARGET="$HOME/.claude/CLAUDE.md"
BEGIN="<!-- models-routing:begin -->"
END="<!-- models-routing:end -->"
touch "$TARGET"
cp "$TARGET" "$TARGET.bak"
# вырезать старый блок, если был
awk -v b="$BEGIN" -v e="$END" '$0==b{skip=1} !skip{print} $0==e{skip=0}' "$TARGET.bak" > "$TARGET"
{ echo; echo "$BEGIN"; cat "$DIR/CLAUDE.md"; echo "$END"; } >> "$TARGET"
echo "инструкция добавлена в ~/.claude/CLAUDE.md (копия прежнего — CLAUDE.md.bak)"
