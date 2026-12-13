"""Operatörün işaretlediği olaylar → telestrasyonda alt yazı ("Beşiktaş · 7 Rafa Silva · orta").

Neden operatör: videodan otomatik pas/orta tespiti ölçüldüğünde güvenilir değildi
(docs/VIDEO-OLAY-SONUCLARI.md: 36 pas adayından 8'i gerçek pasla eşleşti) ve takip
oyuncunun forma numarasını okumuyor. Bu yüzden olayı ve oyuncuyu maçı izleyen kişi
girer; sistem yalnız zamanı tutar ve videoya yazar.

Giriş satırı (`parse_tag`): ``<takım> [numara] <olay>``; takım ``e`` (ev sahibi) ya da
``d`` (deplasman), olay kodu `EVENT_CODES`'tan. Örnek: ``e 7 o`` → ev sahibi 7 numara orta.
Başına ``mm:ss`` eklenirse olay o dakikaya yazılır (maç sonrası işaretleme / düzeltme).

Zaman: tuşa basılan an, `OPERATOR_LAG_S` kadar geri alınır — operatör olayı görüp
yazana kadar geçen süre. Alt yazı olaydan itibaren `SHOW_S` saniye görünür.

Kadro (isteğe bağlı JSON): ``{"home_name": "Beşiktaş", "away_name": "Antalyaspor",
"home": {"7": "Rafa Silva"}, "away": {"10": "..."}}``; numara kadroda yoksa yalnız numara yazılır.
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path

EVENT_CODES = {
    "o": "orta", "p": "pas", "ş": "şut", "s": "şut", "g": "gol", "k": "kurtarış",
    "f": "faul", "kz": "top kazandı", "kb": "top kaybetti", "ko": "korner",
    "of": "ofsayt", "sk": "sarı kart", "kk": "kırmızı kart", "dr": "çalım",
}
OPERATOR_LAG_S = 1.5   # olay ile tuşa basma arası (varsayılan; ölçülmedi, operatöre göre ayarlanır)
SHOW_S = 4.0           # alt yazı ekranda kalma süresi
TEAM_KEYS = {"e": 0, "d": 1}

_TIME = re.compile(r"^(\d{1,3}):([0-5]\d)$")


@dataclass(frozen=True)
class OperatorEvent:
    minute: float          # maç dakikası (olayın kendisi, gecikme düşülmüş)
    team: int              # 0 ev sahibi, 1 deplasman
    kind: str              # EVENT_CODES değeri, ör. "orta"
    number: int | None = None


@dataclass(frozen=True)
class Roster:
    names: tuple[str, str] = ("Ev sahibi", "Deplasman")
    players: tuple[dict[str, str], dict[str, str]] = ({}, {})

    @classmethod
    def load(cls, path: str | Path | None) -> Roster:
        if path is None:
            return cls()
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls((str(data.get("home_name", "Ev sahibi")), str(data.get("away_name", "Deplasman"))),
                   ({str(k): str(v) for k, v in data.get("home", {}).items()},
                    {str(k): str(v) for k, v in data.get("away", {}).items()}))


def parse_tag(line: str) -> tuple[float | None, int, int | None, str]:
    """``[mm:ss] <e|d> [numara] <olay>`` → (dakika ya da None, takım, numara, olay adı).
    Geçersiz girişte ValueError (mesaj operatöre gösterilir)."""
    parts = line.strip().lower().split()
    minute: float | None = None
    if parts and (m := _TIME.match(parts[0])):
        minute = int(m.group(1)) + int(m.group(2)) / 60.0
        parts = parts[1:]
    if len(parts) not in (2, 3) or parts[0] not in TEAM_KEYS:
        raise ValueError("biçim: [mm:ss] e|d [numara] olay   (ör. e 7 o)")
    number = None
    if len(parts) == 3:
        if not parts[1].isdigit() or not 0 <= int(parts[1]) <= 99:
            raise ValueError("numara 0–99 olmalı")
        number = int(parts[1])
    if parts[-1] not in EVENT_CODES:
        raise ValueError("olay kodu: " + ", ".join(f"{k}={v}" for k, v in EVENT_CODES.items()))
    return minute, TEAM_KEYS[parts[0]], number, EVENT_CODES[parts[-1]]


def caption(event: OperatorEvent, roster: Roster) -> str:
    """"Beşiktaş · 7 Rafa Silva · orta"; numara yoksa "Beşiktaş · orta"."""
    parts = [roster.names[event.team]]
    if event.number is not None:
        name = roster.players[event.team].get(str(event.number))
        parts.append(f"{event.number} {name}" if name else str(event.number))
    parts.append(event.kind)
    return " · ".join(parts)


def active(events: list[OperatorEvent], minute: float, show_s: float = SHOW_S) -> OperatorEvent | None:
    """`minute` anında ekranda olması gereken olay: başlamış ve `show_s` dolmamış en yenisi."""
    live = [e for e in events if e.minute <= minute < e.minute + show_s / 60.0]
    return max(live, key=lambda e: e.minute) if live else None


def append(path: str | Path, event: OperatorEvent) -> None:
    with Path(path).open("a", encoding="utf-8") as f:
        f.write(json.dumps(asdict(event), ensure_ascii=False) + "\n")


def load(path: str | Path | None) -> list[OperatorEvent]:
    """JSONL olay dosyası; yoksa boş. Bozuk satır (yazılırken okunmuş olabilir) atlanır;
    "geri al" satırı (``{"undo": true}``) önceki olayı siler."""
    if path is None or not Path(path).is_file():
        return []
    out: list[OperatorEvent] = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if row.get("undo"):
            if out:
                out.pop()
            continue
        out.append(OperatorEvent(float(row["minute"]), int(row["team"]), str(row["kind"]),
                                 None if row.get("number") is None else int(row["number"])))
    return out
