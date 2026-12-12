# Engineering Skills Lab — kalite profili

Taslak v2 · 2026-12-12 · Mimar doğrulaması bekliyor. Kaynaklar: [README](../README.md), [kalite geçişleri](../agents/skills/agent-sdlc/references/kalite-gecisleri.md), [profil şablonu](../agents/skills/agent-sdlc/assets/quality-profile.md). Kök AGENTS.md veya depoda tanımlı CI akışı bulunmadı. Teslim anında Developer uzak zorunlu kontrolleri yeniden sorgular.

| Kontrol | Yöntem ve ortam | Kanıt |
|---|---|---|
| Hedefli geliştirme | Repo kökünde değişen Python davranışları için `python3 -B -m unittest discover -s tests -p 'test_resource_guard.py'` veya `test_install.py`; yeni modüller için ilgili testleri ekle | Aday, ortam, komut ve sonuç |
| Tam doğrulama | macOS/Linux, Python 3.9+; `python3 -B -m unittest discover -s tests`, `git diff --check`, staged değişiklikte `python3 -B scripts/resource_guard.py staged` | Ortam başına gerçekleşen kontroller; boş index testi aday farkının yerine geçmez |
| Derleme ve statik kontroller | Mevcut Python dağıtımında ayrı build tanımlı değil. Yeni OpenCode adaptörünün paketleme, tip ve yükleme kontrolünü T0'da belirle. Depoda özel lint/format komutu saptanmadı | Eksik zorunlu kontrol varsa geçiş bekler |
| Kapsam | Şablondaki değişen üretim satırlarında en az %80; Python alt süreçlerini ve adaptörleri dahil eden ölçüm yöntemini T0'da doğrula | Dil bazında pay/payda ve ölçülemeyen kod; ölçülemeyen kısmı geçmiş sayma |
| Bağımsız kabul | [F-002](features/F-002-agent-governance/plan.md) K1–K9: Tester örnek görev ve teslim kayıtlarıyla akışı sınar. [F-001](features/F-001-enforcement/plan.md) K1–K13: geçici HOME, sahte kaynaklar, sonra yetkili gerçek istemci | Sürüm, aday, karar, yan etki ve geri alma kanıtı |
| CI | Zorunlu iş tanımlanırsa Tester ön onayından sonra aynı adayda çalıştır; yokluğu doğrulanırsa gerekçeli uygulanmaz | İş bağlantısı veya kontrol tarihi ve gerekçe |

## Model kararları

Repo: `yildizib/engineering-skills-lab`. Basic Memory: `main`, `Projects/Engineering-Skills-Lab/model-secimi.md`. OpenCode kullanıcı onayı: 2026-12-12. Katalog fiyatı bilinmiyor. İlk oturum Astra, fiili reasoning doğrulanmadı.

| Rol | OpenAI modeli | Reasoning |
|---|---|---|
| Kullanıcıyla ilk plan ve görevler | GPT-6.3 Astra | medium |
| Plan sonrası PO ve Mimar | GPT-6.2 Sol | medium |
| Reviewer | GPT-6.2 Sol | low, gerekirse medium |
| Developer, Tester, QA | GPT-6.1 Terra | low, gerekirse medium |

Karmaşık hata, çelişkili kanıt veya yetersiz ilk değerlendirmede gerekçeyi kaydederek onaylı medium seviyesine yükselt. Diğer değişikliklerde yeniden onay iste.

## Çalışma ve Git yetkisi

PO + aynı anda en çok üç aktif alt ajan. PO plan, görev, kanıt referansı ve ürün kabulünü yönetir. Teknik kontrolleri Developer, bağımsız sınamayı Tester, kod incelemesini Reviewer, kalite değerlendirmesini QA yapar. PO eksik rolü üstlenmez.

Git profili: 2026-12-12 kullanıcı onayı. PO yerel Git, görev dalı/worktree, commit, issue açma/güncelleme, push, PR ve CI işlemlerini seçtiği Developer'a atar. F-002 ve F-001 için ek onay: kendi fazında feature başına bir issue, kabul sonrası merge, ilgili issue kapanışı ve yalnız birleşmiş, tüketicisiz görev dalı/worktree temizliği. Koruma ve kalite geçişleri geçerlidir. Kayıt: `Projects/Engineering-Skills-Lab/git-yetkileri.md`.

## Hazırlık

2026-12-12 T0a — Developer Terra, low talep edildi. Repo kökünde Serena Python etkin; Context Mode, RTK ölçümü, Basic Memory proje erişimi, ccusage çevrimdışı raporu ve Git ignore kontrolü başarılı. Bazı model fiyatları eksik. Beads CLI `.beads/embeddeddolt` doğrulandı; MCP veritabanı `NOT SET`, doğrulanana kadar CLI kullan. Yeni worktree'de yeniden doğrula.

Planlama bağlamında RTK, Context Mode ve Basic Memory erişimi görüldü. 2026-12-12 kullanıcı istisnası: ilk Developer yalnız [ortak araç hazırlığını](../agents/skills/agent-sdlc/references/ortak-araclar.md) tamamlayıp kanıtını iletebilir. Mimar ve geliştirme bu hazırlığı bekler. F-002/T4 rehberde PO'ya bırakılan teknik hazırlığı düzeltir. Pilot projelerine veya global ayarlara kurulum yapma.
