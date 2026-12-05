# Engineering Skills Lab

Codex’te bu dizini proje kökü olarak aç. Rol dosyaları [agents/skills](agents/skills) klasöründedir. Codex’in kullandığı `.agents` yolu aynı klasör ağacına sembolik bağlantıyla ulaşır. Tek rol için `$mimar Bu API değişikliğini incele`, tüm ekip için `$agent-sdlc CRM’de müşteri atama özelliğini planla.` kullan.

## Seçilen projeye kurulum

macOS veya Linux üzerinde Python 3.9+ ile yerel Lab klonundan çalıştır:

```sh
./install.sh --project ~/Projects/crm
./install.sh --project ~/Projects/crm --agent codex
./install.sh --project ~/Projects/crm --agent claude-code --agent opencode
```

Hedef dizin önceden var olmalı. Varsayılan kurulum üç aracı kapsar. Script başka bir dizinden tam yoluyla da çağrılabilir. Kurulu roller ve teslim şablonu hedef projeye kopyalanır. Yeni oturumu o projede aç.

| Araç | Ekip akışı | Tek rol |
|---|---|---|
| Codex | `$agent-sdlc CRM’de müşteri atamayı planla` | `$mimar Atama sözleşmesini incele` |
| Claude Code ve OpenCode | `/agent-sdlc CRM’de müşteri atamayı planla` | `/mimar Atama sözleşmesini incele` |

Codex ve OpenCode rolleri `.agents/skills/` altında paylaşır. Claude Code `.claude/skills/` kullanır. OpenCode’un kısa komutları `.opencode/commands/` altında bulunur. Claude Code ve OpenCode kendi model ayarlarını kullanır.

Lab klonunu güncelledikten sonra aynı kurulum komutunu tekrarla. Kurucu seçili araçların dosyalarını proje kökündeki `.engineering-skills-lab.json` kaydıyla karşılaştırır. Aynı adlı mevcut roller, komutlar veya yerel düzenlemelerle çakışırsa yolları bildirir. Kurulumu Git ile paylaşırken bu kaydı da ekle.

**Teslim sırası:** Product Owner + Mimar → Developer → Reviewer → Tester → zorunlu CI (tanımlıysa) → Product Owner son kabulü. Bağımsız geliştirme görevleri paralel ilerleyebilir. Birleşik adayın incelemesi, bağımsız testi ve CI kontrolleri aynı commit üzerinde sırayla yürütülür.

Ana ajan Product Owner olarak iş kaydını açar, planı kullanıcıyla hazırlar, görevleri ve düzeltmeleri yönetir. Kodun ve entegrasyonun sahibi Developer, testlerin sahibi Tester, kod incelemesinin sahibi Reviewer’dır. Ana ajan bu işleri devralmaz. Tester’ın kanıtları ile Reviewer’ın mimari görüş içeren raporunu değerlendirir. Son kararı verir ve kabul ettiği işi kapatır. Her planlamada önce Mimar’ın görüşünü alır, ardından planı netleştirip işi alt görevlere böler. Mimar, Developer, Tester ve Reviewer rolleri programlama dili ve teknoloji yığınından bağımsızdır.

## Rol modelleri

Codex’te ana oturumu `gpt-6.2-astra` ve `medium` reasoning effort ile başlat. Ana ajan Mimar için `gpt-6.2-sol` / `medium`, Developer, Tester ve Reviewer için `gpt-6.1-terra` / `low` seçer. Rol dosyası tek başına çalışan oturumun modelini değiştirmez.

## Fazlar ve iş kayıtları

Hedef projede `docs/plan.md` ürün roadmap’idir. Her fazın hedefi ve bitiş ölçütü buradadır. Fazın bağlantısını izleyerek `docs/tasks.md` içindeki ana işlere, oradan her işin planına ve detay görevlerine ulaşabilirsin.

- Yeni feature örneği: `docs/features/F-012-rezervasyon-iptali/`. Ana ajan kullanıcıyla planı hazırlar, Mimar’a danışır ve ardından işin `tasks.md` dosyasına detay görevleri yazar.
- Açık feature kabul kriterini karşılamıyorsa aynı dizindeki görev yeniden açılır. Kabul edilmiş feature’da sonradan bildirilen hata için örneğin `docs/fixes/FIX-003-iptal-sonrasi-oda-dolu/` açılır. Fix’in planı kaynak feature’a bağlanır ve ana listede kendi teslim fazında izlenir.
- Her işin `teslim-kaydi.md` dosyasında kanıtlar, ana ajanın devir notu ve son kabul kararı bulunur. Eski işlerin bağlantıları mevcut dosyalarına verilir. [Teslim kaydı şablonu](agents/skills/agent-sdlc/assets/teslim-kaydi.md)

## Mimari belgeler

Mimar, hedef projenin bileşenlerini ve veri akışını `docs/architecture/README.md` içinde özetler. Bu dosyadaki karar dizini, durumlarıyla birlikte `docs/architecture/adr/` altındaki kayıtlara bağlanır. Feature ve fix planları ilgili karara bağlantı verir. Yeni bir karar eskisinin yerini aldığında her iki kayıttan da diğerine ulaşılabilir.
