"""Ürün işçisi: önizleme videosunda oyuncu kutusu yerine ayak altında animasyonlu halka.

`pipeline.write_preview` dondurulmuş ölçüm kodu olduğu için değiştirilmez; ürün işçisinin
sürecinde bu sürümle değiştirilir. Takip verisine dokunmaz, yalnız önizleme görüntüsünü
etkiler. Takip numarası teşhis için küçük olarak halkanın altında kalır. Önizleme takip
çıktısının hızındadır (~5 kare/sn); akıcı sürüm `scripts/telestrate_video.py`.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from app.tracking import pipeline
from app.tracking.calibration import PitchCalibration
from app.tracking.player_ring import KitPalette, draw_ring, foot_ring
from app.tracking.telestration import TEAM_COLORS


def draw_sample(bgr: np.ndarray, sample: pipeline.SampledObservation, team_by_track: dict[int, int | None],
                factor: float, kits: KitPalette | None = None) -> None:
    """Bir gözlemi `factor` oranında küçültülmüş kareye çizer; `kits` verilirse halkalar forma
    renginde (örnekler çizimden önce bu kareden, kişi kutusunun gövde bandından alınır)."""
    import cv2

    persons = sorted(sample.persons, key=lambda p: p[4])
    teams = {p[0]: pipeline.observed_team(sample, p[0], team_by_track) for p in persons}
    if kits is not None and kits.sampling():
        for tid, x1, y1, x2, y2, _conf in persons:
            kits.observe(bgr, teams[tid], (x1 + x2) / 2 * factor, y2 * factor, (y2 - y1) * factor)
    colors = kits.colors() if kits is not None else TEAM_COLORS
    for tid, x1, y1, x2, y2, _conf in persons:
        color = colors[teams[tid]]
        ring = foot_ring(x1 * factor, y1 * factor, x2 * factor, y2 * factor)
        draw_ring(bgr, ring, color, sample.seconds)
        at = (int(ring[:, 0].mean()) - 6, int(ring[:, 1].max()) + 12)
        cv2.putText(bgr, str(tid), at, cv2.FONT_HERSHEY_SIMPLEX, 0.35, color, 1, cv2.LINE_AA)
    if sample.ball:
        seen = sample.ball_source != "interp"
        cv2.circle(bgr, (int(sample.ball[0] * factor), int(sample.ball[1] * factor)), 5,
                   (255, 255, 255) if seen else (200, 200, 200), 2 if seen else 1, cv2.LINE_AA)


def write_preview(video_path: str | Path, samples: list[pipeline.SampledObservation],
                  team_by_track: dict[int, int | None], calib: PitchCalibration | None,
                  cfg: pipeline.PipelineConfig, out_path: str | Path) -> None:
    """`pipeline.write_preview` ile aynı sözleşme. Çizim, küçültülmüş karede yapılır."""
    import cv2

    by_frame_idx = {s.frame_idx: s for s in samples}
    writer = None
    size = (0, 0)
    kits = KitPalette(TEAM_COLORS)
    fps = pipeline.preview_fps(float(pipeline.video_info(video_path)["fps"]), cfg)
    try:
        for _order, frame_idx, _seconds, rgb in pipeline.iter_video_frames(video_path, fps, cfg.max_seconds):
            sample = by_frame_idx.get(frame_idx)
            bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
            width = bgr.shape[1]
            if writer is None:
                size = pipeline.preview_size(width, bgr.shape[0], cfg.preview_width)
                writer = cv2.VideoWriter(str(out_path), cv2.VideoWriter_fourcc(*"mp4v"), fps, size)
                if not writer.isOpened():
                    raise RuntimeError(f"önizleme video yazıcısı açılamadı: {out_path}")
            frame_calib = sample.calibration if sample is not None and sample.calibration is not None else calib
            if frame_calib is not None:
                pipeline._draw_pitch_lines(bgr, frame_calib)
            if (width, bgr.shape[0]) != size:
                bgr = cv2.resize(bgr, size, interpolation=cv2.INTER_AREA)
            if sample is not None:
                draw_sample(bgr, sample, team_by_track, size[0] / width, kits)
            writer.write(bgr)
    finally:
        if writer is not None:
            writer.release()


def install() -> None:
    """Yalnız ürün işçisinin kendi sürecinde çağrılır."""
    setattr(pipeline, "write_preview", write_preview)  # noqa: B010 — mypy işlev adına atamayı reddeder
