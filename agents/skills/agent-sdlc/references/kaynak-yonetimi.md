# Kaynak yönetimi — tüm roller

Tek başına çağrıldığında da uygula. PO kapsamı, tüketicileri ve geçişleri koordine eder. Atamaya mevcut ortamın mantıksal kimliğini, paylaşım sınırını, teslim adayını ve gereken kaynakları ekler. Aynı kullanıcı ve aynı Lab kökü altındaki oturumlar ortak bütçe kullanır. Kullanıcı yetkileri, veri koruma, makine sınırları ve zorunlu proje kontrolleri birlikte geçerlidir. Proje/görev sınırları daraltabilir; uyuşmazlıkta kontrolü atlama, engeli bildir.

## İşe başlama

1. **L0:** Önce kapsamı ve ilgili manifest, lock, wrapper, sürüm ve CI tanımlarını oku. Salt okuma ve dokümantasyon için SDK, Docker, emulator veya tam disk taraması başlatma. Lab araç hazırlığı için [ortak araçlar](ortak-araclar.md) geçerli.
2. **L1:** Kullanılacak aracı gerçekten gerektiğinde doğrula. Paylaşılan güncel keşif sonucunu, mevcut sistem kurulumunu, sürüm yöneticisini (FVM, mise, SDKMAN vb.), varsa yönetilen sürümü ve devam eden kurulumları kontrol et. Önce dosya ve yol kontrolü yap; sürüm sorgusu bile indirme başlatabilir. Sürüm, izin, platform, güven alanı ve eşzamanlı erişim uyumunu doğrula.
3. **L2:** Yalnız kapsamlı denetim talebinde veya disk sorununda `audit` kullan. Proje, Git nesneleri, worktree, Docker/BuildKit ve ilgili native depoları ayrı ölç. Gerektiğinde AVD/snapshot, Xcode/Simulator, Pods, SwiftPM, Playwright, paket depoları ve daemon loglarını da incele. Eski kurulumları Lab sahipliğinde varsayma.

## Paylaşım ve hata kurtarma

- Mevcut kaynağı yerinde kullan. Uyumlu salt okunur/sürüm bazlı SDK'ları paylaş. Flutter ile gelen Dart'ı tercih et. Gradle, Pub, npm/pnpm, Maven, NuGet, pip/uv, Cargo, Go ve benzerlerinde aracın desteklediği cache, kilit ve incremental build mekanizmasını kullan. Host/container veya farklı güven alanları arasında yazılabilir cache uyumunu varsayma. Kimlik bilgilerini paylaşma.
- Projeye özgü `.dart_tool`, sanal ortam, generated source ve build çıktılarını gerektiği kadar ayır. Test verisini görev/çalıştırma bazında izole et. Worktree başına `HOME`, `GRADLE_USER_HOME`, `PUB_CACHE`, SDK kopyası veya repo içinde global cache üretme. Mevcut SDK'yı yükseltme; gerekirse uygun sürümü yan yana kur.
- `clean`, `precache`, `--no-cache`, `pull`, bağımlılık yenileme veya ortam sıfırlamayı rutin çalıştırma. Eksik girdiyi belirle. İzin, sandbox, kilit, port veya ağ hatasında sahibi ve nedeni doğrula; başka dizine geçerek tekrar indirme. Aynı koşulda tekrarlama. Geçici ağ hatasında araç içi denemeleri de sayarak en fazla iki ek deneme; mümkünse kaldığı yerden devam. Denemeleri ve engeli devret.
- Yeni SDK/platform, emulator imajı, global yükseltme, ortak cache sıfırlama, toplamı 1 GB üzeri indirme veya boyutu belirsiz ağır kurulum için önce kullanıcı onayı al. Normal kilitli bağımlılıkları bütçe içinde çöz. Gerçek izolasyon istisnasında gerekçe, maliyet, sahip ve kaldırma koşulunu kaydet.

## Resource Guard v1

`G="${ENGINEERING_SKILLS_LAB_HOME:-$HOME/.engineering-skills-lab}/bin/resource-guard"`; önce `"$G" doctor` ile API 1 ve erişimi doğrula. `discover` kurulu komutları çalıştırmadan bulur. Hafif iş için Guard gerekmiyorsa başlatma. Ağır build, SDK hazırlığı ve büyük indirmede aynı kökte `run` kullan:

```sh
"$G" preflight --peak-gib 6
"$G" run --task F-012/T3 --peak-gib 6 -- ./gradlew assembleDebug
```

Bu örnekte 6 GiB yerine indirilen, açılan, ara çıktı ve artifact dahil tahmini **tepe ek** alanı gir. `--volume` ile ek mevcut hedefleri belirt; aynı kapasiteyi iki kez sayma. Docker VM kotasını ayrıca doğrula. 50/25/10 GiB başlangıç bantlarında sırasıyla normal, dikkat, düşük (<25: büyük indirmeyi beklet), kritik (<10: ağır işi durdur) politikası uygula. Yüzdesel ve mutlak tabanların büyüğünü koru. Bellek baskısı, CPU yükü ve katılmayan işlemlerin ihtiyacını da değerlendir. Çalışırken tekrar ölç; tahmin kota değildir.

`run` tek ağır işlem için münhasır rezervasyondur. Çakışmada bekleyen ajan veya başka ortam oluşturma; mevcut işlem bittikten sonra ihtiyacı ve geçerliliği yeniden değerlendir. Hedefli build dahi ağırsa aynı sınırlar geçerli. Guard dışında çalışan CI, daemon ve diğer kullanıcıları otomatik kilitlemez. Guard yoksa okuma ve hafif işlemler sürebilir; kurulum, büyük indirme ve otomatik temizliği beklet. Ağır build yalnız eşdeğer kapasite ve koordinasyon kontrolüyle yürütülebilir.

İndirme için `--download` ekle. Sadece çıktı üreten komutta `--artifact <dosya>` veya `--image <etiket>` ile birlikte `--fingerprint <64 küçük hex>` verilebilir. Aday ve bütün build girdileri üzerinden güvenilir SHA-256 üretilemiyorsa bu seçenekleri kullanma. Gerçek çıktı özeti ve parmak izi eşleştiğinde komutun tamamı atlanır; test/CI gibi yan etkileri aynı komuta bağlama. Testin çalıştığına artifact reuse ile hükmetme.

## Sahiplik

Görev kimliğiyle kaynak türü, gerçek kimlik, oluşturan, tüketiciler, paylaşım sınırı, ömür, geçerlilik ve kaldırma koşulunu yerel kaydet. Guard kendi çalıştırmalarını izler; dış kaynakların gerçek durumunu Git, Docker veya işletim sisteminden doğrula. Her aşamada bırak, devret, paylaş, gerekçeli koru veya temizle. Yeni tüketici kabul etmeden devredilen kaynağı silme. Kayıt kaybı, belirsiz sahiplik veya aktif kullanımda koru. Paylaşılan belgelere makine yolları, ortam dökümü, token veya gizli build argümanları yazma.

`"$G" resource create --kind worktree --identity <gerçek-yol-ve-oluşturma-kimliği> --task F-012/T3 --scope project` gibi kaydet. Türler: worktree, docker, artifact, service, environment, temporary. Aynı tür/kimlikle yeni tüketici `join`, eski sahip `transfer --to <clone-id>:<görev>`, tüketici ayrılırken `leave` kullanır. `retain`, `pending`, `cleaned` yalnız akıbet kaydıdır. `cleaned` için gerçek kaldırma kanıtı şart. `status` açık kayıtları, `report` ilgili clone özetini verir.

Yalnız ihtiyaç olduğunda [kalite geçişleri](kalite-gecisleri.md), [Docker](docker-yonetimi.md), [Git hijyeni](git-hijyeni.md) ve [kapanış](kapanis-temizlik.md) ayrıntılarını uygula.
