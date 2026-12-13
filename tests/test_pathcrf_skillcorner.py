import pandas as pd

from scripts.pathcrf_skillcorner import MODEL_FPS, passes_from_events


def _ev(frame, player, receiver, kind, episode=1):
    return {"frame_id": frame, "player_id": player, "receiver_id": receiver,
            "event_type": kind, "episode_id": episode}


def test_kick_becomes_pass_with_arrival_at_next_event():
    events = pd.DataFrame([
        _ev(100, "home_7", "home_9", "kick"),
        _ev(150, "home_9", "home_9", "control"),
        _ev(200, "home_9", "away_4", "kick"),
        _ev(240, "away_4", "away_4", "control"),
    ])
    passes = passes_from_events(events)
    assert [(p["from_player_external_id"], p["to_player_external_id"], p["complete"]) for p in passes] == [
        (7, 9, True), (9, 4, False)]
    assert passes[0]["minute"] == 100 / MODEL_FPS / 60
    assert passes[0]["flight_seconds"] == 50 / MODEL_FPS


def test_outside_receiver_episode_end_and_self_kick_are_not_passes():
    events = pd.DataFrame([
        _ev(100, "home_7", "out_left", "kick"),
        _ev(120, "home_7", "home_7", "kick"),
        _ev(130, "home_7", "home_9", "kick"),
        _ev(140, "home_9", "home_9", "control", episode=2),
    ])
    assert passes_from_events(events) == []
    assert passes_from_events(pd.DataFrame()) == []
