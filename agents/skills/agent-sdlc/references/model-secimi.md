# Projeye özel model seçimi

PO, ilk uzman atamasından önce istemcinin sunabildiği model, reasoning seviyesi ve araç/alt ajan desteğini kontrol eder. Projenin teknoloji yığını, karmaşıklığı, değişikliğin riski ve bütçesi doğrultusunda her rol için yeterli en ekonomik modeli ve gereken en düşük reasoning seviyesini önerir. Model adlarından kalite veya maliyet varsayma. Varsa önceki başarılı proje teslimlerini, güncel model açıklamalarını ve ölçülen kullanım verilerini esas al. Düşük token tüketimi uğruna rolün kabul ve bağımsız doğrulama gereksinimlerini gevşetme.

| Rol | Seçim ölçütü |
|---|---|
| PO | Plan, bağımlılık, karar ve teslim koordinasyonu |
| Mimar | Mimari sınırlar ve değişikliğin riski |
| Developer | Teknoloji yığını, kod değişikliğinin kapsamı ve karmaşıklığı |
| Reviewer | Değişikliğin etkisi ve hata yakalama yeteneği |
| Tester | Kabul kriterleri, test ortamı ve davranış kapsamı |
| QA | Bağımsız kanıt değerlendirmesi ve teslim riski |

İlk kullanımda altı rol için istemci, model, desteklenen reasoning effort, yeterlilik gerekçesi ve gerekiyorsa daha karmaşık işler için alternatif profil göster. Kullanıcıdan proje düzeyinde onay al. Onay gelmeden uzman atama. Ana oturumun modeli hâlihazırda seçilmişse kontrol et ve değişiklik gerekiyorsa istemcinin desteklediği yöntemle yeni oturum açılmasını iste. Doğrudan tek rol çağrısında yalnız gereken rol için aynı prosedürü uygula.

Onaylanan tabloyu `docs/quality-profile.md` içindeki **Model kararları** bölümünde repo kimliği, istemci adı, tarih ve kullanıcı onayıyla sakla. Aynı kapsam bilgilerini hafıza notunun içinde de açıkça yaz. Aynı kararı Basic Memory'de ilgili projenin `Projects/<repo-kimliği>/` klasöründe, [hafıza kapsamı](hafiza.md) kurallarına uyarak `model-secimi` başlıklı tek notta sakla; profilin repo içi yolunu ekle. Tek rol kararı mevcut tablonun diğer satırlarını değiştirmez. Basic Memory erişilemezse kalite profili kalıcı kayıt olarak yeterlidir ve hafıza tekrar erişilebilir olduğunda onaylı kararı eşle.

Sonraki işte önce kalite profilindeki kesin proje klasöründeki `model-secimi.md` notunu `bm_read` ile doğrudan oku. Not yoksa yalnız proje kapsamına yönelik tek bir hedefli arama yap. Proje, istemci ve rol kapsamını doğrula. Geçerli istemciyi çalışan oturumun/talebin ortamından belirle; kalite profilindeki kayıtlı istemci adını mevcut oturum kimliği olarak kabul etme. Geçerli istemci doğrulanamıyorsa başka istemcinin onayını kullanma. Onaylı, mevcut ve yeterli profili yeni onay istemeden kullan. Önceden onaylanmış alternatif profilin koşulları karşılanıyorsa onu kullanıp gerekçesini atamada belirt. Yeni istemci, erişilemeyen model veya onaylanmış profillerin karşılayamadığı iş gereksinimi varsa yalnız değişen seçimi kullanıcıya sun. Açıkça onaylanmamış seçimi hafızaya onaylı olarak yazma. Her atamada gerçekten kullanılan model ve seviyeyi bildir; doğrulanamıyorsa bunu kaydet.
