"""Video takibi iş akışı — kalibrasyon, video ve işleme işleri (arayüzden uçtan uca).

GET/POST /tracking/calibrations          — saha kalibrasyonları (JSON, doğrulanır)
GET  /tracking/videos                     — data/tracking/videos altındaki klipler
POST /tracking/videos                     — klip yükle (multipart)
GET  /tracking/videos/{name}/frame        — kalibrasyon için tek kare (JPEG, işçi ile)
POST /tracking/jobs                       — video → TrackingFrame işi başlat
GET  /tracking/jobs, /tracking/jobs/{id}  — durum + log

İşçi: ayrı `venv-cv` yorumlayıcısı (torch) alt süreç olarak `scripts.track_video_chunked` (o da `scripts.track_video_product`)
çalıştırır; bitince kareler ana süreçte `ingest_tracking_json` ile DB'ye alınır.
İşler TEK işçiyle sırayla koşar (kuyruk): iki iş aynı anda GPU'ya binmez.
Kalibrasyon isteğe bağlı — verilmezse çapa görüntüden bulunur (TV kuralı).
Durum dosyaları data/tracking/jobs/<id>.json (+ .log) — API yeniden başlasa da
görünür kalır.

Ortam değişkenleri (test/kurulum):
  TRACKING_DATA_DIR        — data/tracking kökü
  TRACKING_WORKER_PYTHON   — işçi yorumlayıcı (varsayılan venv-cv)
  TRACKING_WORKER_CMD      — JSON liste; `[python, -m, scripts.track_video]` yerine
  TRACKING_WEIGHTS         — varsayılan ince ayar ağırlık klasörü
"""

from __future__ import annotations

import json
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
import uuid
from copy import deepcopy
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, Field
from threadpoolctl import threadpool_limits

from app.api.auth import get_current_user
from app.core.logging import get_logger
from app.core.system_resources import (
    EXIT_MEMORY_SHORT,
    min_commit_mb,
    system_memory_mb,
    worker_memory_error,
)
from app.db import models
from app.tracking.calibration import CalibrationError, PitchCalibration
from app.tracking.chunk_layout import PLAN_FILE, READY_PREFIX, chunk_dir
from app.tracking.operator_events import (
    EVENT_CODES,
    OPERATOR_LAG_S,
    OperatorEvent,
    Roster,
    append,
    caption,
)
from app.tracking.operator_events import load as load_events

log = get_logger(__name__)
router = APIRouter(prefix="/tracking", tags=["tracking"])

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SAFE_NAME = re.compile(r"^[A-Za-z0-9_.-]{1,120}$")
VIDEO_EXT = {".mp4", ".mov", ".mkv", ".avi", ".m4v"}
LOG_TAIL_LINES = 30
# Uzun video bu uzunlukta parçalarla, parça başına ayrı süreçte işlenir (bellek her
# parçada sıfırlanır). Kısa klip tek parça kalır. Bkz. scripts/track_video_chunked.py.
CHUNK_SECONDS = 300.0
# Koşu sürerken hazır parçalara bakma aralığı.
PART_POLL_SECONDS = 5.0
_jobs_lock = threading.Lock()
_calibration_summary_lock = threading.Lock()

# İşler TEK işçiyle SIRAYLA koşar. Her iş kendi iş parçacığında başlatılıyordu:
# iki iş aynı anda GPU'ya biner, bellek dolar (8 GB kartta tek eğitim 7.8 GB
# alıyor), ikisi de çöker ya da sürünür. Kuyruk: ikinci iş "queued" kalır,
# ilki bitince başlar. Kuyruk konumu iş kaydında görünür.
_job_queue: queue.Queue[dict[str, Any]] = queue.Queue()
_worker_started = threading.Lock()
_worker_thread: threading.Thread | None = None


def _worker_loop() -> None:
    while True:
        job = _job_queue.get()
        try:
            _run_job(job)
        except Exception:  # noqa: BLE001 — bir işin hatası kuyruğu öldürmesin
            log.exception("tracking job worker: %s", job.get("id"))
        finally:
            _job_queue.task_done()


def _ensure_worker() -> None:
    global _worker_thread
    with _worker_started:
        if _worker_thread is None or not _worker_thread.is_alive():
            _worker_thread = threading.Thread(target=_worker_loop, daemon=True,
                                              name="tracking-job-worker")
            _worker_thread.start()


def enqueue_job(job: dict[str, Any]) -> int:
    """İşi kuyruğa koy; önünde kaç iş beklediğini döndür. Testlerde monkeypatch edilir."""
    _ensure_worker()
    ahead = _job_queue.qsize()
    _job_queue.put(job)
    return ahead


# --------------------------------------------------------------------------- #
# Yollar / ortam
# --------------------------------------------------------------------------- #


def data_root() -> Path:
    return Path(os.environ.get("TRACKING_DATA_DIR") or PROJECT_ROOT / "data" / "tracking")


def _dir(name: str) -> Path:
    d = data_root() / name
    d.mkdir(parents=True, exist_ok=True)
    return d


def worker_python() -> str:
    env = os.environ.get("TRACKING_WORKER_PYTHON")
    if env:
        return env
    sub = "Scripts/python.exe" if os.name == "nt" else "bin/python"
    return str(PROJECT_ROOT / "venv-cv" / sub)


def worker_cmd(module: str) -> list[str]:
    env = os.environ.get("TRACKING_WORKER_CMD")
    if env:
        return json.loads(env)
    return [worker_python(), "-m", module]


def default_weights() -> str | None:
    """İnce ayarlı ağırlık klasörü — v2 (karmadan SoccerTrack'e ince ayar), yoksa karma.

    v2 panoramada her telestrasyon ölçütünde karmadan iyi; TeamTrack doğrulamasında
    F1 aynı (docs/DEDEKTOR-INCE-AYAR-SONUCLARI.md).
    """
    env = os.environ.get("TRACKING_WEIGHTS")
    if env:
        return env
    for name in ("rfdetr_soccertrack_ft_v2", "rfdetr_mixed_small", "rfdetr_top_small"):
        cand = data_root() / "models" / name
        if (cand / "meta.json").exists():
            return str(cand)
    return None


def _safe(name: str, what: str) -> str:
    if not SAFE_NAME.match(name) or ".." in name:
        raise HTTPException(status_code=422, detail=f"geçersiz {what} adı: {name!r}")
    return name


def _worker_env() -> dict[str, str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(PROJECT_ROOT) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    env["PYTHONUTF8"] = "1"
    return env


# --------------------------------------------------------------------------- #
# Kalibrasyonlar
# --------------------------------------------------------------------------- #


class CalibrationIn(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    calibration: dict[str, Any]


def _calib_summary(name: str, d: dict[str, Any]) -> dict[str, Any]:
    # Content, not path/mtime: edits, replacements and repairs must invalidate
    # the expensive TPS leave-one-out result, even with identical file stats.
    payload = json.dumps(d, sort_keys=True, separators=(",", ":"))
    # Serialize cold requests: lru_cache alone allows duplicate calculations,
    # and overlapping BLAS contexts would restore process limits out of order.
    with _calibration_summary_lock:
        return deepcopy(_cached_calib_summary(name, payload))


@lru_cache(maxsize=64)
def _cached_calib_summary(name: str, payload: str) -> dict[str, Any]:
    with threadpool_limits(limits=1, user_api="blas"):
        return _calculate_calib_summary(name, json.loads(payload))


def _calculate_calib_summary(name: str, d: dict[str, Any]) -> dict[str, Any]:
    try:
        c = PitchCalibration.from_dict(d)
        err = round(c.reprojection_error_m, 3)
        valid = True
    except CalibrationError as e:
        err, valid = None, False
        d = {**d, "error": str(e)}
    return {
        "name": name,
        "points": len(d.get("points", [])),
        "image_size": d.get("image_size"),
        "pitch_length_m": d.get("pitch_length_m", 105),
        "pitch_width_m": d.get("pitch_width_m", 68),
        "reprojection_error_m": err,
        "valid": valid,
        "meta": d.get("meta") or {},
    }


@router.get("/calibrations", summary="Saha kalibrasyonları")
def list_calibrations(_user: models.User = Depends(get_current_user)) -> dict[str, Any]:
    out = []
    for p in sorted(_dir("calibrations").glob("*.json")):
        try:
            with open(p, encoding="utf-8") as f:
                out.append(_calib_summary(p.stem, json.load(f)))
        except (OSError, ValueError) as e:
            out.append({"name": p.stem, "valid": False, "error": str(e)[:120]})
    return {"calibrations": out, "total": len(out)}


@router.get("/calibrations/{name}", summary="Kalibrasyon JSON'u")
def get_calibration(name: str, _user: models.User = Depends(get_current_user)) -> dict[str, Any]:
    path = _dir("calibrations") / f"{_safe(name, 'kalibrasyon')}.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail="kalibrasyon yok")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


@router.post("/calibrations", status_code=201, summary="Kalibrasyon kaydet (doğrulanır)")
def save_calibration(body: CalibrationIn, _user: models.User = Depends(get_current_user)) -> dict[str, Any]:
    name = _safe(body.name, "kalibrasyon")
    try:
        calib = PitchCalibration.from_dict(body.calibration)
        err = calib.reprojection_error_m
    except (CalibrationError, KeyError, TypeError, ValueError) as e:
        raise HTTPException(status_code=422, detail=f"kalibrasyon geçersiz: {e}") from e
    path = _dir("calibrations") / f"{name}.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(calib.to_dict(), f, ensure_ascii=False, indent=2)
    return {**_calib_summary(name, calib.to_dict()), "reprojection_error_m": round(err, 3), "path": str(path)}


# --------------------------------------------------------------------------- #
# Videolar
# --------------------------------------------------------------------------- #


def _video_path(name: str) -> Path:
    path = _dir("videos") / _safe(name, "video")
    if not path.exists() or path.suffix.lower() not in VIDEO_EXT:
        raise HTTPException(status_code=404, detail="video yok")
    return path


@router.get("/videos", summary="Yüklü klipler")
def list_videos(_user: models.User = Depends(get_current_user)) -> dict[str, Any]:
    out = []
    for p in sorted(_dir("videos").iterdir()):
        if p.suffix.lower() in VIDEO_EXT and p.is_file():
            st = p.stat()
            out.append({
                "name": p.name,
                "size_mb": round(st.st_size / 1e6, 1),
                "modified": datetime.fromtimestamp(st.st_mtime, tz=UTC).isoformat(),
            })
    return {"videos": out, "total": len(out)}


@router.post("/videos", status_code=201, summary="Klip yükle")
async def upload_video(
    file: UploadFile = File(...),
    _user: models.User = Depends(get_current_user),
) -> dict[str, Any]:
    raw = Path(file.filename or "clip.mp4").name
    name = re.sub(r"[^A-Za-z0-9_.-]+", "_", raw)
    if Path(name).suffix.lower() not in VIDEO_EXT:
        raise HTTPException(status_code=422, detail="desteklenen uzantılar: mp4, mov, mkv, avi")
    dest = _dir("videos") / _safe(name, "video")
    size = 0
    with open(dest, "wb") as out:
        while chunk := await file.read(8 * 1024 * 1024):
            out.write(chunk)
            size += len(chunk)
    return {"name": dest.name, "size_mb": round(size / 1e6, 1)}


@router.get("/videos/{name}/frame", summary="Kalibrasyon için tek kare (JPEG)")
def video_frame(
    name: str,
    t: float = Query(1.0, ge=0, le=36000),
    width: int = Query(1920, ge=320, le=3840),
    _user: models.User = Depends(get_current_user),
) -> Response:
    src = _video_path(name)
    cache = _dir("frames") / f"{src.stem}_{t:.2f}_{width}.jpg"
    meta_path = cache.with_suffix(".json")
    if not cache.exists() or not meta_path.exists():
        cmd = [*worker_cmd("scripts.extract_frame"), "--video", str(src), "--t", str(t), "--out", str(cache), "--width", str(width)]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120, env=_worker_env(), cwd=str(PROJECT_ROOT))
        except (OSError, subprocess.TimeoutExpired) as e:
            raise HTTPException(status_code=503, detail=f"işçi çalıştırılamadı: {e}") from e
        last = (proc.stdout.strip().splitlines() or [""])[-1]
        try:
            info = json.loads(last)
        except ValueError:
            info = {}
        if proc.returncode != 0 or "error" in info or not cache.exists():
            raise HTTPException(status_code=500, detail=f"kare çıkarılamadı: {info.get('error') or proc.stderr[-300:]}")
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(info, f)
    with open(meta_path, encoding="utf-8") as f:
        info = json.load(f)
    headers = {
        "X-Frame-Width": str(info.get("width", "")),
        "X-Frame-Height": str(info.get("height", "")),
        "X-Source-Width": str(info.get("src_width", "")),
        "X-Source-Height": str(info.get("src_height", "")),
        "Cache-Control": "private, max-age=3600",
    }
    return Response(content=cache.read_bytes(), media_type="image/jpeg", headers=headers)


# --------------------------------------------------------------------------- #
# İşler
# --------------------------------------------------------------------------- #


class JobCreate(BaseModel):
    video: str
    # None → çapasız başlangıç: kalibratör çapayı saha çizgilerinden kendisi bulur
    # (TV kuralı; bkz. scripts/track_video.py). Elle kalibrasyon daha doğrudur
    # (ölçüldü: 0.09 m vs ~1.7 m), yayın gibi kalibrasyonu olmayan kaynaklar için.
    calibration: str | None = None
    match_id: int | None = None
    home_team_id: int = 9001
    away_team_id: int = 9002
    label: str | None = Field(default=None, max_length=120)
    fps: float = Field(default=5.0, gt=0, le=30)
    track_fps: float = Field(default=15.0, gt=0, le=60)
    tiles: int = Field(default=6, ge=1, le=10)
    threshold: float = Field(default=0.3, ge=0.05, le=0.95)
    ball_threshold: float = Field(default=0.3, ge=0.05, le=0.95)
    weights: str | None = None
    preview: bool = True
    clip_offset_minutes: float = Field(default=0.0, ge=0, le=130)
    max_seconds: float | None = Field(default=None, gt=0)


def _job_path(job_id: str) -> Path:
    return _dir("jobs") / f"{job_id}.json"


def _write_job(job: dict[str, Any]) -> None:
    """Önce yan dosyaya yazar, sonra yerine koyar: yarım yazılmış iş dosyası hiç görünmez.

    Okuyan taraf aynı kilidi alır; Windows'ta açık dosyanın üstüne yazılamadığı için kilit şarttır.
    """
    job["updated_at"] = datetime.now(UTC).isoformat()
    path = _job_path(job["id"])
    tmp = path.with_suffix(".json.tmp")
    with _jobs_lock:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(job, f, ensure_ascii=False, indent=1)
        os.replace(tmp, path)


def _read_job(job_id: str) -> dict[str, Any] | None:
    p = _job_path(job_id)
    with _jobs_lock:
        if not p.exists():
            return None
        with open(p, encoding="utf-8") as f:
            return json.load(f)


def run_ingest(out_json: str, tenant_id: str, match_id: int) -> dict[str, Any]:
    """Kareleri DB'ye al — testlerde monkeypatch edilir."""
    from scripts.ingest_tracking_json import ingest_json

    return ingest_json(path=out_json, tenant_id=tenant_id, match_id=match_id)


def empty_output_error(summary: dict[str, Any] | None) -> str:
    """Kare çıkmayan iş başarı değildir; sebebi işçinin kendi sayaçlarından söyle."""
    stats = (summary or {}).get("calibration_stats") or {}
    reasons = []
    if stats.get("frames_rejected"):
        reasons.append(f"{stats['frames_rejected']} kare saha çizgilerine oturmadı")
    if stats.get("replays_dropped"):
        reasons.append(f"{stats['replays_dropped']} kare tekrar görüntüsü sayıldı")
    detail = "; ".join(reasons) or "işçi sebep bildirmedi"
    return f"videodan kullanılabilir kare çıkmadı ({detail}). Kalibrasyonu ve kamera açısını kontrol edin."


def run_part_ingest(part_json: str, tenant_id: str, match_id: int, *, append: bool) -> dict[str, Any]:
    """Tek parçayı DB'ye al — testlerde monkeypatch edilir."""
    from scripts.ingest_tracking_json import ingest_json

    return ingest_json(path=part_json, tenant_id=tenant_id, match_id=match_id, append=append)


def _ingest_ready_parts(job: dict[str, Any], seen: set[str]) -> None:
    """Hazır parçaları sırayla DB'ye alır ve işin `progress` alanını günceller.

    İlk alınan parça maçın eski karelerini siler (aynı maç yeniden işleniyorsa), sonrakiler
    eklenir. Bir parçanın alımı başarısız olursa iş düşmez: bitişteki tam alım onu da kapsar,
    hata `progress.ingest_errors` içinde sayılır.
    """
    folder = chunk_dir(job["out_json"])
    progress = job.setdefault("progress", {"chunks_ready": 0, "chunks_total": None, "chunks_ingested": 0,
                                           "frames_ready": 0, "minutes_ready": 0.0, "ingest_errors": 0})
    changed = False
    for part in sorted(folder.glob(f"{READY_PREFIX}*.json")):
        if part.name in seen:
            continue
        seen.add(part.name)
        changed = True
        try:
            with open(part, encoding="utf-8") as f:
                frames = json.load(f).get("frames", [])
            if frames:
                run_part_ingest(str(part), job["tenant_id"], int(job["match_id"]),
                                append=progress["chunks_ingested"] > 0)
                progress["chunks_ingested"] += 1
                progress["frames_ready"] += len(frames)
                minutes = [float(fr["minute"]) for fr in frames if fr.get("minute") is not None]
                progress["minutes_ready"] = round(max([progress["minutes_ready"], *minutes]), 1)
        except Exception:  # noqa: BLE001 — ara alım en iyi çaba; tam alım bitişte yapılır
            log.exception("tracking job %s: parça alınamadı: %s", job["id"], part.name)
            progress["ingest_errors"] += 1
    if not changed:
        return
    progress["chunks_ready"] = len(seen)
    try:
        with open(folder / PLAN_FILE, encoding="utf-8") as f:
            progress["chunks_total"] = json.load(f).get("chunks_total")
    except (OSError, ValueError):
        pass
    _write_job(job)


def _memory_refusal(log_path: Path) -> str:
    """İşçi sarmalayıcısının yazdığı bellek sebebi; bulunamazsa çıkış kodunu olduğu gibi söyler."""
    try:
        lines = log_path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        lines = []
    return next((ln.strip() for ln in reversed(lines) if ln.startswith("bellek yetersiz")),
                f"işçi çıkış kodu {EXIT_MEMORY_SHORT} (bellek yetersiz)")


def _run_job(job: dict[str, Any]) -> None:
    log_path = Path(job["log"])
    try:
        shortage = worker_memory_error(system_memory_mb(), min_commit_mb())
        if shortage:
            job["state"] = "failed"
            job["error"] = shortage
            _write_job(job)
            return
        job["state"] = "running"
        job["started_at"] = datetime.now(UTC).isoformat()
        _write_job(job)
        with open(log_path, "a", encoding="utf-8") as lf:
            proc = subprocess.Popen(  # noqa: S603 — komut sabit liste, kullanıcı girdisi yol değil
                job["command"], stdout=lf, stderr=subprocess.STDOUT,
                env=_worker_env(), cwd=str(PROJECT_ROOT),
            )
            # Koşu sürerken biten parçalar veritabanına alınır: kullanıcı maçın ilk dakikalarını
            # bütün video bitmeden görür. Bitişteki tam alım hepsini son haliyle yeniden yazar.
            seen: set[str] = set()
            while True:
                try:
                    rc = proc.wait(timeout=PART_POLL_SECONDS)
                    break
                except subprocess.TimeoutExpired:
                    _ingest_ready_parts(job, seen)
        shutil.rmtree(chunk_dir(job["out_json"]), ignore_errors=True)
        if rc != 0 or not Path(job["out_json"]).exists():
            job["state"] = "failed"
            job["error"] = _memory_refusal(log_path) if rc == EXIT_MEMORY_SHORT else f"işçi çıkış kodu {rc}"
            _write_job(job)
            return
        with open(job["out_json"], encoding="utf-8") as f:
            payload = json.load(f)
        job["summary"] = payload.get("summary")
        job["frames"] = len(payload.get("frames", []))
        summary = job["summary"] or {}
        notes = []
        failed_chunks = summary.get("chunks_failed") or 0
        if failed_chunks:
            notes.append(f"{failed_chunks}/{len(summary.get('chunks') or [])} parça işlenemedi; o dakikalar çıktıda yok")
        if summary.get("tiles_used") is not None:
            notes.append(f"dilim sayısı {summary.get('tiles_requested')} yerine {summary['tiles_used']} kullanıldı "
                         "(bu görüntü boyutunda GPU belleği sınırı)")
        if notes:
            job["warning"] = "; ".join(notes)
        if job["frames"] == 0:
            job["state"] = "failed"
            job["error"] = empty_output_error(job["summary"])
            _write_job(job)
            return
        job["state"] = "ingesting"
        _write_job(job)
        job["ingest"] = run_ingest(job["out_json"], job["tenant_id"], int(job["match_id"]))
        # Ara ilerleme artık geçersiz: son parça çoğu kez işçi çıkışıyla aynı anda biter ve ara
        # alıma yetişmez (gerçek koşuda 1/2'de kaldı). Biten işin sayısı `frames` alanıdır.
        job.pop("progress", None)
        job["state"] = "done"
        job["finished_at"] = datetime.now(UTC).isoformat()
        _write_job(job)
    except Exception as e:  # noqa: BLE001 — iş durumu kullanıcıya raporlanır
        log.exception("tracking job %s failed", job["id"])
        job["state"] = "failed"
        job["error"] = str(e)[:300]
        _write_job(job)


@router.post("/jobs", status_code=202, summary="Video işleme işi başlat")
def create_job(body: JobCreate, user: models.User = Depends(get_current_user)) -> dict[str, Any]:
    video = _video_path(body.video)
    calib_path: Path | None = None
    if body.calibration:
        calib_path = _dir("calibrations") / f"{_safe(body.calibration, 'kalibrasyon')}.json"
        if not calib_path.exists():
            raise HTTPException(status_code=404, detail="kalibrasyon yok")
    weights = body.weights or default_weights()
    if weights and not (Path(weights) / "meta.json").exists():
        raise HTTPException(status_code=422, detail=f"ağırlık klasörü geçersiz: {weights}")
    if not os.environ.get("TRACKING_WORKER_CMD") and not Path(worker_python()).exists():
        raise HTTPException(status_code=503, detail=f"işçi yorumlayıcı yok: {worker_python()} (venv-cv kurulu değil)")

    job_id = uuid.uuid4().hex[:10]
    match_id = body.match_id or int(time.time())
    out_dir = _dir("out")
    out_json = out_dir / f"job_{job_id}_frames.json"
    preview = out_dir / f"job_{job_id}_preview.mp4" if body.preview else None
    cmd = [
        *worker_cmd("scripts.track_video_chunked"),
        "--chunk-seconds", str(CHUNK_SECONDS),
        "--video", str(video),
        *(["--calibration", str(calib_path)] if calib_path else []),
        "--out", str(out_json),
        "--match-id", str(match_id), "--home-team", str(body.home_team_id), "--away-team", str(body.away_team_id),
        "--fps", str(body.fps), "--track-fps", str(body.track_fps), "--tiles", str(body.tiles),
        "--threshold", str(body.threshold), "--ball-threshold", str(body.ball_threshold),
        "--clip-offset-minutes", str(body.clip_offset_minutes),
    ]
    if weights:
        cmd += ["--weights", weights]
    if preview:
        cmd += ["--preview", str(preview)]
    if body.max_seconds:
        cmd += ["--max-seconds", str(body.max_seconds)]

    job: dict[str, Any] = {
        "id": job_id, "state": "queued",
        "created_at": datetime.now(UTC).isoformat(),
        "tenant_id": user.tenant_id, "user": user.email,
        "video": video.name, "calibration": calib_path.stem if calib_path else None,
        "auto_anchor": calib_path is None, "label": body.label,
        "match_id": match_id, "home_team_id": body.home_team_id, "away_team_id": body.away_team_id,
        "params": body.model_dump(exclude={"video", "calibration", "match_id", "label"}),
        "weights": weights, "command": cmd,
        "out_json": str(out_json), "preview": str(preview) if preview else None,
        "log": str(_dir("jobs") / f"{job_id}.log"),
    }
    _write_job(job)
    ahead = enqueue_job(job)
    job["queue_ahead"] = ahead          # bilgi: önünde bekleyen iş sayısı (kayda yazılmaz)
    return _public(job)


def _public(job: dict[str, Any], *, with_log: bool = False) -> dict[str, Any]:
    out = {k: v for k, v in job.items() if k not in {"command", "tenant_id"}}
    if with_log:
        try:
            lines = Path(job["log"]).read_text(encoding="utf-8", errors="replace").splitlines()
            out["log_tail"] = [ln for ln in lines if ln.strip() and "Warning" not in ln][-LOG_TAIL_LINES:]
        except OSError:
            out["log_tail"] = []
    return out


@router.get("/jobs", summary="İşler (en yeni önce)")
def list_jobs(limit: int = Query(50, ge=1, le=200), _user: models.User = Depends(get_current_user)) -> dict[str, Any]:
    jobs = []
    for p in _dir("jobs").glob("*.json"):
        try:
            job = _read_job(p.stem)
        except (OSError, ValueError):
            continue
        if job is not None:
            jobs.append(_public(job))
    jobs.sort(key=lambda j: j.get("created_at", ""), reverse=True)
    return {"jobs": jobs[:limit], "total": len(jobs), "worker_python": worker_python(),
            "worker_available": bool(os.environ.get("TRACKING_WORKER_CMD")) or Path(worker_python()).exists(),
            "default_weights": default_weights(), "python": sys.version.split()[0]}


@router.get("/jobs/{job_id}", summary="İş durumu + log")
def get_job(job_id: str, _user: models.User = Depends(get_current_user)) -> dict[str, Any]:
    job = _read_job(_safe(job_id, "iş"))
    if job is None:
        raise HTTPException(status_code=404, detail="iş yok")
    return _public(job, with_log=True)


@router.delete("/jobs/{job_id}", summary="İş kaydını sil (çıktılarıyla)")
def delete_job(job_id: str, _user: models.User = Depends(get_current_user)) -> dict[str, Any]:
    job = _read_job(_safe(job_id, "iş"))
    if job is None:
        raise HTTPException(status_code=404, detail="iş yok")
    if job.get("state") in {"queued", "running", "ingesting"}:
        raise HTTPException(status_code=409, detail="iş çalışıyor")
    for key in ("out_json", "preview", "log"):
        p = job.get(key)
        if p and Path(p).exists():
            Path(p).unlink()
    _job_path(job["id"]).unlink(missing_ok=True)
    shutil.rmtree(_dir("frames") / job["id"], ignore_errors=True)
    return {"deleted": job["id"]}


# --- Canlı telestrasyon (scripts.telestrate_live çıktısı) ------------------- #

# canli_mac --keep-up adı dakikayı taşır: seg_0007_m13.500
LIVE_SEGMENT = re.compile(r"^seg_\d{4}(_m\d+\.\d{3})?$")
LIVE_VIDEO_HEADERS = {"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"}


def _live_tele_dir(match_id: int) -> Path:
    return data_root() / "live" / str(match_id) / "tele"


# canli_mac'in status.json'undan yalnız bunlar yanıta geçer
LIVE_STATUS_FIELDS = {"updated": str, "stream_minute": float, "processed_minute": float, "lag_seconds": float,
                      "skipped_segments": int, "keep_up": bool, "source_ended": bool,
                      "clock_minute": float, "clock_at": str}
LIVE_STATUS_OPTIONAL = {"clock_minute", "clock_at"}  # eski canli_mac yazmaz
CLOCK_STALE_S = 90.0  # son kapanan segmentten bu kadar sonra yenisi yoksa akış durmuş sayılır


def _live_status(match_id: int) -> dict[str, Any] | None:
    """`canli_mac`'in gecikme durumu; yoksa ya da bozuksa None (telestrasyon yine gösterilir)."""
    path = _live_tele_dir(match_id).parent / "status.json"
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(raw, dict):
        return None
    out: dict[str, Any] = {}
    for key, kind in LIVE_STATUS_FIELDS.items():
        value = raw.get(key)
        if kind is float and isinstance(value, int | float) and not isinstance(value, bool):
            out[key] = float(value)
        elif kind is not float and isinstance(value, kind) and (kind is bool or not isinstance(value, bool)):
            out[key] = value
    return out if set(LIVE_STATUS_FIELDS) - LIVE_STATUS_OPTIONAL <= set(out) else None


@router.get("/live/{match_id}/telestration", summary="Canlı telestrasyonun son segmenti")
def live_telestration(match_id: int, _user: models.User = Depends(get_current_user)) -> dict[str, Any]:
    """`canli_mac --telestration` işçisinin yazdığı `tele/latest.json` + oynatma yolu.

    Video `<video src>` ile değil yetkili istekle (blob) alınmalı: uç kimlik doğrulama ister."""
    path = _live_tele_dir(match_id) / "latest.json"
    if not path.is_file():
        raise HTTPException(status_code=404, detail="bu maç için canlı telestrasyon yok")
    try:
        latest = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise HTTPException(status_code=503, detail="telestrasyon yazılıyor; yeniden deneyin") from exc
    segment = str(latest.get("segment", ""))
    if not LIVE_SEGMENT.match(segment):
        raise HTTPException(status_code=502, detail="telestrasyon kaydı bozuk")
    return {**latest, "video_url": f"/tracking/live/{match_id}/telestration/{segment}.mp4",
            "status": _live_status(match_id)}


@router.get("/live/{match_id}/telestration/{segment}.mp4", summary="Canlı telestrasyon segment videosu")
def live_telestration_video(match_id: int, segment: str,
                            _user: models.User = Depends(get_current_user)) -> FileResponse:
    if not LIVE_SEGMENT.match(segment):
        raise HTTPException(status_code=422, detail=f"geçersiz segment: {segment!r}")
    path = _live_tele_dir(match_id) / f"{segment}.mp4"
    if not path.is_file():
        raise HTTPException(status_code=404, detail="segment videosu yok")
    return FileResponse(path, media_type="video/mp4", headers=LIVE_VIDEO_HEADERS)


# --- Operatör olayları (panelden; scripts.olay_isaretle ile aynı dosya) ------ #
# Olay videodan otomatik çıkarılmaz (docs/OTOMATIK-TELESTRASYON.md "Operatör olay
# alt yazısı"); panel düğmesi `<live>/<maç>/olaylar.jsonl`'a yazar, telestrate_live
# her segmentte okur. Kadro (isteğe bağlı): aynı klasörde `kadro.json`.

class LiveEventIn(BaseModel):
    team: int = Field(ge=0, le=1)
    kind: str = Field(min_length=1, max_length=16)       # EVENT_CODES değeri, ör. "orta"
    number: int | None = Field(default=None, ge=0, le=99)
    # maç dakikası; verilmezse canli_mac'in akış saatinden (status.json) operatör gecikmesi düşülerek
    minute: float | None = Field(default=None, ge=0, le=200)


def _live_dir(match_id: int) -> Path:
    return _live_tele_dir(match_id).parent


def _stream_minute_now(match_id: int) -> float | None:
    """Akışın şu anki maç dakikası: saat çapası (`clock_minute` @ `clock_at`) + o andan beri geçen süre.

    Çapa yoksa (eski `canli_mac`) gecikme göstergesinin `stream_minute`'ı kullanılır; kamera
    akışında o, açık segment yüzünden 0–30 sn kayar.
    """
    status = _live_status(match_id)
    if status is None or status["source_ended"]:
        return None
    if "clock_at" in status:   # yeni canli_mac: çapa yoksa ("") saat de yok
        if "clock_minute" not in status:
            return None
        minute, stamp, stale_s = status["clock_minute"], status["clock_at"], CLOCK_STALE_S
    else:
        minute, stamp, stale_s = status["stream_minute"], status["updated"], None
    try:
        at = datetime.fromisoformat(stamp)
    except ValueError:
        return None
    elapsed = max(0.0, (datetime.now(UTC) - at).total_seconds())
    if stale_s is not None and elapsed > stale_s:
        return None
    return float(minute) + elapsed / 60.0


def _events_payload(match_id: int) -> dict[str, Any]:
    folder = _live_dir(match_id)
    try:
        roster = Roster.load(folder / "kadro.json") if (folder / "kadro.json").is_file() else Roster()
    except (OSError, ValueError, AttributeError) as exc:
        raise HTTPException(status_code=502, detail="kadro.json bozuk") from exc
    events = load_events(folder / "olaylar.jsonl")
    return {
        "events": [{"minute": e.minute, "team": e.team, "kind": e.kind, "number": e.number,
                    "caption": caption(e, roster)} for e in reversed(events[-20:])],
        "kinds": sorted(set(EVENT_CODES.values())),
        "teams": list(roster.names),
        "players": [[{"number": int(k), "name": v} for k, v in sorted(side.items(), key=lambda kv: int(kv[0]))
                     if k.isdigit()] for side in roster.players],
        "clock_minute": _stream_minute_now(match_id),
    }


@router.get("/live/{match_id}/events", summary="Operatör olayları (son 20) ve kadro")
def live_events(match_id: int, _user: models.User = Depends(get_current_user)) -> dict[str, Any]:
    return _events_payload(match_id)


@router.post("/live/{match_id}/events", status_code=201, summary="Operatör olayı işaretle")
def add_live_event(match_id: int, body: LiveEventIn,
                   _user: models.User = Depends(get_current_user)) -> dict[str, Any]:
    if body.kind not in EVENT_CODES.values():
        raise HTTPException(status_code=422, detail=f"bilinmeyen olay: {body.kind!r}")
    minute = body.minute
    if minute is None:
        now = _stream_minute_now(match_id)
        if now is None:
            raise HTTPException(status_code=409, detail="maç saati yok (canlı mod çalışmıyor); dakikayı girin")
        minute = max(0.0, now - OPERATOR_LAG_S / 60.0)
    folder = _live_dir(match_id)
    folder.mkdir(parents=True, exist_ok=True)
    append(folder / "olaylar.jsonl", OperatorEvent(round(minute, 4), body.team, body.kind, body.number))
    return _events_payload(match_id)


@router.post("/live/{match_id}/events/undo", summary="Son operatör olayını sil")
def undo_live_event(match_id: int, _user: models.User = Depends(get_current_user)) -> dict[str, Any]:
    path = _live_dir(match_id) / "olaylar.jsonl"
    if not path.is_file():
        raise HTTPException(status_code=404, detail="silinecek olay yok")
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"undo": True}) + "\n")
    return _events_payload(match_id)
