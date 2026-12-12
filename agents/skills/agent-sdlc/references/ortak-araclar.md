# Ortak araçlarla çalışma

## PO için başlangıç

İlk Mimar dahil her uzman atamasından önce, proje kökü ve atanacak worktree için aşağıdaki hazırlığı doğrula. İlk çalışmada altı aracı denetle; sonraki çalışmada mevcut kanıtı kullan ve değişen yol, oturum veya yapılandırmayı yeniden doğrula.

1. Önce yerel veri ve önbellek yollarını belirle. Aşağıdaki Git kontrolünü yap; eksik ignore kuralını ekle ve gerçek yollar için `git check-ignore --no-index` ile doğrula. Yeni worktree'lerde de aynı denetimi yap. Yerel araç verileri takipteyse kurala rağmen paylaşılabileceğini dikkate al.
2. Serena'yı hedef worktree ile etkinleştir ve doğru yolu doğrula. Context Mode'un aynı çalışma dizininden gerçek bir araç çağrısını tamamladığını kontrol et. RTK ile zararsız bir desteklenen komut çalıştır ve ölçümün kaydedildiğini kontrol et. Beads'in ana proje veritabanını doğrula; yoksa aşağıdaki yöntemle başlat. Basic Memory için proje klasörünü belirle ve kapsamlı arama ile erişimi doğrula. ccusage için yerel istemci raporunu çevrimdışı çalıştır; bu kontrol için raporun tamamını bağlama alma.
3. Eksik aktivasyonu ilgili aracın mevcut yerel komutu veya MCP bağlantısıyla tamamla, sonucu yeniden doğrula. Mevcut kullanıcı ayarlarını ve kancaları koru; yetki veya istemci yeniden başlatması gerekiyorsa engeli kısa biçimde bildir. Başarılı kontrolü, hedef yolu, kullanılan alternatif veya engeli kalite profilinin **Araçlar** bölümüne tarihli kaydet. Mevcut profilde bölüm eksikse ekle. Yalnız komutun kurulmuş olmasını aktivasyon kanıtı sayma.
4. Eksik araç için mümkün olan düzeltme denendikten sonra alternatif yöntemi açıkça kaydet. Yerel veri koruması sağlanmadıysa o çalışma dizininde görev dağıtma. Diğer erişim eksiklerinde aşağıdaki alternatifle ilerle; zorunlu bir testin kendisi çalıştırılamıyorsa sonucu teslim sözleşmesine göre açık bırak.

## Uzmanların çalışma dizini ve kanıtı

### Git'e alınmayacak yerel veriler

Kurucu proje kökündeki `.gitignore` dosyasına proje içinde kullanılan `/.rk/` dizini, Serena çalışma dizini (`/.serena/`), Beads veritabanı ve dışa aktarımları (`/.beads/`) ile Beads'in kök kilidi (`/.beads.gate.lock*`) için kurallar ekler. Kalıcı görev ve teslim bilgilerini repodaki `tasks.md` ve teslim kayıtlarında tut. Context Mode, RTK, Basic Memory ve ccusage için kullanıcı dizinindeki veriler zaten proje ağacının dışındadır. Bu araçlardan biri özel ayarla repo içinde bir önbellek veya yerel not dizini kullanıyorsa ilk planlamada gerçek yolu belirle ve yalnız o yolu projenin `.gitignore` dosyasına ekle.

İlk kullanımda ve paylaşım öncesinde `git ls-files -- .rk .serena .beads '.beads.gate.lock*'` ile zaten izlenen veya sahnelenen yerel verileri kontrol et. Özel yollar varsa onları da sorguya ekle. Sonuç varsa push'u beklet, yolları bildir ve yalnızca yerel veri olarak doğrulanan dosyaları diskte koruyarak Git takibinden çıkar. Daha önce paylaşılmış içerik için geçmişi yeniden yazmak ayrı bir karardır.

- **Serena.** Mimar, Developer ve Reviewer sembol veya referans ararken Serena oturumunu başlatır ve atamadaki worktree'nin tam yolunu proje olarak etkinleştirir. İsimleri aynı olan worktree'lerde yolu doğrular. Dil sunucusu veya MCP erişimi yoksa aynı dizinde repo aramasıyla tanımı ve çağıranları bulur.
- **RTK.** Terminal erişimi olan uzman desteklenen komutları `rtk` ile çalıştırır. Özet çıkış kodunu, hata satırını veya test sayısını belirsiz bırakıyorsa ham çıktıyı inceler. RTK yoksa komutu doğrudan çalıştırır.
- **Context Mode.** Uzun test, derleme ve aramada tam çıktıyı işin kanıt dosyasına veya CI çıktısına al. Komutun çıkış kodunu koru. Context Mode ile bu çıktıda ilk gerçek hatayı, ilgili satırları ve sonucu sorgula. Teslim raporunda aday commit, komut, sonuç ve Tester ile QA'nın erişebildiği tam kanıt yolu veya CI bağlantısı yer alsın. Context Mode yoksa aynı dosyada yerel arama yap. RTK özeti tam kanıt gereken dosyanın yerine geçmez.

## PO için görev durumu ve proje hafızası

**Beads.** Tüm worktree'ler için eşlemeyi PO, projenin ana çalışma kopyasında yürütür. Önce `bd where --json` ile kullanılan veritabanının projeye ait olduğunu doğrula. Depo henüz başlatılmamışsa bir kez `bd init --skip-hooks --skip-agents --non-interactive` çalıştır. Erişim hatasında veya başka depoya yönlendirmede önce yolu doğrula; mevcut veritabanını yeniden başlatma. MCP üzerinden işlem yaparken de hedef proje yolunu belirt.

1. Görev ve bağımlılıkları önce ilgili `tasks.md` dosyasında güncelle. Her Lab görevinin dış referansı iş ve görev kimliğini birlikte içerir, örneğin `lab:F-012/T3`. Aynı kimliği bütün worktree'lerde kullan.
2. `bd list --all --external-ref 'lab:F-012/T3' --json` ile kapalı kayıtlar dahil tam eşleşmeyi ara. Tek kayıt varsa onu güncelle. Başarılı sorgu boş dönerse `bd create` ile aynı `--external-ref` değerini kullanarak oluştur. Birden fazla eşleşmede kimlikleri bildir ve o görevin eşlemesini beklet. Başlığı eşleşen bağımsız bir kaydı sahiplenme. Yazma kesilirse tekrar oluşturmadan önce sorguyu yenile.
3. Bekliyor → `open`, Sürüyor ve Entegrasyona hazır → `in_progress`, Engelli → `blocked`, Tamamlandı → `closed`. Kapalı görevi yeniden açarken aynı Beads kimliğini kullan. Lab görevleri arasındaki önkoşulları görev tablosundan eşle. Bağımsız kayıtları ve onlara ait ilişkileri koru.
4. Sıradaki işi seçerken `bd ready` ve bağımlılık sorgularını kullan. Kaynak görevleri “Entegrasyona hazır” olan bir entegrasyon Beads'te hâlâ bekliyor görünebilir. Bu durumda görev tablosundaki entegrasyon koşullarını kontrol et ve sağlanıyorsa atamayı yap. Çelişkide Beads'i tablodan düzelt. Beads yoksa görev tablosuyla ilerle ve erişim döndüğünde eşle.

**Basic Memory.** İlk planlamada mevcut yerel hafıza projesi içinde yalnız bu repoya ayrılmış kararlı bir not klasörü seç. Kalite profiline hafıza projesini ve klasörü kaydet. Aynı adlı farklı repolar için ayrı klasör kullan. Tüm worktree'ler ve istemciler aynı ikiliyi kullanır. Oturum başında önceki kararları ararken örneğin `bm_search` çağrısına `project`, `path` ve `query` ver. İstemci klasör filtresi sunmuyorsa yalnızca ayrılan klasördeki sonuçları aç. Kalıcı karar veya öğrenimi ilgili ADR, plan veya teslim dosyasının repo içi bağlantısıyla yaz. Aynı karar değişirse mevcut notu güncelle. Erişim yoksa bu kaynak dosyalarını oku. Geçici görev durumunu görev tablosunda tut.

**ccusage.** Tasarruf değerlendirmesi istendiğinde ilgili dönemde `ccusage codex daily --offline` veya `ccusage opencode daily --offline` ile istemci kullanımını raporla. Proje çalışma dizininde `rtk gain -p` ile ölçülen terminal çıktısı tasarrufunu ayrı göster. Worktree veya zaman kapsamı farklıysa belirt. Ölçüm yoksa bunu bildir; istemci toplamından proje tasarrufu hesaplama.
