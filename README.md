# Engineering Skills Lab

Codex’te bu dizini proje kökü olarak aç. Rol dosyaları [agents/skills](agents/skills) klasöründedir. Codex’in kullandığı `.agents` yolu aynı klasör ağacına sembolik bağlantıyla ulaşır. Tek rol için `$mimar Bu API değişikliğini incele`, tüm ekip için `$teslim-yonet Bu özelliği bağımsız alt ajanlarla geliştir ve kabul kanıtını raporla` kullan.

Ana ajan Product Owner olarak iş kaydını açar, planı kullanıcıyla hazırlar, görevleri ve düzeltmeleri yönetir. Kodun ve entegrasyonun sahibi Developer, testlerin sahibi Tester, kod incelemesinin sahibi Reviewer’dır. Ana ajan bu işleri devralmaz. Tester’ın kanıtları ile Reviewer’ın mimari görüş içeren raporunu değerlendirir. Son kararı verir ve kabul ettiği işi kapatır. Her planlamada önce Mimar’ın görüşünü alır, ardından planı netleştirip işi alt görevlere böler. Mimar, Developer, Tester ve Reviewer rolleri programlama dili ve teknoloji yığınından bağımsızdır.

## Rol modelleri

Ana oturumu `gpt-6.2-astra` ve `medium` reasoning effort ile başlat. Ana ajan Mimar için `gpt-6.2-sol` / `medium`, Developer, Tester ve Reviewer için `gpt-6.1-terra` / `low` seçer. Rol dosyası tek başına çalışan oturumun modelini değiştirmez.

## Fazlar ve iş kayıtları

Hedef projede `docs/plan.md` ürün roadmap’idir. Her fazın hedefi ve bitiş ölçütü buradadır. Fazın bağlantısını izleyerek `docs/tasks.md` içindeki ana işlere, oradan her işin planına ve detay görevlerine ulaşabilirsin.

- Yeni feature örneği: `docs/features/F-012-rezervasyon-iptali/`. Ana ajan kullanıcıyla planı hazırlar, Mimar’a danışır ve ardından işin `tasks.md` dosyasına detay görevleri yazar.
- Açık feature kabul kriterini karşılamıyorsa aynı dizindeki görev yeniden açılır. Kabul edilmiş feature’da sonradan bildirilen hata için örneğin `docs/fixes/FIX-003-iptal-sonrasi-oda-dolu/` açılır. Fix’in planı kaynak feature’a bağlanır ve ana listede kendi teslim fazında izlenir.
- Her işin `teslim-kaydi.md` dosyasında kanıtlar, ana ajanın devir notu ve son kabul kararı bulunur. Eski işlerin bağlantıları mevcut dosyalarına verilir. [Teslim kaydı şablonu](teslim-kaydi.md)

## Mimari belgeler

Mimar, hedef projenin bileşenlerini ve veri akışını `docs/architecture/README.md` içinde özetler. Bu dosyadaki karar dizini, durumlarıyla birlikte `docs/architecture/adr/` altındaki kayıtlara bağlanır. Feature ve fix planları ilgili karara bağlantı verir. Yeni bir karar eskisinin yerini aldığında her iki kayıttan da diğerine ulaşılabilir.
