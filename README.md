# Aqlli Dent: stomatologiya markazi sayti

## Saytni ochish (doim ishlaydi)

### 👉 https://programmerbloguz.github.io/aqlli-dent/

Hech narsa o'rnatish shart emas: havolani kompyuter yoki telefonda oching.

## Tayyor akkauntlar (login va parol)

| Kim | Telefon (login) | Parol | Kirgandan keyin ochiladi |
|---|---|---|---|
| **Administrator** | `+998 90 000 00 00` | `admin2026` | Admin panel |
| **Shifokor** (Dilnoza Karimova, ortodont) | `+998 90 000 00 11` | `shifokor2026` | Shifokor paneli |
| **Bemor** (Aziza Karimova) | `+998 90 123 45 67` | `bemor2026` | Bemor kabineti |

Boshqa shifokorlar: `+998 90 000 00 12` (Sardor), `…13` (Jasur), `…14` (Malika). Parol hammasida `shifokor2026`.

**Qanday kiriladi:** saytning yuqori o'ng burchagidagi **"Kirish"** tugmasini bosing. Kirish sahifasidagi sariq
**"Demo akkauntlar"** blokidan kerakli rolni bosing: telefon va parol o'zi yoziladi. Keyin **"Kirish"** tugmasini bosing.
Sahifa rolga qarab o'zi admin paneli, shifokor paneli yoki bemor kabinetiga o'tadi.
Chiqish uchun chap pastdagi **"Chiqish"** tugmasi bor.

Yangi bemor bo'lib sinash ham mumkin: "Ro'yxatdan o'tish" yorlig'ida ism, istalgan `+998` raqam va 6+ belgili parol yozing.

## Nimalarni tekshirish mumkin: 5 daqiqalik yo'l

1. **Bosh sahifa.** Tish xaritasida tishni bosing: u belgilanadi va qabul formasiga qo'shiladi.
2. **AI yordamchi.** "AI yordamchi" bo'limida shikoyat yozing (masalan, *"yuzim shishdi"* yoki
   *"bolamning sut tishi qoraygan"*) yoki tayyor misolni bosing. "AI tahlil qilsin" tugmasi qaysi xizmat kerakligini,
   qanchalik tez kelish kerakligini (shoshilinch, tez orada yoki rejali), maslahatlarni va mos shifokorni ko'rsatadi.
   "Shu bilan yozilish" tugmasi natijani qabul formasiga o'tkazadi.
3. **Narx kalkulyatori.** "Xizmatlar va narxlar" bo'limida xizmatlarni belgilang, jami narx darhol hisoblanadi.
4. **Onlayn qabul.** "Qabulga yozilish" formasida xizmat, shifokor, kun va bo'sh vaqtni tanlang. Band vaqtlar o'chiq turadi.
   Bir vaqtga ikki marta yozilib bo'lmaydi.
5. **Bemor kabineti** (`bemor2026`): yaqin qabullar, tarix, qabulni bekor qilish va shifokor yozgan xulosa.
6. **Shifokor paneli** (`shifokor2026`): bugungi navbat, bemor shikoyati va AI tahlili ko'rinadi. Tashxis va reja yozing,
   **"AI bilan tushuntirish yozish"** tugmasi bemorga oddiy tilda xulosa tayyorlaydi. **"Saqlash"** tugmasidan keyin
   xulosa bemor kabinetida chiqadi. "Haftalik jadval"da keyingi 7 kun ko'rinadi.
7. **Admin panel** (`admin2026`):
   - **Umumiy holat:** bugungi qabullar, yangi so'rovlar, bemorlar soni, oylik tushum, 7 kunlik grafik,
     har bir shifokorning bandligi.
   - **Qabullar:** holatni o'zgartirish (yangi, tasdiqlandi, bajarildi, bekor), boshqa shifokorga o'tkazish, qidiruv va filtr.
   - **Bemorlar:** ro'yxat va qidiruv.
   - **Shifokorlar:** yangi shifokor akkaunti ochish.
   - **Xizmatlar va narxlar:** narx yoki nomni o'zgartirib saqlang, bosh sahifada darhol yangilanadi.
8. **Video yo'riqnoma** (menyuda "Yo'riqnoma"): bemor, admin va shifokor uchun 3 ta video, o'zbekcha ovoz bilan.

Rollarni tekshirish: bemor bo'lib admin paneli manzilini ochsangiz, sayt ruxsat bermaydi va o'z sahifangizga qaytaradi.

## Demo rejim haqida

GitHub Pages faqat sahifalarni ko'rsatadi, server dasturini ishlatmaydi. Shuning uchun GitHub'dagi saytda
`assets/demo.js` serverning o'rnini bosadi: barcha ma'lumotlar (qabullar, bemorlar, narxlar) **shu brauzerning o'zida** saqlanadi.
Shuning uchun boshqa kompyuterda boshqa odam qilgan o'zgarishlar ko'rinmaydi.

Hammasini boshlang'ich holatga qaytarish uchun kirish sahifasidagi **"Demo ma'lumotlarni boshidan tiklash"** havolasini bosing.

## Haqiqiy server bilan ishga tushirish (kompyuterda)

    python server.py

Keyin brauzerda http://127.0.0.1:8775 manzilini oching. Python standart kutubxonasining o'zi yetadi, paket o'rnatish shart emas.
Ma'lumotlar SQLite bazasida (`data/klinika.db`) saqlanadi, parollar PBKDF2 bilan shifrlanadi.
Bu rejimda admin va shifokor parollari birinchi ishga tushishda tasodifiy yaratiladi va `data/admin_sozlama.json` fayliga yoziladi.
`data/` papkasi GitHub'ga yuklanmaydi.

**AI:** kalit bo'lmasa, klinika qoidalari asosidagi tahlil ishlaydi. Gemini bilan ishlatish uchun bepul kalitni
https://aistudio.google.com/apikey dan olib, `data/ai_kalit.txt` fayliga yozing.

## Tuzilma

| Fayl | Vazifasi |
|---|---|
| `server.py` | Python server: API, sessiyalar, rollar, qabul band-bo'shligi, AI tahlil |
| `public/index.html` | Bosh sahifa |
| `public/kirish.html` | Kirish va ro'yxatdan o'tish |
| `public/kabinet.html` | Bemor kabineti |
| `public/shifokor.html` | Shifokor paneli |
| `public/admin.html` | Admin panel |
| `public/yoriqnoma.html` | Video yo'riqnoma |
| `public/assets/demo.js` | GitHub Pages uchun brauzer ichidagi demo server |
| `video/` | Videolar ssenariysi va ularni yig'ish skriptlari |
| `aqlli-dent.zip` | Butun loyiha bitta arxivda |

Dizayn 60-30-10 qoidasiga asoslangan: 60% oq fon, 30% to'q dengiz-yashil, 10% limon rang (faqat asosiy tugmalar).

> Shifokorlar ismlari, rasmlari (AI bilan chizilgan) va sharhlar namuna. Haqiqiy klinika uchun almashtiriladi.
