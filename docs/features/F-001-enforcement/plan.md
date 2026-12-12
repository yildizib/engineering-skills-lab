# F-001 — Resource Guard: üç istemcide kaynak ve kalite denetimi

2026-12-12 · Faz 2. [Görevler](tasks.md) · [Profil v2](../../quality-profile.md) · [ADR-0001](../../architecture/adr/0001-merkezi-karar.md) · [Mevcut kaynak kuralları](../../../agents/skills/agent-sdlc/references/kaynak-yonetimi.md)

## F-002 ile sınır

[F-002](../F-002-agent-governance/plan.md) model, rol, ürün kabulü ve Git yetkisi kurallarını tanımlar. F-001 aynı sözleşmeyi teknik olarak uygular. PO plan, görev ve kabul kayıtlarını yönetir; teknik deneyleri, kurulumu, CI ve Git yazmalarını ilgili uzmana atar. PO'nun ürün kabulü uzman raporlarının yerini almaz.

İstemcinin doğrulayabildiği çağıran rol, üst iş, araç, işlem, hedef ve yetki kapsamını birlikte denetle. PO'nun plan güncellemesi geçebilir; kaynak kodu, test, terminal veya MCP üzerinden teknik yürütmesi ve Git yazımı reddedilir. Developer için de izin kapsamı, aday ve kalite geçişi zorunludur. Araç ismi veya kullanıcı metnindeki rol etiketi yetmez. Kimlik doğrulanamıyorsa korumayı `DEGRADED` göster, kritik eylemi mümkün olan yolda beklet.

Bir PO'nun görev ağacında üç aktif alt ajan sınırı için başlatmadan önce atomik yer ayır. Başlatma başarısızsa geri bırak; iptal belirsizse gerçek durumu uzlaştır. İstemcinin görmediği ajanları doğrulanmış sayma. Kullanıcı genelindeki tek ağır işlem sınırı bu sayıdan bağımsızdır.

## Amaç ve sınır

Aynı makinede OpenCode, Codex ve Claude Code kullanan geliştiricinin projeleri arasında gereksiz SDK, cache, build ve çalışma alanı çoğalmasını azalt. Tekrarlayan izin soruları yerine önce kullanılabilir kaynakları bul. Projeye ait olmayan veriyi koru.

- **Kullanıcı geneli:** Yetkilendirilmiş yerel istemciler aynı bütçeyi paylaşır. Etkinleştirme açık seçimdir. İstemci dışı terminal, başka kullanıcı, uzak makine ve uzaktaki CI için garanti yoktur.
- **Lab projesi:** Yerel güvenilir kayda bağlanan klon ve doğrulanmış worktree'ler için kalite sırası, aday, sahiplik ve teslim kuralları eklenir. Salt bir repo dosyasıyla global yetki değişmez. Bilinen Lab projesinin kimliği çözülemezse kalite gerektiren eylemi beklet.
- **Güven sınırı:** Hook aracın gördüğü çağrıyı değerlendirir. Bir Makefile'ın tüm yan etkilerini, etkileşimli sürecin sonraki girdilerini veya genel amaçlı bir ajanın gerçekte hangi rolü oynadığını çıkaramaz. Aynı kullanıcıyla çalışan keyfi koda karşı tam izolasyon hedeflenmiyor.

## Kararın nasıl verileceği

1. Sürümü, geçerli modu, istemci/araç yolunu, çağrı ve alt ajan kimliğini, gerçek çalışma dizinini, hedefleri ve kaynağı doğrula. Proje, üst iş, aday, rol ve kanıtı gerektiği kadar çöz. Yalnız komutun ilk sözcüğüne güvenme. Örneğin sade `git status` hızlı yoldan geçebilir; `git status && make release` aynı sınıfa girmez. RTK, dizin değiştirme, yönlendirme, değişkenler, script, MCP ve iç içe araç çağrılarını sınamaya dahil et.
2. Yerel istemci yasaklarını ve veri korumasını koru. Rol/geçiş yetkisini denetle. Erken Tester başlatmak veya onaysız CI tetiklemek, hazır artifact olsa bile yasak. Desteklenen ağır doğrudan çağrıyı reddet ve Guard yolunu bildir. Guard adının komut metninde geçmesi muafiyet sağlamaz; doğrulanmış giriş noktası ve tek işlem sözleşmesi gerekir.
3. İşlemi yan etkilere ayır. Yalnız çıktı üretme isteğinde doğrulanmış sonuç varsa `REUSE`; gerekli test, yayın veya CI adımını atlama. Aynı üretim sürüyorsa `DEFER`. Kimliği belirsiz veya bozuk çıktı reuse edilmez. Salt mevcut çıktıyı okumak için yeni build maliyeti ayırma.
4. Kalan iş için kesin yasakları, kapasiteyi ve belirsizlikleri değerlendir. Giderilemeyen yetki/rezerv ihlalinde `DENY`; geçici kapasite veya işlem çakışmasında `DEFER`. Kullanıcının değiştiremeyeceği bir engel için onay isteme. Yalnız çözülebilir maliyet/yetki durumunda `REQUIRE_APPROVAL`. Beklerken kilit tutma.
5. `UNKNOWN` ara sonuçtur. Bilinen salt okumayı normal izin akışına bırak. Yüksek riskli belirsiz çağrıyı PROTECT'te beklet, tanılama veya kapsamlı olmayan tekil onay öner; sahiplik, zorunlu kanıt veya disk bütçesi bilinmiyorsa onayla atlama. STRICT'te zorunlu sınıflandırma tamamlanmadan çalıştırma. İstemci açıkça reddedemiyorsa `DEGRADED` bildir.
6. `ALLOW` yalnız Lab itirazı olmadığı anlamına gelir; istemcide açık izin vererek olağan onayı atlama. `REUSE` ve `DEFER` desteklenmeyen istemcide asıl çağrıyı durdurup gerekçeyi ilet; sahte başarı üretme. Aktif bekleme döngüsü kurma.
7. Yürütücü rezervasyon altında kimlik, aday, girdi, çıktı, maliyet ve onayı yeniden okur. Değişiklikte yeniden karar verir. İşlemden sonra gerçek çıkış, çıktı ve kaynakları doğrular. Post-hook tek başına başarı kaynağı değildir. Aynı olayın tekrar gelmesi sayaçları artırmaz.

Karar kaydı: sözleşme sürümü, tekil istek ve ilişkili işlem kimliği, karar, neden kodu, kapsam, gerekli sonraki adım, kanıt referansı, tahmin güveni ve uygulanan sonuç. Parola, ortam dökümü, ham komut, prompt veya kişisel dosya yolu loglanmaz. Bildirimlerin yinelenmesini önle; doğal istemci onayları saklıdır.

## Mantıksal inceleme ve kabul senaryoları

Her satır uygulama sırasında doğrulanacak bir beklentidir. Örnekler çalışma zamanı sonucu değildir.

| Kriter | Çelişki veya sınır | Beklenen davranış ve karşı örnek | Kanıt sorumlusu / ortam / aşama |
|---|---|---|---|
| K1 — Kapsam ve izin | Proje global kuralı gevşetebilir; başka hook izin verebilir | Global ret + proje izni → ret. Kullanıcı izni gereken normal işlem → olağan izin akışı. Bilinmeyen sözleşme sürümü, sahte Guard adı ve birleşik komut hızlı yoldan geçmez | Developer, geçici yapılandırma/kontrat; Tester, her istemci/ön CI |
| K2 — Eşzamanlılık | İki ön kontrol aynı boş alanı görebilir | İki proje aynı anda ister: yalnız biri başlar; diğeri bekler, sonrasında aynı çıktıysa reuse. SDK, büyük indirme ve ağır Docker/build ortak **1** slot. Hafif test **3**, emulator başlatma **1**. Ağır test iki kez sayılmaz; okuma beklemez | Developer, çok süreçli yerel deney; Tester, iki istemci/ön CI |
| K3 — Disk | Sabit bant yüzdesel rezervi geçersiz kılamaz | Her bağımsız hedefte `boş − diğer etkin rezervler − tepe ek ≥ max(10 GiB, kapasite × %5)`. Eşitlik geçer, bir bayt altı geçmez. 512 GiB diskte 35−24=11 GiB, 25,6 GiB tabanını sağlamaz. Aynı diski iki kez sayma; Docker VM kotasını ayrıca doğrula | Developer, sahte disk/kota ve süreç; Tester, ön CI |
| K4 — İndirme ve onay | Dosya veya alt görev başına sayaç maliyeti gizler | Üst işte 600 MB + 400 MB eşik içinde, +1 bayt onay gerektirir. Yeni SDK/platform, emulator imajı, global yükseltme/paket, bilinmeyen ağır kurulum ve pahalı izolasyon ayrıca onaylıdır. Aynı sürüm zaten uygunsa indirme yok | Developer, sahte paket yöneticisi; Tester, oturum devir ve eşzamanlı talep/ön CI |
| K5 — Ortam ve retry | Tek cache her projeye uymaz; izin hatası indirme gerekçesi değildir | Uyumlu doğal cache/SDK paylaşılır. Sürüm veya ABI uyumsuzsa doğrulanmış ayrı ortam; worktree başına kopya yok. Aynı girdide deterministik hatayı tekrarlama. Geçici ağ hatasında araç içi dahil en fazla iki ek deneme; sayaç bilinmiyorsa otomatik ek deneme yok | Developer, sahte araçlar; Tester, aynı işte iki ajan/ön CI |
| K6 — Artifact | Aynı commit farklı çıktı üretebilir | Kaynak ve yerel girdiler, kilit dosyaları, toolchain, platform, flavor, bayraklar, etkili ortam, build scriptleri ve image digest ile parmak izi; gerçek checksum/image ID doğrulaması. Değişen girdi veya bozuk çıktı → yeniden değerlendir. Test sonucu ayrı kanıt | Developer, dosya ve Docker taklidi; Tester, kontrollü gerçek araç/ön CI |
| K7 — Arıza ve kurtarma | Kapanış kancası çalışmayabilir, çocuk süreç yaşayabilir | İptal, zaman aşımı, ana süreç ölümü, PID yeniden kullanımı, disk dolması ve bozuk kayıt sınanır. Aktif veya belirsiz tüketici varken silme/ikinci ağır işi açma. Sonraki başlangıçta sadece açık Lab kayıtlarını gerçek süreçlerle uzlaştır | Developer, geçici süreçler; Tester, kesilen istemci/ön CI |
| K8 — Akıllı bakım | Yaş, label ve ignore sahiplik değildir | Önce silme önizlemesi. Yalnız Lab'in kanıtlı, tüketicisiz, saklama yükümlülüğü bitmiş geçici kaynaklarını temizle. Takip edilen `test/coverage`, symlink ile değişen hedef, kullanıcı dosyası, açık/birleşmemiş PR, aktif worktree, volume ve paylaşılan cache korunur | Developer, geçici Git/Docker senaryoları; Tester, temizleme ve ikinci çalıştırma/ön CI |
| K9 — İstemci kapsamı | Belgelenmiş API yüklü veya güvenilir olmayabilir | Her sürüm ve araç yolu için izin/ret, yok/çöken/zaman aşan hook, kullanıcı iptali, alt ajan, MCP ve mevcut izin etkileşimi. Ret deneyinde zararsız işaret dosyası oluşmamalı; izin deneyinde tam bir kez oluşmalı | Developer, izole istemci deneyi; Tester, sabit aday + gerçek istemci/ön CI |
| K10 — Kurulum | Genel ve proje hook'u iki kez çalışabilir | Mevcut ayar ve hook sırasını koru. İkinci kurulum fark üretmez. Yarım yazma, sürüm geçişi, eşzamanlı kullanıcı değişikliği, rollback ve uninstall sonrası kullanıcı girdileri korunur. Aktif runtime silinmez | Developer, geçici HOME; Tester, önce/sonra farkları ve yeniden başlatma/ön CI |
| K11 — Kalite | Erken CI, sahte PASS veya eski aday geçiş açabilir | Aşağıdaki geçiş tablosundaki her ret ve geçerli yol sınanır. Rol, bağımsızlık veya aday doğrulanamazsa PASS yok. Doğrudan ve MCP üzerinden bilinen çağrıları ayrı dene | Developer, sahte proje ve CI kayıtları; Tester, kontrollü istemci/ön CI; QA, aynı aday/final |
| K12 — Gözlem ve rapor | OBSERVE kendi başına temizlik veya çift sayım yapabilir | Yeni katman yalnız karar kaydı tutar; komut değiştirme, engelleme, rezervasyon ve silme yok. Mevcut v1 ve rol sözleşmeleri sürer. Tahmin/ölçüm/bilinmeyen ayrılır. Günlükler 14 gün ve boyut sınırıyla döner; aktif sahiplik ve kabul kanıtı log değildir | Developer, saat/disk taklidi ve pilot kurulumu; Tester, performans, gizlilik ve pilot kanıtı |
| K13 — Rol ve kapasite | Yanlış rol, dördüncü ajan veya alternatif araç yolu yetkiyi atlayabilir | PO ürün kaydı yazabilir, teknik işlem yapamaz. İzinli Developer PR açabilir ancak izinsiz merge edemez. İki eşzamanlı talep son boş yer için yarışırsa yalnız biri başlar. Kimliği belirsiz çağrı yetki kazanmaz | Developer, adaptör ve yarış deneyleri; Tester, izole istemci/ön CI; QA, kapsam boşlukları |

### Bütçe, bakım ve kimlik ayrıntıları

- `<10 GiB` ağır işi durdur; `10–<25` indirmeli işi beklet, doğrulanmış çevrimdışı işi rezervle değerlendir; `25–<50` dikkat, `≥50` normal. Bant her zaman rezervle birlikte uygulanır. Arşiv, açılım, ara dosya ve çıktının aynı anda kapladığı tepeyi hesaba kat. Ölçülen kullanımı rezervden iki kez düşme. Uzun işlemde gerçek alanı izle, yeni tahsisi durdur; yalnız güvenle iptal edilebilen kendi işine kontrollü durdurma uygula. Bu bir dosya sistemi kotası değildir.
- İndirme sınırı **1 GB = 1.000.000.000 bayt**; disk birimi GiB. Kapsam: proje + üst iş, oturum ve worktree değişince sıfırlanmaz. Lab dışı oturumlarda güvenilir üst iş yoksa istek grubunu kaydet, çapraz oturum toplamını doğrulanmış gösterme. Bilinen aktarım + ayrılmış kalan tutarı atomik değerlendir. İptalde aktarılmış miktarı koru. Bilinmeyeni sıfır sayma. Sınırsız belirsiz kuruluma açık çek verme; önce hedef ve tepe sınırı belirle.
- Onayı kullanıcı etkileşiminden al; proje, iş, işlem, hedef/sürüm, üst maliyet, süre ve tekil kullanım veya kalan bütçeye bağla. Ajanın kendi yazdığı onay kaydı geçerli değildir. Onay beklerken değişen hedefte yeniden sor. Retten sonra aynı talebi başka istemciden tekrarlama. Doğrulanmış kanal yoksa işi beklet.
- v1 aynı kökteki `flock` üzerinden koordinasyon sağlar. Farklı `ENGINEERING_SKILLS_LAB_HOME` kökleri veya eski çalışan sürümler bölünmüş kilit oluşturabilir. Aynı koordinasyon alanını doğrulamadan kullanıcı genelinde koruma bildirme. Geçişte mevcut kilidi koru veya aktif işler bitene kadar bekle. Kısa kayıt kilidini tutarak uzun işlem kilidi bekleme. İç içe Guard çağrısında yeniden kilitlenme yerine açık ret ver.
- Akıllı bakım, görev kapanışında ve sonraki oturumda sınırlı sayıda açık kayda bakar. Silmeden hemen önce hedef kimliği, gerçek yol, kullanım ve kanıt saklama durumunu yeniden doğrula. Docker etiketi yardımcıdır; global prune, genel `git clean` veya zorla kaldırma yok. Geçici container, ara çıktı ve Lab runtime'ı yalnız güvenli koşullarda kaldır. Worktree ve yerel dal için yetkili teslim, birleşme, temiz içerik (izlenmeyen ve ignore edilen kullanıcı verileri dahil), tüketicisizlik ve dışarıda saklanmış kanıt gerekir. Uzak dal ayrı yetkidir. Belirsizlikte koru ve sorumlu kaydet.

### Kalite geçişlerinin doğruluk tablosu

| Koşul | İzin verilen sonraki adım |
|---|---|
| Developer çalışıyor | Hedefli kontrol; kaynak maliyeti ağırsa yine Guard. Bağımsız Tester ve tam build açılmaz |
| Birleşik sabit aday | Reviewer ve risk varsa Mimar. Bağımsız rol, görev, commit, değişmemiş girdiler, kanıt ve sonuç birlikte doğrulanır |
| Review PASS | Tam build veya doğrulanmış artifact. Build yoksa gerekçe; yalnız CI'da mümkünse ilgili işe bağla |
| Yerel build koşulu tamam | Bağımsız Tester ön CI. Yerel kriter FAIL/UNKNOWN ise dur. Tümü CI'daysa Tester aday ve iş planını doğrular |
| Tester ön onayı | Yalnız bu aday ve güncel onaydan sonra zorunlu CI. Push otomatik tetikliyorsa bilinen yolu önceden kontrol et. Harici erken koşu kabul edilmez; yeniden çalıştırılamazsa engel |
| Gerekli CI kanıtı veya doğrulanmış uygulanmaz | Tester her kriteri sonuçlandırır. Genel yeşil sonuç tek başına yeterli değildir |
| Tester final PASS ve tüm zorunlu kanıtlar | Tek feature QA → PASS → PO kabulü → yetkili teslim → kaynak kapanışı |
| Kod veya etkili girdi değişti | Yeni adayı Review'a döndür. Yalnız eksik kanıt bağlantısı tamamlanırsa aynı aday ve zamanı doğrula; ön CI testi yeniden koşulduysa ön onayı ve bağlı CI'ı yenile |

`tasks.md` iş durumudur; tek başına onay değildir. `PASS` metni, ajan adı veya yerel JSON yeterli olmaz. Bağımsız teslimin kökeni ve kanıt referansı doğrulanamıyorsa teknik geçişi doğrulanmamış göster. Adayı değiştirmemek için çalışma zamanı kayıtlarını repo dışında tut; takip edilen teslim belgelerini aday kimliğini değiştirerek sonsuz onay döngüsüne sokma. Teslim içeriği değişirse yeniden incele.

### İstemci deneyleri ve devreye alma

| İncelenen sürüm | İlk denenecek yol | Özellikle doğrulanacak sınır |
|---|---|---|
| [OpenCode 2.5.1](https://opencode.ai/docs/build/plugins/server) | V2 `permission.evaluate` kararı, `execute.before/after` araç olayları | Özel alt ajan izinleri, otomatik onay, Code Mode, plugin yükleme hatası ve oturum olayları |
| [Codex 0.175.0](https://developers.openai.com/codex/hooks/) | `PreToolUse`, `PostToolUse`, `onFailure: block`, `Agent` | Güven, `write_stdin` ve hosted araç boşlukları, ana oturumla sınırlı `Interrupt`/`SessionEnd` |
| [Claude Code 2.1.236](https://code.claude.com/docs/en/hooks) | `PreToolUse`, `PostToolUseFailure`, `Agent`, alt ajan olayları | Command hook arızasında blok için ≥2.1.295, `Interrupt` için ≥2.1.335. Güncelleme ayrı yetki; mevcut sürümde bu özellikler doğrulanmış sayılmaz |

1. T0'da en küçük engelleme deneyini izole profilde tasarla. İzinli gerçek deney olmadan belge desteğini `VERIFIED` gösterme. `doctor` istemci/sürüm/araç için destek, yükleme, etkinlik, son deney ve açığı ayrı bildirsin. Sürüm veya ayar değişirse ilgili kanıtı geçersiz kıl.
2. Yürütme ve kurtarma çekirdeği → OpenCode → Codex ve Claude → geri alma → kalite kapıları → birleşik aday. Dağıtım öncesi izole ortamda bütün modları sınamak zorunlu. Kurulu kullanıcı ayarlarına varsayılan installer ile dokunma. Hatalı veya güvenle birleştirilemeyen konfigürasyonda yazmadan dur.
3. Ayrı izinle Mirror Line ve Go Car'da OBSERVE. Önce/sonra gecikme, yanlış ret/kaçırılan risk, hook çakışması, tekrar indirme, build/reuse, tepe disk, saklanan/temizlenen kaynak ve bilinmeyenleri kaydet. Gerçek veri silme veya SDK indirme ile test yapma. Log boyut tavanı ve performans ölçüm yöntemi T0'da kararlaştırılır.
4. PROTECT yalnız gerçek ret/izin ve geri alma deneyi geçmiş yollar için normal kullanım hedefi. Açık kritik kaçış, veri kaybı riski veya yanlış ret çözülmeden ilgili yolu yükseltme. STRICT isteğe bağlı; zorunlu yol doğrulanamıyorsa etkinleştirme. Geri dönüş: ilgili adaptörü OBSERVE'a al veya yalnız Lab entegrasyonunu kaldır, önceki izinleri doğrula, aktif işleri ve sahiplik kayıtlarını koru.

## Planlama sonucu

İlk sürümde ek servis, otomatik shell yeniden yazımı veya global cache temizliği yok. Dinamik CPU/RAM tabanlı limitler ölçüm sonrasına bırakıldı. Desteklenmeyen teknoloji için otomatik fingerprint üretmek yerine reuse atlanır. Mimar görüşü, gerçek istemci deneyleri, onay kanalının güvenilirliği, v1 geçişi ve kapsam ölçümü açık doğrulama noktalarıdır. Dış pilot izni yoksa bekle; pilotu başarı sayma.
