# Həftə 2 Hesabatı — Çirkli Datanın Təmizlənməsi

**Tələbə:** Elmar Zeynalov · **Tələbə ID:** `M2026201218` (generator ID: `2026201218`) · **Qrup:** M656a  
**Mühit:** Python 3.12.7 (`pandas 3.1.2`, `polars 2.2.0`, `pyarrow 26.0.1`)

## 1. İlkin Tanıma və 3 Şübhəli Məqam
`python gen_w2.py 2026201218` ilə yaradılmış xam fayllar:
- `customers_2026201218.jsonl`: **`2,239` sətir × 4 sütun**
- `orders_2026201218.csv`: **`61,602` sətir × 5 sütun**

**İlk baxışda aşkarlanan 3 şübhəli məqam:**
1. **`city` və `status` uyğunsuzluğu:** 4 şəhər əvəzinə `11` fərqli yazılış (`Bakı`, `BAKU`, `baki`, ` Bakı `, `GANJA`, `Gence` və s.) və `Completed` / `completed` hərf registr fərqi (`15,399` xam sətir).
2. **Ədədi olmayan, mənfi və ekstremal `amount` dəyərləri:** `amount` sütunu `183` ədəd `"N/A"` dəyərinə görə mətn (`str`) kimi oxundu; ədədə çevrildikdə `290` mənfi məbləğ və `p99.7 = 401.14`-dən `140,785.00`-ə sıçrayan anomal dəyərlər göründü.
3. **Dublikat ID-lər və gələcək tarixlər:** `21` təkrarlanan `customer_id`, `384` təkrarlanan `order_id` və `126` ədəd `15.03.2027` gələcək tarixi aşkarlandı.

## 2. Altı Keyfiyyət Ölçüsü və Başlanğıc → Son Sətir Sayları
Bütün addımlar [cleaning_log.csv](cleaning_log.csv) faylında qeyd olunub:
- **Müştərilər:** `2,239` → **`2,218`** (`-21` dublikat)
- **Sifarişlər:** `61,602` → **`59,666`** (cəmi `-1,936` sətir; onlardan tamamlanmış: **`29,736`**)

| Keyfiyyət ölçüsü | Tapılan problem | Təsir edən sətir | Tətbiq olunan əməliyyat |
|---|---|---:|---|
| **Unikallıq** | Təkrarlanan `customer_id` / `order_id` | `21` / `384` | Dublikat sətirlər silindi |
| **Ardıcıllıq** | `city` variantları / `phone` formatları / `status` registri | `1,329` / `1,498` / `15,319` | Standart ad, `+994 XX XXXXXXX` və kiçik hərfə çevrildi |
| **Tamlıq** | Boş `email` (müştərilər) / `"N/A"` `amount` / yetim sifarişlər (`left_only`) | `88` / `182` / `819` | `88` müştəri saxlanıldı; `182` `"N/A"` və `819` yetim sifariş silindi |
| **Düzgünlük** | Mənfi məbləğ (`amount <= 0`) | `289` | Keçərsiz sifarişlər kimi silindi |
| **Vaxtında olma** | Gələcək tarix (`15.03.2027 > 2026-12-31`) | `125` | Sistem tarix xətası kimi silindi |
| **Dəqiqlik** | 500× şişirdilmiş ekstremal outlier (`amount > 1200`) | `137` | Xətalı məbləğlər kimi silindi |

**Outlier-lərin silinmə əsası:** Normal sifariş məbləğləri sağa meyilli loq-normal paylanma izləyir (`median = 33.45`, `p99 = 225.74`, ən böyük normal dəyər `1,132.35`). Bundan sonra kəskin boşluq yaranır və `1,285.00`, `1,340.00`, `2,065.00` ... `140,785.00` aralığında 500× vurulmuş (`5.0`-ın misli) `137` xətalı sətir başlayır. `amount <= 1200` qaydası həmin `137` xətalı qeydi təmizləyir, eyni zamanda kor-koranə `Q3 + 1.5×IQR` metodunun səhvən kəsəcəyi minlərlə real yüksək məbləğli sifarişi qoruyur.

## 3. Birləşdirmə və Analitik Nəticələr
- **Yetim sifarişlər (`validate="many_to_one"`, `indicator=True`):** Müştəri cədvəli əvvəlcə deduplikasiya edildi (`2,218` unikal `customer_id`). Birləşdirmədə **`819` sifarişin** müştərisi tapılmadı (`left_only`, tamamlanmış gəlir payı `18,568.56`). Şəhər atributu məlum olmadığı üçün bu sətirlər şəhər analitikasından çıxarıldı və jurnalda qeyd olundu.
- **4(b) 1-ci və 2-ci sifariş arasındakı günlərin medianası:** Bütün etibarlı sifarişlər üzrə **`9.0` gün** (yalnız tamamlanmış sifarişlər üzrə **`18.0` gün**).
- **4(c) Ən yüksək gəlir:** Ən yüksək gəlirli ay **12-ci ay (`115,866.03`)**, ən yüksək gəlirli şəhər **Bakı (`352,321.46`)**, ən yüksək `(şəhər, ay)` xanası **Sumqayıt, 02-ci ay (`32,046.51`)**. Ümumi təmiz tamamlanmış gəlir: **`1,352,620.52`**.

### 4(a) Şəhər × Ay Gəlir Pivot Cədvəli (yalnız tamamlanmış sifarişlər)

| Şəhər | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Bakı** | 29,237.28 | 30,815.60 | 28,431.63 | 29,363.97 | 28,321.30 | 26,071.73 | 28,929.32 | 30,407.22 | 29,458.81 | 31,899.25 | 30,635.47 | 28,749.88 |
| **Gəncə** | 25,138.54 | 25,228.04 | 27,477.00 | 27,048.60 | 26,382.02 | 23,859.33 | 27,699.21 | 29,658.04 | 24,872.10 | 25,845.71 | 25,928.86 | 27,039.26 |
| **Lənkəran** | 25,886.84 | 25,955.47 | 27,879.31 | 29,421.25 | 27,550.48 | 29,592.95 | 28,677.19 | 27,278.61 | 28,847.87 | 25,244.32 | 25,473.89 | 30,726.51 |
| **Sumqayıt** | 28,500.40 | 32,046.51 | 30,349.47 | 29,941.63 | 27,772.83 | 30,387.07 | 26,137.26 | 27,937.11 | 30,299.04 | 28,584.48 | 30,281.48 | 29,350.38 |

## 4. `pandas` vs `Polars Lazy API` (3 ölçmənin ortası)
- **`pandas` orta müddəti:** `0.2319 s`
- **`Polars Lazy API` orta müddəti:** `0.0611 s` (**`3.79×` daha sürətli**)
- **Eynilik yoxlaması:** Bütün `48` xanada qəpik dəqiqliyi ilə **100% eyni** (`maks fərq = 1.82e-11`).

```text
SORT BY [col("city"), col("month")]
  AGGREGATE[maintain_order: false] [col("amount").sum().alias("revenue")] BY [col("city"), col("month")]
    INNER JOIN ON [col("customer_id")]
      LEFT: FILTER (amount > 0 & amount <= 1200 & order_date <= 2026-12-31 & status == "completed")
            <- UNIQUE(order_id) <- Csv SCAN [orders_2026201218.csv] (PROJECT 5/5)
      RIGHT: replace_strict(CITY_MAP) <- UNIQUE(customer_id)
             <- NDJson SCAN [customers_2026201218.jsonl] (PROJECT 2/4 COLUMNS)
```

## 5. Sınanılmış Maraqlı Məsləhətlər
- **`df.sample(15, random_state=1)`:** İlk sətirlər təmiz görünsə də, təsadüfi nümunə dərhal `Sumgait`, `GANJA`, `BAKU`, `Completed` və müxtəlif telefon formatlarını üzə çıxardı.
- **`unicodedata.normalize("NFC", s)`:** Bütün şəhər adlarının artıq NFC formasında olduğu (`non_nfc = []`, `'Bakı'` → `b'Bak\xc4\xb1'`) yoxlanıldı və normallaşdırma pipeline-a qoruyucu addım kimi əlavə edildi.
- **`lf.explain(optimized=True)`:** Polars optimallaşdırıcısı müştəri JSONL faylından yalnız `2/4` sütunu (`customer_id`, `city`) oxuyub (`projection pushdown`) və `INNER JOIN`-dən əvvəl filtrləmə (`predicate pushdown`) tətbiq etdi.
- **Müştəri dublikatlarının gəlirə təsiri (Maraqlı sual):** `customers` cədvəlindəki `21` dublikat sətir silinmədən birləşdirilsəydi, tamamlanmış gəlir `1,352,620.52` əvəzinə `1,366,382.39` çıxaraq **`+13,761.87` (`+1.02%`)** süni şəkildə şişərdi.
