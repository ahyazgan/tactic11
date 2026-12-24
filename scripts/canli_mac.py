"""Canlı maç modu: kaynak ver (dosya / RTSP / HTTP akışı), gerisi otomatik (venv-cv).

## Neden bu script var

Parçalar vardı ama tek komut yoktu: kamera segment yazar (ffmpeg, README'de
örnek), `track_live` klasörü izler, panel kareleri okur. Kullanıcı üç şey
istiyor: kendi kamerası, stadyum kamerası (RTSP), canlı yayın. Üçü de aynı
hatta iner; fark yalnız girişte. Bu script girişi tek komuta indirir ve
GECİKMEYİ ÖLÇÜP GÖSTERİR — gizlemez.

    venv-cv\\Scripts\\python.exe -m scripts.canli_mac --source mac.mp4 \\
        --match-id 990201 --home-team 611 --away-team 612 [--calibration saha.json]
    venv-cv\\Scripts\\python.exe -m scripts.canli_mac --source rtsp://kamera/stream ...
    venv-cv\\Scripts\\python.exe -m scripts.canli_mac --source https://.../index.m3u8 ...
    venv-cv\\Scripts\\python.exe -m scripts.canli_mac --source "dshow:Integrated Camera" ...

## USB kamera (DirectShow)

`dshow:<aygıt adı>` bilgisayara takılı kamerayı doğrudan alır (ffmpeg `-f dshow`).
Aygıt adları için `--source dshow:` (boş ad) listeyi yazar ve çıkar. Kamera ham/MJPEG
kare verdiğinden segmentler her zaman H.264'e kodlanır; `--device-size 3840x2160
--device-fps 30` kameranın desteklediği bir kip olmalı (desteklemiyorsa ffmpeg açılışta
hata verir, hattın gerisi başlamaz). OBS'nin gördüğü her kaynak "OBS Virtual Camera"
adıyla aynı kapıdan girer.

## Dosya kaynağı = canlı prova

Dosya verildiğinde ffmpeg `-re` ile GERÇEK HIZDA okur: 90 dakikalık maç 90
dakikada akar, segmentler maç saatinde düşer. Böylece "sistem canlı maça
yetişiyor mu, kaç dakika geriden geliyor" dürüstçe ölçülür; kamera almadan
önce cevap bu ölçümden gelir. `--no-realtime` ile dosya olabildiğince hızlı
işlenir (maç sonrası analiz).

## Gecikme nasıl ölçülür

Her turda iki saat karşılaştırılır: akışın maç saati (dosyada: geçen duvar
saati; akışta: yazılan segment sayısı) ve panelin gördüğü son kare (işlenen
segment sayısı). Fark = koçun gördüğü resmin kaç saniye eski olduğu. Ekrana
`[canlı] işlenen dk 63.0 · akış dk 66.5 · gecikme 210 sn` yazılır.

## Sınırlar (dürüst)

- Gecikme ilk kurulumda dakikalar mertebesindedir (geniş açıda dilimli tespit
  gerçek zamanın ~4 katı yavaş — README "Canlı takip performansı"). Devre arası
  ve 60-80. dk kararları için yeterli, 89. dk için değil.
- Sabit kamera için kalibrasyon JSON'u gerekir (`scripts.propose_calibration`);
  verilmezse çapa görüntüden aranır (TV kuralı) — sabit kamerada yanlış olabilir.
- Skor ve dakika videodan okunmaz. Servis yoksa dakika segment sırasından türetilir
  (`--start-minute`), skor panelde şut olaylarından gelir.

## Maç saati (`--service sportmonks --service-fixture <id>`)

Dakika ve devre canlı servisin devre başlangıçlarından türetilir
(`app.tracking.match_clock`): `clock.json` başta yazılır, ikinci yarı başlayınca
güncellenir; devre arası segmentleri işlenmez. Yayın gecikmesi `--stream-delay-s`
ile verilir ya da 0 bırakılırsa devre başındaki başlama vuruşu dizilişinden
çapalanır (`clock_anchor.json`; sezgisel, makul aralık dışında alınmaz). Panel
skoru için WS'e `service=` / `service_fixture=` verilir.

## Canlı kalma (`--keep-up`)

Takip segmenti gerçek zamandan yavaş işliyorsa (ölçüldü: 1080p panorama, 4 dilim,
RTX 5060'ta 30 sn'lik segment ~96 sn) gecikme her segmentte ~66 sn büyür; 6 dk
sonra koç 14 dk eski resmi görür. `--keep-up` ile ffmpeg segmentleri
`<watch>/incoming/` klasörüne yazar; takip boştayken yalnız EN YENİ kapanmış
segment izlenen klasöre alınır, aradakiler atlanır. Gecikme sınırlı kalır
(≈ bir segmentin işlenme süresi + segment süresi) ama maçın bir kısmı görülmez;
atlanan segmentler `incoming/` içinde kalır ve maç sonu tam işlenebilir. Alınan
segment adı dakikasını taşır (`seg_0007_m13.500.mp4`) ve takip dakikayı addan
okur (`--minute-from-name`), çünkü sıra numarası artık işlenen segment sayısına
eşit değildir. Operatör olay işaretlediyse, olayı içeren segment en yeniden en çok
`EVENT_MAX_AGE_S` gerideyse önce o alınır ki alt yazısı görünsün; sınır, sık olayda
gecikmenin büyümesini önler (ölçüm: docs/CANLI-HIZ-VE-PROVA.md §5).

## Panelde gecikme (`<watch>/status.json`)

Her turda ölçülen gecikme `status.json` olarak da yazılır (akış ve işlenen dakika,
gecikme, atlanan segment, kaynak bitti mi, yazılma zamanı). API bunu canlı
telestrasyon yanıtına ekler; panel kartı koçun gördüğü resmin kaç saniye eski
olduğunu gösterir. `clock_minute` + `clock_at` olay işaretleme saatidir: kamera ve
akışta son kapanan segmentin bitişine bağlanır (bkz. `stream_clock`).

## Kalibrasyon ön kontrolü (`--telestration`)

Telestrasyonun çizgi/etiket kapısı bağımsız doğrulanmamış ya da 2,0 m'den hatalı
kalibrasyonla hiç çizmez; operatör bunu ancak maç başladıktan sonra "neden çizgi
yok" diye fark ederdi. Başlamadan önce aynı kapı çalıştırılır; geçmiyorsa akış
başlamaz ve ne yapılacağı yazılır (`--allow-unverified-calibration` yalnız halka
isteyen operatör için).

## Veritabanı ön kontrolü

Kareler ana ortamın ingest süreciyle veritabanına yazılır; yazılamayan segment
"işlendi" sayılmaz ve gecikme göstergesi ilerlemez. Başlamadan önce aynı
yorumlayıcı ve aynı `DATABASE_URL` ile bağlantı denenir; ulaşılamazsa akış hiç
başlamaz ve ne yapılacağı yazılır (ölçüldü: `.env`'deki şablon adresle 12
segmentin hepsi sessizce reddedilmişti). Yerel kurulum için
`--database-url sqlite:///<proje>/demo.db`.

## Küçültülmüş segment ve kalibrasyon (`--height`)

Piksel kalibrasyonu çekildiği çözünürlüğe bağlıdır; takip hattı boyut farkında
kareyi reddeder. `--height` ile `--calibration` birlikte verilirse ilk segment
bitince gerçek boyutu okunur, kalibrasyon o boyuta ölçeklenip
`<watch>/calibration_<g>x<y>.json` olarak yazılır ve takip ile telestrasyona bu
dosya verilir. Saha konumları ve çizgi doğrulaması değişmez (yalnız piksel ölçeği).

## Telestrasyon (`--telestration`)

`scripts.telestrate_live` işçisi takiple birlikte başlar: işlenen her segment
için `<watch>/tele/seg_XXXX.mp4` (halka, blok çizgileri, faz etiketi) ve
`latest.json` yazar. Sabit kamera kalibrasyonu (`--calibration`, saha çizgisi
noktalı) ve hücum yönü (`--home-attack`) gerekir; kaynak bitince işçinin kalan
segmentleri bitirmesi beklenir.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from app.tracking.operator_events import load as load_events

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SEGMENT_SECONDS = 30.0
EVENT_MAX_AGE_S = 120.0        # --keep-up: olaylı segment en yeniden en çok bu kadar gerideyse öne alınır
EVENTS_FILE = "olaylar.jsonl"  # operatör olayları (scripts.olay_isaretle, panel), watch klasöründe
ROSTER_FILE = "kadro.json"     # --roster kopyası; panel oyuncu düğmeleri buradan
# Sabit kamerada (panorama) üretim dedektörü; kanıt docs/DEDEKTOR-INCE-AYAR-SONUCLARI.md
STATIC_DEFAULT_WEIGHTS = PROJECT_ROOT / "data" / "tracking" / "models" / "rfdetr_soccertrack_ft_v2"
POLL_SECONDS = 5.0
STREAM_SCHEMES = ("rtsp://", "rtsps://", "rtmp://", "http://", "https://", "udp://", "srt://")
DEVICE_PREFIX = "dshow:"          # Windows DirectShow kamerası: dshow:<aygıt adı>
DEVICE_RTBUF = "512M"             # ham kareler için ffmpeg gerçek-zaman tamponu


@dataclass(frozen=True)
class SourceKind:
    is_stream: bool
    realtime: bool          # dosyayı gerçek hızda oku (-re)
    label: str
    is_device: bool = False  # takılı kamera (dshow): akış gibi canlı, ama ham kare → kodlama şart


def device_name(source: str) -> str:
    """`dshow:Integrated Camera` → `Integrated Camera` (boş olabilir: listele)."""
    return source[len(DEVICE_PREFIX):].strip()


def classify_source(source: str, *, realtime_file: bool) -> SourceKind:
    low = source.lower()
    if low.startswith(DEVICE_PREFIX):
        return SourceKind(is_stream=True, realtime=False, label="USB kamera (dshow)", is_device=True)
    if low.startswith(STREAM_SCHEMES):
        return SourceKind(is_stream=True, realtime=False, label="akış")
    return SourceKind(is_stream=False, realtime=realtime_file,
                      label="dosya (canlı prova)" if realtime_file else "dosya (hızlı)")


def find_ffmpeg(explicit: str | None = None) -> str:
    """ffmpeg yolu: verilen → PATH → imageio-ffmpeg statik ikilisi. Yoksa hata."""
    if explicit:
        return explicit
    on_path = shutil.which("ffmpeg")
    if on_path:
        return on_path
    try:
        import imageio_ffmpeg  # noqa: PLC0415 — isteğe bağlı bağımlılık
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError as e:
        raise SystemExit(
            "ffmpeg bulunamadı. Kur: `winget install Gyan.FFmpeg` ya da "
            "`venv-cv\\Scripts\\pip install imageio-ffmpeg`"
        ) from e


def ffmpeg_segment_command(
    ffmpeg: str, source: str, kind: SourceKind, watch: Path, *,
    segment_seconds: float, start_seconds: float = 0.0, transcode: bool = False,
    height: int | None = None, device_size: str | None = None, device_fps: float | None = None,
) -> list[str]:
    """Kaynağı `watch/seg_%04d.mp4` segmentlerine böl.

    `-c copy` (H.264 kaynak) kayıpsız ve ucuzdur; VP9/webm ya da çözünürlük
    düşürme istenirse yeniden kodlanır (`transcode`, `height`). Segmentler
    anahtar kareye hizalanır; `-reset_timestamps 1` her segmenti 0'dan başlatır
    ki takip kare zamanlarını segment içi saysın. Takılı kamera (`dshow:`) ham
    kare verir: giriş `-f dshow`, kip `device_size`/`device_fps`, kodlama zorunlu.
    """
    cmd = [ffmpeg, "-hide_banner", "-loglevel", "warning", "-nostdin"]
    if kind.is_stream and source.lower().startswith(("rtsp://", "rtsps://")):
        cmd += ["-rtsp_transport", "tcp"]
    if kind.realtime:
        cmd += ["-re"]
    if start_seconds > 0 and not kind.is_device:
        cmd += ["-ss", f"{start_seconds:.3f}"]
    if kind.is_device:
        cmd += ["-f", "dshow", "-rtbufsize", DEVICE_RTBUF]
        if device_fps:
            cmd += ["-framerate", f"{device_fps:g}"]
        if device_size:
            cmd += ["-video_size", device_size]
        cmd += ["-i", f"video={device_name(source)}", "-an"]
        transcode = True
    else:
        cmd += ["-i", source, "-an"]
    if transcode or height:
        cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                "-g", str(int(segment_seconds * 2)), "-pix_fmt", "yuv420p"]
        if height:
            cmd += ["-vf", f"scale=-2:{int(height)}"]
        cmd += ["-force_key_frames", f"expr:gte(t,n_forced*{segment_seconds:g})"]
    else:
        cmd += ["-c:v", "copy"]
    cmd += ["-f", "segment", "-segment_time", f"{segment_seconds:g}",
            "-reset_timestamps", "1", "-segment_format", "mp4",
            str(watch / "seg_%04d.mp4")]
    return cmd


def list_devices(ffmpeg: str) -> list[str]:
    """ffmpeg'in gördüğü DirectShow video aygıt adları (yalnız Windows)."""
    proc = subprocess.run([ffmpeg, "-hide_banner", "-list_devices", "true", "-f", "dshow", "-i", "dummy"],
                          capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    return parse_device_list(proc.stderr)


def parse_device_list(ffmpeg_stderr: str) -> list[str]:
    return re.findall(r'"([^"]+)" \(video\)', ffmpeg_stderr)


def source_needs_transcode(source: str) -> bool:
    """H.264 değilse (VP9/AV1/HEVC…) mp4 segment için yeniden kodla."""
    try:
        import cv2  # noqa: PLC0415
    except ImportError:
        return False
    cap = cv2.VideoCapture(source)
    try:
        code = int(cap.get(cv2.CAP_PROP_FOURCC))
    finally:
        cap.release()
    fourcc = "".join(chr((code >> (8 * i)) & 0xFF) for i in range(4)).strip("\x00").lower()
    return fourcc not in {"avc1", "h264", "x264"}


@dataclass(frozen=True)
class Latency:
    processed_minute: float
    stream_minute: float
    lag_seconds: float


def latency(processed_segments: int, written_segments: int, *, segment_seconds: float,
            start_minute: float, elapsed_seconds: float | None,
            source_ended: bool = False) -> Latency:
    """Gecikme = akışın maç saati − panelin gördüğü son kare.

    Akış saati: dosya provasında geçen duvar saati (gerçek hız); akışta yazılan
    segment sayısı (duvar saati bilinmez, kamera ne yazdıysa o). Kaynak bittiyse
    akış saati yazılan son segmentte durur — duvar saati akmaya devam etse de
    maç akmıyor (ölçüldü: prova sonunda "akış dk 23.8" gibi sahte büyüme).
    """
    processed = start_minute + processed_segments * segment_seconds / 60.0
    written = start_minute + written_segments * segment_seconds / 60.0
    if elapsed_seconds is not None and not source_ended:
        stream = start_minute + elapsed_seconds / 60.0
    else:
        stream = written
    return Latency(
        processed_minute=round(processed, 2), stream_minute=round(stream, 2),
        lag_seconds=round(max(0.0, (stream - processed) * 60.0), 1),
    )


def _processed_count(watch: Path) -> int:
    state = watch / ".track_live_state.json"
    if not state.is_file():
        return 0
    try:
        return len(json.loads(state.read_text(encoding="utf-8")).get("processed", []))
    except (ValueError, OSError):
        return 0


def _written_count(watch: Path) -> int:
    return len(list(watch.glob("seg_*.mp4")))


# --keep-up: alınan segment adı dakikayı taşır; track_live `--minute-from-name` ile okur
KEEP_UP_MINUTE_PATTERN = r"_m(\d+\.\d+)"


def keep_up_name(index: int, *, start_minute: float, segment_seconds: float) -> str:
    """`incoming/seg_0007.mp4` → `seg_0007_m13.500.mp4` (segmentin başladığı maç dakikası)."""
    return f"seg_{index:04d}_m{start_minute + index * segment_seconds / 60.0:.3f}.mp4"


def segment_index(name: str) -> int:
    """`seg_0007.mp4` / `seg_0007_m13.500.mp4` → 7."""
    return int(name[4:8])


def keep_up_choice(closed: list[str], promoted: list[str], processed: set[str]) -> str | None:
    """Takip boştaysa alınacak segment: kapanmış olanların en yenisi, son alınandan yeniyse.

    `closed` ffmpeg'in bitirdiği `incoming` adları; `promoted` izlenen klasöre alınmış
    adlar; `processed` takibin bitirdikleri. Takip hâlâ bir segmentle meşgulse None.
    """
    if any(name not in processed for name in promoted):
        return None
    last = max((segment_index(n) for n in promoted), default=-1)
    newer = [n for n in closed if segment_index(n) > last]
    return max(newer, key=segment_index) if newer else None


def event_segments(events_file: Path, *, start_minute: float, segment_seconds: float) -> set[int]:
    """Operatörün olay işaretlediği segmentlerin sıra numaraları (geri alınanlar hariç)."""
    return {math.floor((e.minute - start_minute) * 60.0 / segment_seconds + 1e-6)
            for e in load_events(events_file) if e.minute >= start_minute}


def event_choice(closed: list[str], promoted: list[str], events: set[int], *, segment_seconds: float,
                 max_age_s: float = EVENT_MAX_AGE_S) -> str | None:
    """Son alınandan yeni, olay içeren ve bitişi en yeni segmentten en çok `max_age_s` geride olan
    ilk segment. Yalnız ileri gidilir: panel daha eski bir resme dönmez, takip sırası bozulmaz."""
    last = max((segment_index(n) for n in promoted), default=-1)
    newest = max((segment_index(n) for n in closed), default=-1)
    fresh = [n for n in closed if segment_index(n) > last and segment_index(n) in events
             and (newest - segment_index(n)) * segment_seconds <= max_age_s]
    return min(fresh, key=segment_index) if fresh else None


def to_promote(closed: list[str], promoted: list[str], processed: set[str], *, keep_up: bool,
               events: set[int] | None = None, segment_seconds: float = DEFAULT_SEGMENT_SECONDS) -> list[str]:
    """İzlenen klasöre bu turda alınacak `incoming` segmentleri.

    `--keep-up`: takip boşsa yakın zamanda olay işaretlenen ilk segment (`event_choice`),
    yoksa yalnız en yenisi (aradakiler atlanır). Aksi halde (maç
    saati kipinde segmentler yine `incoming`'den geçer) kapanan her segment sırayla."""
    if keep_up:
        choice = keep_up_choice(closed, promoted, processed)
        if choice is not None and events:
            choice = event_choice(closed, promoted, events, segment_seconds=segment_seconds) or choice
        return [choice] if choice is not None else []
    last = max((segment_index(n) for n in promoted), default=-1)
    return [n for n in closed if segment_index(n) > last]


def clocked_target(clock, index: int) -> tuple[str, int] | None:
    """Maç saatine göre izlenen klasördeki ad ve devre; oyun yoksa (başlamadı/devre arası) None."""
    state = clock.segment_state(index)
    if state.status != "in_play" or state.minute is None or state.period is None:
        return None
    return f"seg_{index:04d}_m{state.minute:.3f}.mp4", state.period


def closed_segments(incoming: Path, source_ended: bool) -> list[str]:
    """ffmpeg'in kapattığı segmentler: yazılan son dosya, kaynak bitmedikçe hâlâ açıktır."""
    names = sorted(p.name for p in incoming.glob("seg_*.mp4"))
    return names if source_ended else names[:-1]


def _processed_names(watch: Path) -> set[str]:
    state = watch / ".track_live_state.json"
    if not state.is_file():
        return set()
    try:
        return set(json.loads(state.read_text(encoding="utf-8")).get("processed", []))
    except (ValueError, OSError):
        return set()


# hata sınıfı + ilk satır: SQLAlchemy'nin "Background on this error" kuyruğu bilgi taşımaz
DB_CHECK = (
    "import sys\n"
    "from sqlalchemy import text\n"
    "from app.db.session import engine\n"
    "try:\n"
    "    with engine.connect() as c:\n"
    "        c.execute(text('select 1'))\n"
    "except Exception as exc:\n"
    "    print(type(exc).__name__ + ': ' + (str(exc).splitlines() or [''])[0], file=sys.stderr)\n"
    "    sys.exit(1)\n"
)


def check_calibration(calibration: Path) -> str | None:
    """Telestrasyon kapısının başlangıçta uygulanması: sorun varsa operatöre tek cümle, yoksa None."""
    from app.tracking.calibration import PitchCalibration  # noqa: PLC0415 — numpy yalnız bu yolda
    from app.tracking.telestration import (  # noqa: PLC0415
        MAX_REPROJECTION_M,
        calibration_validation,
    )

    try:
        calib = PitchCalibration.load(calibration)
    except (OSError, ValueError, KeyError) as exc:
        return f"kalibrasyon okunamadı: {exc}"
    source, error = calibration_validation(calib)
    if source == "unverified":
        return ("kalibrasyon bağımsız doğrulanmamış (noktalar saha işareti değil ya da çizgi doğrulaması yok); "
                "telestrasyon çizgi/etiket çizmez. Saha işaretleriyle (≥5 nokta) yeniden kalibre edin.")
    if error is None or error > MAX_REPROJECTION_M:
        return (f"kalibrasyon doğrulama hatası {error if error is None else round(error, 2)} m > {MAX_REPROJECTION_M} m; "
                "telestrasyon çizgi/etiket çizmez. Noktaları kontrol edip yeniden kalibre edin.")
    return None


def check_database(ingest_python: str, database_url: str | None, timeout_s: float = 30.0) -> str | None:
    """Ingest ortamında veritabanı bağlantısını dene → None (tamam) ya da hata metninin son satırı."""
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    if database_url:
        env["DATABASE_URL"] = database_url
    try:
        proc = subprocess.run([ingest_python, "-c", DB_CHECK], cwd=str(PROJECT_ROOT), env=env,  # noqa: S603
                              capture_output=True, text=True, timeout=timeout_s)
    except subprocess.TimeoutExpired:
        return f"{timeout_s:g} sn içinde yanıt yok"
    except OSError as exc:
        return f"yorumlayıcı başlatılamadı: {exc}"
    if proc.returncode == 0:
        return None
    lines = [ln for ln in (proc.stderr or proc.stdout).splitlines() if ln.strip()]
    return lines[-1] if lines else f"çıkış kodu {proc.returncode}"


def stream_clock(seg_dir: Path, *, start_minute: float, segment_seconds: float,
                 elapsed_seconds: float | None, now: float) -> tuple[float, float] | None:
    """Olay işaretleme saati: (maç dakikası, o dakikanın duvar saati, epoch sn).

    Dosya provasında akış duvar saatiyle ilerler. Kamera/akışta duvar saati
    bilinmez; yazılan segment sayısı da yanlış olur (açık segment ya sayılır ya
    sayılmaz → 0–30 sn kayma). Bunun yerine son KAPANAN segmentin bitişi kullanılır:
    ffmpeg onu kapattığında akış tam `(n kapalı) × segment` noktasındaydı, o an da
    dosyanın değişme zamanıdır. Okuyucu aradaki süreyi duvar saatinden ekler.
    """
    if elapsed_seconds is not None:
        return start_minute + elapsed_seconds / 60.0, now
    closed = closed_segments(seg_dir, source_ended=False)
    if closed:
        return start_minute + len(closed) * segment_seconds / 60.0, (seg_dir / closed[-1]).stat().st_mtime
    # ilk segment henüz kapanmadı: açıldığı an akışın başıdır (oluşturma zamanı; yalnız
    # Windows/macOS'ta bilinir — yoksa saat verilmez, operatör dakikayı yazar)
    first = seg_dir / "seg_0000.mp4"
    born = getattr(first.stat(), "st_birthtime", None) if first.is_file() else None
    return None if born is None else (start_minute, float(born))


def write_status(watch: Path, lat: Latency, *, skipped: int, keep_up: bool, source_ended: bool,
                 clock: tuple[float, float] | None = None) -> None:
    """Paneldeki gecikme göstergesi için durum; okuyucu yarım dosya görmesin diye geçici dosya + yer değiştirme."""
    payload = {"updated": datetime.now(UTC).isoformat(timespec="seconds"),
               "stream_minute": lat.stream_minute, "processed_minute": lat.processed_minute,
               "lag_seconds": lat.lag_seconds, "skipped_segments": skipped, "keep_up": keep_up,
               "source_ended": source_ended}
    if clock is not None:
        payload["clock_minute"] = round(clock[0], 4)
        payload["clock_at"] = datetime.fromtimestamp(clock[1], UTC).isoformat(timespec="milliseconds")
    else:
        payload["clock_at"] = ""  # saat yok: panel eski kaba dakikaya düşmesin, dakika elle girilsin
    tmp = watch / "status.json.tmp"
    tmp.write_text(json.dumps(payload), encoding="utf-8")
    os.replace(tmp, watch / "status.json")


def scale_calibration(calibration: Path, size: tuple[int, int], out_dir: Path) -> Path:
    """Kalibrasyonu yeni görüntü boyutuna ölçekle (saha noktaları aynı); boyut aynıysa olduğu gibi."""
    data = json.loads(calibration.read_text(encoding="utf-8"))
    w0, h0 = (int(v) for v in data["image_size"])
    if (w0, h0) == size:
        return calibration
    sx, sy = size[0] / w0, size[1] / h0
    scaled = {**data, "image_size": [size[0], size[1]],
              "points": [{**pt, "image": [pt["image"][0] * sx, pt["image"][1] * sy]} for pt in data["points"]],
              "meta": {**(data.get("meta") or {}), "scaled_from": [w0, h0], "scaled_source": str(calibration)}}
    out = out_dir / f"calibration_{size[0]}x{size[1]}.json"
    out.write_text(json.dumps(scaled, ensure_ascii=False, indent=2), encoding="utf-8")
    return out


def resolve_weights(weights: str | None, camera: str, default: Path = STATIC_DEFAULT_WEIGHTS) -> str | None:
    """`--weights` verilmediyse sabit kamerada v2 (klasör varsa); diğer kameralarda COCO.

    v2 yalnız sabit panoramada ölçüldü; yayın/operatörlü kamerada eski davranış kalır.
    """
    if weights:
        return weights
    if camera == "static" and (default / "meta.json").exists():
        return str(default)
    return None


def wait_first_segment_size(seg_dir: Path, seg_proc: subprocess.Popen, timeout_s: float = 180.0) -> tuple[int, int]:
    """İlk segment tamamlanınca (ikincisi başlayınca ya da kaynak bitince) boyutunu oku."""
    import cv2  # noqa: PLC0415 — yalnız --height ile gerekir (venv-cv)

    first, second = seg_dir / "seg_0000.mp4", seg_dir / "seg_0001.mp4"
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        if first.exists() and (second.exists() or seg_proc.poll() is not None):
            cap = cv2.VideoCapture(str(first))
            size = (int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)))
            cap.release()
            if size[0] > 0 and size[1] > 0:
                return size
        time.sleep(1.0)
    raise SystemExit("ilk segment zamanında oluşmadı; kalibrasyon ölçeklenemedi")


def _telestration_backlog(watch: Path) -> int:
    """Takibi bitmiş ama telestrasyonu (çıktı ya da hata kaydı) henüz yazılmamış segment sayısı."""
    tele = watch / "tele"
    return sum(1 for f in (watch / "frames").glob("seg_*.json")
               if not (tele / f"{f.stem}.mp4").exists() and not (tele / f"{f.stem}.error.json").exists())


CLOCK_REFRESH_S = 60.0


def load_watch_clock(watch: Path):
    from app.tracking.match_clock import load_watch_clock as _load  # noqa: PLC0415

    return _load(watch)


def try_kickoff_anchor(watch: Path, clock, incoming_name: str, target: str | None,
                       args: argparse.Namespace) -> str | None:
    """İşlenmiş devre başı segmentinde başlama vuruşu → yayın gecikmesi (`clock_anchor.json`).

    Dondurulmuş takip koduna dokunmadan: takip işçisinin yazdığı kare JSON'u okunur."""
    if target is None or clock is None:
        return None
    from app.domain import TrackingFrame  # noqa: PLC0415
    from app.tracking.match_clock import kickoff_anchor, save_anchor  # noqa: PLC0415

    frames_json = watch / "frames" / f"{Path(target).stem}.json"
    if not frames_json.is_file():
        return None
    index = segment_index(incoming_name)
    state = clock.segment_state(index)
    payload = json.loads(frames_json.read_text(encoding="utf-8"))
    frames = [TrackingFrame.model_validate(f) for f in payload.get("frames", [])]
    if not frames:
        return None
    anchored = kickoff_anchor(clock, state, index, frames[0].minute, frames, args.home_team, args.away_team)
    if anchored is None:
        return None
    save_anchor(watch, anchored)
    return (f"maç saati: {state.period}. devre başlama vuruşu bulundu — yayın gecikmesi "
            f"{anchored.delay_s:.0f} sn (önceki {clock.delay_s:.0f} sn)")


def service_clock(snapshot, *, started_at: datetime, segment_seconds: float, delay_s: float):
    """Servisin devre başlangıçlarından maç saati (track_live `clock.json`'dan okur)."""
    from app.tracking.match_clock import MatchClock  # noqa: PLC0415

    return MatchClock(period_starts=tuple(snapshot.period_starts), delay_s=delay_s,
                      stream_started_at=started_at, segment_seconds=segment_seconds)


def refresh_service_clock(watch: Path, snapshot) -> bool:
    """Yeni devre başladıysa `clock.json`'u güncelle; değiştiyse True."""
    from app.tracking.match_clock import CLOCK_FILE, MatchClock  # noqa: PLC0415

    path = watch / CLOCK_FILE
    clock = MatchClock.load(path)
    starts = tuple(sorted(snapshot.period_starts))
    if not starts or starts == clock.period_starts:
        return False
    clock.with_period_starts(starts).save(path)
    return True


def main() -> int:
    p = argparse.ArgumentParser(description="Canlı maç modu: kaynak → segment → takip → panel")
    p.add_argument("--source", required=True,
                   help="video dosyası | rtsp://... | http(s)://... (HLS) | dshow:<kamera adı> (dshow: → listele)")
    p.add_argument("--match-id", type=int, required=True)
    p.add_argument("--home-team", type=int, required=True)
    p.add_argument("--away-team", type=int, required=True)
    p.add_argument("--tenant", default="t-default")
    p.add_argument("--watch", default=None, help="segment klasörü (varsayılan data/tracking/live/<match-id>)")
    p.add_argument("--calibration", default=None, help="sabit kamera için saha kalibrasyon JSON'u")
    p.add_argument("--segment-seconds", type=float, default=DEFAULT_SEGMENT_SECONDS)
    p.add_argument("--start-minute", type=float, default=0.0, help="akışın başladığı maç dakikası")
    p.add_argument("--start-seconds", type=float, default=0.0, help="dosyada bu saniyeden başla")
    p.add_argument("--no-realtime", action="store_true", help="dosyayı gerçek hızda değil, olabildiğince hızlı oku")
    p.add_argument("--height", type=int, default=None, help="segmentleri bu yüksekliğe indir (ör. 1080)")
    p.add_argument("--device-size", default=None, help="dshow kamera kipi, ör. 3840x2160 (kamera desteklemeli)")
    p.add_argument("--device-fps", type=float, default=None, help="dshow kamera kare hızı, ör. 30")
    p.add_argument("--ffmpeg", default=None)
    p.add_argument("--camera", default="auto", choices=["auto", "static", "broadcast", "operated"],
                   help="static=sabit, broadcast=TV, operated=operatörlü tek kamera (pan/zoom, kesme yok)")
    p.add_argument("--tiles", type=int, default=4)
    p.add_argument("--track-fps", type=float, default=15.0)
    p.add_argument("--weights", default=None)
    p.add_argument("--backend", default="auto", choices=["auto", "torch", "onnx"])
    p.add_argument("--onnx-model", default=None)
    p.add_argument("--database-url", default=None)
    p.add_argument("--fresh", action="store_true", help="klasördeki eski segment ve durumu sil")
    p.add_argument("--keep-up", action="store_true",
                   help="takip yetişemezse aradaki segmentleri atla, hep en yenisini işle (gecikme sınırlı)")
    p.add_argument("--telestration", action="store_true",
                   help="işlenen her segment için telestrasyonlu video üret (scripts.telestrate_live)")
    p.add_argument("--swap-at-minute", type=float, default=None,
                   help="telestrasyon: bu dakikadan sonra hücum yönünü ters çevir (ikinci yarı, ör. 45)")
    p.add_argument("--home-attack", default="auto", choices=["auto", "x+", "x-"],
                   help="telestrasyon: ev sahibi kalibrasyonun saha x'i artan/azalan yöne hücum eder")
    p.add_argument("--roster", default=None,
                   help="telestrasyon: kadro JSON (takım adları, numara → isim; operatör olay alt yazısı)")
    p.add_argument("--allow-unverified-calibration", action="store_true",
                   help="telestrasyon kapısını geçmeyen kalibrasyonla yine başla (yalnız halkalar çizilir)")
    p.add_argument("--service", default=None, choices=["sportmonks", "api_football"],
                   help="maç saati canlı servisten: segment dakikası/devresi devre başlangıçlarından "
                        "türetilir, devre arası işlenmez (--start-minute yerine)")
    p.add_argument("--service-fixture", type=int, default=None, help="servisteki fikstür kimliği")
    p.add_argument("--stream-delay-s", type=float, default=0.0,
                   help="yayının stadyumdan gecikmesi (sn); bilinmiyorsa 0 bırakın, başlama "
                        "vuruşundan otomatik çapalanır")
    args = p.parse_args()
    if bool(args.service) != bool(args.service_fixture):
        p.error("--service ve --service-fixture birlikte verilmeli")
    if args.telestration and not args.calibration:
        p.error("--telestration sabit kamera kalibrasyonu ister (--calibration)")
    if args.telestration:
        calib_error = check_calibration(Path(args.calibration))
        if calib_error is not None and not args.allow_unverified_calibration:
            print(f"[canlı] {calib_error}")
            print("[canlı] yine de başlamak için --allow-unverified-calibration.")
            return 2
        if calib_error is not None:
            print(f"[canlı] uyarı: {calib_error}")

    kind = classify_source(args.source, realtime_file=not args.no_realtime)
    if kind.is_device and not device_name(args.source):
        names = list_devices(find_ffmpeg(args.ffmpeg))
        print("[canlı] kameralar: " + (" | ".join(f"dshow:{n}" for n in names) if names else "yok"))
        return 0
    if not kind.is_stream and not Path(args.source).is_file():
        print(f"kaynak yok: {args.source}")
        return 2
    watch = Path(args.watch) if args.watch else PROJECT_ROOT / "data" / "tracking" / "live" / str(args.match_id)
    if args.fresh and watch.exists():
        shutil.rmtree(watch)
    watch.mkdir(parents=True, exist_ok=True)
    clocked = args.service is not None
    seg_dir = watch / "incoming" if args.keep_up or clocked else watch
    seg_dir.mkdir(exist_ok=True)

    # track_live ile aynı ingest yorumlayıcısı
    from scripts.track_live import default_ingest_python  # noqa: PLC0415

    db_error = check_database(default_ingest_python(), args.database_url)
    if db_error is not None:
        print(f"[canlı] veritabanına ulaşılamıyor: {db_error}")
        print("[canlı] kareler yazılamaz; --database-url verin (yerel: sqlite:///<proje>/demo.db) "
              "ya da DATABASE_URL'i düzeltin.")
        return 2

    ffmpeg = find_ffmpeg(args.ffmpeg)
    transcode = kind.is_device or ((not kind.is_stream) and source_needs_transcode(args.source))
    seg_cmd = ffmpeg_segment_command(
        ffmpeg, args.source, kind, seg_dir, segment_seconds=args.segment_seconds,
        start_seconds=args.start_seconds, transcode=transcode, height=args.height,
        device_size=args.device_size, device_fps=args.device_fps,
    )
    track_cmd = [
        sys.executable, "-m", "scripts.track_live_candidates" if args.telestration else "scripts.track_live",
        "--watch", str(watch), "--match-id", str(args.match_id),
        "--home-team", str(args.home_team), "--away-team", str(args.away_team),
        "--tenant", args.tenant, "--segment-seconds", f"{args.segment_seconds:g}",
        "--start-minute", f"{args.start_minute:g}", "--camera", args.camera,
        "--tiles", str(args.tiles), "--track-fps", f"{args.track_fps:g}",
        "--backend", args.backend, "--poll-seconds", f"{POLL_SECONDS:g}",
    ]
    if args.keep_up or clocked:
        track_cmd += ["--minute-from-name", KEEP_UP_MINUTE_PATTERN]
    weights = resolve_weights(args.weights, args.camera)
    for flag, val in (("--calibration", args.calibration), ("--weights", weights),
                      ("--onnx-model", args.onnx_model), ("--database-url", args.database_url)):
        if val:
            track_cmd += [flag, val]

    print(f"[canlı] kaynak: {kind.label} · {args.source}")
    print(f"[canlı] dedektör: {weights or 'COCO ön-eğitimli'}")
    print(f"[canlı] segment: {args.segment_seconds:g} sn → {watch}"
          f"{' · yeniden kodlama' if transcode or args.height else ' · kopya'}")
    print(f"[canlı] panel: /admin/matches/{args.match_id}/live-decision?my_team_id={args.home_team}"
          f"&current_minute=<işlenen dk>")
    poller = None
    if args.service:
        from app.data.sources.live_service import (  # noqa: PLC0415
            LiveServicePoller,
            make_live_service,
        )

        poller = LiveServicePoller(make_live_service(args.service), args.service_fixture,
                                   interval_s=CLOCK_REFRESH_S)
        poller.poll()
        if poller.snapshot is None:
            print(f"[canlı] servis yanıt vermedi: {poller.last_error}")
            return 2
        snap = poller.snapshot
        service_clock(snap, started_at=datetime.now(UTC), segment_seconds=args.segment_seconds,
                      delay_s=args.stream_delay_s).save(watch / "clock.json")
        print(f"[canlı] maç saati: {args.service} · {snap.home_name} – {snap.away_name} · durum {snap.status}"
              f" · başlamış devre {len(snap.period_starts)} · gecikme {args.stream_delay_s:g} sn"
              f"{' (başlama vuruşundan çapalanacak)' if not args.stream_delay_s else ''}")
    t0 = time.time()
    seg_proc = subprocess.Popen(seg_cmd, cwd=str(PROJECT_ROOT))  # noqa: S603
    calibration = args.calibration
    if args.height and calibration:
        size = wait_first_segment_size(seg_dir, seg_proc)
        calibration = str(scale_calibration(Path(calibration), size, watch))
        track_cmd[track_cmd.index("--calibration") + 1] = calibration
        print(f"[canlı] kalibrasyon {size[0]}x{size[1]} segmentlere ölçeklendi: {calibration}")
    track_proc = subprocess.Popen(track_cmd, cwd=str(PROJECT_ROOT),  # noqa: S603
                                  env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    tele_proc = None
    if args.telestration:
        tele_cmd = [sys.executable, "-m", "scripts.telestrate_live", "--watch", str(watch),
                    "--calibration", calibration, "--home-attack", args.home_attack]
        if args.swap_at_minute is not None:
            tele_cmd += ["--swap-at-minute", f"{args.swap_at_minute:g}"]
        # düzeltilmiş top veritabanındaki aynı karelere de yazılır
        tele_cmd += ["--match-id", str(args.match_id), "--tenant", args.tenant]
        if args.database_url:
            tele_cmd += ["--database-url", args.database_url]
        # operatör olayları (scripts.olay_isaretle) bu dosyaya yazar; yoksa alt yazı çıkmaz
        tele_cmd += ["--events", str(watch / EVENTS_FILE)]
        if args.roster:
            # panel (olay düğmeleri) kadroyu canlı klasörden okur
            shutil.copyfile(args.roster, watch / ROSTER_FILE)
            tele_cmd += ["--roster", args.roster]
        tele_proc = subprocess.Popen(tele_cmd, cwd=str(PROJECT_ROOT),  # noqa: S603
                                     env=dict(os.environ, PYTHONIOENCODING="utf-8"))
        print(f"[canlı] telestrasyon: {watch / 'tele'} (latest.json)")
        print(f"[canlı] olay işaretleme: python -m scripts.olay_isaretle --out {watch / EVENTS_FILE}"
              + (f" --roster {args.roster}" if args.roster else ""))
    promoted: list[str] = []   # --keep-up / maç saati: incoming adları, alınış sırasıyla
    target_of: dict[str, str | None] = {}   # incoming adı → izlenen klasördeki ad (None: oyun yok, atlandı)
    track_period = 1
    anchor_checked: set[str] = set()
    skipped_total = 0
    try:
        while True:
            time.sleep(POLL_SECONDS)
            source_ended = seg_proc.poll() is not None
            elapsed = (time.time() - t0) if kind.realtime else None
            if poller is not None and poller.due():
                poller.poll()
                if poller.snapshot is not None and refresh_service_clock(watch, poller.snapshot):
                    print(f"[canlı] maç saati: {len(poller.snapshot.period_starts)}. devre başladı", flush=True)
            if args.keep_up or clocked:
                done_names = _processed_names(watch)
                processed = {n for n in promoted if target_of.get(n) is None or target_of[n] in done_names}
                closed = closed_segments(seg_dir, source_ended)
                clock = load_watch_clock(watch) if clocked else None
                tagged = event_segments(watch / EVENTS_FILE, start_minute=args.start_minute,
                                        segment_seconds=args.segment_seconds) if args.keep_up else set()
                for choice in to_promote(closed, promoted, processed, keep_up=args.keep_up, events=tagged,
                                         segment_seconds=args.segment_seconds):
                    skipped = [n for n in closed
                               if max((segment_index(m) for m in promoted), default=-1)
                               < segment_index(n) < segment_index(choice)]
                    if clock is not None:
                        planned = clocked_target(clock, segment_index(choice))
                        if planned is None:
                            # maç saati: başlamadı / devre arası → takibe verilmez
                            promoted.append(choice)
                            target_of[choice] = None
                            processed.add(choice)
                            continue
                        target, period = planned
                        if period != track_period:
                            # yeni devre: takip işçisi kuyruğu bitirince --period ile yeniden başlar
                            if len(processed) < len(promoted):
                                break
                            track_proc.terminate()
                            track_proc.wait(timeout=30)
                            track_period = period
                            track_proc = subprocess.Popen(  # noqa: S603
                                [*track_cmd, "--period", str(period)], cwd=str(PROJECT_ROOT),
                                env=dict(os.environ, PYTHONIOENCODING="utf-8"))
                            print(f"[canlı] maç saati: {period}. devre — takip işçisi yeniden başladı", flush=True)
                    else:
                        target = keep_up_name(segment_index(choice), start_minute=args.start_minute,
                                              segment_seconds=args.segment_seconds)
                    # kopya: incoming tam kayıt olarak kalır; .part uzantısı takibe yarım dosya göstermez
                    shutil.copy2(seg_dir / choice, watch / f"{target}.part")
                    os.replace(watch / f"{target}.part", watch / target)
                    promoted.append(choice)
                    target_of[choice] = target
                    skipped_total += len(skipped)
                    lost = sum(segment_index(n) in tagged for n in skipped)
                    print(f"[canlı] işlenecek: {target}"
                          f"{f' · atlandı {len(skipped)} segment' if skipped else ''}"
                          f"{f' ({lost} tanesinde olay var, alt yazısı çıkmaz)' if lost else ''}", flush=True)
                if clock is not None:
                    for name in sorted(processed - anchor_checked):
                        anchor_checked.add(name)
                        note = try_kickoff_anchor(watch, clock, name, target_of.get(name), args)
                        if note:
                            print(f"[canlı] {note}", flush=True)
                            clock = load_watch_clock(watch)
                done = max((segment_index(n) + 1 for n in processed), default=0)
                written = len(closed)
                caught_up = source_ended and len(processed) == len(promoted) and \
                    not to_promote(closed, promoted, processed, keep_up=args.keep_up)
            else:
                done, written = _processed_count(watch), _written_count(watch)
                caught_up = source_ended and done >= written
            lat = latency(done, written, segment_seconds=args.segment_seconds, start_minute=args.start_minute,
                          elapsed_seconds=elapsed, source_ended=source_ended)
            print(f"[canlı] işlenen dk {lat.processed_minute:.1f} · akış dk {lat.stream_minute:.1f} "
                  f"· gecikme {lat.lag_seconds:.0f} sn", flush=True)
            tag_clock = None if source_ended else stream_clock(
                seg_dir, start_minute=args.start_minute, segment_seconds=args.segment_seconds,
                elapsed_seconds=elapsed, now=time.time())
            write_status(watch, lat, skipped=skipped_total, keep_up=args.keep_up, source_ended=source_ended,
                         clock=tag_clock)
            if caught_up:
                if tele_proc is not None and tele_proc.poll() is None and _telestration_backlog(watch):
                    print(f"[canlı] telestrasyon bekleniyor: {_telestration_backlog(watch)} segment", flush=True)
                    continue
                print("[canlı] kaynak bitti ve bütün segmentler işlendi.")
                break
            if track_proc.poll() is not None:
                print(f"[canlı] izleyici durdu (kod {track_proc.returncode}).")
                break
    except KeyboardInterrupt:
        print("\n[canlı] durduruluyor…")
    finally:
        for proc in (seg_proc, track_proc, tele_proc):
            if proc is not None and proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
    return 0


if __name__ == "__main__":
    sys.exit(main())
