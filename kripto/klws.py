"""Closed 1-minute Binance perp bars over the PUBLIC kline websocket (insilico LT40W 2026-12-01; spec research/is3/lt40s_spec.json).

Why: a 40-coin resting ladder (backlog LT40S) cannot poll REST klines every minute at the server's polite <= 1 request/s (40 coins x 1.5 s = 60 s).
What: ONE connection to wss://fstream.binance.com/market/stream?streams=<sym>@kline_1m/... (public, unauthenticated, read-only market data;
HARD RULE 1 as amended 2026-11-10). Legacy /ws/ and /public/ws/ paths connect but deliver nothing (probed 2026-12-01). Only CLOSED bars
(k.x true) are kept, in kripto.ladder's layout: per coin a deque of (open_ms, low, close).
Wired into kripto.ladder 2026-12-02 (LT40S research): one feed for every ladder rule's coins + held coins; REST only for history and late bars. Usage:
    feed = KlineFeed(["BTC", "ETH"]); feed.start(); ... feed.new_bars("BTC", after_open_ms) ... feed.age_s()
"""
from __future__ import annotations

import asyncio
import json
import threading
import time
from collections import deque

BASE = "wss://fstream.binance.com/market/stream?streams="
RECONNECT_S = 23 * 3600          # Binance drops a connection after 24 h: reconnect on our schedule
KEEP = 1442                      # bars per coin (the ladder's WIN + 2)


def sym(coin: str) -> str:
    return f"{coin}USDT"


def url(coins: list[str]) -> str:
    return BASE + "/".join(f"{sym(c).lower()}@kline_1m" for c in coins)


def parse(msg: str | dict) -> tuple[str, int, float, float] | None:
    """One combined-stream kline message -> (coin, open_ms, low, close) if the bar is CLOSED, else None."""
    m = json.loads(msg) if isinstance(msg, str) else msg
    d = m.get("data", m)
    k = d.get("k") if isinstance(d, dict) else None
    if not k or d.get("e") != "kline" or k.get("i") != "1m" or not k.get("x"):
        return None
    s = k.get("s") or d.get("s", "")
    if not s.endswith("USDT"):
        return None
    return s.removesuffix("USDT"), int(k["t"]), float(k["l"]), float(k["c"])


class KlineFeed:
    def __init__(self, coins: list[str], keep: int = KEEP):
        self.coins = list(coins)
        self.bars: dict[str, deque] = {c: deque(maxlen=keep) for c in self.coins}
        self.lock = threading.Lock()
        self.last_msg = 0.0
        self.connects = 0
        self.errors: list[str] = []
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    # ---- data -----------------------------------------------------------------------------------------------------
    def add(self, coin: str, o: int, lo: float, c: float) -> bool:
        """Append a closed bar; ignores duplicates and out-of-order bars. Returns True if stored."""
        with self.lock:
            b = self.bars.setdefault(coin, deque(maxlen=KEEP))
            if b and o <= b[-1][0]:
                return False
            b.append((o, lo, c))
            return True

    def on_message(self, msg) -> None:
        self.last_msg = time.time()
        r = parse(msg)
        if r and r[0] in self.bars:
            self.add(*r)

    def new_bars(self, coin: str, after_open_ms: int) -> list[tuple]:
        with self.lock:
            return [x for x in self.bars.get(coin, ()) if x[0] > after_open_ms]

    def last_open(self, coin: str) -> int | None:
        with self.lock:
            b = self.bars.get(coin)
            return b[-1][0] if b else None

    def age_s(self) -> float:
        """Seconds since the last message of any kind (a closed bar per coin arrives every minute; ticks every ~250 ms)."""
        return time.time() - self.last_msg if self.last_msg else float("inf")

    # ---- connection -----------------------------------------------------------------------------------------------
    async def _run(self):
        import websockets
        while not self._stop.is_set():
            try:
                async with websockets.connect(url(self.coins), ping_interval=60, max_size=2 ** 22, open_timeout=20) as ws:
                    self.connects += 1
                    opened = time.time()
                    while not self._stop.is_set() and time.time() - opened < RECONNECT_S:
                        try:
                            self.on_message(await asyncio.wait_for(ws.recv(), timeout=30))
                        except asyncio.TimeoutError:
                            pass
            except Exception as e:
                self.errors = (self.errors + [f"{time.strftime('%FT%TZ', time.gmtime())} {e!r}"[:160]])[-20:]
                await asyncio.sleep(5)

    def start(self) -> "KlineFeed":
        self._thread = threading.Thread(target=lambda: asyncio.run(self._run()), name="klws", daemon=True)
        self._thread.start()
        return self

    def stop(self) -> None:
        self._stop.set()
