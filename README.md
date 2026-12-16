# Aqlli Dent — stomatologiya markazi sayti

Bemor, shifokor va administrator uchun to'liq sayt: onlayn qabul, AI yordamchi, shifokor paneli va admin panel.
Faqat Python standart kutubxonasi (paket o'rnatish shart emas), baza: SQLite.

## Ishga tushirish
    python server.py
Keyin brauzerda: http://127.0.0.1:8775

## Sahifalar
- `/`           bosh sahifa: interaktiv tish xaritasi, AI yordamchi, narx kalkulyatori, oldin/keyin, onlayn qabul
- `/kirish`     kirish va ro'yxatdan o'tish (telefon + parol)
- `/kabinet`    bemor: yaqin qabullar, tarix, bekor qilish, shifokor xulosasi
- `/shifokor`   shifokor: kunlik navbat, AI tahlili, tashxis va reja, bemorga oddiy tilda xulosa
- `/admin`      admin: statistika, qabullar, bemorlar, shifokorlar, xizmat narxlari
- `/yoriqnoma`  3 ta video yo'riqnoma (bemor, admin, shifokor)

## AI
- **AI yordamchi** (bosh sahifa): bemor shikoyatini va tanlangan tishlarni tahlil qilib, xizmat, shoshilinchlik va mos shifokorni taklif qiladi.
- **AI xulosa** (shifokor paneli): tashxis va rejani bemor tushunadigan tilga o'giradi.
- Kalit bo'lmasa, klinika qoidalari asosidagi mahalliy tahlil ishlaydi. Gemini bilan ishlatish uchun bepul kalitni
  https://aistudio.google.com/apikey dan olib, `data/ai_kalit.txt` fayliga yozing (yoki `GEMINI_API_KEY` muhit o'zgaruvchisi).

## Kirish ma'lumotlari
Birinchi ishga tushishda admin va 4 ta namuna shifokor yaratiladi, parollar `data/admin_sozlama.json` da.
`data/` papkasi repoga yuklanmaydi. Bazani noldan boshlash uchun serverni to'xtatib, `data/` papkasini o'chiring.

## Videolar
`video/` papkasida: `ssenariy.json` (matn), `ovoz_api.py` (ovoz, "O'zbekcha Gapir" ilovasi orqali),
`suratlar.py` (sayt kadrlari, Chrome headless), `yigish.py` (ffmpeg bilan video yig'ish).

## Ishga tushirishdan oldin almashtiring
- Telefon, manzil, litsenziya raqami (index.html, futer)
- Shifokorlar ismlari, rasmlari va sharhlar: hozir NAMUNA (rasmlar AI bilan chizilgan), haqiqiy ma'lumot bilan almashtiring
- Xizmat narxlari: admin panel > Xizmatlar va narxlar
- Internetga chiqarishda HTTPS orqasida (masalan, nginx yoki Cloudflare Tunnel) ishlating
