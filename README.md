# Hud2 Offline Data (babakriazi)

داده‌های آفلاین جاده‌های استان‌های ایران برای اپ **Hud_2**.

## فایل نسخه

```
https://raw.githubusercontent.com/babakriazi/Hud2-Offline-Data/main/versions.json
```

هر استان یک فایل فشرده `*-roads.json.gz` دارد (مرکز هر way + name + maxspeed + highway).

## آپدیت

- خودکار: روز ۱ هر ماه (GitHub Actions)
- دستی: Actions → Update Province Extracts → Run workflow

## فرمت JSON داخل gzip

```json
{
  "v": 1,
  "province": "tehran",
  "count": 174880,
  "roads": [
    {"i": 123, "h": "primary", "n": "خیابان ...", "s": "50", "a": 35.7, "o": 51.4}
  ]
}
```

- `a` / `o` = lat / lon مرکز way
- `h` = highway
- `n` = نام
- `s` = maxspeed خام
