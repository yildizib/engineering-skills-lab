# Ürün yönetişimi ve Git delegasyonu

## Karar ve devir

Her yeni işte mevcut plan ve kararları oku; yanıtlanmış soruyu tekrar sorma. Amaç ve hedef kullanıcı, kapsam ve kapsam dışı, normal akış, hata ve sınırlar, veri ve izinler, uyumluluk ve bağımlılıklar, maliyet ve süre, kabul kanıtı, teslim ve geri alma konularında sonucu etkileyen boşlukları belirle. Önce diğerlerini etkileyenleri, ilişkili soruları kısa gruplarla sor; seçenek, öneri ve kullanıcı etkisini belirt. Teknik araştırmayı kullanıcıya yükleme. Yanıt yeni belirsizlik çıkarırsa takip sorusu sor. Sessizlik onay değildir.

Her kararı, kaynağını, kapsamını ve ilgili görev/kriteri kaydet. Kullanıcı kararı açıkça devrederse yetkinin sınırını ve seçilen varsayımı kaydet. Zorunlu yanıt veya yetki eksikse ilgili devir ve geliştirmeyi engelle; yanıt veya açık yetki kayda ve kriterlere yansıdığında engeli kaldır. Bilinmeyenleri tahminle onaylanmış karar yapma.

PO ürün planını, görevleri ve kanıtları yönetir; küçük işte bile teknik hazırlık, kod, test, teknik inceleme ve Git yazımı uygun uzmana aittir. Uzman veya gerekli yetki yoksa iş engellidir. PO dahil olmayan en çok üç aktif alt ajan vardır; iç içe atamalar da sayılır. Üçü aktifken dördüncü bekler; dosya, bağımlılık veya ağır kaynak çakışması varsa boş kapasite de başlatma izni değildir. Teknik PASS kullanıcı kanıtının yerine geçmez: kullanıcı senaryosu eksikse aynı görev kimliğini yeniden aç. Kabul her kriteri aynı adayın bağımsız kanıtına bağlar.

## Git yetkisi ve güvenli yürütme

GitHub üzerinde issue, PR, uzak durum/check/CI, merge ve kapanış için Developer `gh` CLI kullanır; desteklenen komutlarda `rtk gh`, gerekli API çağrılarında `gh api` kullanır. Yerel Git işlemleri için `git` kullanılır. Kimlik veya yetki yoksa ya da 403 alınırsa yetkiyi aşma; hassas token veya logları kaydetmeden ve paylaşmadan sonucu kanıtla, etkilenen adımı beklet. Bu araç tercihini başka Git sağlayıcılarına dayatma.

İlk görüşmede model onayından ayrı olarak repo, hedef dal, süre/iş ve işlem bazında `izinli / her seferinde sor / yasak` kaydet. Yerel dal/worktree, commit, issue, push, PR, CI, merge, issue kapanışı ve kaynak temizliği ayrı kapsamlardır. Belirsiz kapsam izin değildir; yayın, deploy, geçmişi zorla değiştirme veya koruma aşma ayrıca yetki gerektirir. Proje branch düzenini, issue eşleşmesini, hedefi, korumaları, merge yöntemini ve push/PR CI tetikleyicilerini önce araştır.

PO yalnız yetkili sonraki işlemi Developer'a atar. Her yazmadan önce güncel yetkiyi ve hedefi doğrula; izin geri çekilirse hemen dur. Belirsiz yanıt veya kesintide yeniden denemeden önce issue, PR veya CI run ve durumunu sorgula, aynı kapsamda kopya oluşturma. Otomatik kapanış yetkisizse kapanış anahtar sözcüğü kullanma. Sunucu insan onayı istiyorsa bekle.

Push veya PR otomatik CI tetikleyecekse erken çalışmayı önlemek için aynı adayın güncel Tester ön onayını bekle. Merge öncesi hedef, korumalar, izin ve onaylanan head SHA'yı tekrar doğrula; SHA veya birleşme içeriği değişirse dur ve yeni adayın kalite geçişlerini baştan değerlendir. Açık veya birleşmemiş PR worktree'si, aktif tüketici ve kullanıcı verisi içeren kaynak korunur. Yalnız yetkili ve güvenli kapanış koşulları doğrulanan kaynak temizlenir.

## Mantıksal senaryolar

| Girdi | Beklenen karar |
|---|---|
| Bilinen karar; yanıtta yeni sınır durumu | Bilineni sorma; sınır için takip sor, zorunlu yanıt yoksa devri engelle |
| Üç aktif ajan; dördüncü bağımsız iş | Dördüncü bekler; iç içe ajan da sınıra dahildir |
| Issue açık, PR izinli, merge yasak | PR'a kadar ilerle; merge etme; belirsiz yanıtta mevcut nesneyi sorgula |
| CI tetikleyen push; Tester ön onayı yok | Push bekler |
| Ön onaylı SHA değişti veya izin geri çekildi | Yazmayı durdur; yeni adayı ve yetkiyi yeniden değerlendir |
| Teknik PASS, kullanıcı kanıtı eksik; birleşmemiş PR | Aynı görevi yeniden aç; worktree'yi koru |

F-001'e devir v1: proje/istemci, doğrulanmış rol, çağrı, üst iş, yetki kapsamı ve güncelliği, işlem/hedef, aday/girdi kimliği, aktif ajan sayısı, kanıt referansları ve kökeni. Plan onayı veya ajanın kendi beyanı tek başına işlem yetkisi değildir.
