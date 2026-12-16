# Aqlli Dent: ish holati (2026-12-16)

## Tayyor
- 60-30-10 ranglar: 60% oq fon, 30% to'q dengiz-yashil, 10% limon (tugmalar, tanlangan holat)
- AI yordamchi (bosh sahifa, #ai): shikoyat + tish xaritasi -> xizmat, shoshilinchlik, shifokor; natija qabulga tushadi.
  Gemini kaliti `data/ai_kalit.txt` ga yozilsa Gemini ishlaydi, bo'lmasa qoidaviy tahlil.
- Shifokor roli: `/shifokor` paneli (navbat, tashxis, reja, "AI bilan tushuntirish", bajarildi), 4 shifokor akkaunti
  (parollar `data/admin_sozlama.json` da). Bemor kabinetida shifokor xulosasi ko'rinadi.
- Admin: shifokorlar bo'limi, qabulni shifokorga o'tkazish, shifokor bandligi, xizmat yo'nalishi.
- Qabul: shifokor tanlash, bo'sh vaqt shifokorlar bo'yicha hisoblanadi.
- `/yoriqnoma` sahifasi (3 video uchun joy), galereya va shifokor rasmlari uchun joylar.
- Video ssenariylari: `video/ssenariy.json`, ovoz skripti: `video/ovoz_batch.py`.

## Qolgan
1. Rasmlar (Gemini, limit 13:25 da ochiladi): `public/assets/img/` ga
   klinika.jpg, skaner.jpg, bolalar.jpg, doc-dilnoza.jpg, doc-sardor.jpg, doc-jasur.jpg, doc-malika.jpg
2. Ovoz: alohida model yuklash GPU xotirasiga sig'madi (4 GB). "O'zbekcha Gapir" ilovasi
   http://127.0.0.1:8790 da ishlab turibdi: uning `/api/tts` orqali ssenariy gaplarini generatsiya qilish kerak.
3. Ekran yozuvi (Chrome headless) + ovoz -> public/assets/video/{bemor,admin,shifokor}.mp4
4. Zip + GitHub (public repo, brauzer orqali). `data/` papkasini YUKLAMASLIK kerak (parollar bor).
