# Süni İntellektdən İstifadə (AI_USAGE.md) — Həftə 2

**Tələbə:** Elmar Zeynalov (`M2026201218`)

- **İstifadə olunan alət:** Antigravity AI köməkçisi.
- **Harada istifadə olundu:**
  - Profil (`profile_data.py`), mərhələli təmizləmə (`clean_pipeline.py`), birləşdirmə/analitika (`analytics.py`) və Polars Lazy API (`polars_pipeline.py`) modullarının təmiz strukturlaşdırılması.
  - `REPORT.md` və `DECISIONS.md` fayllarının tərtibatı.
- **Necə yoxlanıldı və təsdiqləndi:**
  - Bütün skriptlər lokal olaraq `2026201218` fərdi datası üzərində icra edilib, hər təmizləmə addımının sətir fərqləri `cleaning_log.csv`-də təsdiqlənib (`61,602 - 1,936 = 59,666`).
  - `pandas` və `Polars Lazy API` nəticələrinin bütün 48 `(şəhər, ay)` xanasında qəpik dəqiqliyi ilə eyni olduğu yoxlanılıb (`maks fərq = 1.82e-11`).
  - Şifahi müdafiədə istənilən təmizləmə qaydasını (məs. outlier həddi, mənfi məbləğ və ya yetim sifariş siyasəti) yerində dəyişib yeni sətir sayını və gəlir fərqini izah edə bilərəm.
