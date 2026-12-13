"""Run the external PathCRF model on SkillCorner open data and write its passes.

Measurement only (docs/measurements/pathcrf-skillcorner-2017461-preregistration.json).
PathCRF (https://github.com/hyunsungkim-ds/pathcrf, MPL-2.0) is NOT a project
dependency and is not vendored: pass a local clone with ``--pathcrf-repo`` and a
folder holding pandas<3, pyarrow and torch_geometric with ``--extra-path``.
The ball is never given to the model; only the 22 player trajectories.

    venv-cv\\Scripts\\python.exe -m scripts.pathcrf_skillcorner \\
        --dir data/tracking/skillcorner/2017461 --pathcrf-repo <clone> \\
        --extra-path <pkgs> --out pathcrf_passes.json

Then score with ``scripts.audit_skillcorner_passes --external-passes``.
"""
from __future__ import annotations

import argparse
import importlib
import json
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np

SRC_FPS = 10.0       # SkillCorner tracking
MODEL_FPS = 25.0     # PathCRF Sportec training data; resampled to 5 fps inside
SAMPLE_FREQ = 5
HALF_L, HALF_W = 52.5, 34.0


def _read(d: Path) -> tuple[dict[int, str], list[dict[str, Any]]]:
    meta = json.loads((d / "match.json").read_text(encoding="utf-8"))
    home = meta["home_team"]["id"]
    side = {p["id"]: ("home" if p["team_id"] == home else "away") for p in meta["players"]}
    rows = []
    with open(d / "tracking.jsonl", encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            if row.get("period") is None or not row.get("player_data"):
                continue
            rows.append(row)
    return side, rows


def build_tracking(d: Path, pd: Any, utils: Any) -> Any:
    """SkillCorner 10 fps -> PathCRF 25 fps frame table with running features."""
    side, rows = _read(d)
    periods = []
    for period in sorted({r["period"] for r in rows}):
        recs = [r for r in rows if r["period"] == period]
        src = _wide(recs, side, pd)
        t_src = src.index.to_numpy() / SRC_FPS
        t = np.arange(round(t_src[0] * MODEL_FPS), round(t_src[-1] * MODEL_FPS) + 1) / MODEL_FPS
        out = pd.DataFrame(index=pd.Index(np.round(t * MODEL_FPS).astype(int), name="frame_id"))
        for col in src.columns:
            s = src[col]
            ok = s.notna().to_numpy()
            if ok.sum() < 2:
                continue
            first, last = t_src[ok][0], t_src[ok][-1]
            vals = np.interp(t, t_src[ok], s.to_numpy()[ok])
            vals[(t < first) | (t > last)] = np.nan   # no extrapolation past a substitution
            out[col] = vals
        # alive: both 10 fps neighbours exist and are consecutive frames
        frames = src.index.to_numpy()
        pos = np.searchsorted(t_src, t, side="right") - 1
        pos = np.clip(pos, 0, len(frames) - 2)
        exact = np.isclose(t_src[pos], t) | np.isclose(t_src[pos + 1], t)
        alive = (frames[pos + 1] - frames[pos] == 1) | (exact & (np.abs(t_src[pos] - t) < 1e-6))
        out["ball_state"] = np.where(alive, "alive", "dead")
        out["period_id"] = period
        out["timestamp"] = t - t[0]
        periods.append(out)
    tracking = pd.concat(periods).reset_index()
    tracking["ball_owning_team_id"] = np.nan
    tracking, _ = utils.label_frames_and_episodes(tracking, fps=MODEL_FPS)
    tracking, _ = utils.label_phases(tracking)
    return utils.calculate_running_features(tracking, fps=MODEL_FPS).reset_index(drop=True)


def _wide(recs: list[dict[str, Any]], side: dict[int, str], pd: Any) -> Any:
    data: dict[str, dict[int, float]] = {}
    for r in recs:
        for p in r["player_data"]:
            if p.get("x") is None:
                continue
            key = f"{side[p['player_id']]}_{p['player_id']}"
            data.setdefault(f"{key}_x", {})[r["frame"]] = p["x"] + HALF_L
            data.setdefault(f"{key}_y", {})[r["frame"]] = p["y"] + HALF_W
        ball = r.get("ball_data") or {}
        if ball.get("x") is not None:
            data.setdefault("ball_x", {})[r["frame"]] = ball["x"] + HALF_L
            data.setdefault("ball_y", {})[r["frame"]] = ball["y"] + HALF_W
    return pd.DataFrame(data).sort_index()


def passes_from_events(events: Any) -> list[dict[str, Any]]:
    """PathCRF kick -> pass; arrival is the next detected event in the episode."""
    out: list[dict[str, Any]] = []
    if events.empty:
        return out
    events = events.sort_values("frame_id").reset_index(drop=True)
    for i, ev in events.iterrows():
        src, dst = str(ev["player_id"]), str(ev["receiver_id"])
        if ev["event_type"] != "kick" or not dst.startswith(("home_", "away_")) or src == dst:
            continue
        nxt = events.iloc[i + 1] if i + 1 < len(events) else None
        if nxt is None or nxt["episode_id"] != ev["episode_id"]:
            continue
        dep = float(ev["frame_id"]) / MODEL_FPS
        arr = float(nxt["frame_id"]) / MODEL_FPS
        out.append({
            "minute": dep / 60.0,
            "flight_seconds": arr - dep,
            "from_player_external_id": int(src.split("_")[1]),
            "to_player_external_id": int(dst.split("_")[1]),
            "complete": src.split("_")[0] == dst.split("_")[0],
        })
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dir", type=Path, required=True)
    ap.add_argument("--pathcrf-repo", type=Path, required=True)
    ap.add_argument("--extra-path", type=Path, required=True)
    ap.add_argument("--trial", default="140")
    ap.add_argument("--model-file", default="state_dict_best.pt")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    sys.path[:0] = [str(args.extra_path), str(args.pathcrf_repo)]
    pd = importlib.import_module("pandas")
    torch = importlib.import_module("torch")
    utils = importlib.import_module("datatools.utils")
    postprocess = importlib.import_module("datatools.postprocess")
    inference = importlib.import_module("inference").inference
    mutils = importlib.import_module("models.utils")

    t0 = time.time()
    tracking = build_tracking(args.dir, pd, utils)
    t_prep = time.time() - t0
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    save = args.pathcrf_repo / "saved" / args.trial
    trial = json.loads((save / "args.json").read_text(encoding="utf-8"))
    torch.manual_seed(trial.get("seed", 128))
    model = mutils.build_model(trial, device=device)
    model.load_state_dict(torch.load(save / "model" / args.model_file, map_location=device, weights_only=True))
    t1 = time.time()
    _, _, pred, stats = inference(
        model, tracking, ball_feature=trial.get("ball_feature", False),
        use_crf=trial.get("crf_weight", 0) > 0, decode="indep", correct_episode_lasts=True,
        evaluate=False, window_seconds=trial.get("window_seconds"), fps=MODEL_FPS,
        sample_freq=SAMPLE_FREQ, skip_red_phases=True)
    valid = pred.index[pred["edge_src"].notna()]
    events = postprocess.detect_events(tracking[tracking["frame_id"].isin(valid)], pred.loc[valid])
    passes = passes_from_events(events)
    alive = tracking["ball_state"] == "alive"
    report = {
        "model": f"pathcrf saved/{args.trial}/model/{args.model_file}",
        "frames_25fps": int(len(tracking)), "alive_frames_25fps": int(alive.sum()),
        "predicted_frames_25fps": int(len(valid)),
        "events": int(len(events)), "passes": passes,
        "event_types": events["event_type"].value_counts().to_dict() if len(events) else {},
        "seconds": {"prepare": round(t_prep, 1), "inference": round(time.time() - t1, 1)},
        "device": str(device),
    }
    args.out.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "passes"} | {"n_passes": len(passes)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
