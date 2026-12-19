"""Single-worker, coalescing scheduler for symbol markup."""
import threading
import time


class MarkupScheduler:
    def __init__(self, symbols, calculate, period, retry_delay=30.0,
                 stale_delay=2.0, log=print):
        self.symbols = tuple(dict.fromkeys(symbols))
        self.calculate = calculate
        self.period = max(float(period), 0.1)
        self.retry_delay = max(float(retry_delay), 0.1)
        self.stale_delay = max(float(stale_delay), 0.1)
        self.log = log
        self._cv = threading.Condition()
        self._pending = {}
        self._stopped = False

    def notify(self, sym, delay=0.0):
        if sym not in self.symbols:
            return
        with self._cv:
            self._pending.setdefault(sym, time.monotonic() + max(0.0, delay))
            self._cv.notify()

    def stop(self):
        with self._cv:
            self._stopped = True
            self._cv.notify_all()

    def run(self):
        deadline = time.monotonic() + self.period
        while True:
            with self._cv:
                while True:
                    if self._stopped:
                        return
                    now = time.monotonic()
                    if now >= deadline:
                        for sym in self.symbols:
                            self._pending.setdefault(sym, now)
                        deadline = now + self.period
                    ready = next((sym for sym, due in self._pending.items() if due <= now), None)
                    if ready is not None:
                        del self._pending[ready]
                        break
                    wake = min([deadline, *self._pending.values()])
                    self._cv.wait(max(0, wake - now))
            try:
                success = self.calculate(ready)
            except Exception as exc:  # noqa: BLE001
                self.log(f"[{ready}] ошибка планировщика разметки: {exc}")
                success = False
            if not success:
                with self._cv:
                    delay = self.stale_delay if success is None else self.retry_delay
                    self._pending[ready] = max(self._pending.get(ready, 0),
                                               time.monotonic() + delay)
                    self._cv.notify()
