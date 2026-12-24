"""`--keep-up` + olay önceliği benzetimi: görünen olay payı ile gecikme takası.

    python -m scripts.sim_event_segments --work-s 96

Seçimi canlı modun kendi kuralı (`canli_mac.to_promote`) yapar; yalnız takip süresi
(segment başına sabit `--work-s`) ve olay dakikaları (Poisson) varsayımdır. Gerçek
operatörün olayları kümelenir, gerçek takip süresi oynar: sayılar karşılaştırma içindir.
"""
from __future__ import annotations

import argparse
import math
import random
import statistics

from scripts.canli_mac import to_promote

SEGMENT_S = 30.0


def simulate(events: set[int], *, segments: int, work_s: float,
             prefer_events: bool) -> tuple[list[float], float, float]:
    """→ (işlenen her segmentin gecikmesi sn, işlenen olaylı segment payı, kapsama)."""
    names = [f"seg_{i:04d}.mp4" for i in range(segments)]
    promoted: list[str] = []
    lags: list[float] = []
    now = SEGMENT_S
    while True:
        closed = names[:min(segments, int(now // SEGMENT_S))]
        choice = to_promote(closed, promoted, set(promoted), keep_up=True,
                            events=events if prefer_events else None, segment_seconds=SEGMENT_S)
        if not choice:
            if len(closed) == segments:
                break
            now = (len(closed) + 1) * SEGMENT_S
            continue
        now += work_s
        promoted += choice
        # canli_mac.latency gibi: kaynak bitince akış saati durur
        lags.append(min(now, segments * SEGMENT_S) - (names.index(choice[0]) + 1) * SEGMENT_S)
    done = {names.index(n) for n in promoted}
    return lags, len(events & done) / len(events) if events else 1.0, len(done) / segments


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--work-s", type=float, default=96.0, help="segment başına takip süresi (ölçülen: ~96)")
    p.add_argument("--minutes", type=float, default=45.0)
    p.add_argument("--runs", type=int, default=200)
    args = p.parse_args()
    segments = int(args.minutes * 60 / SEGMENT_S)
    for per_minute in (0.25, 0.5, 1.0, 2.0):
        chance = 1 - math.exp(-per_minute * SEGMENT_S / 60)
        for prefer in (False, True):
            lags: list[float] = []
            shown: list[float] = []
            for seed in range(args.runs):
                rng = random.Random(seed)
                events = {i for i in range(segments) if rng.random() < chance}
                if not events:
                    continue
                run_lags, share, _coverage = simulate(events, segments=segments, work_s=args.work_s,
                                                      prefer_events=prefer)
                lags += run_lags
                shown.append(share)
            print(f"olay/dk {per_minute:<4} · öncelik {'var' if prefer else 'yok'} · "
                  f"olaylı segment görünen %{100 * statistics.mean(shown):.0f} · "
                  f"gecikme medyan {statistics.median(lags):.0f} sn, en çok {max(lags):.0f} sn")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
