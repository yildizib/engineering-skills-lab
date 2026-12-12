# Ortak mühendislik hafızası

Basic Memory'nin mevcut yerel `main` projesinde şu dört alanı kullan. Özel yapılandırma seçilmişse aynı düzeni o yerel projede uygula. Her aramada Basic Memory proje adını ve ilgili alanın yolunu belirt.

| Alan | Saklanacak bilgi |
|---|---|
| General | Dil ve proje bağımsız, doğrulanmış mimari, tasarım, test, güvenlik, DevOps ve AI mühendisliği prensipleri |
| Projects | Yalnız ilgili repo için kararlar, teknik tercihler, model onayları ve kalıcı bağlam |
| Learning | Somut hatalar, nedenleri, doğrulanan çözümler ve yeniden kullanılabilir öğrenimler |
| Research | Model, araç, kaynak ve deney karşılaştırmaları; koşullar, veriler ve sınırlamalar |

## Oturum ve atama

PO, ilk planlamada `Projects/<kararlı-repo-kimliği>/` yolunu belirler ve kalite profiline Basic Memory proje adıyla birlikte kaydeder. Aynı adlı farklı repoları ayrı kimliklerle ayır; worktree'ler aynı proje kimliğini kullanır. Var olan proje eşlemesini koru, gerekiyorsa önce mevcut notları incele ve bağlantıları koruyarak yeni düzene yerleştir. Model onayı yalnızca notun açıkça kapsadığı proje ve istemci için geçerlidir. Alt klasördeki pilot kararını üst projenin kararı sayma.

PO oturum başında bu repo için ilgili kararları arar. Onaylı model notu için proje klasöründeki `model-secimi.md` yolunu doğrudan oku. İstemci ve repo kimliği notta açık olmalıdır. Geçerli istemciyi oturum ortamından belirle; kalite profili önceki bir istemcinin tercihini saklayabilir. Her atamada uzmanlara hafıza proje adı ve proje klasörünü ilet. Uzman, görev için anlamlı anahtar sözcüklerle o projenin notlarını, ilgili General ve Learning alt alanlarını arar. Araştırma veya teknoloji seçimi gerektiğinde Research alanında ilgili önceki sonuçları bul. Bağlama yalnız iş için yararlı sonuçları getir. Örneğin `bm_search` için `project=main`, `path=General/Testing` ve göreve uygun `query` kullan. Sonuç bulunmazsa aynı sorguyu sürekli tekrarlama.

## Kayıt ve doğrulama

İş sonunda PO, kalıcı değeri olan bilgi için önce uygun alanda aynı konuyu ara. Yeni not veya mevcut not güncellemesinde kapsam, kaynak (repo içi ADR/plan/teslim bağlantısı veya erişilebilir araştırma kaynağı), tarih ve doğrulama durumunu kaydet. Proje deneyimini Learning'e, araştırma bulgusunu Research'e yaz. Genel ilkeye dönüşmesini destekleyen doğrulama varsa General'da tek bir genel not oluştur veya güncelle. İlgili proje ve kaynak notlarından bu nota ilişki bağlantısı ver. Ölçülen sonuçları deney koşulları ve sınırlamalarıyla sakla. Proje kararını başka projeye taşımadan önce o proje için geçerliliğini değerlendir.

Geçici görev durumu `tasks.md` ve Beads eşlemesinde, kanıtlar repo teslim kayıtlarında kalır. Gizli değerleri veya ham oturum ve test dökümlerini hafızaya kopyalama. Model tercihlerinde proje/istemci kapsamı ve kullanıcı onayı aranır. Basic Memory erişilemezse ilgili repo kayıtlarıyla devam et, yeniden erişim sağlandığında kalıcı kararları eşle.
