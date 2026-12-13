"""Operatör olay işaretleme: maçı izleyen kişi olayı yazar, telestrasyon alt yazı olarak gösterir.

    python -m scripts.olay_isaretle --out data/tracking/live/990201/olaylar.jsonl \\
        [--roster kadro.json] [--lag 1.5]

Komutlar (Enter ile):
    b [mm:ss]     başlama vuruşu: saat şimdi bu dakikadan (varsayılan 00:00) işlemeye başlar
    dk mm:ss      saati düzelt: şu an maçın bu dakikası
    e 7 o         ev sahibi 7 numara orta (d = deplasman; numara isteğe bağlı)
    12:30 d 10 ş  olayı açıkça 12:30'a yaz (maç sonrası / düzeltme; saat gerekmez)
    geri          son olayı sil
    ?             olay kodları;  q  çıkış

Aynı dosya `scripts.telestrate_live --events` / `scripts.telestrate_video --events` ile
okunur; canlıda her segmentte yeniden okunduğu için işaretlenen olay sonraki segmentte
görünür. Kodlar ve zaman kuralı: app/tracking/operator_events.py.
"""
from __future__ import annotations

import argparse
import json
import time
from dataclasses import dataclass
from pathlib import Path

from app.tracking.operator_events import (
    EVENT_CODES,
    OPERATOR_LAG_S,
    OperatorEvent,
    Roster,
    append,
    caption,
    parse_tag,
)


@dataclass
class Clock:
    """Maç saati: `base_minute`, monotonik `base_t` anında; başlamadıysa None."""
    base_minute: float | None = None
    base_t: float = 0.0

    def set(self, minute: float, now: float) -> None:
        self.base_minute, self.base_t = minute, now

    def minute(self, now: float) -> float | None:
        return None if self.base_minute is None else self.base_minute + (now - self.base_t) / 60.0


def _mmss(text: str) -> float:
    m, _, s = text.partition(":")
    if not m.isdigit() or not s.isdigit() or int(s) >= 60:
        raise ValueError("zaman mm:ss olmalı (ör. 23:10)")
    return int(m) + int(s) / 60.0


def fmt(minute: float) -> str:
    total = round(minute * 60)
    return f"{total // 60:02d}:{total % 60:02d}"


def handle(line: str, clock: Clock, out: Path, roster: Roster, lag_s: float, now: float) -> str:
    """Bir komutu uygula, operatöre gösterilecek yanıtı döndür."""
    words = line.strip().lower().split()
    if not words:
        return ""
    if words[0] == "?":
        return "olaylar: " + ", ".join(f"{k}={v}" for k, v in EVENT_CODES.items())
    if words[0] in ("b", "dk"):
        if words[0] == "dk" and len(words) != 2:
            raise ValueError("dk mm:ss")
        minute = _mmss(words[1]) if len(words) > 1 else 0.0
        clock.set(minute, now)
        return f"saat {fmt(minute)}'dan işliyor"
    if words[0] == "geri":
        with out.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"undo": True}) + "\n")
        return "son olay silindi"
    given, team, number, kind = parse_tag(line)
    if given is None:
        current = clock.minute(now)
        if current is None:
            raise ValueError("saat başlamadı: önce 'b' (başlama vuruşu) ya da 'dk mm:ss', ya da zamanı yazın")
        given = max(0.0, current - lag_s / 60.0)
    event = OperatorEvent(round(given, 4), team, kind, number)
    append(out, event)
    return f"{fmt(event.minute)}  {caption(event, roster)}"


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", type=Path, required=True, help="olay dosyası (JSONL; yoksa oluşturulur)")
    p.add_argument("--roster", default=None, help="kadro JSON (takım adları, numara → isim)")
    p.add_argument("--lag", type=float, default=OPERATOR_LAG_S, help="olay ile Enter arası saniye")
    args = p.parse_args()
    roster = Roster.load(args.roster)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    clock = Clock()
    print("hazır — 'b' başlama vuruşu, '?' kodlar, 'q' çıkış", flush=True)
    while True:
        try:
            line = input("> ")
        except EOFError:
            return 0
        if line.strip().lower() == "q":
            return 0
        try:
            reply = handle(line, clock, args.out, roster, args.lag, time.monotonic())
        except ValueError as exc:
            reply = f"hata: {exc}"
        if reply:
            print(reply, flush=True)


if __name__ == "__main__":
    raise SystemExit(main())
