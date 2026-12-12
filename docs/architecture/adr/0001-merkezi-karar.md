# ADR-0001 — Merkezi karar ve kontrollü yürütme

Durum: Önerildi · [F-001](../../features/F-001-enforcement/plan.md)

Üç istemci ayrı izin akışları kullanıyor. İki olumlu disk ön kontrolü aynı kapasiteyi iki kez tahsis edebilir. Kapanış olayı da süreç ölümünü garanti etmez.

**Öneri:** Mevcut Python Guard'ı genişlet. İstemciye özgü eşlemeyi ince adaptörlerde tut. Statik izinler açık yasakları uygulasın; dinamik değerlendirme mevcut izinleri genişletmesin. Ayrıcalıklı işlem için otomatik shell dönüşümü yerine yapılandırılmış Guard çağrısı iste. Kullanıcıya ait sabit koordinasyon kökünde kısa kayıt işlemlerini uzun ağır işlem kilidinden ayır. İstisnalar merkezi sınırları düşüremez.

**Alternatifler:** Üç bağımsız motor farklılaşır. Sadece hook ile kontrol işlem süresini kapsamaz. Sürekli servis ve işletim sistemi izolasyonu daha geniş denetim sunabilir fakat kurulum ve bakım maliyeti yüksektir; görünmeyen alt süreçleri kesin sınırlama zorunlu olursa yeniden değerlendir.

**Bedel:** Destek matrisi ve gerçek istemci deneyleri gerekir. Aynı kullanıcı yetkisiyle çalışan keyfi kod karşısında güvenlik sınırı sağlanmaz. Bir adaptör yüklü değilse diğerlerini korumaya devam et; kapsanmayan yolu görünür kıl. Geri dönüşte Lab kaydını kaldır, aktif v1/v2 süreçleriyle çakışan geçişi beklet.
