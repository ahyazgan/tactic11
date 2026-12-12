"""Oyuncunun ayağının altında dönen ışıklı halka (kutu yerine).

Tek çizim kodu, iki kullanım: telestrasyon (`app/tracking/telestration.render`, canlı mod dahil)
ve ürün işçisinin önizleme videosu (`app/tracking/ring_preview.py`).

Halka zemindedir: oyuncunun bacağına denk gelen pikseller boyanmaz (`_ground_weight`), böylece
halkanın arka yarısı oyuncunun arkasında kalır. Animasyon yalnız video saatine bağlıdır; aynı
saniye her zaman aynı görüntüyü verir.

Sınır: bacak ayrımı çimin çevre rengine uzaklığına bakar. Çim rengine yakın forma/çorapta halka
bacağın üstünden geçer.
"""
from __future__ import annotations

import numpy as np

TURN_S = 1.8               # ışığın halkayı bir kez dolaşma süresi
PULSE_S = 1.6              # dışa yayılan dalganın süresi
EMPHASIS_SPEED = 1.8       # pres yapan oyuncuda animasyon bu kat hızlı
PULSE_GROWTH = 0.7         # dalga, yarıçapın bu katı kadar büyüyüp söner
SWEEP_TURN = 0.4           # ışık kuyruğunun uzunluğu (tam turun payı)
FILL_ALPHA = 0.28
GROUND_NEAR, GROUND_FAR = 45.0, 95.0   # çim rengine uzaklık (BGR toplamı): altı zemin, üstü oyuncu
_SHIFT = 4                 # OpenCV alt-piksel çizim biti
_POINTS = 48
_SWEEP_STEPS = 12


def foot_ring(x1: float, y1: float, x2: float, y2: float) -> np.ndarray:
    """Kalibrasyon gerektirmeyen halka: kişi kutusunun alt ortasında yatık elips (48×2).

    Boy ölçü alınır (kol/bacak açılınca kutu genişliği oynar)."""
    radius = 0.45 * (y2 - y1)
    a = np.linspace(0, 2 * np.pi, _POINTS, endpoint=False)
    return np.c_[(x1 + x2) / 2 + radius * np.cos(a), y2 + 0.34 * radius * np.sin(a)]


def _resample(points: np.ndarray) -> np.ndarray:
    """Kapalı çokgeni eşit aralıklı `_POINTS` noktaya tamamlar (ışık akıcı dönsün)."""
    at = np.arange(_POINTS) * len(points) / _POINTS
    closed = np.vstack([points, points[:1]])
    grid = np.arange(len(closed))
    return np.c_[np.interp(at, grid, closed[:, 0]), np.interp(at, grid, closed[:, 1])]


def _ground_weight(roi: np.ndarray, center: np.ndarray, half_width: float) -> np.ndarray:
    """1 = zemin (boyanır), 0 = oyuncunun bacağı. Yalnız ayak üstündeki dar sütunda aranır;
    saha çizgileri başka yerde halkayı kesmez."""
    weight = np.ones(roi.shape[:2], np.float32)
    left, right = (int(max(0, round(center[0] + s * 0.75 * half_width))) for s in (-1, 1))
    bottom = int(max(0, round(center[1] + 1)))
    column = roi[:bottom, left:right].astype(np.float32)
    if column.size:
        grass = np.median(roi[::2, ::2].reshape(-1, 3), axis=0)
        distance = np.abs(column - grass).sum(axis=2)
        weight[:bottom, left:right] = np.clip((GROUND_FAR - distance) / (GROUND_FAR - GROUND_NEAR), 0.0, 1.0)
    return weight


def draw_ring(bgr: np.ndarray, points: np.ndarray, color: tuple[int, int, int], seconds: float, *,
              emphasis: bool = False) -> None:
    """`points` (kapalı halka, görüntü pikseli) üzerine animasyonlu halkayı yerinde çizer."""
    import cv2

    ring = _resample(np.asarray(points, dtype=float))
    center = ring.mean(axis=0)
    radius = np.abs(ring - center).max(axis=0)
    thick = max(1, round(radius[0] / 14)) + int(emphasis)       # uzaktaki küçük halka ince kalır
    reach = radius * (1 + PULSE_GROWTH) + 2 * thick + 2
    x0, y0 = np.maximum(np.floor(center - reach), 0).astype(int)
    x1, y1 = np.minimum(np.ceil(center + reach) + 1, (bgr.shape[1], bgr.shape[0])).astype(int)
    if x1 <= x0 or y1 <= y0:
        return
    roi = bgr[y0:y1, x0:x1]
    ring, center = ring - (x0, y0), center - (x0, y0)
    ground = _ground_weight(roi, center, float(radius[0]))
    clock = seconds * (EMPHASIS_SPEED if emphasis else 1.0)

    def fixed(p: np.ndarray) -> np.ndarray:
        return np.rint(p * (1 << _SHIFT)).astype(np.int32)

    # takım rengi: dolgu, sönerek büyüyen dalga, halka (tek maskede, üstteki alttakini ezer)
    paint = np.zeros(roi.shape[:2], np.uint8)
    pulse = clock / PULSE_S % 1.0
    wave = center + (ring - center) * (1 + PULSE_GROWTH * pulse)
    cv2.polylines(paint, [fixed(wave)], True, round(204 * (1 - pulse)), thick, cv2.LINE_AA, _SHIFT)
    cv2.fillPoly(paint, [fixed(ring)], round(255 * FILL_ALPHA), cv2.LINE_AA, _SHIFT)
    cv2.polylines(paint, [fixed(ring)], True, 255, thick, cv2.LINE_AA, _SHIFT)

    # dönen ışık: baştan kuyruğa sönen beyaz yay
    at = (clock / TURN_S - np.linspace(SWEEP_TURN, 0.0, _SWEEP_STEPS + 1)) % 1.0 * _POINTS
    low = at.astype(int) % _POINTS
    part = (at % 1.0)[:, None]
    arc = fixed(ring[low] * (1 - part) + ring[(low + 1) % _POINTS] * part).tolist()
    light = np.zeros(roi.shape[:2], np.uint8)
    for i in range(_SWEEP_STEPS):
        cv2.line(light, arc[i], arc[i + 1], round(255 * (i + 1) / _SWEEP_STEPS),
                 thick + int(radius[0] > 20), cv2.LINE_AA, _SHIFT)

    a = (paint.astype(np.float32) / 255.0 * ground)[..., None]
    b = (light.astype(np.float32) / 255.0 * ground)[..., None]
    mixed = roi * (1 - a) + np.array(color, np.float32) * a
    roi[:] = (mixed * (1 - b) + 255.0 * b + 0.5).astype(np.uint8)
