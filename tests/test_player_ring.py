"""Ayak altı animasyonlu halka: zamanla döner, bacağı boyamaz, önizlemede kutunun yerini alır."""
from __future__ import annotations

import numpy as np
import pytest

from app.tracking import pipeline, ring_preview
from app.tracking.player_ring import (
    KIT_EVERY,
    KIT_MIN_SAMPLES,
    PULSE_S,
    TURN_S,
    KitPalette,
    draw_ring,
    foot_ring,
    kit_sample,
)
from app.tracking.telestration import TEAM_COLORS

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


BLUE, WHITE = (200, 60, 20), (235, 235, 235)


def player(bgr: np.ndarray, x: int, kit: tuple[int, int, int]) -> tuple[float, float, float]:
    """Ayakları y=160'ta, 100 px boyunda forma renkli dikdörtgen oyuncu → (ayak x, ayak y, boy)."""
    bgr[60:160, x - 10:x + 10] = kit
    return float(x), 160.0, 100.0


def learned(kits: dict[int, tuple[int, int, int]]) -> KitPalette:
    palette = KitPalette(TEAM_COLORS)
    bgr = frame()
    feet = {team: player(bgr, 100 + 150 * team, kit) for team, kit in kits.items()}
    for _ in range(KIT_MIN_SAMPLES):
        for team, foot in feet.items():
            palette.observe(bgr, team, *foot)
    return palette


def test_kit_sample_reads_torso_and_skips_grass():
    bgr = frame()
    assert kit_sample(bgr, 100.0, 160.0, 100.0) is None
    assert kit_sample(bgr, *player(bgr, 100, BLUE)) == pytest.approx(BLUE)


def test_rings_take_kit_colours_once_both_teams_learned():
    colors = learned({0: BLUE, 1: WHITE}).colors()
    assert colors[1] == (245, 245, 245)               # renksiz açık forma → beyaz halka
    assert colors[0][0] >= 220 and colors[0][0] > 1.5 * colors[0][2]   # mavi, canlı tonda
    assert colors[None] == TEAM_COLORS[None]


def test_fixed_colours_until_enough_samples_or_when_kits_alike():
    palette = KitPalette(TEAM_COLORS)
    bgr = frame()
    palette.observe(bgr, 0, *player(bgr, 100, BLUE))
    palette.observe(bgr, 1, *player(bgr, 250, WHITE))
    assert palette.colors() == TEAM_COLORS
    assert learned({0: WHITE, 1: (225, 230, 230)}).colors() == TEAM_COLORS
    assert learned({0: BLUE}).colors() == TEAM_COLORS


def test_kits_sampled_every_few_frames():
    palette = KitPalette(TEAM_COLORS)
    assert [palette.sampling() for _ in range(2 * KIT_EVERY)] == ([True] + [False] * (KIT_EVERY - 1)) * 2


def test_preview_ring_in_kit_colour():
    palette = learned({0: BLUE, 1: WHITE})
    sample = pipeline.SampledObservation(0, 0, 0.5, [(7, *BOX, 0.9)], None)
    bgr = frame()
    ring_preview.draw_sample(bgr, sample, {7: 1}, 1.0, palette)
    ring = bgr[150:175, 160:260].reshape(-1, 3).astype(int)
    assert (ring.min(axis=1) > 200).any()             # beyaz formalı takımın halkası beyaz
    assert not ((ring[:, 2] > 150) & (ring[:, 1] < 120)).any()   # sabit kırmızı yok
