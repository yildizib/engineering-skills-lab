# Ortak ajan teslim sözleşmesi

Her uzman, görev teslimini, engeli ve yeniden doğrulama sonucunu atamadaki alıcıya tek bir geçerli YAML kod bloğu olarak iletir (Mimar’ın aday görüşü Reviewer’a, gerekirse ana ajan üzerinden). Aşağıdaki alanları atlama; ek açıklamayı summary veya bağlantılı raporda tut. Ana ajan rapora erişebilmelidir. Ayrıntılı rapor ve logları tekrar yazmak yerine kalıcı kanıtlarına bağlantı ver. Alanlar iş kaydına aktarılabilir olmalı; rolün özel rapor yükümlülükleri devam eder.

```yaml
task: F-012/T3
role: developer
status: Entegrasyona hazır
commit: "139f5a6f97f956f533b28ef4b31042bfb629c606"  # örnek tam Git kimliği
branch: feature/F-012-T3
worktree: worktrees/clone-id/task-id
criteria: [K1, K2]
checks:
  - name: unit
    result: PASS
    evidence: "test komutu ve rapor yolu"
  - name: integration
    result: PENDING
    reason: "T2 depolama modülü birleşince çalıştırılır"
blockers: []
pending: ["T2 sonrası entegrasyon testi"]
findings: []
summary: "Kaynak teslimi birleştirilebilir; entegrasyon doğrulaması bekliyor."
```

- `role`: mimar, developer, reviewer, tester veya qa.
- `status`: Bekliyor, Sürüyor, Entegrasyona hazır, Engelli veya Tamamlandı. Uzman önerir, görevin gerçek durumunu PO kaydeder. Sadece Developer, birleşik adayda doğrulanacak kaynak teslimi için Entegrasyona hazır kullanır; bu durum Tamamlandı sayılmaz.
- `commit`: doğrulanan sabit aday veya kaynak tesliminin tam Git kimliği. PO, raporu kayda işlerken bu değeri atanan adayın `git rev-parse --verify '<aday>^{commit}'` çıktısıyla karşılaştırır. Uyuşmazlıkta düzeltilmiş raporu ister. Planlama gibi henüz aday bulunmayan görevde `null` ve plan/ADR referansı; dal veya worktree yoksa `null` ve gerekçesi. Her kanıtın hangi sürüme ait olduğunu açıkla; önceki sürümün kanıtı güncel aday kanıtı değildir.
- `checks`: ilgili kontrol/kriter, sonucu (PASS, FAIL, UNKNOWN, PENDING veya N/A), çalıştırılan komut/rapor/ortam ve kanıt. PENDING yalnızca henüz yapılmayan iş; UNKNOWN yetersiz kanıt; N/A gerçekten uygulanmayan kontrol ve gerekçesi. Zorunlu başarısız veya eksik kontrolü PASS/N/A yapma.
- `blockers`, `pending`, `findings`: açık engel, kalan bağımlılık ve bulguları ayır. Bulgu için kriter/kontrol, etki, kanıt ve gerekli sorumlu; önerileri engelleyicilerden ayır. Yoksa boş liste. Raporun kapsamını `summary` içinde belirt.

- Kalıcı `worktree` yolunu Lab köküne göreli (ana kopya için proje köküne göreli) kaydet; tam yolu yalnız yerel atamada çöz. Kaynak devirlerini ve açık temizliği özette bildir. Aday SHA, kanıt kayıt revizyonu ve merge SHA ayrı tutulur.

## Role özgü kanıtlar

| Rol | Gerekli ek bilgi |
|---|---|
| Mimar | Plan/ADR bağlantısı, bağımlılıklar, karar gerekçesi; aday incelemesinde commit ve uyum görüşü (uyumlu/sapma var/kanıt yetersiz). |
| Developer | Değişiklik referansı, yerel test/derleme sonuçları ve seçim gerekçesi; kapsam payı/paydasını ve yüzdeyi, bekleyen entegrasyon kontrollerini ver. |
| Reviewer | Engelleyiciler/öneriler, dosya konumu ve etki, kontrol kanıtları, aynı commit için mimari değerlendirme ve [risk gerektiriyorsa Mimar görüşü](kalite-gecisleri.md), varsa regresyon testi adı ve sonucu. |
| Tester | Her kriter için beklenen/gözlenen sonuç, ortam/sürüm, aday girdilerinin doğrulaması ve senaryo kanıtı. Yalnız CI’da ölçülecek kriter için geçici PENDING ve beklenen iş, kapanışta her kriter için PASS/FAIL/UNKNOWN; CI öncesi onayın zamanını ve CI’dan gelen kanıtta ilgili işin çalıştırma bağlantısını belirt. Önceki kanıt kullanılırsa geçerlilik gerekçesini yaz. |
| QA | Feature/fix veya sürüm kapsamı, aday kimliği, ilgili rapor/CI bağlantıları, kanıt boşluğu ve kalan riskler; checks içinde `name: qa-quality` satırında sonuç PASS/FAIL/UNKNOWN. |

PO, raporları görev ve teslim kayıtlarında izlenebilir bağlantılarıyla tutar; uzmanların işini kendisi yapmaz.

Orkestrasyon raporunda görev ve yeniden açma sayısı, tepe aktif alt ajan sayısı, istenen ve fiilen doğrulanan model/effort, model geçişi ve gerekçesi, ölçülebilen token ve maliyetin kapsamı ile rol ihlallerini göster. Ölçülemeyen kullanım, maliyet veya profil `UNKNOWN`'dur; sıfır varsayma ve istemci toplamını proje maliyeti sayma.
