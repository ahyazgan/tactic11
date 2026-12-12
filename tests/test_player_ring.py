"""Ayak altı animasyonlu halka: zamanla döner, bacağı boyamaz, önizlemede kutunun yerini alır."""
from __future__ import annotations

import numpy as np
import pytest

from app.tracking import pipeline, ring_preview
from app.tracking.player_ring import PULSE_S, TURN_S, draw_ring, foot_ring

cv2 = pytest.importorskip("cv2")

GRASS = (60, 130, 70)
COLOR = (60, 80, 230)
BOX = (190.0, 60.0, 230.0, 160.0)


def frame() -> np.ndarray:
    return np.full((240, 420, 3), GRASS, np.uint8)


def drawn(seconds: float, *, base: np.ndarray | None = None, emphasis: bool = False) -> np.ndarray:
    bgr = frame() if base is None else base.copy()
    draw_ring(bgr, foot_ring(*BOX), COLOR, seconds, emphasis=emphasis)
    return bgr


def test_ring_is_flat_and_centred_on_feet():
    ring = foot_ring(*BOX)
    assert ring.mean(axis=0) == pytest.approx((210.0, 160.0))
    assert np.ptp(ring[:, 0]) > 2 * np.ptp(ring[:, 1])


def test_animation_follows_video_clock():
    assert (drawn(1.0) == drawn(1.0)).all()
    assert (drawn(1.0) != drawn(1.3)).any()
    # ışığın başı çeyrek turda sağdan alta geçer (görüntüde y aşağı)
    bright = [np.argwhere(drawn(k * TURN_S / 4).min(axis=2) > 200) for k in (0, 1)]
    assert len(bright[0]) and len(bright[1])
    assert bright[1][:, 0].mean() > bright[0][:, 0].mean()


def test_legs_stay_in_front_of_ring():
    base = frame()
    base[60:160, 203:217] = (240, 240, 240)          # beyaz bacak, halkanın içinden geçer
    out = drawn(0.4, base=base)
    assert (out[100:158, 204:216] == 240).all()
    assert (out != base).any()


def test_ring_at_image_border_and_outside():
    bgr = frame()
    draw_ring(bgr, foot_ring(-20, 180, 10, 239), COLOR, 0.0)
    assert (bgr != frame()).any()
    bgr = frame()
    draw_ring(bgr, foot_ring(900, 900, 930, 990), COLOR, PULSE_S / 2)
    assert (bgr == frame()).all()


def test_preview_draws_ring_not_box():
    sample = pipeline.SampledObservation(0, 0, 0.5, [(7, *BOX, 0.9)], None)
    bgr = frame()
    ring_preview.draw_sample(bgr, sample, {7: 1}, 1.0)
    assert (bgr[50:120] == GRASS).all()              # kutunun üst yarısı artık çizilmez
    assert (bgr[150:175, 160:260] != GRASS).any()


def test_preview_video_written_at_contract_size(tmp_path, monkeypatch):
    rgb = np.zeros((1080, 4096, 3), np.uint8)
    monkeypatch.setattr(pipeline, "video_info", lambda _: {"fps": 25})
    monkeypatch.setattr(pipeline, "iter_video_frames", lambda *a: iter([(0, 0, 0.0, rgb), (1, 6, 0.24, rgb)]))
    monkeypatch.setattr(pipeline, "write_preview", pipeline.write_preview)
    ring_preview.install()
    out = tmp_path / "preview.mp4"
    sample = pipeline.SampledObservation(0, 0, 0.0, [(7, 2000.0, 500.0, 2040.0, 600.0, 0.9)], None)
    pipeline.write_preview("unused", [sample], {}, None, pipeline.PipelineConfig(), out)
    cap = cv2.VideoCapture(str(out))
    assert (cap.get(cv2.CAP_PROP_FRAME_WIDTH), cap.get(cv2.CAP_PROP_FRAME_HEIGHT)) == (1600, 422)
    assert cap.get(cv2.CAP_PROP_FRAME_COUNT) == 2
    cap.release()
