# Holat (2026-12-16)

## Tayyor
- Sayt v2: 60-30-10 ranglar, AI yordamchi, shifokor paneli, admin shifokorlar bo'limi, yo'riqnoma sahifasi.
- Ovoz: 22 ta gap G'ayratbek ovozida ("O'zbekcha Gapir" ilovasi, `python video/ovoz_api.py gayratbek`).
- 3 ta video: `public/assets/video/{bemor,admin,shifokor}.mp4` (53-56 s, ~2 MB).
- GitHub: https://github.com/Programmerbloguz/aqlli-dent (public, `data/` yuklanmagan).
- Rasmlar (Gemini): klinika.jpg, skaner.jpg.

## Qolgan
- Rasmlar: bolalar.jpg + 4 ta shifokor (doc-*.jpg). Gemini'da yaratilgan, brauzer "Saqlash" oynasi orqali
  `aqlli_dent_rasmlar.bin` bo'lib Downloads'ga tushadi, keyin papkaga ochiladi.
- Zip: rasmlar qo'shilgach `aqlli-dent.zip` yasab, GitHub'ga ikkinchi commit.

## Videoni qayta yig'ish
    python video/suratlar.py      # kadrlar (server 8775 da ishlab turishi kerak)
    python video/yigish.py        # video (ovoz_gayratbek papkasidan)
