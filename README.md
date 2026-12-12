# Engineering Skills Lab

Codex’te bu dizini proje kökü olarak aç. Rol dosyaları [agents/skills](agents/skills) klasöründedir. Codex’in kullandığı `.agents` yolu aynı klasör ağacına sembolik bağlantıyla ulaşır. Tek rol için `$mimar Bu API değişikliğini incele`, tüm ekip için `$agent-sdlc CRM’de müşteri atama özelliğini planla.` kullan.

## Seçilen projeye kurulum

macOS veya Linux üzerinde Python 3.9+ ile yerel Lab klonundan çalıştır:

```sh
./install.sh --project ~/Projects/crm
./install.sh --project ~/Projects/crm --agent codex
./install.sh --project ~/Projects/crm --agent claude-code --agent opencode
```

Hedef dizin önceden var olmalı. Varsayılan kurulum üç aracı kapsar. Script başka bir dizinden tam yoluyla da çağrılabilir. Altı rol, teslim ve kalite profili şablonları ile ortak teslim sözleşmesi hedef projeye kopyalanır. Yeni oturumu o projede aç.

| Araç | Ekip akışı | Tek rol |
|---|---|---|
| Codex | `$agent-sdlc CRM’de müşteri atamayı planla` | `$mimar Atama sözleşmesini incele` |
| Claude Code ve OpenCode | `/agent-sdlc CRM’de müşteri atamayı planla` | `/mimar Atama sözleşmesini incele` |

Codex ve OpenCode rolleri `.agents/skills/` altında paylaşır. Claude Code `.claude/skills/` kullanır. OpenCode’un kısa komutları `.opencode/commands/` altında bulunur. Claude Code ve OpenCode kendi model ayarlarını kullanır.

Lab klonunu güncelledikten sonra aynı kurulum komutunu tekrarla. Kurucu seçili araçların dosyalarını proje kökündeki `.engineering-skills-lab.json` kaydıyla karşılaştırır. Aynı adlı mevcut roller, komutlar veya yerel düzenlemelerle çakışırsa yolları bildirir. Güncelleme, seçili hedefte paketten çıkarılmış ve yerelde değiştirilmemiş dosyaları kaldırır. Kesilen kurulumda aynı komutu tekrar çalıştır. Kurucu kayıttaki yarım işlemi tamamlar ve arada değiştirilen dosyada durup yolunu bildirir. Kurulum kaydı yerel kalır; her kullanıcı Lab kurucusunu kendi proje kopyasında çalıştırır.

### Ortak araçlarla çalışma

Yeni projeye rolleri ve [ortak araç rehberini](agents/skills/agent-sdlc/references/ortak-araclar.md) eklemek için `./install.sh --project ~/Projects/crm --agent codex --agent opencode` çalıştır. Mevcut Lab projesini güncellemek için Lab klonunu güncelledikten sonra aynı komutu, o projede seçtiğin istemcilerle tekrarla.

Proje kurulumu rehberi dağıtır. Serena, Context Mode, RTK, Beads, Basic Memory ve ccusage kullanıcı ortamından sağlanır. Yeni oturumda agent-sdlc ilk planlama sırasında erişimi kontrol eder ve uzmanlara çalışma diziniyle birlikte ilgili aracı bildirir.

Kurulum ve güncelleme, hedef projenin mevcut `.gitignore` kurallarını koruyarak `/.rk/`, `/.serena/`, `/.beads/`, `/.beads.gate.lock*`, `/.agents/`, `/.codex/`, `/.opencode/`, `/.claude/` ve `/.engineering-skills-lab.json` yollarını ekler. Bu dosyayı projeyle paylaş. Önceden Git takibine girmiş yerel dosyalar ve özel önbellek yolları için ortak araç rehberindeki paylaşım kontrolünü uygula.

**Teslim sırası:** Product Owner + Mimar → Developer → Reviewer → Tester → zorunlu CI (tanımlıysa) → QA → Product Owner son kabulü. Bağımsız geliştirme görevleri paralel ilerleyebilir. Tester, doğrulanmış adayda CI öncesi kriterleri onaylar. Yalnız CI’da ölçülebilen kriterleri aynı commit’in iş sonuçlarıyla kapatır. QA ve son kabul tüm zorunlu kriterlerin kanıtını bekler.

Ana ajan Product Owner olarak iş kaydını açar, planı kullanıcıyla hazırlar, görevleri ve düzeltmeleri yönetir. Kodun ve entegrasyonun sahibi Developer, bağımsız davranış testlerinin sahibi Tester, kod incelemesinin sahibi Reviewer’dır. QA kalite kanıtlarının yeterliliğini, regresyon risklerini ve sürüm hazırlığını değerlendirir; her alt görev için değil, feature/fix ve planlanmış sürüm düzeyinde çalışır. Ana ajan bu işleri devralmaz. Tester’ın kanıtlarını, Reviewer’ın mimari görüş içeren raporunu ve QA’nın değerlendirmesini kullanarak son kabul kararını verir. Her planlamada önce Mimar’ın görüşünü alır, ardından planı netleştirip işi alt görevlere böler. Uzman roller programlama dili ve teknoloji yığınından bağımsızdır.

### Ortak mühendislik hafızası

[Hafıza rehberi](agents/skills/agent-sdlc/references/hafiza.md), Basic Memory main içinde General, Projects, Learning ve Research alanlarını tanımlar. Proje kararları ve model onayları kendi proje kapsamına bağlıdır. Uzmanlar ilgili genel bilgi ve geçmiş öğrenimleri seçerek kullanır.

## Rol modelleri

PO, ilk atamadan önce mevcut istemcide araçları aktive eder, proje ve worktree veri dizinlerinin Git dışında kaldığını doğrular. [Proje model seçimi](agents/skills/agent-sdlc/references/model-secimi.md) ile her rol için yeterli en ekonomik modeli ve reasoning seviyesini kullanıcıya sunar. Onaylı karar proje kalite profili ve Basic Memory'de saklanır. Sonraki işlerde aynı proje ve istemci için uygun onaylı profil yeniden sorulmadan kullanılır. Rol dosyası tek başına çalışan oturumun modelini değiştirmez.

## Fazlar ve iş kayıtları

Hedef projede `docs/plan.md` ürün roadmap’idir. Her fazın hedefi ve bitiş ölçütü buradadır. Fazın bağlantısını izleyerek `docs/tasks.md` içindeki ana işlere, oradan her işin planına ve detay görevlerine ulaşabilirsin.

- Yeni feature örneği: `docs/features/F-012-rezervasyon-iptali/`. Ana ajan kullanıcıyla planı hazırlar, Mimar’a danışır ve ardından işin `tasks.md` dosyasına detay görevleri yazar.
- Açık feature kabul kriterini karşılamıyorsa aynı dizindeki görev yeniden açılır. Kabul edilmiş feature’da sonradan bildirilen hata için örneğin `docs/fixes/FIX-003-iptal-sonrasi-oda-dolu/` açılır. Fix’in planı kaynak feature’a bağlanır ve ana listede kendi teslim fazında izlenir.
- Her işin `teslim-kaydi.md` dosyasında kanıtlar, ana ajanın devir notu ve son kabul kararı bulunur. Eski işlerin bağlantıları mevcut dosyalarına verilir. [Teslim kaydı şablonu](agents/skills/agent-sdlc/assets/teslim-kaydi.md)
- Görev durumları: Bekliyor, Sürüyor, Entegrasyona hazır, Engelli, Tamamlandı. Entegrasyona hazır kaynak teslimi birleşebilir; bekleyen birleşik kontroller kanıtlanmadan tamamlanmış sayılmaz.
- Uzmanlar [ortak teslim sözleşmesi](agents/skills/agent-sdlc/references/teslim-sozlesmesi.md) ile görev, commit, kontroller, kanıtlar ve açık noktaları bildirir.

## Kalite profili

İlk planlamada Product Owner, Mimar ile hedef projenin `docs/quality-profile.md` dosyasını [kalite profili şablonundan](agents/skills/agent-sdlc/assets/quality-profile.md) oluşturur veya mevcut profili günceller. Derleme ve test komutları, format/lint, kapsam hesabı, zorunlu CI, test ortamları ve projede tanımlı güvenlik/performans/sürüm kontrolleri burada kaydedilir. Kurulum mevcut proje profilini oluşturmaz veya üzerine yazmaz. Profil rol skill’lerinin asgari gerekliliklerini gevşetmez.

## Mimari belgeler

Mimar, hedef projenin bileşenlerini ve veri akışını `docs/architecture/README.md` içinde özetler. Bu dosyadaki karar dizini, durumlarıyla birlikte `docs/architecture/adr/` altındaki kayıtlara bağlanır. Feature ve fix planları ilgili karara bağlantı verir. Yeni bir karar eskisinin yerini aldığında her iki kayıttan da diğerine ulaşılabilir.
