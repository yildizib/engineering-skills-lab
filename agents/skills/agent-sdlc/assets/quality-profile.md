# Proje kalite profili

- Proje/kapsam:
- Geçerli kaynaklar (AGENTS.md, repo komutları, CI ve ilgili kararlar):
- Son güncelleme ve doğrulayan Mimar:

Mevcut proje kuralları ve rol skill'lerinin asgari gereklilikleri birlikte uygulanır. Komutun nerede ve hangi ortamda yürütüldüğünü, beklenen kanıtı ve zorunlu olup olmadığını kaydet. Tanımsız veya uygulanmayan kontrolü gerekçelendir; uygulanabilir zorunlu kontrolün eksikliği engeldir.

| Kontrol | Komut veya yöntem / çalışma dizini | Ortam ve kapsam | Zorunlu / uygulanmaz (gerekçe) | Kanıt kaynağı |
|---|---|---|---|---|
| Derleme (hedefli / tam) | | | | |
| Format, lint, kullanılmayan import, tip kontrolü | | | | |
| Birim ve entegrasyon testleri | | | | |
| Regresyon ve uçtan uca kabul | | | | |
| Değişen üretim satırı kapsamı | | | En az %80 | |
| Zorunlu CI | | | | |
| Projede tanımlı güvenlik kontrolleri | | | | |
| Projede tanımlı performans kontrolleri | | | | |
| Projede tanımlı sürüm kontrolleri | | | | |

## Araçlar

- Kontrol edilen istemci ve tarih:
- Erişilebilen MCP araçları ve terminal komutları; eksik araç için kullanılacak yöntem:
- Worktree’lerin paylaşacağı Basic Memory proje adı (varsayılan main) ve bu repoya ayrılan Projects/<repo-kimliği>/ klasörü:
- Proje kökü ve worktree bazında ignore/aktivasyon doğrulaması, tarih ve kanıt:

## Model kararları
- İlk planlama PO ve yürütme PO dahil rol bazında onaylı model/effort, alternatif ve geçiş koşulları:
- İstenen ve fiilen doğrulanan profil; doğrulanamayan değer için UNKNOWN:
- Ölçülebilen token ve maliyet kapsamı, bilinmeyenler ve proje dışı istemci toplamları:

- İstemci, proje kapsamı, son kullanıcı onayı ve tarih:

| Rol | Model | Reasoning effort | Yeterlilik gerekçesi | Onaylı alternatif ve kullanım koşulu |
|---|---|---|---|---|
| PO | | | | |
| Mimar | | | | |
| Developer | | | | |
| Reviewer | | | | |
| Tester | | | | |
| QA | | | | |

- Basic Memory karar notu:

## Değişen satır kapsamı

- Diff tabanı ve adayın sabit commit kimliğinin belirlenmesi:
- Üretim dosyaları ve çalıştırılabilir eklenen/değişen satırların belirlenmesi:
- Kapsam raporu ile diff eşleştirme yöntemi ve komutu:
- Kapsam raporunda görünmeyen değişen üretim dosyalarının nasıl ele alınacağı (eksik kanıtı paydadan sessizce çıkarma):
- Yürütülen/toplam satır ve yüzde; yuvarlamadan en az %80. Payda sıfırsa gerekçeli uygulanmaz, zorunlu ölçüm yoksa eksik kanıt.

## Test ortamları ve kanıt sınırları

- Mantıksal SDK/araç sürümleri, paylaşım kapsamı, güven sınırı ve izolasyon gerekçesi:
- Kaynak profili, tepe alan tahmini, disk ve paralellik sınırları, Guard API/erişim:
- Hedefli derleme, Review sonrası tam build, platform/flavor, artifact saklama ve geçerlilik:
- CI tetikleyicileri, ön onay, sadece CI'da ölçülebilen kriterler ve Tester final:
- Kalıcı kanıt konumu, yerel veri/ignore kontrolü ve kapanış sorumlusu (özel yolları paylaşma):

- Kullanılabilir bağımsız test ortamı, veriler ve yeniden çalıştırma yöntemi:
- Simülasyon ile gerçek ortam kanıtının sınırı:
- Bilinen ortam/araç eksikleri, sorumlu ve bekleyen karar:
- Varsa sürüm düzeyinde regresyon, migrasyon, operasyonel hazırlık ve geri dönüş kanıtı gereksinimleri:
