# BACKLOG.md — Work Queue

> Current camera work continues through Codex in `football-intelligence` / `codex-work` (see AGENTS.md).
> Preserve the adjacent Claude worktree; unrelated backlog items do not expand the current camera task.
> Format per item: `- [ ] <goal>` then a `Done when:` line.
> Check off completed items with the commit SHA: `- [x] <goal>  (abc1234)`
> Append new sub-tasks here instead of stopping to ask.

-----

## Now (current session — work top to bottom, don't pause between items)

### Claude otonom oturum 2026-11-01 (12:00'ye kadar) — günlük: docs/CALISMA-GUNLUGU-2026-11-01.md

- [x] Dedektör v2: eğitim kliplerindeki topları eski modelle (öğretmen) etiketle, 128058'i tamamen teste ayır, yeniden eğit ve ön kayıtlı şartlarla ölç.
  Done when: ön kayıt eğitimden önce commit; 128058 oyuncu testi, TeamTrack top testi, 117092 panorama (tekrar) ölçüldü; sonuç belgede, üretim yalnız şartlar geçerse değişir. (3a9f38e: 6/7 şart, terfi yok; kullanıcı kararı bekliyor)
- [x] Telestrasyonu canlı moda bağla: her işlenen segment için çizim öğeleri (marks) ve telestrasyonlu video üret; panelde video üstü katman.
  Done when: canli_mac akışında segment başına marks JSON + mp4; dondurulmuş dosyalara dokunulmadı; testler yeşil. (PR #301, #302)
- [x] Canlı prova: 1080p ön ayarıyla gerçek hızda 10+ dk prova, gecikme ve doğruluk ölçümü.
  Done when: gecikme eğrisi ve segment süreleri belgede; ön ayar önerisi ölçüme dayalı. (docs/CANLI-HIZ-VE-PROVA.md; 6 dk prova, kaynak 6 dk)
- [x] Hız: ONNX arka ucu ve 1080p ile segment süresini ölç; gerçek zamana ne kadar yaklaşıldığını raporla.
  Done when: aynı segmentlerde torch/onnx × 4K/1080p süre ve tespit oranı tablosu. (1080p × 4/3/2 dilim; 4K süre önceki ölçümde ~100 sn; gerçek zamana ulaşılmadı → --keep-up)


- [x] Codex devamı: GitHub ana dalını al, başka projelerin portlarını koruyarak gerçek API arayüzünü aç; video girişini ve eksik edinim kapısını doğrula.
  Done when: 3100/8100 başlatıcısı, gerçek-mod giriş/401 görünürlüğü, 5 giriş tarayıcı testi, gerçek hesaptan 12 başarılı takip isteği ve 17 ham edinim testi. Sonuç: docs/CODEX-DEVAM-DURUMU-2026-10-09.md. Sonraki ölçümlü koşuda gece ham edinimi tamamlandı; palet adayı varsayılan yapılmadı.

- [x] Codex kamera: dondurulmuş palet adayının dört kesitteki kör kaynak etiketlerini tamamla, mühürle ve üç kolu bütün ayrımlarıyla karşılaştır. (etiket mührü e3d9618; sonuç raporu bu değişiklikte)
  Done when: 273 başlangıç, 282 bitiş kutusu ve 322 ilişki kaynak görüntüden incelendi; tahmin açılmadan hash ile mühürlendi. Dört kesitte 1.500 ham örnek ve 12 tekrar geçti; üç kolun 31.771 çıktı kişi gözlemi birebir aynı. Sonraki incelemede iki ters bitiş indeksi bulundu; mühürlü kayıt korunup açıkça tahmin sonrası düzeltme eklendi. Yeni/reddedilen sınır yok; olumlu kontrol düzeltmesi yok, üretime terfi yok. Tek AI ve aynı maçtan kontrol sınırları raporlu. Sonuç: docs/PALET-UZLASISI-KONTROL-SONUCLARI.md.

- [x] Codex kamera: kısa kopma için hareket, tekil eşleşme, rakip yakınlığı ve palet/destek ayrımını 11 eski + 4 tüketilmiş palet kesitinde ölç.
  Done when: iki aynı-kişi ilişkisi ve bir yanlış birleşme düzeldi; 114.602 eski gözlem ve forma kararları korundu. 16 öneriden 14'ü seçildi, 3 kimlik ayrımı; bir kayıp kutu tüm-kesit geri dönüşüyle korundu. 42 yeni test, kaynak/koşu hashleri, başarısız bellek koşusu ve 26 önerinin tek-AI görüntü incelemesi raporlu. Sonuç: docs/KISA-KOPMA-GELISTIRME-SONUCLARI.md. Canlı entegrasyon/varsayılan terfisi veya yeni kontrol başarısı değildir.

- [x] Codex kamera: kısa kopma adayını önceki dört uzlaşı kesitiyle toplam 19 bilinen kesitte genişlet; altı doğru ayrımı ve beyaz 6 korumasını doğrula, sonra canlı entegrasyonunu sabitle. (entegrasyon ef2a4c3; kontrol dondurması bu değişiklikte)
  Done when: gündüz 60/62 ve gece 80/82 dahil kaynak bazında eski doğru ilişkiler/kapsam korunmuş, eski doğru ayrımlar kaybolmamış; iki akışın kimlik/forma kanıtı ve gecikmeli ayrım video/canlı yollarda eşit. Yeni kontrol açılmadan kod/model/parametre ve kabul koşulları dondurulur.
  İlerleme: 19 kesit / 7.125 örnek tamamlandı; 144.623 eski gözlem ve forma kararı korundu. Birleşik aday altı doğru ayrımı ve beyaz 6 korumasını geçti; eski yöntemin 15 kesit / 112.852 gözlemi birebir üretildi. Üretim `guarded` yolu 19/19 araştırma çıktısını gerçek RGB/OSNet ile aynen verdi; 2.375 kare / 48.227 oyuncu kaydı bellek DB aktarımında korundu. 22 eski varsayılan çıktı / 164.772 gözlem değişmedi. Gerçek RF-DETR/top ROI ile gündüz ve gece kayıtlı/canlı kare, kimlik, olay ve önizleme eşitliği geçti; 500 kare / 10.618 oyuncu / 16 olay kaydı bellek DB kontrolünden geçti. 150 ilgili CV ve 3.104 uygulama testi geçti. Entegrasyon tamam; yeni kontrol için araç/kod/model dondurması, etiket ve değerlendirme açık. 30 saniyelik gerçek koşular 231–359 sn sürdü; gerçek zaman hedefi sağlanmadı. Kanıt: docs/BIRLESIK-KIMLIK-VIDEO-ENTEGRASYONU.md; görüntü açılmadan hazırlanan sonraki plan: docs/BIRLESIK-KIMLIK-KONTROL-PLANI.md.
  Dondurma: 103 kod ve 19 girdi/kanıt hash'i, ortam sürümleri ve dört yeni aralık sabitlendi; 67 ilgili test geçti. Yeni görüntüler açılmadan karar kaydedildi. Kanıt: docs/BIRLESIK-KIMLIK-KONTROL-DONDURMA.md. Önceki paragraftaki açık dondurma adımı bu kayıtla tamamlandı; bağımsız olumlu kontrol sonucu henüz yok.

- [ ] Codex kamera: dondurulmuş birleşik adayı gündüz 68/72 ve gece 74/76 kesitlerinde kör kaynak etiketleriyle değerlendir.
  Done when: dört kesitte 375'er tam ham örnek ve kaynak/kod/model bütünlüğü doğrulanmış; bütün başlangıç/bitiş kutuları ve kişi ilişkileri tahminlerden önce etiketlenip mühürlenmiş; üç kol aynı girdilerde puanlanmış; her kaynağın gerilemeleri ile bütün öneri/ayrım/geri dönüşleri görüntüde değerlendirilmiş. Olumsuz veya belirsiz sonuç açıkça raporlanır; doğrulanmış olumlu düzeltme olmadan genel doğruluk/varsayılan terfisi ilan edilmez. Plan: docs/BIRLESIK-KIMLIK-KONTROL-PLANI.md. Gerçek kişi/kadro, top/olay ve gerçek zaman hedefleri ayrıca açık kalır.

- [ ] Codex kamera: tüketilen palet kontrolündeki tam/kısmi kutu kopmalarını, örtüşmede kimlik devrini ve gece forma hatalarını geliştirme senaryolarında ayır.
  Done when: etiket düzeltmesinden sonraki tanı sayımlarıyla 11 yanlış aynı-kişi ilişkisi, 1 yanlış farklı-kişi birleşmesi, 63 kapsam dışı ilişki ve gece forma/sahte kutu hataları kaynak/karar izine bağlı; düzeltme yalnız geliştirmede seçilmiş, eski doğru ayrımlar ve kutu/forma kapsamı korunmuş. Yeni aday başka kontrol açılmadan dondurulur; bu dört kesit yeniden bağımsız başarı sayılmaz.

- [x] Codex kamera: sistemi gerçek dedektör/aktarım ile doğrula; bağımsız motor ve renk uzlaşısını geliştirmede ölçerek açık seçimle entegre et. (d25c7a0)
  Done when: 30 saniyelik gerçek RF-DETR/OSNet/top ROI çıktısı ve bellek DB aktarımı doğrulandı; 11 kesitte üretim/araştırma eşitliği, 22 eski çıktı ve 164.772 gözlem birebir korundu. Son kodda 83 CV + 4 kanıt zinciri testi, Ruff ve mypy geçti; tam uygulama koşusu 2.926 başarılı/51 atlanan test verdi. Gündüz etiketlerinde yalnız bir yanlış kişi birleşmesi düzeldi; forma doğruluğu korunur. Sonuç: docs/KIMLIK-UZLASISI-SONUCLARI.md. Deneysel consensus varsayılan değil; yeni kontrol ve gerçek zaman hedefi henüz geçilmedi.

- [x] Codex kamera: sabitlenmiş uzlaşı adayını önceden ayrılmış iki gündüz ve iki gece kontrolünde kör etiketlerle değerlendir. (27e7800; sonuç raporu bu değişiklikte)
  Done when: kod/model/parametre/plan hashleri kontrol açılmadan sabit; bütün başlangıç kutuları ve kişi ilişkileri tahminden bağımsız etiketli, tüm yeni ayrımlar incelenmiş, kaynak bazında gerileme kapıları ve kapsam sınırları raporlu. Plan: docs/KIMLIK-UZLASISI-KONTROL-PLANI.md. Gerileme veya bağımsız olumlu ayrım yoksa varsayılan değişmez.

- [x] Codex kamera: Torch ana dedektöründe gerçek dilim sayısıyla gruplamayı düzelt, eski/yeni çıktı eşitliğini yeni gündüz ve gece kesitlerinde doğrula. (154968d; kontrol 4f1ec8a/e0e06a5)
  Done when: geliştirmede gündüz %28,4/gece %5,8 süre azalması, iki kontrolün dörder tekrarında kare ve olay eşitliği, 2.947 uygulama + 32 ilgili CV testi ve kanıt zinciri raporlu. İlk gece aralık hatası korunup görüntü açılmadan ikame edildi; aday kodu değişmedi. Sonuç: docs/TORCH-GRUPLAMA-SONUCLARI.md. Gerçek zaman veya kimlik doğruluğu tamamlanmış sayılmaz.

- [x] Codex kamera: ayrı top ROI modelini yoğun gözlem ve yeni gündüz/gece kontrolleriyle sınayıp varsayılan kararını ver. (6567f89; kontrol 7fa50fa)
  Done when: gerçek iki kol/iki tekrar, bütünlük ve ayrıntılı top/oyuncu eşitliği raporlu. Gündüz iki son kare farklı olduğu için varsayılan kapalı; gece çıktı eşit fakat hız artmadı. Sonuç: docs/ROI-GRUPLAMA-SONUCLARI.md. Açık deneysel seçim video/canlı yollarında korunur.

- [x] Codex kamera: genel/spor OSNet, GTA kısa parça bağlantısı, optik akış ve mevcut palet desteğini tüm eski ayrımlarda ölç.
  Done when: yedi ayrımın tamamı, sabit model/kod kaynakları, negatif bulgular, hareket görselleri ve 15 kesit önbellek tanısı raporlu. RGB palet adayı altı doğru ayrımı koruyup beyaz 6 yanlış bölünmesini reddediyor; bağımsız kontrol başarısı değildir. Sonuç: docs/KIMLIK-GORUNUS-TANISI.md; toplu durum: docs/TAKIP-ENTEGRASYON-DURUMU.md.

- [ ] Codex kamera: kontrolde görülen beyaz 6 numara yanlış bölünmesini geliştirme senaryosuna bağla; görünüş/renk/hareket desteğini tüm ayrımlarda karşılaştır.
  Done when: yanlış ayrımın kaynak/karar izi açıklanır, alternatif yalnız geliştirmede seçilir; hız ve kutu/kimlik/takım kapsamı ölçülür, sonraki aday yeni kontrolden geçmeden varsayılan olmaz. Önceki aday dört kontrolde üç doğru/bir yanlış ayrım üretti ve reddedildi. Sonuç: docs/KIMLIK-UZLASISI-KONTROL-SONUCLARI.md.

- [x] Codex kamera: kaybolan iki gündüz kimlik bağlantısını görüntü/karar iziyle ayır ve tekrarlanabilir regresyon senaryolarına bağla. (f31e088)
  Done when: 407 kaynak örnek karesinden iki hata yeniden üretildi; görüntü/karar izi ve dört tanı kolu kaydedildi. 17 yeni test, eski korumalarla birlikte 63 test geçti. Sonuç: docs/KIMLIK-HATA-DENETIMI-SONUCLARI.md. Beyazda parçalı kutu + hareket kapısı, mavide oyuncu/hakem alt-gövde karışımı ayrıldı. Oracle müdahaleleri üretim düzeltmesi değildir; üretim kodu değişmedi, yeni kontrol açılmadı.

- [x] Codex kamera: Deep OC-SORT + OSNet görünüş eşleştirmesini ölç ve video/canlı takip motoru seçimine entegre et. (b2310a9)
  Done when: sabit resmî model/kod, 11 kesitte üç kol, video/sıcak/izole canlı seçim, 22 birebir eski çıktı ve 164.772 kişi gözlemi; 95 ilgili CV testi ve 2.893 uygulama testi geçti. Sonuç: docs/TAKIP-REID-SONUCLARI.md. ReID bazı kişi çiftlerini iyileştirdi, fakat iki eski doğru gündüz bağlantısını kaybetti ve bazı forma hatalarını artırdı; deneysel açık seçimle entegre, varsayılan ByteTrack korundu, yeni kontrol açılmadı.

- [x] Codex kamera: açık kaynak ByteTrack/BoT-SORT/OC-SORT motorlarını aynı tespitlerde karşılaştır; Deep OC-SORT uyumluluğunu incele. (3eb023b)
  Done when: 11 kesit, motor başına 4.125 kare, 44 birebir tekrar; kişi/forma/kapsam ve süre ölçümleri, 65 ilgili CV testi, 2.882 uygulama testi ve PR kontrolleri tamamlandı. Sonuç: docs/TAKIP-MOTORU-KARSILASTIRMA-SONUCLARI.md. Hiçbir alternatif tüm geliştirme kapılarını geçmedi; üretim motoru korundu, yeni kontrol açılmadı. Deep OC-SORT'un kaynak/CUDA uyumu incelendi; ReID çıkarımı henüz ölçülmedi.

- [x] Codex kamera: kişi kimliği/forma zincirini ortak üretim akışında düzelt; mükerrer parçaları, kimlik devrini, güvenli bağlantıyı ve canlı segment kimliklerini birlikte doğrula. (401adb3, 9f571a3, 8a66672)
  Done when: değişmez kutularla üretim tekrarı, kişi bağlantısı denetimi, dondurulmuş kontrol, video/canlı/önizleme ve bütün PR kontrolleri tamamlandı. 2.877 uygulama, 164 ilgili CV ve gerçek PostgreSQL'de 14 test geçti. Sonuç: docs/SABIT-KAMERA-KIMLIK-SONUCLARI.md. Gündüz kontrolünde aynı kişi bağlantısı 92/134→90/134 gerilediği için deneysel profil otomatik açılmadı; gündüz kontrolünün bağımsızlık sınırları raporlu, genel kişi kimliği doğruluğu tamamlanmış sayılmaz.

- [x] Codex kamera: kesme/tekrar/kalibrasyon boşluğunda kimlik ve forma geçmişini ayır, çekimler arası hız hesabını kes; takip süresini aynı tespitlerde ölç. (76797ec)
  Done when: 13 gerçek CV/çekirdek testi, 87 ilgili uygulama testi, 2.635 tam yerel test; üretim yolunda 1.125 sabit kamera karesinin oyuncu/renk geçmişi eşit. Sonuç: docs/TAKIP-SUREKLILIGI-SONUCLARI.md. Daha uzun bekleme gündüz doğruyu 195→194 düşürüp karışık ID'yi 7→8 artırdığı için reddedildi; gerçek süre raporlanıyor. Sabit kamerada oyuncular arası ID değişimi ve genel forma/olay doğruluğu tamamlanmış sayılmaz.

- [x] Codex kamera: saha çevresindeki sahte takipleri ayır, kamera bazında doğrula ve önizleme zaman/boyut/geometri hatalarını düzelt. (a9079c1)
  Done when: dondurulmuş filtre, 248 yeni kör kontrol kutusu, iki yeni gece klibi, gerçek dedektör tekrarında 375 karenin birebir eşleşmesi ve okunabilir önizleme. Sonuç: docs/OYUNCU-SUZGECI-SONUCLARI.md. Gündüz 25 sahte kutu→0, forma kaybı 0, doğru 83→95; gece ek başka-renk ataması nedeniyle yalnız 117093 profili etkin. 89 ilgili test geçti; genel doğruluk/oyuncu kimliği/olay doğruluğu tamamlanmış sayılmaz.

- [x] Codex kamera: aydınlık 117093 maçını ayrı kalibrasyonla işle, kör dış kontrolü ölç ve başarısız ışık varsayılanını geri al. (417b25e)
  Done when: üç kaynak klip/hash, 172 kutu etiketi, 65 saha işareti, aynı kutularda ham/çim karşılaştırması, üretim yolu eşitliği ve takip önizlemesi hazır. Sonuç: docs/GUNDUZ-MACI-SONUCLARI.md; kontrol ham 53/13/8, çim 16/54/4 (doğru/yanlış/atanamayan). Ham varsayılan, normalizasyon açık seçimle korunur. 29 ilgili ve 2.594 tam yerel test geçti, 1 atlandı. Kişi olmayan tespit ve olay doğruluğu çözülmüş sayılmaz.

- [x] Codex kamera: gölge düzeltmesini yeni kontrol klipleriyle yeniden dene ve geçen yerel çim normalizasyonunu takip hattına bağla. (93d2413)
  Done when: iki ayrı dondurulmuş deney, yeni 149 kör kutu etiketi, üretim fonksiyonuyla 54.103 gözlemin aynı sonucu vermesi, video/canlı entegrasyonu ve regresyonlar. Sonuç: docs/YEREL-CIM-ISIGI-SONUCLARI.md; yeni kontrol 54→56 doğru, 7→4 yanlış, 5→6 atanamayan. 80 ilgili ve 2.569 tam yerel test geçti; 1 atlandı. Genel maçlar arası doğruluk hedefi tamamlanmış sayılmaz.

- [x] Codex kamera: gölgeli forma için doğrudan görüntü etiketleriyle medyan/parlak dörtte birlik deneyini dondurulmuş kontrolde ölç. (943d411)
  Done when: tahminden bağımsız 142 kutu, kör görüntü incelemesi, geliştirme/kontrol ayrımı ve kabul regresyonları. Sonuç: docs/GOLGE-FORMA-SONUCLARI.md; 58 ilgili test geçti. Geliştirme 36→41 doğru, kontrol 66→65 doğru; aday üretime alınmadı. Otomatik PR tamamlama yetkisi AGENTS.md'de kayıtlı (f7baf5b).

- [x] Codex kamera: konumsal takım uyuşmazlıklarını görüntü kanıtıyla ayır ve tekrar üretilebilir hata tanısı ekle. (407a565)
  Done when: geliştirme/kontrol tanısı, kaynak kutu görüntüleri ve görsel inceleme notları, anlamlı regresyonlar ve lint/tip kontrolü. Sonuç: docs/TAKIM-HATA-TANISI-SONUCLARI.md; 49 ilgili test geçti. %81,11 ve 119 uyuşmazlık gerçek forma doğruluğu/hata sayısı olarak kullanılamaz; model değişmedi.

- [x] Codex kamera: ayırt edilemeyen forma renklerinden takım üretmeyi ve geçersiz canlı renk çapasını önle. (b52767e)
  Done when: tek renk/canlı geçiş regresyonları, aynı geliştirme-kontrol kayıtlarında ölçüm ve tam test/lint/tip kontrolü. Sonuç: docs/TAKIM-RENK-BELIRSIZLIGI-SONUCLARI.md; 2529 test geçti. Kontrol doğruluğu %81,11 kaldı; genel doğruluk hedefi henüz geçilmedi.

- [x] Karne incelemesi: yetersiz bayrakla başarı hükmünü ve aynı dakikadaki oyuncu sayımını düzelt; özgün veride yeniden ölç. (8c7b938)
  Done when: regresyonlar ve birleşik testler temiz, 100 maçlık özgün girdi SHA-256 ile eşleşir, yeni ölçüm ve sınırlar raporlanır. Sonuç: docs/KARNE-DUZELTME-SONUCLARI.md.

- [x] Top adaylarını, oyuncu çevresi ROI aramasını ve saha çizgisi kalibrasyonunu dondurulmuş kontrolle karşılaştır; farklı piksel boyutunda kalibrasyonu reddet. (4b8d149)
  Done when: aynı tam kare tespitleriyle tekrar takip, çizgi/pas/takım ölçümleri ve başarısız deney raporu; test/lint/tip kontrolleri temiz. Sonuç: docs/TOP-SECIMI-SONUCLARI.md. Alternatifler doğruluk kapısını geçmedi; varsayılanlar değiştirilmedi.

- [x] Video top/pas/top kazanımı kanıt zincirini düzelt; yoğun kare denemesini ve gerçek olay eşleşmesini ölç. (b1eb581)
  Done when: kamera/zaman/top belirsizliği korunur; video/canlı JSON→DB→domain zinciri ve kısmi savunma koruması testli; birebir GT karşılaştırması ve başarısız deneyler raporlu. Sonuç: docs/VIDEO-OLAY-SONUCLARI.md. Pas duyarlılığı ve gerçek görüntüde savunma doğruluğu hedefleri geçilmedi; yoğun olay akışı varsayılan kapalı.

- [x] Sabit kamera: takım renklerine sızan kısa takipleri/farklı renkleri ele ve GT ile ölç. (8ae76c3)
  Done when: aynı gözlemlerle geliştirme/kontrol karşılaştırması, oyuncu kaybı ve pas/savunma başlangıç raporu; test/lint/tip kontrolleri temiz. Kapsam: docs/SABIT-KAMERA-SINYAL-PLANI.md.

- [x] Mobile sidebar drawer  (ba07618)
  Done when: drawer opens/closes on mobile breakpoints, nav items reachable, tsc+build clean, committed.
- [x] Decisions API load-perf cache  (b2c55d6)
  Done when: /decisions endpoints cached with sane TTL, repeat-load latency measurably lower, tests cover cache hit/miss, committed.
- [x] End-to-end smoke run — La Liga match  (bc44854)
  Done when: full decision flow (live → apply → track → reconcile) runs green on a La Liga fixture in demo mode, no console errors, committed.

-----

## Next (pull these once "Now" is clear)

- [x] return_to_play engine  (ceec769)
  Done when: engine implemented in engine layer, wired api→ai→engine→domain, unit tests green, committed.
- [x] minutes_management engine  (8a9f839)
  Done when: as above.
- [x] congestion_risk engine  (a94952d)
  Done when: as above.
- [x] weekly_digest output motor  (3951a49)
  Done when: generates digest from real engine outputs, rendered in UI, tested, committed.
- [x] prematch_brief output motor  (b2083cf)
  Done when: as above.

-----

## Later (lower priority — only if Now + Next clear)

- [x] PDF report export for scout_report_generator — modül yok; rakip analizi PDF'i `perspective=scout` ile geldi (PR 382)
- [ ] Push/email delivery for digests (currently pull-only)
- [ ] i18n scaffold for English UI
- [x] Security headers (CSP / HSTS / X-Frame-Options / X-Content-Type-Options)  (b067175)
- [x] Retry + circuit-breaker on external API calls  (868f289)
- [x] Liveness/readiness split on /health  (pre-existing — /healthz + /readyz)

-----

## Done (archive — keep last ~10 for context)

- [x] LiveDecisionDigestAgent → AI brief paneli  (5b36b56, PR #193)
- [x] Video clip stub + PWA offline shell + pilot pitch  (97d6eba, PR #192)
- [x] Audit fixes — replay commit + docs eksikleri  (dd08676, PR #191)
- [x] 3 yeni engine (hot_hand/set_piece/referee) + La Liga smoke  (d2da3d1, PR #190)
- [x] Decisions UI cilası — hub tiles + tooltipler + Karar Yansıt  (9f6646b, PR #189)
- [x] Closing/foul/star engines + frontend + ingest derinliği  (cad18bc, PR #188)

-----

## Notes / blockers (anything needing human eyes)

- (none currently)
- [x] Dedektör v2'yi üretime al (kullanıcı kararı 2026-11-01): canli_mac sabit kamera + API varsayılanı.
- [x] Top tespiti: olay tabanlı ölçüm + aday izi, ön kayıtlı kontrol 6/6 geçti (feat/top-izi).
- [x] Top: gündüz maçında doğrulama — 132877, ön kayıtlı 5/5 geçti (test/gunduz-132877).
- [x] Top: veritabanına giden karelere de aday izini uygula (telestrasyon işçisi takip aktarımından sonra günceller; fix/panel-gercek-mod).
- [x] Top: pasları düzeltilmiş topla yeniden türetme — iki ön kayıtlı sınav geçmedi (kesinlik −8, savunan takım −4/−22); bağlanmadı (TOP-TESPITI-OLAY-OLCUMU §7).
- [ ] Pas motoru: gecede duyarlılık ~%0–15; top görünürlüğü sınırı — kare başına top GT'li yeni veriyle tasarım.
- [x] Panel gerçek modda doğrulandı: Canlı Telestrasyon kartı videoyu gösteriyor; genel bakıştaki yanlış 'backend bağlı değil' uyarısı düzeltildi.
- [x] Takım ataması, renk oranıyla yeniden atama: ön kayıtlı kontrol 1/4 — GEÇMEDİ, canlıya bağlanmadı; üretim net renkte %93–97 doğru (docs/TAKIM-AYRIMI-GUNES.md).
- [x] Takım: 132831 GSR'ye karşı ölçüldü — takım uyumu %76,7; sınır tespit/konum (9,1 eşleşen oyuncu/kare, 3,4 m).
- [x] Yeni sahada tespit kapsaması: 132831 MOT klibinde v2 %96,1 — tespit sorun değil; düşük GSR eşleşmesi referans geometrisi (2–3 m en kayması).
- [x] GSR–kalibrasyon 2–3 m en kayması çözüldü: resmî saha işaretlerine karşı GSR dönüşümü 5–9 m sapıyor, bizimki 1,5 m → kayma GSR tarafında (gsr-reference-geometry.json).
- [x] GSR referansı saha işaretlerine göre düzeltildi (correct_gsr_positions); gündüz ve üçüncü saha karnesi yeniden hesaplandı. Gece (117092) GSR görüntüsü panorama kırpımı değil — düzeltilemedi.
- [ ] Aday izi 132831'de yanlış topu +5 puan artırdı (ön kayıtlı sınır +2): yeni sahada adayları seçicilik ayarı, yeni ön kayıtla.
- [x] Aday izi sonrası aktör/sahip alanları eski topta kalıyor — bilinçli: `recompute_actors` iki ön kayıtlı kontrolde kaldı (ball_track.py başlığı, TOP-TESPITI-OLAY-OLCUMU §7); pencere çoğunluğu da kaldı (frame-possession-window-vs-gt.json).
- [x] Şekil bekçisi eşikleri referansa karşı ölçüldü: blok 6 m ve hat aralığı 4 m gündüz güvenilir, gecede sınırda; genişlik 6 m ve boy 6 m gürültü içinde (SEKIL-BEKCISI-OLCUMU.md).
- [ ] (diğer oturum) genişlik → %10–90 aralığı + eşik 8 m; boy → p90 derinlik − geri hat; hat aralığı eşiği 5 m; sonra aynı araçla yeniden ölç.
- [x] USB kamera (Insta360 X5) ile canlı hat ilk koşu: segment/dedektör/DB ön kontrolü tamam; sahasız görüntüde kare yazılmaz (otomatik çapa bulunamaz, doğru davranış) — docs/measurements/live-rehearsal-990771-usb-camera.json
- [x] Saha günü ön kontrolü `scripts/saha_hazirlik.py`: ffmpeg/kamera kipleri/disk bütçesi/GPU/DB/kalibrasyon tek komutta GEÇTİ-UYARI-KALDI; çıkış kodu 0/1/2 — docs/CANLI-MOD-KILAVUZU.md §0
- [x] VLSC U19 (CC BY) operatörlü kamera provası, PR #221 kapılarıyla: 0 kare (3 segment, çapa karesi dahil); çapa kendi karesinde %37, iyileştirme en çok %57 < %85 — çizgi çıkarıcı çit korkuluğunu taç çizgisi sanıyor, yakın yarı çizgileri çıkmıyor; Eylül'deki %91 bozuk kalibrasyon koduyla alınmıştı, geçersiz — docs/measurements/live-rehearsal-990774-vlsc-operated.json
- [x] Çizgi çıkarımı adayı (yerel kontrast + doyma bekçisi) gündüz ölçüldü, ÜRETİME ALINMADI: J.League çapa karesi inlier %47 → %63, VLSC %37 → %52, ama uçtan uca doğrulanabilir kare ≈0 ve yakın çekimde yanlış kabul arttı; `pitch_lines.py` dondurulmuş kimlik kontrollerinin ölçtüğü kod (hash korumalı) — docs/measurements/line-extraction-daylight-2026-11-02.json
- [ ] Gündüz kalibrasyon: gece bench tablosu (README) gündüzde geçersiz; gündüz sabit kamera + DOĞRU kalibrasyonlu bir kaynakla bench yeniden kurulmalı (bench_day'in 117093 landmarks gerçek-değeri 1,43 m, kullanılamaz)
- [ ] Çim maskesi ağaç örtüsünü içine alıyor (VLSC): aday çıkarıcıda maske doyup bekçiyi tetikliyor → saha bölgesi için doku/erozyon ayrımı; ölçüt VLSC 60 s çapa inlier (aday: bekçi → 0)
- [ ] ENGEL — yayın (hareketli kamera) yolu profesyonel GÜNDÜZ yayınında çalışmıyor (J.League 6 dk, 5395 kare): otomatik çapa 0/326; elle çapayla doğrulanabilir kare ≈0, buna karşılık yakın çekim / kale kamerasında YANLIŞ KABUL (eski çıkarıcı 356 s yüz yakın çekimi %100 inlier; yeni 38–207 s kale yakın çekimleri %86). Kapı tasarımı: kesme/kamera değişiminde az model noktalı karede inlier anlamsız → kadraj içi görünür nokta + kapsama + kesme tespiti birlikte; PR #221'in gece sentetik "0 yanlış kabul"u gündüze taşınmıyor — docs/measurements/line-extraction-daylight-2026-11-02.json
- [x] Yayın çapası kör kontrolü KALDI, üretime BAĞLANMADI: main 51/172 = %29,7 (şart %30, 52 gerekiyordu); medyan hata 0,93 m, yanlış >5 m 1/25, other 2/68 tuttu. chiba_tokushima ve kashiwa_machida görüldü, yeni deneme yeni maç ister. Takip kaybı (3/675) açık — docs/measurements/broadcast-anchor-control-result.json
- [x] Yayın takibi kör kontrolü KALDI, üretime BAĞLANMADI: main 79/159 = %49,7 (şart %50, 80 gerekiyordu); 30 işaretli üretimde medyan 0,37 m, kare medyanı >5 m yok, other 0/81 tuttu. hiroshima_kyoto ve kashiwa_hiroshima_final görüldü, yeni deneme yeni maç ister — docs/measurements/broadcast-track-control-result.json
- [x] Yayın takibi 4. tur kör kontrolü GEÇTİ, üretime BAĞLANMADI: main 82/101 = %81,2 (şart %50), en düşük maç kashima_machida_2024 22/34 = %64,7; 42 işaretli üretimde medyan 0,40 m, kare medyanı >5 m yok, other 1/139. İki maç, 6şar dakika, yalnız maç sonrası; kashima_machida_2024 ve kobe_shonan_2024 görüldü — docs/measurements/broadcast-track-round4-control-result.json
- [x] Yayın takibi maç sonrası hatta bağlama, parça 1 (hız): kamera önseli ızgarasının izdüşümü kare başına değil bir kez hesaplanır (`camera_anchor.grid_index`). İki kontrol kesitinde ikinci geçiş çıktısı birebir aynı (states, samples, poses); süre kashima_machida_2024 2618 → 1171 sn, kobe_shonan_2024 1656 → 916 sn (ikisi aynı anda koşarken). Sınır: 6 dk'lık kesit iki geçişle hâlâ ~25 dk; tam maç ~6 saat.
- [x] Yayın takibi maç sonrası hatta bağlama, parça 2: iki geçiş + bekçi tek giriş noktası `app/tracking/broadcast_two_pass.track_two_pass`; çapa `BackfillingTracker(anchor=...)` ile verilir, modül yamalanmaz. İki kontrol kesitinde örnek karelerdeki duruşlar ve kare durumları kontrol kaydıyla birebir aynı (23 ve 60 duruş). İki geçiş birlikte 1654 ve 1494 sn (aynı anda koşarken). Sınır: video iki kez okunur; kamera konumu 3 sn'de bir duruştan bulunur (kontroldeki örnekleme).
- [x] Yayın takibi maç sonrası hatta bağlama, parça 3: `scripts/track_video_product.py --broadcast-two-pass` (`scripts/track_video.py` hash'le dondurulmuş, kip oraya yazılmadı; parçalı işçi argümanı aynen geçirir). Duruşlar hat koşmadan önce bulunur ve hatta kalibratör olarak verilir (`app/tracking/broadcast_calibrator.py`); dondurulmuş hat koduna dokunulmadı, kip istenmedikçe davranış aynı. Uçtan uca: kobe_shonan_2024 ilk 90 sn → 1349 karenin 533'ü duruşlu (%39,5; diğer kameralar dahil), bekçi 86 duruş attı, 170 çıktı karesi, kare başına 14,1 oyuncu; hat 85 sn sürdü, iki geçişin süresi bu koşuda ölçülmedi. Ölçülmeyen: oyuncu konumlarının doğruluğu (yalnız duruş doğruluğu kör kontrolde ölçüldü).
- [x] Yayın iki geçiş kipi, tekrar süzme: ilk geçişin tekrar saydığı (kırmızı J.League logo geçişi) karede duruş üretilmez; kapanış geçişi görülmeyen pencerede (izleyicinin 60 sn tavanına dayanan) duruş atılmaz, pencere özette `replay_unclosed_windows_s` ile bildirilir. Ölçüm (iki gündüz kesiti, 6'şar dk): kobe_shonan 3 pencere, atılan duruş 0 (2629 → 2629); kashima_machida 2 kapalı pencere, atılan duruş 3 (1083 → 1080), 1 kapanmamış pencere (80–140. sn). Kapanmamış pencere kuralı olmadan kashima'da 188 duruş atılıyordu; örnek karelerde atılan 4 duruşun dördü de (105, 108, 135, 138. sn) canlı oyundu: kapanış geçişi kırmızı formalı yakın çekimle birleşip (kırmızı dilim 4 sn, sınır 1,2 sn) kaçıyor. Sınır: atılan 3 karenin gerçekten tekrar olduğuna tek tek bakılmadı; bu iki kesitte duruşlu ana kamera tekrarı neredeyse yok, süzgecin yararı bu veriyle gösterilemedi.
- [ ] Yayın tekrar izleyici: kapanış geçişi kırmızı içerikle birleşince kaçıyor (kashima_machida 89–93. sn); o pencere süzülmeden kalıyor ve ilk geçişte (kamera bulma) 60 sn canlı oyun tekrar sayılıyor. `shot_filter.py` dondurulmuş; yeni geçiş kuralı ayrı modülde ve yeni maçlarla ön kayıtlı ölçülmeli. İşaret yalnız J.League yayınına özgü. Done when: kırmızı formalı en az 2 yeni gündüz maçında kaçan geçiş sayısı ölçülür ve kural ya düzeltilir ya da bırakılır.
- [ ] Yayın iki geçiş kipi: kamera konumu kısa videoda oynuyor (90 sn: 51,0; 104,0; 17,8 — 6 dk: 52,1; 107,8; 17,6). Done when: en az video süresi ölçülüp yazılır ya da kip kısa videoyu reddeder.
- [ ] (engel: yerelde tam uzunlukta gündüz yayın maçı yok; yalnız kısa J.League klipleri) Yayın iki geçiş kipi: tam maç koşusu (süre, bellek, kapsama) ve 90 sn'de 23 takipçi sıfırlamasının kimlik sürekliliğine etkisi. Done when: bir tam gündüz maçı uçtan uca koşulur, sayılar yazılır.
- [ ] Yayın takibi 2. tur: uzun köprü geliştirmede kaldı, aynı 3 maçta %66,2 → %60,1, kod geri alındı; sonraki adım kullanıcı kararında — docs/measurements/broadcast-track-round2-development-result.json
- [ ] Yayın takibi kapsama tanısı: kayıp %39,4 çapa eksik (maç farkının ana kaynağı, 0-26 örnek), %50,0 çekim ayırıcı + tekrar; filtresiz 3 maçta %53,8 → %81,3 ama verdy other 4/39; gölge açıklamıyor; taşınan duruş aramayı engelliyor (long_search 215/309, long_block 184/309). hiroshima_kyoto ve kashiwa_hiroshima_final artık geliştirme verisi, bir daha kontrol olamaz. 3. tur taslağı kullanıcı onayında — docs/measurements/broadcast-track-coverage-diagnosis.json
- [ ] Yayın takibi 3. tur: filtre engellemez + sabit kamera bekçisi geliştirmede kaldı, main 326/468 = %69,7 (şart %70), kashima_marinos %44,9 (şart %50), other %2,4; kod geri alındı; kullanıcı yönü önce çapa — docs/measurements/broadcast-track-round3-development-result.json
- [ ] Yayın çapası kamera önseli geliştirmede kaldı: takip hattında main 280 → 307/468 = %65,6 (şart %70), other 3/252; kayıpların 94/161 filtrelerde, 39 arama bekleme, no_anchor 6; kod geri alındı, kontrol açılmadı — docs/measurements/broadcast-anchor-camera-prior-development-result.json
- [x] Çekim ayırıcı kör sınavı KALDI, takip hattına BAĞLANMADI: kontrol (verdy_kashima, niigata_kashiwa) main geçme 95/163 = %58,3 (Wilson %50,6–%65,6; ölçüt ≥%85), other sızıntı 4/77 = %5,2 (Wilson %2,0–%12,6; ölçüt ≤%5). Geliştirme 209/228 ve 1/132 iyimser çıktı. Aynı kontrolle ikinci deneme yok; yeni deneme yeni kontrol maçı ister — docs/measurements/shot-exam-control-result.json
- [ ] Kapı %85 vs çapa tavanı: elle 6 nokta çapa kadraj dışı yakın tacı içeri düşürüyor (J.League tavan ~0,70) → operatör çapasında kadraj içi nokta zorunluluğu ya da inlier'ı yalnız kadraj içi GÖRÜNÜR çizgi noktalarında hesaplama; ölçülmeden kapı değişmez
- [x] Gündüz panel demosu: 990741 (132877, gündüz, sabit kamera) telestrasyonla panelde; gece 990731 yerine bu gösterilir — docs/measurements/panel-daylight-demo-990741.json
- [ ] (diğer oturum) Otomatik hücum yönü gündüz 990741'de karelerin %71'ini kesiyor (çizilen %29; bilinen yönle %100): canlı başlangıçta operatör yön seçimi (`--home-attack` panele) ya da otomatik yönün doğruluğunu ölçüp kapıyı düzeltme
- [ ] (diğer oturum) Panelde AI brief ve kapanış reçetesi kaydırıcıdan 80' okuyor, telestrasyon 19,5': aynı ekranda iki maç anı; canlı modda hepsi takip dakikasından gelmeli; brief hâlâ STUB
- [ ] (diğer oturum) decisions/live dakika kaydırıcısı 50–95: prova maçları 10–45. dakikada, canlı modda dakika takip durumundan (processed_minute) gelmeli; telestrasyon kartı 401'de 'giriş gerekli' demeli.


### Gece 2026-11-13 (03:00–07:00, kullanıcı devretti; kararlar bende) — dal exam/urun-tam-mac

- [x] Parça çökmesi: ffmpeg kare-zamanı sınırı kimlik ad alanını düşürüyordu; başlangıç ms'ye yuvarlanır. (c3ed6ba)
  Done when: gerçek videoda ikinci parça ve sonrası çalışır. (150 sn / 60 sn: 3/3 parça bitti)
- [x] Dondurulmuş `app/tracking/replay.py` 14eb4b4'te değişti, `test_guarded_control` kırmızı. Karar: dosyayı dondurulmuş haline döndür, yeniden ısınmayı ayrı modüle taşı, ürün işçisinde bağla.
  Done when: tüm pytest yeşil, ruff + mypy temiz, davranış testleri yeni modüle taşındı. (1cb311c; 3384 geçti, 0 kaldı)
- [x] İş başlamadan bellek/disk ön kontrolü: yetmiyorsa iş açık sebeple reddedilir.
  Done when: test var; eşik ölçülen işçi isteğine (10 GB commit) dayanır ve belgelidir. (3d036bb; disk kapısı parçalı işlemede zaten vardı)
- [x] PR aç, CI yeşilse birleştir. (tactic11#354)
- [x] Sınav 3. deneme: 117093 ilk 1800 sn, maç 990806, iş 11747bcb4e. KALDI: 7/8 şart, süre oranı 5,307 > 5,0. Sonuç docs/measurements/product-full-match-exam-result-attempt3.json; rapor docs/GECE-RAPORU-2026-11-13.md.
- [ ] El kontrolü (kullanıcı): data/tracking/out/el_kontrol_attempt3/ altındaki 20 kare; el-kontrol.json doldurulacak.
- [x] Hız: panoramada parça başına 5,1–5,5 kat neden (önceki ölçüm 3,3 kat)? Gerileme yok: dilim başına 7,1 ms aynı, bu geometri 30 yerine 55 dilim/kare. docs/measurements/panorama-speed-attribution-2026-11-13.json
- [x] 3 dilim, 4 dilime karşı ön kayıtlı ölçüldü: KALDI (%96,3, şart %97); varsayılan değişmedi. docs/measurements/panorama-tiles-3-vs-4-result.json
- [x] Parça parça sonuç: biten parça iş sürerken DB'ye alınır, panel ilerlemeyi gösterir; gerçek koşuda ilk 5 dk 1623. sn'de göründü (iş 2496 sn). docs/measurements/progressive-ingest-verification-2026-11-13.json
- [x] Parçalı birleştirmede yalnız ilk parçanın pasları kalıyordu; hepsi birleştirilir.
- [x] Paneldeki ilerleme satırı gerçek işle tarayıcıda doğrulandı (iş 7bb3b379bb, maç 990808: "ilk 5 dk hazır · 1/3 parça").
- [x] Saha dışı dilim pencerelerini atlama ön kayıtlı ölçüldü: KALDI. Çıktı birebir aynı (16453/16453) ama 55 pencereden yalnız 8'i atıldı, süre %4 kısaldı (şart %15); kod geri alındı. docs/measurements/pitch-window-skip-result.json
- [x] Ürün sınavı 4. deneme (süre şartı 6 kat, sonuç görüldükten sonra gevşetildi): otomatik şartlar 8/8, oran 5,958; el kontrolü bekliyor. (8223399, docs/measurements/product-full-match-exam-result-attempt4.json)
- [x] 4. denemenin 20 karelik kontrolü (Claude yaptı, insan değil): isabet 0,959, hayalet 0,028; iki şart tuttu. İnceleme aracı yarım saniye erken kare okuyordu, ffmpeg ile düzeltildi. Bulgu: takım rengi sık sık yanlış.
- [x] Takım rengi ölçüldü (117093, 4. deneme çıktısı, 120 kare): renk kuralıyla etiketlenebilen 1510 işaretin %78,3'ü doğru takımda; parça başına %73–85, parçalar arası takım yer değiştirmesi yok; işaretlerin %11'inde takım yok. Araç scripts/soccertrack_v2/team_color_spot_check.py, kayıt docs/measurements/team-color-spot-check-117093-2026-11-13.json. Referans insan etiketi değil.
- [ ] Takım atamasını düzelt. Engel: bağımsız etiketli gündüz verisi yok (HF token). Önceki üç ön kayıtlı deneme (çapa, kapılı çapa, iz içi oylama) kaldı; sebep iz içi kimlik kayması (docs/TAKIM-CAPA-DENEYI-SONUCLARI.md). Bitti sayılır: görülmemiş etiketli veride ön kayıtlı şart geçince.
- [ ] Panoramada süre şartı hâlâ açık (kullanıcı kararı): şartı gevşet, takip hızını düşür (ölçülmedi), ya da saha dışı dilimleri atla (dedektör dilimleme kodu dondurulmuş).
  Done when: sebep ölçümle gösterildi; düzeltme varsa ön kayıtlı yeni denemede süre şartı sınandı.
- [x] Bellek kapısı 1080p'den büyük karede 14 GB; işçi tarafındaki ret sebebiyle gösterilir. (a63fe75)
- [ ] 132877 ve tam maç: kullanıcıdan HF_TOKEN gerekli.
- [x] Eskimiş README'ler (app/ai, app/agents, app/engine, app/api) gerçek durumu anlatsın. (855172c)
- [x] Panorama yüklemesinde 6 dilim GPU belleğini taşırıyordu; dilim sayısı kare başına 50 dilim sınırıyla düşürülür. (db6508e)
- [x] El kontrol sayfası aracı: scripts/urun_mac_el_kontrol.py (5a9c940)
- [x] Kullanımdan kalkan utcnow / 422 sabiti temizlendi. (31eed5e)
- [x] Sabah raporu: docs/GECE-RAPORU-2026-11-13.md
- [x] Maç raporu ucu: `GET /tracking/matches/{id}/report` dilim dilim takım şekli + pres, güvenilir dilim özeti, ortalamadan sapma bulguları, sınırlar yanıtta. 4. deneme verisinde (990809, 5 dk dilim) 6/6 dilim güvenilir; yerleşim desteği %3–9 çıktığı için yerleşim yazılmıyor (eşik %50). Doğruluk ölçümü değildir.
- [x] Maç raporu ekranı: Video Analiz sayfasında rapor kartı (özet, öne çıkanlar, dilim tablosu, sınırlar; dilim 5/10/15 dk). 990809 verisiyle tarayıcıda doğrulandı.
- [x] (PR 380, c5ab236: operatör 1. yarı yönü + devre arası) Maç raporunda saha yönü: hücum yönü bilinmeden blok yüksekliği ve geri hat verilemiyor; yön kaynağı (operatör seçimi ya da ölçülmüş otomatik yön) bağlanınca eklenir.
- [x] Maç raporu bulgu eşikleri gerçek konumda ölçüldü (aşağıdaki madde, match-report-vs-gt.json).
- [x] Fiziksel yük (takım düzeyi): maç raporunda oyuncu-dakika başına metre, yüksek hız ve sprint payı, kapsama ve güvenilirlik; ham hız yerine 1 sn düzeltilmiş konum (ham hızda yükleme yolunda oyuncu-zamanın %8,5'i sprint görünüyordu). Geliştirme (canlı yol, 132877 600-1200): 121,7 vs GT 121,1 m/dk.
- [x] Fiziksel yük görülmemiş doğrulama GEÇTİ (132877 1800-2100, yükleme yolu): tempo 118,2 vs GT 115,0 m/dk (%2,8), yüksek hız %2,90 vs %2,64, sprint %0,95 vs %0,85. docs/measurements/physical-load-vs-gt-132877-result.json
- [x] Ürün konum/takım görülmemiş doğrulama (aynı koşu) 4/5: duyarlılık %82,8, ortanca 1,23 m, takım %89,6, takımsız %11,7 geçti; kesinlik %67,9 KALDI (şart %80). docs/measurements/product-vs-gt-132877-result.json
- [x] Fazla işaret ayrıştırıldı: eşleşmeyenlerin %48'i 0..100 kırpmasıyla çizgiye yapışmış saha dışı kişi (çizgideki işaretlerin %99,8'i eşsiz), %33'ü 3-6 m konum hatası, %8'i saha içinde yalnız (hakem adayı). Kırpılmışlar atılsa kesinlik %80,4 (görülmüş veri). docs/measurements/product-excess-markers-132877.json
- [x] Saha dışı işaretleri atma KALDI (132877 2100-2400, ön kayıtlı): kesinlik %78,7 (şart %80), diğer 4 şart geçti; kural geri alındı. Fiziksel yük ikinci pencerede de 3/3 geçti (tempo %8,7). docs/measurements/off-pitch-drop-132877-2100-result.json
- [x] 3-6 m konum hatası tanısı: gecikme ve bölgesel kalibrasyon değil; kaçan işaretin ayak noktası ~10 px yukarıda, kutu boyu normal (kısa kutu varsayımı reddedildi, kural ön kayda alınmadı). docs/measurements/near-miss-diagnosis-132877.json
- [ ] Uzak kenarda ~10 px yukarı kayan kutuların nedenini kare görüntüsünde ayırt et (kalabalıkta komşuya kayma / izleyici sürüklenmesi / GSR etiket farkı); neden bulunmadan kural yazma.
- [ ] Orta hakem (eşsizlerin %13'ü): yeni ön kayıtla, yeni pencerede.
- [ ] Yükleme yolu hızı 8,2x (urun_mac_sinavi şartı 6x): 5 dk klip 41 dk sürdü.
- [x] Maç sonu raporu PDF'i: `GET /tracking/matches/{id}/report.pdf` (aynı rapor, tek sayfa, Biz/Rakip `our_side`a göre, Vera yazı tipi ile Türkçe) ve maç raporu kartında "PDF indir". Gerçek gündüz çıktısıyla denendi: SoccerTrack 117093 ilk yarı (iş 0b9979c312) geçici SQLite'a yüklendi, iki uç 200, PDF tek sayfa. Sınır: arayüz düğmesi canlı modda tarayıcıda tıklanarak denenmedi (tsc + eslint temiz); rapor yalnız takım düzeyi, oyuncu bazında değil.
- [x] Kulüp pilot belgesi `docs/KULUP-PILOT.md`: söz, kanıtlı sayılar (her biri ölçüm dosyasına bağlı), yapılmayanlar, pilot önerisi.
- [x] Maç raporu PDF başlığında takım adları ve maç tarihi; ad kayıtlı değilse "Takım {id}".
- [ ] Kulübün kendi geniş açılı maç videosuyla uçtan uca koşu + PDF'in analistle okunması (video kullanıcıdan).
- [x] Maç raporu bulgu eşikleri gerçek konuma karşı (betimleyici, görülmüş veri): `scripts/soccertrack_v2/eval_match_report.py`, `docs/measurements/match-report-vs-gt.json`. Dakikalık dilimde bulgu kesinliği 132877 %57, 132831 %41; derinlik bulguları 22'de 6 doğru → rapordan çıkarıldı (sonra %72 / %58). Açık: üründeki 5 dk'lık dilimle tam maçta ölçüm (GT'li tam maç yok).
- [x] İş durumu ucu yarış anında 500 veriyordu (`GET /tracking/jobs/{id}`): iş dosyası `open("w")` ile boşaltılıp yazılırken kilitsiz okunuyordu; CI'da iki kez düştü (PR 372 ilk koşu, main c0d548f). Düzeltme: yan dosyaya yazıp `os.replace`, okuma ve listeleme aynı kilitle. Regresyon testi eski kodda düşüyor.
- [x] İlk kurulumda (boş veritabanı) `physical_tests` ve diğer ayrı modül tabloları oluşmuyordu: `dev_seed` yalnız `app.db.models`'i içe aktarıp `create_all` çağırıyordu; ana sayfanın kadro listesi 500 veriyor, sayfa "backend bağlı değil" diyordu. Düzeltme: `MODEL_MODULES` + `load_models()`; test, tablo tanımlayan her `app/db` modülünün listede olmasını şart koşar. Tarayıcıda doğrulandı (canlı mod, 13 sayfa, arka uçta 500 yok; maç raporu PDF düğmesi 200).
- [x] `/admin` sayfasında hydration uyumsuzluğu: `RequireRole` sunucuda "Giriş gerekli.", istemcide "Yetki kontrol ediliyor..." basıyor (React toparlıyor, konsolda hata). Done when: ilk çizim iki tarafta aynı.
- [x] Video Analiz saha overlay'inde "~162 km/h" etiketi: top hızının 45 m/s tavanına yapışmış değeriydi (990809'da top örneklerinin 174/4679'u; oyuncuda 12 m/s tavanı 4207/163023 örnek, karelerin 3118/7496'sında "En hızlı ~43 km/h"). Tavandaki değer ölçüm değil kırpılmış sıçrama; arayüz artık göstermiyor (`lib/tracking-geometry.ts` fmtKmh/fastestPlayer).
- [x] Fiziksel yükteki sprint/yüksek hız payı tavana yapışmış hız örneklerinden etkilenmiyor: `engine/tracking/physical_load.py` hattın `velocity_mps` alanını kullanmaz, hızı 1 sn düzeltilmiş konumlardan kendisi alır ve 12 m/sn üstü adımları atar (kod okumasıyla; ayrıca ölçülmedi).
- [x] Maç raporuna saha yönü + savunma hattı/blok: operatör yönü (`home_attack`, `halftime_minute`) ya da kaleci/en derin oyuncu çıkarımı; rapor, PDF ve arayüz kartı. Gerçek konuma karşı 5 dk dilimde medyan 0,65/0,5 m, blok uyumu %100/%75 (ölçüt önceden yazılı geçti). docs/measurements/match-report-def-line-vs-gt.json
- [x] Faz ayrımı denendi, ölçüt KALDI (savunurken genişlik 8,2 m vs tüm kareler 5,2 m); rapora eklenmedi, kod 4774cd0'da. docs/measurements/match-report-phase-vs-gt.json
- [x] Geçiş anları kapısı KALDI: karelerden top kaybı kesinliği %17,5 (şart %60); kurulmadı. Aynı ölçüm dosyası.
- [x] Sahiplik alanı pencere çoğunluğu (1,0 sn) ölçüt KALDI: kayıp kesinliği %34,9 (şart %60), duyarlılık %52,4; yöntem elendi. docs/measurements/frame-possession-window-vs-gt.json. Sonraki aday sahiplik kaynağı top-oyuncu temasından değil olay verisinden/gerçek kulüp videosundan gelmeli.
- [x] Rakip raporu: `perspective=scout` PDF'i ("İzlenen / Karşısındaki", raporun sayılarından "Nasıl oynuyor" notları) + arayüzde "Rakip analizi" kutusu. Notlar yeni ölçüm değil; çok maçlı rakip profili yok.
- [x] Oyuncu kutusu yerine ayak altında animasyonlu halka: telestrasyon (canlı dahil) ve ürün önizlemesi; 132877 gündüz görüntüsünde doğrulandı. docs/OTOMATIK-TELESTRASYON.md
- [x] PathCRF (dış model, topu görmeden pas) SkillCorner 2017461 ön kayıtlı sınavı KALDI, eklenmedi: duyarlılık 0,261 → 0,451 (+0,19, şart +0,05 geçti) ama kesinlik 0,566 → 0,360 (şart en çok −0,02). Birleşim 0,306/0,525. Bu maçta başka ayar denenmeyecek — docs/measurements/pathcrf-skillcorner-2017461-result.json
- [x] Halka rengi forma renginden (videodan, `KitPalette`); örnek yetersiz ya da formalar benzerse sabit yeşil/kırmızı. 132877 gündüz kesitinde beyaz/mavi doğru, ek yük ≤1,5 ms/kare. docs/OTOMATIK-TELESTRASYON.md
- [x] Faz etiketine savunan takımın adı ve hat mesafesi ("Deplasman · Alçak blok · hat 20 m"); mesafe yalnız etiketle tutarlıysa. 132877 gündüz kesitinde doğrulandı. docs/OTOMATIK-TELESTRASYON.md
- [x] Faz etiketinin altına savunan takımın blok boyu ve genişliği; taça kırpılmış kenar kişisi düşülür (132877'de 62 m sıçraması giderildi). docs/OTOMATIK-TELESTRASYON.md
- [x] Operatör olay alt yazısı: scripts/olay_isaretle.py (e 7 o → "Beşiktaş · 7 Rafa Silva · orta"), canlı ve maç sonrası telestrasyona bağlı; otomatik tespit güvenilir olmadığı için. docs/OTOMATIK-TELESTRASYON.md
- [x] Panelde olay işaretleme kartı (takım → oyuncu → olay; akış saatinden), API uçları + geri al. docs/OTOMATIK-TELESTRASYON.md
- [x] `--keep-up` olay işaretlenen segmenti öne alır (≤120 sn eski); provada 4/5 olay videoda. docs/CANLI-HIZ-VE-PROVA.md §5
- [ ] Canlı segment süresi neden 154–205 sn (önceki ölçüm 89–102)? Done when: aynı kesit boş makinede tekrarlandı, fark maç/yük/GPU olarak ayrıldı.
