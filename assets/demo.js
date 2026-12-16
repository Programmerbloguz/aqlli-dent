// Aqlli Dent — DEMO rejim (GitHub Pages). Python server o'rniga brauzer ichida ishlaydi.
// Ma'lumotlar faqat shu brauzerning localStorage'ida saqlanadi. Haqiqiy server bor joyda o'chiq turadi.
(() => {
  let flag = false;
  try { if (new URLSearchParams(location.search).has("demo")) sessionStorage.setItem("aqlli_demo_on", "1"); flag = sessionStorage.getItem("aqlli_demo_on") === "1"; } catch {}
  const on = /github\.io$/.test(location.hostname) || flag || location.protocol === "file:";
  if (!on) return;
  window.AQLLI_DEMO = true;

  const KEY = "aqlli_demo_v1", SKEY = "aqlli_demo_sid";
  const SLOTS = []; for (let h = 9; h < 20; h++) for (const m of ["00", "30"]) SLOTS.push(`${String(h).padStart(2, "0")}:${m}`);
  const STATUSES = ["yangi", "tasdiqlandi", "bajarildi", "bekor"];
  const SPECIALTIES = { ortodont: "Ortodont, elaynerlar", implant: "Implantolog, jarroh", estetik: "Estetik stomatolog, vinirlar", bolalar: "Bolalar stomatologi", umumiy: "Terapevt stomatolog" };
  const DOW = ["Yakshanba", "Dushanba", "Seshanba", "Chorshanba", "Payshanba", "Juma", "Shanba"];
  const iso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  const plus = (n) => { const d = new Date(); d.setDate(d.getDate() + n); return iso(d); };
  const now = () => Math.floor(Date.now() / 1000);

  // Ustoz va tekshiruvchilar uchun ochiq demo akkauntlar (faqat demo!)
  const DEMO_USERS = {
    admin: { phone: "+998900000000", password: "admin2026" },
    doctor: { phone: "+998900000011", password: "shifokor2026" },
    patient: { phone: "+998901234567", password: "bemor2026" },
  };
  window.AQLLI_DEMO_USERS = DEMO_USERS;

  function seed() {
    const svc = [
      ["Ko'rik va 3D-skan", "Raqamli skaner, AI-rentgen tahlili va davolash rejasi. Birinchi tashrif bepul.", 40, 0, "umumiy"],
      ["Professional gigiyena", "Ultratovush va Air Flow bilan tosh va dog'larni tozalash, ftorlash.", 60, 350000, "umumiy"],
      ["Kariyesni davolash", "Mikroskop ostida, og'riqsiz anesteziya bilan; fotopolimer plomba.", 60, 450000, "umumiy"],
      ["Kanal davolash", "Endodontiya mikroskop va apeks-lokator bilan, bitta tashrifda.", 90, 900000, "umumiy"],
      ["Implant o'rnatish", "Kompyuter shabloni bo'yicha implant, 10 yillik kafolat.", 90, 4500000, "implant"],
      ["Elaynerlar", "Breketsiz tekislash: shaffof kapalar, 3D-reja oldindan ko'rsatiladi.", 45, 12000000, "ortodont"],
      ["Tishlarni oqartirish", "Klinikada bir seansda 6-8 tonga oqartirish.", 75, 1800000, "estetik"],
      ["Vinirlar (1 tish)", "Keramik vinir; dizayn avval ekranda tasdiqlanadi.", 60, 2500000, "estetik"],
      ["Bolalar stomatologiyasi", "O'yin xonasi, yumshoq yondashuv, sut tishlarini davolash.", 40, 250000, "bolalar"],
    ].map(([name, info, minutes, price, specialty], i) => ({ id: i + 1, name, info, minutes, price, specialty, active: 1, sort: i }));
    const t = now() - 86400 * 20;
    const users = [
      { id: 1, name: "Administrator", ...DEMO_USERS.admin, role: "admin", created: t },
      { id: 2, name: "Dilnoza Karimova", phone: "+998900000011", password: "shifokor2026", role: "doctor", specialty: "ortodont", bio: "11 yil tajriba. Elaynerlar bo'yicha sertifikatlangan mutaxassis.", photo: "dilnoza", created: t },
      { id: 3, name: "Sardor Rahimov", phone: "+998900000012", password: "shifokor2026", role: "doctor", specialty: "implant", bio: "14 yil tajriba. 3000 dan ortiq implant o'rnatgan.", photo: "sardor", created: t },
      { id: 4, name: "Jasur Aliyev", phone: "+998900000013", password: "shifokor2026", role: "doctor", specialty: "estetik", bio: "9 yil tajriba. Raqamli tabassum dizayni va vinirlar.", photo: "jasur", created: t },
      { id: 5, name: "Malika Yusupova", phone: "+998900000014", password: "shifokor2026", role: "doctor", specialty: "bolalar", bio: "8 yil tajriba. Bolalar bilan o'yin orqali ishlaydi.", photo: "malika", created: t },
      { id: 6, name: "Aziza Karimova", ...DEMO_USERS.patient, role: "patient", created: t + 86400 },
      { id: 7, name: "Bobur Toshmatov", phone: "+998935554433", password: "x-demo-yopiq", role: "patient", created: t + 86400 * 3 },
    ];
    const A = (id, user_id, name, phone, service_id, doctor_id, day, time, status, extra = {}) =>
      ({ id, user_id, name, phone, service_id, doctor_id, day, time, status, note: "", teeth: "", diagnosis: "", plan: "", summary: "", ai_triage: "", created: now() - 3600 * id, ...extra });
    const appointments = [
      A(1, 6, "Aziza Karimova", "+998901234567", 3, 2, plus(-12), "10:00", "bajarildi", {
        note: "Sovuqdan og'riyapti", teeth: "36", diagnosis: "36-tish: o'rta kariyes, pulpa saqlangan.", plan: "Fotopolimer plomba qo'yildi. 6 oydan keyin ko'rik.",
        summary: "Bugun sizga \"Kariyesni davolash\" xizmati ko'rsatildi. Pastki chap tishingizdagi kichik teshik tozalandi va plomba qo'yildi, nerv sog'lom. 2 soat davomida ovqat yemang. 6 oydan keyin nazorat ko'rigiga keling." }),
      A(2, 6, "Aziza Karimova", "+998901234567", 6, 2, plus(0), "11:00", "tasdiqlandi", {
        note: "Tishlarim qiyshiq, elayner haqida maslahat kerak", ai_triage: "Elaynerlar (rejali): Tishlarni tekislash uchun ortodont 3D-skan asosida reja tuzadi." }),
      A(3, 7, "Bobur Toshmatov", "+998935554433", 6, 2, plus(0), "14:30", "yangi", { note: "Pastki tishlarim ustma-ust chiqqan", teeth: "31, 41" }),
      A(4, null, "Nilufar Ergasheva", "+998977001122", 9, 5, plus(1), "10:30", "yangi", {
        note: "Bolamning sut tishi qoraygan", ai_triage: "Bolalar stomatologiyasi (tez orada): Bolalar tishlari tez yemiriladi, erta ko'rik muhim." }),
      A(5, null, "Rustam Qodirov", "+998909998877", 5, 3, plus(2), "15:00", "tasdiqlandi", { note: "Pastki chap tomonda tish yo'q, implant qo'ymoqchiman", teeth: "46" }),
      A(6, 7, "Bobur Toshmatov", "+998935554433", 2, 4, plus(3), "09:30", "yangi", { note: "Milkim qonaydi", ai_triage: "Professional gigiyena (rejali): Milk qonashi ko'pincha tish toshi belgisi." }),
      A(7, null, "Kamola Saidova", "+998946667788", 7, 4, plus(4), "17:00", "yangi", { note: "Tishlarim sarg'aygan" }),
      A(8, null, "Jamshid Nurmatov", "+998931112244", 4, 3, plus(-3), "12:00", "bajarildi", { note: "Kechasi zirqirab og'riydi", teeth: "26" }),
    ];
    return { users, services: svc, appointments, seq: { user: 8, svc: 10, app: 9 } };
  }

  const load = () => { try { const d = JSON.parse(localStorage.getItem(KEY)); if (d && d.users) return d; } catch {} const d = seed(); save(d); return d; };
  const save = (d) => { try { localStorage.setItem(KEY, JSON.stringify(d)); } catch {} };
  const sid = { get: () => { try { return +localStorage.getItem(SKEY) || null; } catch { return null; } }, set: (v) => { try { v ? localStorage.setItem(SKEY, v) : localStorage.removeItem(SKEY); } catch {} } };
  window.aqlliDemoReset = () => { try { localStorage.removeItem(KEY); localStorage.removeItem(SKEY); } catch {} };

  class ApiErr extends Error { constructor(status, msg) { super(msg); this.status = status; } }
  const normPhone = (raw) => { let d = String(raw || "").replace(/\D/g, ""); if (d.length === 9) d = "998" + d; return d.length === 12 && d.startsWith("998") ? "+" + d : null; };
  const clean = (t, n) => String(t ?? "").trim().slice(0, n);
  const userPublic = (u) => ({ id: u.id, name: u.name, phone: u.phone, role: u.role });
  const docPublic = (u) => ({ id: u.id, name: u.name, specialty: u.specialty, specialty_name: SPECIALTIES[u.specialty] || "", bio: u.bio || "", photo: u.photo || "" });
  const rowOf = (db, a) => { const s = db.services.find((x) => x.id === a.service_id) || {}; const d = db.users.find((x) => x.id === a.doctor_id); return { ...a, service: s.name, price: s.price, doctor: d ? d.name : null }; };
  const rows = (db, f) => db.appointments.filter(f).sort((x, y) => (x.day + x.time).localeCompare(y.day + y.time)).map((a) => rowOf(db, a));
  const candidates = (db, serviceId, doctorId) => {
    if (doctorId) return db.users.filter((u) => u.id === doctorId && u.role === "doctor").map((u) => u.id);
    const spec = (db.services.find((s) => s.id === serviceId) || {}).specialty || "umumiy";
    return db.users.filter((u) => u.role === "doctor" && (spec === "umumiy" || u.specialty === spec)).map((u) => u.id);
  };
  const busy = (db, day, slot) => new Set(db.appointments.filter((a) => a.day === day && a.time === slot && a.status !== "bekor").map((a) => a.doctor_id));

  const RULES = [
    [["shish", "yiring", "isitma", "harorat", "yuzim"], "Kanal davolash", "shoshilinch", "Shish va isitma yallig'lanish (abssess) belgisi bo'lishi mumkin.", ["Bugun yoki ertaga albatta ko'rining", "Yuzga tashqaridan sovuq bosing, issiq qo'ymang", "Antibiotikni o'zingiz boshlamang"]],
    [["tun", "kechasi", "uxlay olmay", "urib", "tepib", "chidab bo'lmas", "zirqirab"], "Kanal davolash", "shoshilinch", "Kuchli va o'z-o'zidan boshlanadigan og'riq ko'pincha tish nervi (pulpit) yallig'langanini bildiradi.", ["Imkon qadar tezroq ko'rining", "Og'riq qoldiruvchini qutidagi yo'riqnoma bo'yicha ichish mumkin", "Tishga aspirin yoki spirt qo'ymang"]],
    [["sindi", "siniq", "singan", "urildi", "zarba", "tushib ketdi", "qimirlayapti"], "Ko'rik va 3D-skan", "shoshilinch", "Tish shikastlangan. Tez yordam berilsa, tishni saqlab qolish imkoni yuqori.", ["Tushgan tishni sut yoki sho'r suvda olib keling", "Ildizini ushlamang va yuvmang", "1-2 soat ichida keling"]],
    [["aql tish"], "Implant o'rnatish", "tez orada", "Aql tishi muammosi: uni olib tashlash kerakligini rentgen hal qiladi.", ["Shu hafta ko'rining", "Iliq sho'r suv bilan chayqang", "Og'iz ochilmay qolsa, kechiktirmang"]],
    [["sovuq", "issiq", "shirin", "sezuvchan", "qimirla", "qora", "teshik", "dog'"], "Kariyesni davolash", "tez orada", "Sovuq yoki shirinlikdan og'rish ko'pincha kariyes yoki emal yupqalashganini bildiradi.", ["1-2 hafta ichida ko'rining", "Sezgir tishlar uchun pasta ishlating", "Juda sovuq va shirin narsalarni kamaytiring"]],
    [["milk", "qon", "qonay", "hid", "tosh"], "Professional gigiyena", "rejali", "Milk qonashi va hid ko'pincha tish toshi va milk yallig'lanishi (gingivit) belgisi.", ["Professional tozalash yordam beradi", "Ip (floss) bilan kuniga bir marta tozalang", "Yumshoq cho'tka ishlating"]],
    [["qiyshiq", "egri", "tekis", "breket", "elayner", "tishlam"], "Elaynerlar", "rejali", "Tishlarni tekislash uchun ortodont 3D-skan asosida reja tuzadi.", ["Bepul ko'rikda natija 3D-da ko'rsatiladi", "Elaynerlar 6-18 oy davom etadi"]],
    [["sariq", "oqart", "rang", "qoraygan"], "Tishlarni oqartirish", "rejali", "Rang o'zgarishi uchun oqartirish yoki vinir mos kelishi mumkin.", ["Avval gigiyena, keyin oqartirish tavsiya qilinadi", "Choy, qahva va sigaret rangga ta'sir qiladi"]],
    [["yo'q tish", "tishim yo'q", "olib tashlangan", "protez", "implant"], "Implant o'rnatish", "rejali", "Yo'qolgan tish o'rnini implant bilan tiklash mumkin.", ["Kompyuter tomografiyasi bilan suyak hajmi tekshiriladi", "10 yillik kafolat beriladi"]],
    [["bola", "farzand", "o'g'l", "qiz", "sut tish"], "Bolalar stomatologiyasi", "tez orada", "Bolalar tishlari tez yemiriladi, erta ko'rik muhim.", ["Birinchi tashrif o'yin tarzida o'tadi", "Kechasi shirin ichimlik bermang"]],
  ];
  function localTriage(text) {
    const t = text.toLowerCase().replace(/[ʻ‘’]/g, "'");
    const order = { shoshilinch: 0, "tez orada": 1, rejali: 2 };
    const hits = RULES.filter((r) => r[0].some((k) => t.includes(k)));
    if (!hits.length) return { service: "Ko'rik va 3D-skan", urgency: "rejali", summary: "Aniq sababni 3D-skan va shifokor ko'rigi ko'rsatadi.", advice: ["Bepul ko'rikka yoziling", "Kuniga 2 marta 2 daqiqa tish yuving"] };
    hits.sort((a, b) => order[a[2]] - order[b[2]]);
    let best = hits[0];
    const child = hits.find((r) => r[1] === "Bolalar stomatologiyasi");
    if (child && best[2] !== "shoshilinch") best = [best[0], child[1], best[2], best[3] + " " + child[3], best[4]];
    const advice = [...best[4]];
    for (const ex of hits.slice(1, 2)) for (const a of ex[4].slice(0, 1)) if (!advice.includes(a)) advice.push(a);
    return { service: best[1], urgency: best[2], summary: best[3], advice: advice.slice(0, 4) };
  }

  function route(db, method, path, body, q) {
    const me = db.users.find((u) => u.id === sid.get()) || null;
    const need = (...roles) => { if (!me) throw new ApiErr(401, "Avval kabinetingizga kiring"); if (!roles.includes(me.role)) throw new ApiErr(403, "Bu bo'limga kirish huquqingiz yo'q"); };
    let m;
    if (method === "GET" && path === "/me") return { user: me ? userPublic(me) : null };
    if (method === "GET" && path === "/services") return { services: db.services.filter((s) => s.active).sort((a, b) => a.sort - b.sort || a.id - b.id) };
    if (method === "GET" && path === "/doctors") return { doctors: db.users.filter((u) => u.role === "doctor").map(docPublic) };
    if (method === "GET" && path === "/slots") {
      const c = new Set(candidates(db, +q.service_id || 0, +q.doctor_id || null));
      return { slots: SLOTS, taken: SLOTS.filter((s) => { const b = busy(db, q.day, s); return ![...c].some((x) => !b.has(x)); }) };
    }
    if (method === "POST" && path === "/ai/triage") {
      const text = clean(body.text, 600);
      if (text.length < 3) throw new ApiErr(400, "Nima bezovta qilayotganini bir-ikki gap bilan yozing");
      const r = localTriage(text);
      const active = db.services.filter((s) => s.active);
      const svc = active.find((s) => s.name === r.service) || active[0];
      const doc = svc.specialty !== "umumiy" ? db.users.find((u) => u.role === "doctor" && u.specialty === svc.specialty) : null;
      return { service_id: svc.id, service: svc.name, urgency: r.urgency, summary: r.summary, advice: r.advice, doctor: doc ? docPublic(doc) : null, source: "local" };
    }
    if (method === "POST" && path === "/register") {
      const name = clean(body.name, 80), phone = normPhone(body.phone), pw = String(body.password || "");
      if (name.length < 2) throw new ApiErr(400, "Ismingizni yozing");
      if (!phone) throw new ApiErr(400, "Telefon raqam +998 XX XXX XX XX ko'rinishida bo'lsin");
      if (pw.length < 6) throw new ApiErr(400, "Parol kamida 6 belgidan iborat bo'lsin");
      if (db.users.some((u) => u.phone === phone)) throw new ApiErr(409, "Bu raqam bilan akkaunt bor. Kirish bo'limidan kiring");
      const u = { id: db.seq.user++, name, phone, password: pw, role: "patient", created: now() };
      db.users.push(u);
      db.appointments.forEach((a) => { if (a.phone === phone && !a.user_id) a.user_id = u.id; });
      sid.set(u.id); return { user: userPublic(u) };
    }
    if (method === "POST" && path === "/login") {
      const phone = normPhone(body.phone);
      const u = phone && db.users.find((x) => x.phone === phone);
      if (!u || u.password !== String(body.password || "")) throw new ApiErr(401, "Telefon raqam yoki parol noto'g'ri");
      sid.set(u.id); return { user: userPublic(u) };
    }
    if (method === "POST" && path === "/logout") { sid.set(null); return { ok: true }; }
    if (method === "POST" && path === "/appointments") {
      const name = clean(body.name || me?.name, 80), phone = normPhone(body.phone || me?.phone);
      const day = clean(body.day, 10), slot = clean(body.time, 5), serviceId = +body.service_id, doctorId = +body.doctor_id || null;
      if (!serviceId) throw new ApiErr(400, "Xizmatni tanlang");
      if (name.length < 2) throw new ApiErr(400, "Ismingizni yozing");
      if (!phone) throw new ApiErr(400, "Telefon raqam +998 XX XXX XX XX ko'rinishida bo'lsin");
      if (!/^\d{4}-\d\d-\d\d$/.test(day)) throw new ApiErr(400, "Sanani tanlang");
      if (day < plus(0) || day > plus(60)) throw new ApiErr(400, "Bugundan boshlab 60 kun ichidagi sanani tanlang");
      if (!SLOTS.includes(slot)) throw new ApiErr(400, "Vaqtni tanlang");
      const hm = new Date().toTimeString().slice(0, 5);
      if (day === plus(0) && slot <= hm) throw new ApiErr(400, "Bu vaqt o'tib ketdi, keyingisini tanlang");
      if (!db.services.some((s) => s.id === serviceId && s.active)) throw new ApiErr(400, "Xizmatni tanlang");
      const b = busy(db, day, slot);
      const free = candidates(db, serviceId, doctorId).filter((x) => !b.has(x));
      if (!free.length) throw new ApiErr(409, "Bu vaqt hozirgina band bo'ldi. Boshqa vaqtni tanlang");
      const a = { id: db.seq.app++, user_id: me && me.role === "patient" ? me.id : null, name, phone, service_id: serviceId, doctor_id: free[0], day, time: slot,
        note: clean(body.note, 500), teeth: clean(body.teeth, 200), ai_triage: clean(body.ai_triage, 600), diagnosis: "", plan: "", summary: "", status: "yangi", created: now() };
      db.appointments.push(a);
      const [y, mo, d] = day.split("-").map(Number);
      return { appointment: { ...rowOf(db, a), weekday: DOW[new Date(y, mo - 1, d).getDay()] } };
    }
    if (method === "GET" && path === "/my/appointments") { need("patient", "admin", "doctor"); return { appointments: rows(db, (a) => a.user_id === me.id) }; }
    if (method === "POST" && (m = path.match(/^\/my\/appointments\/(\d+)\/cancel$/))) {
      need("patient", "admin", "doctor");
      const a = db.appointments.find((x) => x.id === +m[1] && x.user_id === me.id);
      if (!a) throw new ApiErr(404, "Qabul topilmadi");
      if (["bajarildi", "bekor"].includes(a.status)) throw new ApiErr(400, "Bu qabulni bekor qilib bo'lmaydi");
      a.status = "bekor"; return { ok: true };
    }
    if (path.startsWith("/doctor/")) {
      need("doctor"); const p = path.slice(7);
      if (method === "GET" && p === "/appointments") {
        const day = q.day || plus(0);
        return { appointments: rows(db, (a) => a.doctor_id === me.id && a.day === day && a.status !== "bekor"),
          week: rows(db, (a) => a.doctor_id === me.id && a.day >= plus(0) && a.day <= plus(6) && a.status !== "bekor"), doctor: docPublic(me) };
      }
      if (method === "POST" && (m = p.match(/^\/appointments\/(\d+)$/))) {
        const a = db.appointments.find((x) => x.id === +m[1] && x.doctor_id === me.id);
        if (!a) throw new ApiErr(404, "Qabul topilmadi");
        const st = body.status ?? a.status; if (!STATUSES.includes(st)) throw new ApiErr(400, "Holat noto'g'ri");
        Object.assign(a, { status: st, diagnosis: clean(body.diagnosis ?? a.diagnosis, 800), plan: clean(body.plan ?? a.plan, 800), summary: clean(body.summary ?? a.summary, 1200) });
        return { ok: true };
      }
      if (method === "POST" && p === "/ai/summary") {
        const dx = clean(body.diagnosis, 800), plan = clean(body.plan, 800), service = clean(body.service, 80);
        const parts = [`Bugun sizga "${service}" xizmati ko'rsatildi.`];
        if (dx) parts.push(`Shifokor xulosasi: ${dx.replace(/\.+$/, "")}.`);
        if (plan) parts.push(`Keyingi reja: ${plan.replace(/\.+$/, "")}.`);
        parts.push("Savol tug'ilsa, klinikaga qo'ng'iroq qiling yoki kabinetdan yangi qabulga yoziling.");
        return { text: parts.join(" "), source: "local" };
      }
    }
    if (path.startsWith("/admin/")) {
      need("admin"); const p = path.slice(6), today = plus(0);
      if (method === "GET" && p === "/stats") {
        const live = db.appointments.filter((a) => a.status !== "bekor");
        return {
          today: live.filter((a) => a.day === today).length,
          new: db.appointments.filter((a) => a.status === "yangi").length,
          patients: db.users.filter((u) => u.role === "patient").length,
          revenue: db.appointments.filter((a) => a.day.startsWith(today.slice(0, 7)) && ["tasdiqlandi", "bajarildi"].includes(a.status)).reduce((s, a) => s + ((db.services.find((x) => x.id === a.service_id) || {}).price || 0), 0),
          ai: db.appointments.filter((a) => a.ai_triage).length,
          week: Array.from({ length: 7 }, (_, i) => ({ day: plus(i), count: live.filter((a) => a.day === plus(i)).length })),
          doctors: db.users.filter((u) => u.role === "doctor").map((u) => ({ name: u.name, count: live.filter((a) => a.doctor_id === u.id && a.day >= today).length })),
        };
      }
      if (method === "GET" && p === "/appointments") {
        const qq = (q.q || "").toLowerCase();
        return { appointments: rows(db, (a) => (!STATUSES.includes(q.status) || a.status === q.status) && (!q.day || a.day === q.day) && (!q.doctor_id || a.doctor_id === +q.doctor_id) && (!qq || a.name.toLowerCase().includes(qq) || a.phone.includes(qq))) };
      }
      if (method === "POST" && (m = p.match(/^\/appointments\/(\d+)$/))) {
        const a = db.appointments.find((x) => x.id === +m[1]); if (!a) throw new ApiErr(404, "Qabul topilmadi");
        const st = body.status ?? a.status; if (!STATUSES.includes(st)) throw new ApiErr(400, "Holat noto'g'ri");
        let did = body.doctor_id ?? a.doctor_id;
        if (did) {
          did = +did; if (!db.users.some((u) => u.id === did && u.role === "doctor")) throw new ApiErr(400, "Shifokor topilmadi");
          if (did !== a.doctor_id && busy(db, a.day, a.time).has(did)) throw new ApiErr(409, "Bu shifokor shu vaqtda band");
        }
        a.status = st; a.doctor_id = did || null; return { ok: true };
      }
      if (method === "GET" && p === "/patients") {
        return { patients: db.users.filter((u) => u.role === "patient").sort((a, b) => b.created - a.created).map((u) => {
          const mine = db.appointments.filter((a) => a.user_id === u.id);
          return { id: u.id, name: u.name, phone: u.phone, created: u.created, visits: mine.length, last_day: mine.map((a) => a.day).sort().pop() || null };
        }) };
      }
      if (method === "GET" && p === "/doctors") return { doctors: db.users.filter((u) => u.role === "doctor").map((u) => ({ ...docPublic(u), phone: u.phone })), specialties: SPECIALTIES };
      if (method === "POST" && p === "/doctors") {
        const name = clean(body.name, 80), phone = normPhone(body.phone), pw = String(body.password || ""), spec = body.specialty;
        if (name.length < 2 || !phone || pw.length < 6 || !SPECIALTIES[spec]) throw new ApiErr(400, "Ism, telefon, kamida 6 belgili parol va yo'nalishni to'ldiring");
        if (db.users.some((u) => u.phone === phone)) throw new ApiErr(409, "Bu raqam bilan akkaunt bor");
        db.users.push({ id: db.seq.user++, name, phone, password: pw, role: "doctor", specialty: spec, bio: clean(body.bio, 200), photo: "", created: now() });
        return { ok: true };
      }
      if (method === "GET" && p === "/services") return { services: [...db.services].sort((a, b) => a.sort - b.sort || a.id - b.id), specialties: SPECIALTIES };
      if (method === "POST" && ((m = p.match(/^\/services\/(\d+)$/)) || p === "/services")) {
        const name = clean(body.name, 80), info = clean(body.info, 300), spec = SPECIALTIES[body.specialty] ? body.specialty : "umumiy";
        const price = Math.max(0, parseInt(body.price, 10)), minutes = Math.max(10, parseInt(body.minutes, 10));
        if (Number.isNaN(price) || Number.isNaN(minutes)) throw new ApiErr(400, "Narx va davomiylik son bo'lsin");
        if (name.length < 2) throw new ApiErr(400, "Xizmat nomini yozing");
        const fields = { name, info, price, minutes, active: body.active === false ? 0 : 1, specialty: spec };
        if (m) Object.assign(db.services.find((s) => s.id === +m[1]) || {}, fields);
        else db.services.push({ id: db.seq.svc++, sort: 999, ...fields });
        return { ok: true };
      }
    }
    throw new ApiErr(404, "Bunday manzil yo'q");
  }

  window.demoApi = async (fullPath, body) => {
    await new Promise((r) => setTimeout(r, fullPath.startsWith("/ai") || fullPath.includes("/ai/") ? 700 : 120));
    const [path, qs] = fullPath.split("?");
    const q = Object.fromEntries(new URLSearchParams(qs || ""));
    const db = load();
    const res = route(db, body === undefined ? "GET" : "POST", path, body || {}, q);
    save(db);
    return JSON.parse(JSON.stringify(res));
  };

  // Kirish sahifasida demo akkauntlar paneli
  document.addEventListener("DOMContentLoaded", () => {
    const form = document.getElementById("fLogin");
    if (!form) return;
    const box = document.createElement("div");
    box.className = "demo-box";
    box.innerHTML = `<b>Demo akkauntlar</b><p>Bosing: telefon va parol o'zi yoziladi, keyin "Kirish"ni bosing.</p>
      <div class="demo-grid">
        <button type="button" data-r="admin"><span>Administrator</span><small>+998 90 000 00 00 · admin2026</small></button>
        <button type="button" data-r="doctor"><span>Shifokor (Dilnoza)</span><small>+998 90 000 00 11 · shifokor2026</small></button>
        <button type="button" data-r="patient"><span>Bemor (Aziza)</span><small>+998 90 123 45 67 · bemor2026</small></button>
      </div>
      <button type="button" class="demo-reset">Demo ma'lumotlarni boshidan tiklash</button>`;
    form.parentNode.insertBefore(box, form);
    box.addEventListener("click", (e) => {
      const b = e.target.closest("[data-r]");
      if (b) {
        const u = DEMO_USERS[b.dataset.r];
        document.getElementById("tLogin")?.click();
        document.getElementById("lPhone").value = u.phone;
        document.getElementById("lPw").value = u.password;
        document.getElementById("lPw").focus();
      }
      if (e.target.closest(".demo-reset")) { window.aqlliDemoReset(); e.target.textContent = "Tiklandi. Sahifa yangilanmoqda"; setTimeout(() => location.reload(), 600); }
    });
  });
})();
