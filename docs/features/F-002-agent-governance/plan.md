# F-002 — Ajan yönetimi ve Git delegasyonu

[Faz 1](../../plan.md) · [Görevler](tasks.md) · [Kalite profili v2](../../quality-profile.md) · [Model rehberi](../../../agents/skills/agent-sdlc/references/model-secimi.md) · [Git hijyeni](../../../agents/skills/agent-sdlc/references/git-hijyeni.md)

**Amaç:** Kullanıcı bir kez proje kapsamını seçsin. PO, ürün ihtiyacını doğrulanabilir görevlere çevirsin; teknik uygulamayı ve teslim işlemlerini uzmanlara devretsin. Başarı ölçütü, kabul edilen işin toplam maliyeti ve kanıtlanan kullanıcı davranışıdır.

## Kullanıcıyla ilk planlama: zorunlu netleştirme

Her yeni işte ilk planlama modeli, plan ve görevleri kesinleştirmeden önce sonucu değiştirecek **tüm açık soruları kullanıcıyla netleştirir**. Proje profili onaylı olsa bile yeni işin ürün kararları ayrıca değerlendirilir.

1. Kullanıcı talebini, geçerli proje kararlarını ve mevcut belgeleri karşılaştır. Cevabı bilinen soruyu tekrarlama. Çelişki varsa hangi kararların çatıştığını göster.
2. İşe göre amaç ve hedef kullanıcı, kapsam ve kapsam dışı davranışlar, normal akış, hata ve sınır durumları, veri ve izinler, uyumluluk, bağımlılıklar, maliyet ve süre, kabul kanıtı, teslim ve geri alma koşullarındaki boşlukları belirle. Teknik olarak araştırılabilecek ayrıntıları kullanıcıya yükleme.
3. Önce diğer kararları etkileyen soruları sor. İlişkili soruları kısa gruplarda sun; seçenek, öneri ve kullanıcıya etkisini açıkla. Yanıt yeni belirsizlik doğurursa takip sorusu sor. Sessizliği onay sayma. Kullanıcı karar vermeyi devrederse kapsamını ve seçilen varsayımı kaydet.
4. Her açık konuyu planda ilgili kabul kriteri ve görevle ilişkilendir: soru → yanıt veya açık yetki devri → karar → etkisi. Gerekli yanıt yoksa etkilenen görev **Engelli** kalır. Bağımsız analiz sürebilir. Mimar görüşünden yeni bir ürün kararı çıkarsa netleştirmeye geri dön.
5. İlk planlama modeli, kapsamı, görevleri, kabul ölçütlerini ve yetki sınırlarını kullanıcıya özetler. Kullanıcının mevcut talimatıyla çözülen konularda yeniden onay istemez. Gerekli açık soru veya çelişki varken planı tamamlanmış saymaz, yürütme PO'suna devretmez ve etkilenen geliştirmeyi başlatmaz.

## İlk açılış ve devam

**Bu iki iş için netleştirme kaydı (2026-12-12):** Kullanıcı F-002 ve F-001 için teslim hedefi olarak merge ve kapanışı seçti (K5–K6, T14–T15); her feature kendi fazında bir GitHub issue ile izlenecek (K5, T2). Eşleşme varsa yeniden kullan. Teslim, birleşme ve ilgili issue kapanışı doğrulanmadan tamamlanmaz. Yalnız birleşmiş, kullanılmayan ve kullanıcı verisi içermeyen görev dalı/worktree kaldırılır. Korunması gereken kaynak için gerekçe ve sorumlu kaydet. Başka işlere otomatik yetki verme.

**Mimar görüşü sonrası karar:** İlk hazırlık yalnız yetkili Developer'a ait; Mimar görüşü yürütme devri değildir. Model tablosu PO'nun ilk planlama ve yürütme adımlarını ayırır; istenen ve gözlenen model/effort ile kullanım ayrı kaydedilir. İstemci toplamı proje maliyeti değildir. Teknik ek servis gerekmez. Aday commit, kanıt kaydı revizyonu ve birleşme SHA'sı ayrı tutulur. Plan girdilerinin sürümü T2'de sabitlenir.

1. PO kararlı repo kimliğini, istemciyi, mevcut proje kurallarını ve `docs/quality-profile.md` kaydını okur. Aynı klonun worktree'leri aynı profili kullanır. Yalnız proje adı veya başka projedeki pilot onayı yeterli değildir.
2. Projeye ait `Projects/<repo-kimliği>/model-secimi.md` kaydını yükler. Onaylı ve geçerli profili tekrar sormadan kullanır. Kayıtlar çelişirse daha geniş yetkiyi varsaymaz. Hafıza erişilemiyorsa doğrulanmış repo kaydını kullanır, eşitlemeyi bekleyen iş olarak yazar.
3. Projenin ilk planlamasında geçerli onay yoksa planlama modeli, ilk planlama ve yürütme PO'sunu ayrı göstererek altı rolün model/effort ve alternatif tablosunu gerçek istemci kataloğuyla doldurur. **İlk uzman atamasından önce** “Bu dağılımı proje için onaylıyor musun, hangi satırları değiştirmek istersin?” diye sorar. Kullanıcı tek tek satırları veya tüm tabloyu değiştirebilir. Değişikliklerin desteklendiğini kontrol eder; açık nihai seçimi onay sayar, yalnız belirsiz kısmı netleştirir. Taslağı veya sessizliği onay olarak kaydetmez. Git izinlerini ayrı sorar.
4. Onaydan sonra repo, istemci, tarih, rol, model kimliği, desteklenen reasoning seviyesi, alternatif, geçiş koşulu, kullanıcı kararı ve sürümü profil ile proje hafızasına kaydedilir. Git izinleri ayrı `git-yetkileri.md` hafıza kaydı ve profil bölümünde tutulur; erişim anahtarı saklanmaz. İptal ve daraltma bekleyen görevlerde de uygulanır.
5. **Aynı projede geçerli kararı tekrar onaya sunma.** Yeni oturum, feature, görev, dal, worktree, ajan veya planlama turu onayı sıfırlamaz. Kullanıcı değişiklik isterse yalnız değişen satırları güncelle, diğerlerini koru. Yeni istemci veya erişilemeyen modelde önce onaylı seçenekleri kullan. Onay kapsamı dışında kalan zorunlu değişiklik varsa yalnız o yeni kararı sor. PO oturumu seçilen profili desteklemiyorsa yeni oturum ihtiyacını bildir. Bilinmeyen reasoning seviyesini doğrulanmış gösterme.

### Model teklifi nasıl hazırlanır?

| Rol | Kaliteyi belirleyen görev | Daha güçlü profil gerektirebilen örnek |
|---|---|---|
| PO | Gereksinim, kabul ve bağımlılık yönetimi | Çelişen ürün hedefleri, çoklu teslim |
| Mimar | Teknik sınırlar ve geri dönüş | Eşzamanlılık, migration, veri kaybı |
| Developer | Sınırlı ve doğrulanabilir değişiklik | Paylaşılan sözleşme veya birden fazla sistem |
| Reviewer | Regresyon ve hata bulma | Yetki, veri bütünlüğü veya süreç yarışları |
| Tester | Bağımsız davranış ve hata senaryoları | Çok istemcili iptal ve kurtarma |
| QA | Adaya bağlı kanıt yeterliliği | Çelişen sonuçlar ve teslim riski |

Her satırda gerçek varsayılan ve alternatif model/effort, yeterlilik gerekçesi, bilinen maliyet veya `UNKNOWN` ve geçiş koşulu gösterilir. Önce gerekli araç, bağlam ve doğruluk koşullarını karşılamayan adayları ele. Kalanları ilk teslim, düzeltme, tekrar inceleme/test ve koordinasyon toplamıyla karşılaştır. Ölçüm yoksa model isminden fiyat veya kalite çıkarma; en düşük yeterli profili öner, belirsizliği göster. Yeniden çalışma artarsa öneriyi güncelle; onaysız sağlayıcıya geçme. Zorunlu bağımsız rolleri tasarruf için birleştirme.

## PO'nun görev ve ürün kontrolü

- Atama: kullanıcı ihtiyacı → K numarası → gözlenebilir sonuç ve karşı örnek → tek sahip → bağımlılık → gerekli kanıt. Görevin kapsamını, hedef dosya/alanları, aday kimliğini, bütçeyi ve gereken referansları ver. Tam sohbeti ve büyük logları aktarma.
- PO ürün planı, görevler, Beads, profil, hafıza, devir ve kabul alanlarını yönetir. Uzman raporlarını değiştirmez. Teknik veya mimari belge değişikliğini sahibine verir. Durum ve raporları salt okur. Kod, test, lint, build, kurulum, teknik inceleme, QA, CI ve Git yazma işlemi yapmaz. Tek satırlık değişiklik veya uzman eksikliği istisna değildir.
- PO her teslimde doğru ihtiyacın karşılanmasını, kanıtın ilgili davranışı kapsamasını ve kapsam dışı değişiklikleri değerlendirir. Örneğin çevrimdışı faturalar için önbellek yazıldığını gösteren rapor yeterli değildir; ağ yokken uygulamanın açılması ve önceden alınmış faturanın görüntülenmesi için Tester kanıtı gerekir. Eksikse aynı görevi gerekçeyle yeniden açar. Teknik PASS, ürün kabulünü zorunlu kılmaz; PO eksik teknik PASS'i de geçersiz kılamaz.
- PO yalnız hazır ve birbirinden bağımsız işler için alt ajan başlatır. PO dışında aynı anda en çok **üç aktif alt ajan**; alt ajanların yeni ajan açması varsayılan olarak kapalı. İzinli iç içe çalışanlar da aynı havuzdadır. Askıda ama çalışmayı sürdürebilen ajan kapasiteyi tutar. Tamamlanma veya doğrulanmış durdurmadan sonra yeni görev açılır. Çakışan yazma işleri sıralanır. Ayrı yazarlara ayrı worktree'yi Developer hazırlar. Üç ajan bir ağır işlem sınırını değiştirmez.

## Git Flow: karar ve icra

**GitHub için Developer doğrudan `gh` CLI kullanır.** Issue, PR, uzak durum, kontroller, CI, merge ve kapanış işlemlerinde destekleniyorsa `rtk gh`, gerektiğinde `gh api` kullanılır. Yerel dal, worktree, commit ve push için Git kullanılır. CLI veya yetki eksikse etkilenen adımı beklet, eksik yetkiyi ve doğrulanamayan bilgiyi sır paylaşmadan bildir. Örneğin koruma sorgusundaki 403, koruma olmadığı anlamına gelmez. Bu araç tercihi işlem yetkisini genişletmez ve diğer Git sağlayıcılarına uygulanmaz.

Projenin branch düzeni, issue zorunluluğu, hedef dal, korumalar, merge yöntemi ve CI tetikleyicileri önce belirlenir. Her kapsam için `izinli / her seferinde sor / yasak` ve repo, hedef dal, süre veya iş sınırı kaydedilir. Tanımsız işlem için izin varsayılmaz. Yayın/deploy, zorla geçmiş değişikliği ve korumaları aşma yetkisi bu profilden türemez.

| PO kararı ve koşul | Developer işlemi | PO'nun okuyacağı sonuç |
|---|---|---|
| İş kapsamı kesin, issue gerekli ve yetkili | Aynı iş kimliğini ara; mevcut issue'yu bağla veya oluştur/güncelle | Issue kimliği ve kabul kriterleri |
| Görev hazır, yazma alanı ayrıldı | Branch/worktree oluştur veya güvenli alanı kullan; hedefli kontroller ve commit | Alan, dal, commit ve sonuçlar |
| Push/PR yetkili, erken CI riski yok | Push ve gerektiğinde draft PR; CI tetiklenirse Tester ön onayını bekle | Kaynak ve hedef dal, PR, head SHA |
| Güncel Tester ön onayı var | Gerekli push/PR ve CI tetikle veya otomatik koşuyu bağla | Run kimliği, zaman ve aynı aday |
| Reviewer, Tester final, QA ve PO kabulü tam; merge yetkili | Hedefi, korumaları ve beklenen head SHA'yı yeniden doğrula; uyuşmazlıkta dur, aksi halde merge et | PR durumu ve birleşme kimliği |
| Birleşme ve saklama koşulları doğrulandı | Otomatik kapanmayı kontrol et; gerekiyorsa issue kapat. Yetkili dal ve worktree temizliğini yap | Issue durumu, kaldırılan/korunan kaynak ve gerekçe |

PO yalnız izin kapsamındaki bir sonraki adımı atar. Her yazmadan önce güncel izin ve hedef yeniden kontrol edilir. Belirsiz API yanıtında ikinci issue, PR veya CI üretmeden önce gerçek durumu sorgula. Git sunucusu insan onayı istiyorsa bekle. Otomatik kapanış yetkisizse kapanış anahtar sözcüğü kullanma. Birleşme içeriği değişirse yeni aday akışına dön.

## Kabul senaryoları

Developer sözleşme örneklerini hazırlayacak; bağımsız Tester sabit adayda, CI öncesinde izole görev ve Git kayıtlarıyla aşağıdaki davranışları sınayacak. Reviewer rol sınırlarını, QA aynı adayın kanıtlarını değerlendirecek. F-001 gerçek hook deneylerini ayrıca yürütür.

| K | Geçerli yol ve karşı örnek |
|---|---|
| K1 | İlk planlamada tablo sunulur; kullanıcı bir satırı değiştirir. Yalnız nihai tablo iki kayda yazılır. Yeni oturumda farklı feature ve worktree aynı seçimi **sıfır tekrar onayıyla** kullanır. Yanıtsız öneride kayıt ve uzman ataması yok. Başka projeye onay taşınmaz |
| K2 | Yeterli ekonomik profil ve onaylı alternatif seçilir; bilinmeyen fiyat uydurulmaz. Profil dışındaki maliyet artışı yeniden sorulur |
| K3 | PO görevi ve kanıt bağlantısını günceller; kod, test, teknik kontrol ve Git yazımını kapsam küçük olsa da uzmana verir. Uzman yoksa görev engelli |
| K4 | Üç bağımsız görev yürürken dördüncü bekler. İç içe ajan sınırı aşamaz. Aynı dosya, bağımlılık veya ağır işlem çakışmasında kapasite boş olsa da beklenir |
| K5 | Developer kurulu rol rehberinden GitHub işlemleri için `gh` CLI kuralını bulur. Issue açık, PR izinli, merge yasak örneğinde PR'a kadar ilerler. Tekrar denemede kopya üretmez; izin geri çekildiğinde yazma durur. 403 yanıtını kontrol yok diye yorumlamaz |
| K6 | Erken CI tetikleyen push bekler; onaylanan SHA değişirse merge durur. Birleşmemiş PR'ın worktree'si korunur |
| K7 | Teknik PASS olup kullanıcı senaryosu eksikse PO işi aynı kimlikle yeniden açar. Kabulde her K, aday ve bağımsız kanıta bağlıdır |
| K8 | Orkestrasyon raporu görev, yeniden açma, tepe ajan sayısı, fiili profil, model geçişi, ölçülebilen token/maliyet ve rol ihlallerini gösterir. Ölçülemeyen değer sıfır değildir |
| K9 | İlk planlamada bilinen karar tekrar sorulmaz; eksik veya çelişkili gereksinim sorulur. Yanıt yeni bir sınır durumu çıkarırsa takip sorusu gelir. Yanıtsız zorunlu karar devri ve ilgili geliştirmeyi engeller. Yanıt veya açık yetki devri kayda ve görev kriterlerine yansıyınca engel kalkar. Tester aynı senaryoyu eksik ve tamamlanmış cevaplarla sınar |

F-002 sözleşme ve atama davranışını kapsar. F-001'e devir v1: proje/istemci, doğrulanmış rol, çağrı, üst iş, yetki kapsamı ve güncelliği, işlem/hedef, aday/girdi kimliği, aktif ajan sayısı, kanıt referansları ve kökeni. Plan onayı veya ajanın kendi beyanı tek başına işlem yetkisi değildir.
