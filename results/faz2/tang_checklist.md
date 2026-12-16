# Tang & Zheng (2026) kontrol listesi — Jev-RAG eşlemesi

Kaynak: Lijuan Tang, Yuemeng Zheng, *Typed Decision Models: An Early Evidence Audit and
Evaluation Checklist*, arXiv:2609.32160 (Eylül 2026). 14 madde; makale sayısal eşik vermiyor,
yöntemsel öneri veriyor. "Denetim" sütunu makalenin 28 çalışmalık taramasında maddeyi karşılayan
oran (uygulanabilir olanlar içinde; boş = makale puanlamamış).

Durum: ✅ karşılanıyor · 🟡 kısmen · ❌ eksik. Tarih: 27 Kasım 2026.

| # | Madde (özet) | Denetim | Jev-RAG durumu | Kanıt | Eksik / makalede yazılacak |
|---|---|---|---|---|---|
| B1 | Sıradan bir LM'den etiket log-olasılığı baseline'ı (tercihen aynı omurga) | 5/26 | 🟡 | Blok B'de açık modellerde M1 (token logprob): Qwen3-14B, Llama-3.3-70B, gpt-oss-120b (Cerebras'ta A1/A2'de %63–68 kapsama). Clef aynı Decisions API ile açık karar modeli. `results/blockB/report.md` (ECE/Brier sütunları) | Jev'in omurgası bilinmiyor, aynı-omurga baseline'ı mümkün değil — sınırlılık. Qwen30B (Nebius) logprob döndürmüyor; M1 kapsaması rol ve model başına raporlanmalı. |
| B2 | Eşik kararı başka modele devrediyorsa ucuz üretken cascade baseline'ı | 1/5 | 🟡 | P9 (her karar yuvasında Haiku), P6 (Jev route → G-büyük). `results/blockC/report*.md` | P6'nın karşısına "her zaman küçük, `unknown` derse büyük" gibi bir LLM-cascade baseline'ı yok. Ya eklenmeli ya sınırlılık. |
| B3 | Etiketli veri varsa görev-özel model (encoder, sınıflandırıcı, probe) | 7/13 | 🟡 | Rerank: cross-encoder (P2). A5: LettuceDetect + HHEM (`results/faz1/a5_baselines.md`) — LettuceDetect claim F1 0,638 vs Jev 0,239. | A2 filtre ve A4 abstention için görev-özel model yok (ör. HotpotQA supporting-fact sınıflandırıcısı). LettuceDetect'in RAGTruth'ta eğitildiği (alan içi) belirtilmeli. |
| T1 | Modeller arası yayılımı raporla; doymuş testte eşitlik iddiası kurma | — | 🟡 | Blok B her rolde 10 modeli birlikte gösteriyor. | A1'de tüm modeller 0,87–0,95 (tavana yakın): A1'deki "eşdeğer" sonuçları doymuş test uyarısıyla verilmeli. |
| T2 | Tekrar / sıra / ifade değişikliğinde karar bazında tutarlılık | 17/26 | 🟡 | Blok D: 10 tekrar, karar değişimi %0, P std 0,003. Blok E (n=12): paraphrase ve seçenek sırası değişimi %0. Faz 0: Clef sıra testi Spearman 0,99. A3b iki seçenek sırasıyla. | Blok B'nin "Consistency and wording" tabloları boş (V1 dışında tekrar/paraphrase koşulmadı). Kanıt Jev tarafında küçük n'li; LLM'ler için yok. |
| T3 | Seçenek adı değişmezlik testi (adları takas et; nötr vs anlamlı adlar) | 1/27 | ✅ (27 Kasım) | `results/faz2/label_invariance.md`: A2 (200) ve A4 (150), Jev + Clef-Flash, 4 varyant (anlamlı, nötr A/B, ters adlar, ters sıra). Ters adlarda karar değişimi Jev A2 %6, Jev A4 %16,7, Clef A2 %20,5, Clef A4 %10. AUROC tüm varyantlarda ±0,03 içinde. | Adlar tanımların önüne geçebiliyor (özellikle Jev A4, Clef A2); sıralama korunuyor, 0,5'teki karar kayıyor. Ayrıca noul→Choice biçim değişikliği tek başına Jev A2'de %10–13 karar değiştiriyor. Sınırlılık olarak yazılmalı. |
| T4 | Veri kökeni: sentetik mi gerçek mi, gold kaynağı, benchmark modelden eski mi | — | 🟡 | Tüm veri setleri kamuya açık ve Jev'den eski (HotpotQA, 2Wiki, SciFact, SQuAD 2.0, NQ, RAGTruth). Cevapsız sorular sentetik (gold çıkarma). Sızıntı kontrolü (`results/leakage/report.md`): pasaj sayısı tek başına AUROC 1,0. | Kontaminasyon olasılığı ve gold-çıkarma yapısının yüzey ipucu taşıdığı Yöntem/Sınırlılık'ta açıkça yazılmalı. |
| R1 | Kesin model sürümü ve koşu tarihi | — | ✅ | Her satırda `model_returned` (jev-1.14-20261014); sağlayıcı/quantization `configs/model_capabilities.json`, değişiklikler `configs/provider_history.json`; run id'lerinde tarih. Clef için sağlayıcı + doğrulama tarihi. | gpt-oss sağlayıcısının role göre farklı olduğu (A1/A2 Cerebras, diğerleri DekaLLM) yazılmalı. |
| R2 | Manşet sonuçlarda GA/anlamlılık; mümkünse tekrar-koşu kararlılığı | 15/27 | ✅ | Birim bazında bootstrap GA'lar, eşdeğerlik (TOST), MDD, 58 karşılaştırmada Holm (`results/blockB/comparisons.json`). Blok C eşleştirilmiş bootstrap. | Tekrar-koşu kararlılığı yalnız Blok D (Jev). |
| R3 | Test verisini gördükten sonra seçilen prompt/eşik/baseline'ları açıkla | — | 🟡 | Blok C eşikleri dev setlerinde seçildi; 1.3 eşiği önceden kaydedilmiş kuralla (`results/faz1/abstain_preregistration.md`). | Açıklanması gerekenler: orijinal 100 soruluk Blok C setine karşı v2 ayarları yapıldı (`queries.py` notu); P4-open'da Jev eşiğinin kullanılması tasarım kararı; A5'te LettuceDetect "span" eşlemesinin manşet seçilmesi (üç varyant raporlandı); Opus/Haiku retry'ı sonuçlardan sonra eklendi. |
| C1 | Olasılık kullanılıyorsa kalibrasyon (ECE, Brier, reliability); held-out; yeniden kalibrasyon öncesi/sonrası | 13/17 | ✅ (28 Kasım) | Blok B ECE/Brier; Excel "Kalibrasyon" sayfası. `results/faz2/confidence_checks.md`: 5 katlı, birim gruplu, katman dışı Platt ve isotonic. Jev ECE: A2 0,081→0,047, A3a 0,271→0,050, A4 0,131→0,083, A5 0,205→0,022 (Platt). | Sert 0/1 çıktı veren modellerde (argmax) yeniden kalibrasyon yalnız iki değeri sınıf frekanslarına eşliyor; bu satırlar † ile işaretli ve karşılaştırılmamalı. Clef'in P4-open çöküşü bu madde altında tartışılmalı. |
| C2 | En yüksek güvenli örneklerde doğruluk, görev bazında | — | ✅ (28 Kasım) | `results/faz2/confidence_checks.md`: rol ve model başına tüm/üst %50/%20/%10 doğruluk. Jev üst %10: A2 0,99, A3a 0,75, A3b 1,00, A4 0,87, A5 0,97. 1.3'te coverage–risk ve E-AURC. | Olasılığı olmayan (argmax) modeller sıralanamadığı için tabloda yok. |
| C3 | Eşikler değerlendirme setinden ayrı veride seçilmeli / önceden sabitlenmeli; transfer testi | 7/7 | 🟡 | Dev kalibrasyonu + önceden kaydedilmiş 1.3 kuralı. | Donmuş eşiğin başka iş yüküne/modele transferi test edilmedi — tek örnek P4-open (Jev eşiği Clef'te çöküyor), bu bir transfer başarısızlığı olarak raporlanabilir. |
| C4 | Latency iddiası varsa önbellekli ve önbelleksiz; servis yeri, eşzamanlılık, doğru sonuç başına maliyet | 3/20 | ✅ | Blok C'den latency kaldırıldı (önbellek bozuyordu). Latency iddiası Blok B önbelleksiz çağrılar + Blok D (eşzamanlılık taraması, soak, burst). Blok C'de $/doğru cevap. Excel "Latency & Maliyet": yalnız önbelleksiz çağrılar. | Servis yeri (OpenRouter → TypeSafe, istemci tarafı ölçüm) metinde belirtilmeli. |

## Özet

- Karşılanan: R1, R2, T3 (27 Kasım ek koşusu), C1 ve C2 (28 Kasım, API'siz), C4.
- Kısmen: B1, B2, B3, T1, T2, T4, R3, C3 — çoğu yazımla kapanır.
- Eksik: yok. T3 27 Kasım'da koşuldu (0,07 $); sonuç karışık — bkz. tablo.

## Önerilen ek işler (öncelik sırasıyla)

1. ~~T3 deneyi~~ — yapıldı.
2. ~~C2 tablosu~~ — yapıldı. (API'siz): Blok B'deki her rol ve model için en güvenli %10/%20/%50'de doğruluk.
3. ~~C1 yeniden kalibrasyon~~ — yapıldı. (API'siz): Blok A dev loglarında Platt/isotonic, Blok B testinde öncesi/sonrası ECE.
4. **T2 genişletmesi** (ücretli): Blok B'de 50 öğede 5 tekrar + paraphrase, Jev ve 2–3 LLM.
5. Geri kalanlar Yöntem/Sınırlılık metnine yazılacak notlar.
