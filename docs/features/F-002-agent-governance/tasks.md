# F-002 — görev taslağı

[Ana iş](../../tasks.md#faz-1) · [Plan ve kriterler](plan.md) · [Devir](teslim-kaydi.md)

Roller önerilen sahiplerdir; henüz uzman atanmadı. T0 sonrası Mimar görüşüyle görev ayrımı kesinleşir. Tüm satırlar uç görevdir.

| Kimlik | Sorumlu | Ön koşul | Kriter ve bitiş kanıtı | Durum |
|---|---|---|---|---|
| T0 | PO | — | K1–K2, K9: model, Git ve hazırlık kaydı profilde; kullanıcı zorunlu netleştirme istedi, K9 ve T4 kapsamına işlendi | Tamamlandı |
| T0a | Developer | Kullanıcı istisnası | K3: altı araç ve Git hijyeni kanıtı [profilde](../../quality-profile.md); repo kökü, Beads CLI kullanılabilir | Tamamlandı |
| T1 | Mimar | T0 + T0a | K1–K9: Sol görüşü alındı. İlk tutarlılık kontrolü FAIL; bulgular ve kullanıcı takip kararları plana işlendi | Tamamlandı |
| T2 | Developer | T1 + ilgili Git yetkisi | K5: [#11](https://github.com/yildizib/engineering-skills-lab/issues/11), `feat/f-002-agent-governance`, repo kökü, taban `0262d1e`. Actions 0 workflow; koruma/ruleset 403, T10'da PR kontrolleri doğrulanacak | Tamamlandı |
| T3 | Developer | T2 | K1–K2, K8: `e8fb000` model rehberi, değiştirilebilir tablo, tekrar sormama ve maliyet kaydı; kurulum testleri geçti | Tamamlandı |
| T4 | Developer | T2 | K3–K4, K7, K9: `e8fb000` netleştirme, devir, kapasite ve ürün kabulü sözleşmeleri; hedefli kontroller geçti | Tamamlandı |
| T5 | Developer | T2 | K5–K6: Git delegasyon rehberi ve doğrudan Developer rolünde GitHub için `gh` CLI, 403 ve izin sınırları | Sürüyor |
| T6 | Developer | T3–T5 | K1–K9: `e8fb000` sonrası genişleyen K5 için plan ve rol sözleşmelerini yeni sabit adayda birleştir | Bekliyor |
| T7 | Reviewer | T6 | K1–K9: rol çelişkileri, mimari uyum ve gerekli Mimar görüşü PASS | Bekliyor |
| T8 | Developer | T7 | K1–K9: gerekli paket veya build doğrulaması ya da gerekçeli uygulanmaz | Bekliyor |
| T9 | Tester | T8 | K1–K9: değiştirilen satırın yeni oturumda tekrar sorulmadan kullanımı, yanıtsız teklif, takip sorusu/devir engeli, tarihli ön CI kararı | Bekliyor |
| T10 | Developer | T9 + yetki | K5–K6: gerekli push, `gh pr create`, `gh pr view` ve `gh pr checks` ile gerçek PR durumu, zorunlu CI bağlantıları veya uygulanmaz gerekçesi | Bekliyor |
| T11 | Tester | T10 | K1–K9: aday ve kriter bazlı final raporu | Bekliyor |
| T12 | QA | T11 | K1–K9: tek feature kalite değerlendirmesi | Bekliyor |
| T13 | PO | T12 | K7–K9: kullanıcı ihtiyacı ve kanıt eşleşmesi, kabul veya gerekçeli yeniden açma | Bekliyor |
| T14 | Developer | T13 + yetki | K5–K6: izinli merge, issue ve kaynak kapanış sonuçları | Bekliyor |
| T15 | PO | T14 | K1–K9: teslim kayıtlarını salt okuyarak kapanışı ve F-001'e devri kaydet | Bekliyor |

T3–T5 yalnız dosyaları ve teslimleri ayrılabiliyorsa paraleldir. Ortak dosyalar T6'ya aittir. T6 yalnız birleşik kanıtı bekleyen entegrasyona hazır teslimleri alabilir. T0 sonrası teknik ortam hazırlığı gerekiyorsa yetkili kurulum sorumlusu sağlar; PO çalıştırmaz.

Geçmiş: 2026-12-12 — T0: model, Git ve ilk hazırlık onayı alındı. T0a Terra low hazırlığa atandı. Mimar ve ürün geliştirmesi bu kanıttan sonra başlar.

2026-12-12 — T5/T6 `e8fb000`: kullanıcının GitHub için `gh` CLI seçimi Developer rolüne doğrudan eklenecek. Yeni aday T7 öncesi bekleniyor.

2026-12-12 — T2 tamamlandı. T3 → T4 → T5 → T6 aynı Developer'a sıralı paket, `feat/f-002-agent-governance`, repo kökü. Plan girdileri: F-002 K1–K9, profil v2 ve bağlantılı roadmap, F-001 planı ve mimari taslaklar; yalnız ilgili Markdown dosyaları, F-001 uygulaması hariç.
