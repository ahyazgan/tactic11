import json
from pathlib import Path

import pytest

from app.tracking.operator_events import (
    OperatorEvent,
    Roster,
    active,
    caption,
    load,
    parse_tag,
)
from scripts.olay_isaretle import Clock, handle

ROSTER = Roster(("Beşiktaş", "Antalyaspor"), ({"7": "Rafa Silva"}, {}))


def test_parse_tag_forms() -> None:
    assert parse_tag("e 7 o") == (None, 0, 7, "orta")
    assert parse_tag("d ş") == (None, 1, None, "şut")
    assert parse_tag("12:30 d 10 kz") == (12.5, 1, 10, "top kazandı")
    for bad in ("x 7 o", "e 7", "e 100 o", "e 7 zz", ""):
        with pytest.raises(ValueError):
            parse_tag(bad)


def test_caption_uses_roster_name_when_known() -> None:
    assert caption(OperatorEvent(3.0, 0, "orta", 7), ROSTER) == "Beşiktaş · 7 Rafa Silva · orta"
    assert caption(OperatorEvent(3.0, 1, "şut", 9), ROSTER) == "Antalyaspor · 9 · şut"
    assert caption(OperatorEvent(3.0, 1, "faul"), Roster()) == "Deplasman · faul"


def test_active_shows_latest_for_a_few_seconds() -> None:
    events = [OperatorEvent(10.0, 0, "pas", 4), OperatorEvent(10.05, 1, "top kazandı", 8)]
    assert active(events, 9.99) is None
    assert active(events, 10.02) == events[0]
    assert active(events, 10.06) == events[1]           # yenisi eskisinin yerine geçer
    assert active(events, 10.05 + 4.1 / 60.0) is None    # 4 sn sonra kalkar


def test_operator_session_writes_events_with_lag_and_undo(tmp_path: Path) -> None:
    out, clock = tmp_path / "olaylar.jsonl", Clock()
    with pytest.raises(ValueError):
        handle("e 7 o", clock, out, ROSTER, 1.5, now=0.0)  # saat başlamadı
    assert handle("b", clock, out, ROSTER, 1.5, now=100.0) == "saat 00:00'dan işliyor"
    reply = handle("e 7 o", clock, out, ROSTER, 1.5, now=100.0 + 61.5)  # 1:01,5 → olay 1:00
    assert reply == "01:00  Beşiktaş · 7 Rafa Silva · orta"
    handle("45:00 d 9 ş", clock, out, ROSTER, 1.5, now=200.0)           # açık zaman
    handle("geri", clock, out, ROSTER, 1.5, now=201.0)
    handle("dk 20:00", clock, out, ROSTER, 1.5, now=300.0)
    handle("d kb", clock, out, ROSTER, 1.5, now=301.5)
    events = load(out)
    assert [(round(e.minute, 3), e.team, e.kind, e.number) for e in events] == [
        (1.0, 0, "orta", 7), (20.0, 1, "top kaybetti", None)]


def test_load_skips_partial_line_and_roster_file(tmp_path: Path) -> None:
    path = tmp_path / "olaylar.jsonl"
    path.write_text(json.dumps({"minute": 2.0, "team": 0, "kind": "gol", "number": 9}) + "\n{\"minu",
                    encoding="utf-8")
    assert load(path) == [OperatorEvent(2.0, 0, "gol", 9)]
    assert load(tmp_path / "yok.jsonl") == []
    roster_file = tmp_path / "kadro.json"
    roster_file.write_text(json.dumps({"home_name": "Beşiktaş", "home": {"7": "Rafa Silva"}}), encoding="utf-8")
    roster = Roster.load(roster_file)
    assert roster.names == ("Beşiktaş", "Deplasman") and roster.players[0] == {"7": "Rafa Silva"}
