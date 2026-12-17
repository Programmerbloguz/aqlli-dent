# Holat (2026-12-16)

## Tayyor
- Sayt v2: 60-30-10 ranglar, AI yordamchi, shifokor paneli, admin shifokorlar bo'limi, yo'riqnoma sahifasi.
- Rasmlar (Gemini): klinika, 3D skaner, bolalar xonasi, 4 ta shifokor (AI chizgan, namuna).
- Ovoz: 22 ta gap G'ayratbek ovozida ("O'zbekcha Gapir" ilovasi, `python video/ovoz_api.py gayratbek`).
- 3 ta video: `public/assets/video/{bemor,admin,shifokor}.mp4` (53-56 s, ~2 MB).
- GitHub: https://github.com/Programmerbloguz/aqlli-dent (public, `data/` yuklanmagan), zip: `aqlli-dent.zip`.

## Doimiy havola (GitHub Pages, demo rejim)
- https://programmerbloguz.github.io/aqlli-dent/  (gh-pages branchi = public/ papkasi)
- Demo akkauntlar: admin +998900000000 / admin2026, shifokor +998900000011 / shifokor2026, bemor +998901234567 / bemor2026.
- public/ o'zgarsa, saytni yangilash:
      git subtree split --prefix public -b gh-pages && git push origin gh-pages --force

## Ishga tushirishdan oldin
- Shifokor ismlari, rasmlari, sharhlar, telefon va manzil: haqiqiy ma'lumot bilan almashtiring.
- Gemini AI uchun bepul kalitni `data/ai_kalit.txt` ga yozing (README'da).

## Videoni qayta yig'ish
    python video/suratlar.py      # kadrlar (server 8775 da ishlab turishi kerak)
    python video/yigish.py        # video (ovoz_gayratbek papkasidan)
