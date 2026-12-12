# Kaynak yönetimi mimarisi

Bugün `scripts/install.py` sürümlü Guard'ı dağıtır. `scripts/resource_guard.py` üzerinden yürüyen işlemler aynı kullanıcı ve Guard kökünde koordinasyon sağlar. Doğrudan istemci çağrıları bu kilide kendiliğinden katılmaz.

Önerilen akış: istemci izinleri ve adaptör → ortak değerlendirme → izin verilen yürütmede Guard'ın yeniden kontrolü ve rezervasyonu → sonuç doğrulama → kaynak kaydı. Kalite kanıtları ayrı kalır; kaynak kaydı rol onayı değildir.

| Karar | Durum |
|---|---|
| [ADR-0001 — Merkezi karar ve kontrollü yürütme](adr/0001-merkezi-karar.md) | Önerildi |
