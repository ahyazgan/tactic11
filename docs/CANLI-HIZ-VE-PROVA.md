# Canlı mod: prova, hız ve canlı kalma (2026-11-01)

Soru: canlı maçta koç ne kadar eski bir resim görür, ve bu kapatılabilir mi?

## 1. Gerçek hızda prova

6 dakikalık SoccerTrack v2 117092 panoraması gerçek hızda akıtıldı (1080p'ye
indirildi, landmark kalibrasyonu ölçeklendi, 4 dilim, telestrasyon açık, RTX 5060 8 GB).
Ölçüm `docs/measurements/live-rehearsal-990601.json`.

| | Değer |
|---|---|
| Segment (30 sn) takip süresi | ort. 96 sn (89–102) |
| Takipten sonra telestrasyon | ort. 21 sn |
| Gerçek zaman oranı | 3,2× yavaş |
| Gecikme büyümesi | segment başına ~66 sn |
| 6. dakikanın sonunda gecikme | 824 sn (telestrasyon 838 sn) |
| Hata / DB'ye yazılan kare | 0 / 1500 (1145'inde top var) |

İlk prova denemesi bir hata ortaya çıkardı: `.env`'deki şablon `DATABASE_URL` ile 12
segmentin hepsinin DB yazımı sessizce reddedildi ve gecikme göstergesi takıldı.
Düzeltme: başlamadan önce veritabanı ön kontrolü (PR #308).

## 2. Hız matrisi (ön kayıtlı)

Plan `docs/measurements/live-speed-plan.json` (sonuçlardan önce commit 3d2b0d4).
Aynı üç segment, ölçeklenmiş kalibrasyon, GT'ye karşı tespit denetimi. Sonuç
`docs/measurements/live-speed-results.json`.

| Arka uç | Dilim | sn / segment | GT oyuncu tespit | Hayalet payı |
|---|---|---|---|---|
| torch | 4 | 89 | %49,9 | %46,1 |
| torch | 3 | 48 | %44,1 | %46,9 |
| torch | 2 | 36 | %26,3 | %46,4 |
| onnx | 4 | 185 | %49,8 | %46,1 |
| onnx | 3 | 98 | %44,1 | %47,0 |
| onnx | 2 | 58 | %26,3 | %46,5 |

- Ön kayıtlı şart (tespit kaybı ≤ 2 puan) hiçbir hızlı ayarda geçmedi: 3 dilim −5,8,
  2 dilim −23,6 puan. Öneri değişmedi: torch, 4 dilim.
- ONNX aynı tespitleri veriyor ama derlenmiş fp16 torch yolundan ~2× yavaş.
- `--height 1080` tespiti hızlandırmaz: dilim sayısı satır sayısından ve en-boy
  oranından gelir, çözünürlükten değil. Üstelik kapsama düşürür: aynı ayarla 4K'da
  çizilen kare %78,2, 1080p'de %70,9; dengeli doğruluk %68,5'e karşı %67,3; segment
  süresi ~99'a karşı ~96 sn (`docs/measurements/live-resolution-4k-vs-1080p.json`).
  Panoramada doğal çözünürlükte kalın.
- Gerçek zamana ulaşılmadı. En hızlı ayar bile (2 dilim, oyuncuların yarısı kayıp)
  30 sn'lik segmenti 36 sn'de işliyor.
- Ölçülüp elenen: iki takip işçisini paralel çalıştırmak. Tek işçide GPU zaten
  ort. %76 meşgul (p90 %88, 3,4 GB / 8 GB); kazanç en çok ~1,3× olurdu, bellek de dar.
- Düşünülüp elenen: görüntüyü saha bandına kırpmak. Oyuncular yüksekliğin ~%52'sinde
  ama genişliğin tamamında; dilim ızgarası en-boy oranını izlediği için kazanç
  sınırlı, `detect.py` de dondurulmuş.

## 3. Canlı kalma (`--keep-up`)

Ayarlar gecikmeyi kapatamadığına göre, koçun gördüğü resim eskimesin diye
`canli_mac --keep-up` eklendi: ffmpeg segmentleri `incoming/` klasörüne yazar,
takip boşalınca yalnız en yeni kapanmış segment işlenir, aradakiler atlanır.
Atlananlar silinmez (maç sonu tam işlenebilir). Segment adı dakikayı taşır
(`seg_0007_m13.500`), takip dakikayı addan okur.

Aynı 6 dk'lık prova `--keep-up` ile (`docs/measurements/live-rehearsal-990602-keep-up.json`):

| | `--keep-up` yok | `--keep-up` |
|---|---|---|
| İşlenen segment | 12 / 12 | 5 / 12 (%42) |
| Akış sürerken takip gecikmesi | 98 → 750 sn, büyüyor | 96–116 sn, sabit |
| Telestrasyon gecikmesi | 122 → 838 sn | 117–133 sn |
| Son segment | 824 sn | 185 sn (bir tur bekledi) |

Kare dakikaları segment adlarıyla birebir tuttu (ör. `seg_0007_m13.500` → 13,5–14,0).
Koçun gördüğü resim her an yaklaşık 2 dakika eskidir; buna karşılık maçın %40 kadarı
işlenir.

Atlamadan sonra telestratör durumu (hat yumuşatma, etiket bekletme, sahiplik penceresi)
sıfırlanır: aynı beş segment yeniden işlendiğinde sıfırlama yalnız üç boşlukta oldu,
ardışık 10→11'de olmadı. Bedeli segment başında 9–33 karelik (~1 sn) "sahiplik
bekleniyor" süresi; karşılığında 1,5 dk önceki sahiplik ve hat yeni resme karışmıyor.

## 4. Olay işaretleme saati ve alt yazı (13 Aralık 2026)

Soru: operatör panelden olay işaretlediğinde dakika doğru mu, alt yazı videoda doğru
anda mı çıkıyor? Gündüz kesiti (SoccerTrack v2 132877, 20:00–25:00) bu kez **akış**
olarak verildi (`ffmpeg -re ... -listen 1 http://…/live.ts`), çünkü kamera/akış yolu
dosya provasından farklı saat kullanıyor. Gerçek akış saati ffmpeg'in `-progress`
çıktısından okundu; bir benzetim betiği 20 sn'de bir olay işaretledi
(`docs/measurements/live-event-clock-990801.json`).

| | Eski (gecikme göstergesinin dakikası) | Yeni (son kapanan segmente bağlı) |
|---|---|---|
| Saat hatası, medyan | −14,9 sn | +0,2 sn |
| Ortalama mutlak hata | 12,9 sn | 1,5 sn (açılış dahil) |
| 13 olayın dakika hatası | — | en çok 0,44 sn |

- Kusur: akışta dakika yazılan segment sayısından geliyordu; açık segment sayılmadığı
  için olay 0–30 sn erken damgalanıyordu. Dosya provası duvar saati kullandığından
  görünmüyordu. Düzeltme: `canli_mac` `clock_minute`/`clock_at` yazar (son kapanan
  segmentin bitişi; ilk segment kapanmadan onun oluşturma zamanı), API olay saatini
  ondan sürer, 90 sn yeni segment gelmezse saat vermez.
- Segment kapanışları gerçek akışla −0,05…−0,25 sn tuttu; ilk segmentin oluşturma
  zamanı başlangıçtan 2,7 sn sonra (ilk 30 sn'de saat ~3 sn geride kalır).
- İşlenen segmentlere düşen 2 olayın alt yazısı olay dakikasından 0,02–0,04 sn sonra
  başladı ve 4 sn kaldı.
- **Bulgu:** `--keep-up` atladığı segmentlerdeki olayların alt yazısı videoda hiç
  görünmez (bu provada 13 olaydan 11'i; olaylar panel listesinde ve dosyada durur).
  Bu prova ürün dışı COCO dedektörüyle koştu (segment ~230 sn), bu yüzden atlama
  normalden fazlaydı; ürün ayarıyla kapsama ~%42 ölçülmüştü (§3). İşaretlemeden
  videoya geçen süre burada 272–399 sn; ürün ayarında ~2 dk beklenir (ölçülmedi).
- Ölçülmeyen: gerçek operatörün tuşa basma gecikmesi (1,5 sn varsayımı), gerçek
  kamera/RTSP (yerel HTTP akışıyla benzetildi), Linux'ta ilk segment (oluşturma
  zamanı yoksa ilk 30 sn saat verilmez).

## 5. Olaylı segmente öncelik (24 Aralık 2026)

§4'teki kayıp için `--keep-up` kuralı değişti: takip boşalınca, içinde olay işaretlenmiş
ve bitişi en yeni segmentten en çok 120 sn geride olan ilk segment alınır; yoksa eskisi gibi
en yenisi. Hep ileri gidilir. Bu yüzden atlanan segment sonradan alınmaz.

Sınır neden var: sınırsız sıralama ilk benzetimde dakikada 1 olayda gecikmeyi medyan 480,
en çok 2034 sn'ye çıkardı. Sınırlı kural (`python -m scripts.sim_event_segments --work-s N`;
45 dk, 200 tekrar, rastgele olaylar, seçimi canlı kodun kendisi yapar):

| Takip süresi / segment | olay/dk | Görünen olaylı segment, eski → yeni | En çok gecikme, eski → yeni |
|---|---|---|---|
| 96 sn | 0,5 | %31 → %91 | 120 → 240 sn |
| 96 sn | 1 | %32 → %75 | 120 → 240 sn |
| 180 sn | 0,5 | %19 → %58 | 180 → 300 sn |
| 180 sn | 1 | %18 → %44 | 180 → 300 sn |

Gerçek prova (ürün ağırlığı, gündüz akışı, `docs/measurements/live-event-priority-990803.json`):
5 olaydan 4'ünün alt yazısı videoda çıktı, olaydan ≤0,03 sn sonra başladı, ~4 sn kaldı.
Aynı olaylarda eski kural benzetimde 1/5 gösterir. Kaçan olay 120 sn sınırını aşmıştı.

- **Açık soru:** segment 154–205 sn sürdü; §1–2'de 89–102 sn ölçülmüştü. Neden bulunmadı
  (farklı maç, o an makinede çalışan başka işler ya da GPU hızı olabilir; ayrılmadı).
  Bu hızda işaretlemeden videoya 258 sn (ilk olay) ve üzeri geçti; "~2 dk" beklentisi tutmadı.
- Kesit 5 dk: kaynak bittikten sonra işlenen segmentlerin süresi canlı gecikme sayılmaz,
  uzun maçtaki sabit durum yalnız benzetimle biliniyor.
- Pas gibi sık olaylar öncelik hakkını tüketir; seyrek ve önemli olaylar işaretlenmeli.
- `--service` maç saatinde olay dakikası hâlâ doğrusal akış saatidir (§4 sınırı).

## Sınırlar

- Tek GPU (RTX 5060 8 GB), tek maç, sabit panorama kamerası. Daha güçlü GPU ya da
  daha dar açılı kamera sonucu değiştirir; ölçüm komutları belgelerde.
- `--keep-up` gecikmeyi sınırlar ama kapsamayı düşürür; hangisinin seçileceği
  maç durumuna bağlı (devre arası analizi için tam işleme, maç içi karar için canlı kalma).
