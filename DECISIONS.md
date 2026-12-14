# Qərar Jurnalı (DECISIONS.md) — Həftə 2

**Tələbə:** Elmar Zeynalov (`M2026201218`)

## Qərar 1: `"N/A"` (`182`) və mənfi (`289`) məbləğli sifarişlərin silinməsi
- **Seçilən yanaşma:** `amount` dəyəri `"N/A"` və ya `<= 0` olan cəmi `471` sifarişi silmək.
- **Rədd edilən alternativlər:** `"N/A"` dəyərlərini median (`33.45`) ilə doldurmaq; mənfi məbləğləri `abs()` ilə müsbətə çevirmək.
- **Səbəb (öz datamıza istinadla):** Bu sətirlər deduplikasiyadan sonra datanın cəmi `0.77%`-ni (`471 / 61,218`) təşkil edir. Mənfi məbləğin geri qaytarma yoxsa işarə xətası olduğu mənbədə təsdiqlənmədiyi üçün `abs()` gəliri süni artıra bilər, medianla doldurma isə şəhər×ay gəlir paylanmasını təhrif edərdi.

## Qərar 2: Boş `email`-li (`88`) müştərilərin saxlanılması
- **Seçilən yanaşma:** `email` sütunu `null` olan `88` müştərini cədvəldə saxlamaq (yalnız jurnalda qeyd etmək).
- **Rədd edilən alternativ:** `customers.dropna(subset=["email"])` ilə bu müştəriləri silmək.
- **Səbəb (öz datamıza istinadla):** Şəhər×ay gəlir və təkrar sifariş analizində `email` istifadə olunmur; `88` müştərini (`3.97%`) silmək onların `~2,400` etibarlı sifarişini süni şəkildə yetim (orphan) vəziyyətinə salaraq ciddi məlumat itkisinə yol açardı.

## Qərar 3: 500× ekstremal outlier-lərin (`137`) `amount <= 1200` həddi ilə silinməsi
- **Seçilən yanaşma:** Paylanmadakı real boşluğa (`1,132.35` → `1,285.00`) əsasən `amount > 1200` olan `137` sətiri silmək.
- **Rədd edilən alternativlər:** Outlier-ləri saxlamaq və ya standart `Q3 + 1.5×IQR` qaydası tətbiq etmək.
- **Səbəb (öz datamıza istinadla):** Bu `137` sətir (`0.23%`) `140,785.00`-ə qədər çatır və saxlanılsa aylıq gəlir cədvəlini tamamilə pozur; digər tərəfdən, loq-normal sağa meyilli paylanmada standart `1.5×IQR` həddi (`~100`) minlərlə real yüksək məbləğli sifarişi səhvən silərdi.

## Qərar 4: Müştərisi tapılmayan `819` yetim sifarişin şəhər analitikasından çıxarılması
- **Seçilən yanaşma:** `validate="many_to_one"` və `indicator=True` ilə aşkarlanan `819` `left_only` sifarişi audit jurnalında (`cleaning_log.csv`) qeyd edib şəhər analitikasından çıxarmaq.
- **Rədd edilən alternativ:** Onları `"Naməlum"` şəhəri altında pivot cədvəlinə əlavə etmək.
- **Səbəb (öz datamıza istinadla):** `customer_id` dəyəri mövcud `1..2218` aralığından kənarda (`2219..2248`) olan bu sətirlər istinad bütövlüyü (referential integrity) pozuntusudur (`819 / 60,485 = 1.35%`); onların tamamlanmış gəlir payı (`18,568.56`) ayrıca hesabatda göstərilir, lakin 4 real şəhərin müqayisəsinə qarışdırılmır.
