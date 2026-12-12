# F-001 — görev taslağı

[Ana iş](../../tasks.md#faz-2) · [Kriterler](plan.md) · [Devir](teslim-kaydi.md)

Planlama öncesi bağımlılık önerisi; uzman ataması yapılmadı. T0 sonrasında kapsam ve görev ayrımı kesinleşir. Tüm satırlar F-001'in uç görevleridir. Sorumlu, atama yapılana kadar önerilen roldür.

| Kimlik | Sorumlu | Ön koşul | Kriter ve tamamlanma kanıtı | Durum |
|---|---|---|---|---|
| T0 | PO | F-002/T13 (ürün kabulü) | K1–K13: kabul edilen değişmez F-002 adayını temel al; profil, Mimar görüşü ve hazırlık raporlarından kapsamı, pilot izin sınırını ve ölçüm sorumlularını kesinleştir | Bekliyor |
| T1 | Developer | T0 + yetki | K1, K9, K10, K13: tek F-001 issue eşleştir/aç ve çalışma alanını hazırla; izinli izole istemci deneyleri, rol kimliği, ret/izin ve arıza matrisi, güvenilir onay kanalı veya belgelenen kısıt | Bekliyor |
| T2 | Developer | T1 | K1, K4, K5: ortak karar ve kimlik sözleşmesi, sınıflandırma, maliyet/onay ve tekrar senaryoları | Bekliyor |
| T3 | Developer | T2 | K2–K7: v1 uyumlu yürütme, kaynak rezervasyonu, süreç takibi, reuse ve iptal kanıtı | Bekliyor |
| T4 | Developer | T3 | K7, K8, K12: kurtarma, bakım önizleme/uygulama, rapor ve saklama sınırları | Bekliyor |
| T5 | Developer | T3 | K1, K9: OpenCode adaptörü ve örnek istemci sözleşme sonuçları | Bekliyor |
| T6 | Developer | T5 | K1, K9: Codex adaptörü, izin ve hata senaryoları | Bekliyor |
| T7 | Developer | T5 | K1, K9: Claude adaptörü, sürüm sınırları ve hata senaryoları | Bekliyor |
| T8 | Developer | T4–T7 | K9, K10, K12: doctor, idempotent kurulum, migration ve geri alma kanıtı | Bekliyor |
| T9 | Developer | T2 | K11, K13: F-002 rol, kapasite ve Git yetkisi denetimi, aday ve kanıt geçişleri, erken CI ve geçersizleştirme senaryoları | Bekliyor |
| T10 | Developer | T1–T9 | K1–K13: tek aday, adaptör/kapı bağlantıları, hedefli kontroller ve commit | Bekliyor |
| T11 | Reviewer | T10 | K1–K13: aday incelemesi ve risk nedeniyle Mimar görüşü PASS | Bekliyor |
| T12 | Developer | T11 | K9–K10: aynı aday için gerekli paket/build, doğrulanmış çıktı veya gerekçeli uygulanmaz | Bekliyor |
| T13 | Tester | T12 | K1–K13: bağımsız ön CI sonuçları ve tarihli onay | Bekliyor |
| T14 | Developer | T13 + yetki | K1–K13: push/PR, zorunlu CI bağlantıları veya doğrulanmış uygulanmaz | Bekliyor |
| T15 | Tester | T14 | K1–K13: kriter bazında final raporu | Bekliyor |
| T16 | QA | T15 | K1–K13: tek feature kalite kararı ve kalan riskler | Bekliyor |
| T17 | PO | T16 | K1–K13: kullanıcı ihtiyacı, görev ve uzman kanıtları üzerinden ürün kabulü ve pilot uygunluğu | Bekliyor |
| T18 | Developer | T17 + kullanıcı izni | K9, K10, K12: iki projede OBSERVE kurulumu ve öncesi durum kaydı | Bekliyor |
| T20 | Tester | T18 | K9, K10, K12, K13: bağımsız pilot gözlemleri ve sapma raporu; bulguda PO ilgili görevi yeniden açar | Bekliyor |
| T21 | Developer | T18 + pilot bitişi veya kesinti | K10: hata veya iptal dahil kullanıcı ayarlarını geri yükle, geri dönüş kanıtını kaydet | Bekliyor |
| T19 | Developer | F-002/T15, T20, T21 + geçerli kabul ve yetki | K1–K13: yetkili merge, issue, dal ve worktree kapanış kanıtları | Bekliyor |
| T22 | PO | T19 | K1–K13: uzman raporları ve teslim sonucunu okuyarak iş kaydını kapat. PROTECT için ayrıca izin gerekir | Bekliyor |

Ortak dosyalar sıralı değişir. T6/T7 yalnız ayrı adaptörlerde bağımsız doğrulanabiliyorsa ve üç alt ajan sınırında yer varsa paralel; yeni ortam maliyeti gerektiriyorsa sırala. T10 yalnız birleşik kanıtı bekleyen entegrasyona hazır teslimleri alabilir. T13 için K12'nin izole deneyleri zorunlu; T18 gerçek kullanım gözlemidir, T17'nin ön koşulu değildir. Kısmi T18 hatasında da T21 devreye girer. T20 başarısızsa teslim bekler; aday değişirse T11'den itibaren ilgili geçişler yenilenir.

Yerel uygulama ve test, F-002/T13 sonrası ayrı çalışma alanında başlayabilir. F-002 tabanı değişirse etkilenen kanıtları yenile. Harici yayın ve gerçek pilot yerel test koşulu değildir. Pilot bulgusunda T21 her durumda yürür. PO ilgili görevi yeniden açar; kod değişirse T10'da yeni aday oluşturulur, T11–T17 yeniden değerlendirilir ve etkilenen pilot tekrarlanır. T21 geri dönüşü doğrulanamazsa T19 kapalı kalır.

2026-12-12 — T14, T18 ve T19 icrası Developer'a devredildi. T20–T22 bağımsız gözlem, geri alma ve ürün kapanışı için eklendi; eski kimlikler korundu.

Geçmiş: 2026-12-12 — T0 açıldı; ürün planı ve mantıksal senaryolar hazır, uzman görüşü bekleniyor.
