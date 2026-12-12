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

Kurucu `.gitignore` içinde `.rk`, `.rtk`, `.serena`, `.beads`, `.beads.gate.lock*`, `.agents`, `.codex`, `.opencode`, `.claude`, `.engineering-skills-lab` ve `.engineering-skills-lab.json` yerel yollarını korur. Paylaşılan istemci klasörlerinde kapsamı daraltır; paylaşım çakışmalarını bildirir. Mevcut takip, özel cache, teknoloji ve Docker kuralları için [Git hijyeni](agents/skills/agent-sdlc/references/git-hijyeni.md) kontrolünü uygula.

**[Teslim sırası](agents/skills/agent-sdlc/references/kalite-gecisleri.md):** PO + Mimar → Developer hedefli kontroller → entegrasyon ve sabit aday → Reviewer (risk varsa Mimar) → tam build veya geçerli çıktı → bağımsız Tester ön onayı → zorunlu CI → Tester final → QA → son kabul → yetkili teslim → [kaynak kapanışı](agents/skills/agent-sdlc/references/kapanis-temizlik.md). Paralel geliştirme mümkün; sonraki aşama için erken ajan, ortam veya işlem başlatılmaz.

### Resource Guard (macOS / Linux, Python 3.9+)

Kurucu, seçilen projenin **dışına**, kullanıcı başına bir kez çalıştırılabilir yardımcı kurar. Tüm istemcilerde aynı güvenilir `ENGINEERING_SKILLS_LAB_HOME` mutlak dizinini kullan (varsayılan `~/.engineering-skills-lab`, üst dizin mevcut olmalı). PATH değiştirilmez. `bin/resource-guard` içerik özetli `runtime/v1-*.py` sürümüne atomik olarak işaret eder. Eski sürümü çalışan görevler bitene kadar koru. Önceki sürümden geçişte aynı kurucuyu seçilen istemcilerle yeniden çalıştır; eski cache ve worktree'ler otomatik sahiplenilmez.

```sh
G="${ENGINEERING_SKILLS_LAB_HOME:-$HOME/.engineering-skills-lab}/bin/resource-guard"
"$G" doctor
"$G" discover
"$G" inspect
"$G" preflight --peak-gib 6
"$G" run --task F-012/T3 --peak-gib 6 --scratch -- ./gradlew assembleDebug
"$G" status
"$G" report
```

`audit` mevcut ağaçta olası yerel çıktıların ayrılmış baytlarını ve Git durum özetini tarar; isim eşleşmesi silme önerisi değildir. `status` kullanıcı genelinde açık kayıtları, `report` clone özetini gösterir. `run` komut çıktısını geçirir, son satıra JSON yazar. Çakışmada çalıştırmadan çıkar. İndirmede `--download`, ek disk için `--volume /mevcut/yol` kullan. `config/resources.json` isteğe bağlı: `{"min_free_gib": 10, "min_free_percent": 5}`. Tepe ek kullanımını açılmış dosyalar dahil gir. Bu bir ön kontrol ve işbirlikçi kilittir; işletim sistemi kotası değildir.

Yalnız üretim komutlarında `run` seçeneklerine `--artifact göreli/dosya` **veya** `--image yerel:etiket` ile `--fingerprint <64-küçük-hex>` eklenebilir. Parmak izini [aday ve tüm build girdilerinden](agents/skills/agent-sdlc/references/kalite-gecisleri.md) üret; yalnız commit/tag kullanma. Eşleşen girdi ve gerçek dosya SHA-256 / Docker image ID varsa komut **çalışmaz**. Test, CI veya ek yan etkileri bu komuta bağlama. İlk kayıtta değişmeyen çıktı için kimliği ayrıca doğrula. Docker daemon ve native builder davranışı için [Docker rehberine](agents/skills/agent-sdlc/references/docker-yonetimi.md) bak.

`resource create --kind docker --identity <context-ve-değişmez-ID> --task T1 --scope project` ile oluşturduğun kaynağı kaydet. Aynı tür ve kimlikle T2 `join` yapar, T1 `transfer --to <project>:T2` ile devreder. `leave`, `retain`, `pending` ve `cleaned` kayıt işlemleridir; sonuncusu ancak gerçek kaldırma doğrulandıktan sonra kullanılır. Kimlik yerelde özetlenir. Tekrar oluşturulan kaynağa yeni nesil kimliği ver.

`cleanup --run <run-id> --dry-run` sonrası aynı komutta `--apply` yalnız Guard'ın oluşturduğu, aynı clone'a ait, tamamlanmış boş TMP dizinini kaldırır. Dolu dizinler, API dışı süreçler, Git ve Docker temizliği [rol sözleşmesi](agents/skills/agent-sdlc/references/kaynak-yonetimi.md) ile yönetilir. Guard dışındaki komutları veya harici CI'ı engelleyen bir sistem kancası kurulmaz.

Ana ajan Product Owner olarak iş kaydını açar, planı kullanıcıyla hazırlar, görevleri ve düzeltmeleri yönetir. Kodun ve entegrasyonun sahibi Developer, bağımsız davranış testlerinin sahibi Tester, kod incelemesinin sahibi Reviewer’dır. QA kalite kanıtlarının yeterliliğini, regresyon risklerini ve sürüm hazırlığını değerlendirir; her alt görev için değil, feature/fix ve planlanmış sürüm düzeyinde çalışır. Ana ajan bu işleri devralmaz. Tester’ın kanıtlarını, Reviewer’ın mimari görüş içeren raporunu ve QA’nın değerlendirmesini kullanarak son kabul kararını verir. Her planlamada önce Mimar’ın görüşünü alır, ardından planı netleştirip işi alt görevlere böler. Uzman roller programlama dili ve teknoloji yığınından bağımsızdır.

### Ortak mühendislik hafızası

[Hafıza rehberi](agents/skills/agent-sdlc/references/hafiza.md), Basic Memory main içinde General, Projects, Learning ve Research alanlarını tanımlar. Proje kararları ve model onayları kendi proje kapsamına bağlıdır. Uzmanlar ilgili genel bilgi ve geçmiş öğrenimleri seçerek kullanır.

## Rol modelleri

PO önce [proje model seçimi](agents/skills/agent-sdlc/references/model-secimi.md) ile kullanıcıya düzenlenebilir model ve reasoning tablosunu sunar; açık nihai onay olmadan uzman atamaz. Ardından araç aktivasyonu ve proje/worktree yerel veri doğrulamasını yetkili Developer'a verir. Onaylı karar proje kalite profili ve Basic Memory'de saklanır. Sonraki işlerde aynı proje ve istemci için uygun onaylı profil yeniden sorulmadan kullanılır. Rol dosyası tek başına çalışan oturumun modelini değiştirmez. Ürün soruları, rol sınırları ve ayrı Git izinleri için [yönetişim rehberini](agents/skills/agent-sdlc/references/yonetisim-ve-git.md) uygula.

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
