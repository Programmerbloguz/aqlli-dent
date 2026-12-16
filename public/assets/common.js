// Aqlli Dent — barcha sahifalar uchun umumiy yordamchilar
const api = async (path, body) => {
  if (window.AQLLI_DEMO) return window.demoApi(path, body); // GitHub Pages: brauzer ichidagi demo server
  const res = await fetch("/api" + path, {
    method: body === undefined ? "GET" : "POST",
    headers: body === undefined ? {} : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
    credentials: "same-origin",
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const err = new Error(data.error || "Server bilan aloqa yo'q. Internetni tekshirib, qayta urinib ko'ring.");
    err.status = res.status;
    throw err;
  }
  return data;
};

const som = (n) => (n === 0 ? "Bepul" : Number(n).toLocaleString("ru-RU").replace(/ |,/g, " ") + " so'm");

const MONTHS = ["yanvar", "fevral", "mart", "aprel", "may", "iyun", "iyul", "avgust", "sentyabr", "oktyabr", "noyabr", "dekabr"];
const DAYS = ["Yakshanba", "Dushanba", "Seshanba", "Chorshanba", "Payshanba", "Juma", "Shanba"];
const prettyDay = (iso) => {
  const d = new Date(iso + "T00:00:00");
  return `${d.getDate()}-${MONTHS[d.getMonth()]}, ${DAYS[d.getDay()].toLowerCase()}`;
};
const todayISO = () => {
  const d = new Date();
  d.setMinutes(d.getMinutes() - d.getTimezoneOffset());
  return d.toISOString().slice(0, 10);
};

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

function toast(text) {
  let t = document.querySelector(".toast");
  if (!t) {
    t = document.createElement("div");
    t.className = "toast";
    t.setAttribute("role", "status");
    document.body.appendChild(t);
  }
  t.textContent = text;
  t.classList.add("show");
  clearTimeout(t._h);
  t._h = setTimeout(() => t.classList.remove("show"), 2600);
}

// Telefon maydoni: +998 XX XXX XX XX
function phoneMask(input) {
  const fmt = () => {
    let d = input.value.replace(/\D/g, "");
    if (d.startsWith("998")) d = d.slice(3);
    d = d.slice(0, 9);
    const p = [d.slice(0, 2), d.slice(2, 5), d.slice(5, 7), d.slice(7, 9)].filter(Boolean);
    input.value = "+998" + (p.length ? " " + p.join(" ") : " ");
  };
  input.addEventListener("focus", () => { if (!input.value) input.value = "+998 "; });
  input.addEventListener("input", fmt);
  if (input.value) fmt();
}

// Tish yoyi (FDI raqamlash). Bosh sahifa va kirish sahifasida ishlatiladi.
const TOOTH_NAMES = {
  1: "markaziy kesuvchi tish", 2: "yon kesuvchi tish", 3: "qoziq tish", 4: "birinchi kichik oziq tish",
  5: "ikkinchi kichik oziq tish", 6: "birinchi katta oziq tish", 7: "ikkinchi katta oziq tish", 8: "aql tishi",
};
const TOOTH_W = { 1: 32, 2: 27, 3: 29, 4: 28, 5: 28, 6: 38, 7: 36, 8: 33 };
const TOOTH_D = { 1: 17, 2: 17, 3: 22, 4: 26, 5: 26, 6: 34, 7: 33, 8: 31 };
const SIDE = { 1: "yuqori o'ng", 2: "yuqori chap", 3: "pastki chap", 4: "pastki o'ng" };

function buildArch(svg, { numbers = true } = {}) {
  const NS = "http://www.w3.org/2000/svg";
  const W = 520, H = 560, cx = W / 2;
  // Ko'ruvchidan qaraganda chapdan o'ngga: bemorning o'ng tomoni chapda
  const rows = [
    { codes: [18, 17, 16, 15, 14, 13, 12, 11, 21, 22, 23, 24, 25, 26, 27, 28], cy: 262, upper: true },
    { codes: [48, 47, 46, 45, 44, 43, 42, 41, 31, 32, 33, 34, 35, 36, 37, 38], cy: 298, upper: false },
  ];
  const rx = 178, ry = 206, span = 1.42; // radian, yoyning yarmi
  const teeth = [];
  rows.forEach((row) => {
    const widths = row.codes.map((c) => TOOTH_W[c % 10] + 3);
    const total = widths.reduce((a, b) => a + b, 0);
    let acc = 0;
    row.codes.forEach((code, i) => {
      const mid = acc + widths[i] / 2;
      acc += widths[i];
      const t = (mid / total) * 2 - 1; // -1..1
      const th = t * span;
      const x = cx + rx * Math.sin(th);
      const y = row.upper ? row.cy - ry * Math.cos(th) : row.cy + ry * Math.cos(th);
      const rot = (row.upper ? th : -th) * (180 / Math.PI);
      const k = code % 10, w = TOOTH_W[k], d = TOOTH_D[k];
      const g = document.createElementNS(NS, "g");
      g.setAttribute("class", "tooth");
      g.setAttribute("transform", `translate(${x.toFixed(1)} ${y.toFixed(1)}) rotate(${rot.toFixed(1)})`);
      g.dataset.code = code;
      g.dataset.y = y.toFixed(0);
      g.setAttribute("tabindex", "0");
      g.setAttribute("role", "button");
      g.setAttribute("aria-pressed", "false");
      g.setAttribute("aria-label", `Tish ${code}: ${SIDE[Math.floor(code / 10)]} ${TOOTH_NAMES[k]}`);
      const r = document.createElementNS(NS, "rect");
      r.setAttribute("x", -w / 2); r.setAttribute("y", -d / 2);
      r.setAttribute("width", w); r.setAttribute("height", d);
      r.setAttribute("rx", k <= 2 ? d / 2 : k === 3 ? 10 : 9);
      g.appendChild(r);
      if (k >= 4) {
        const p = document.createElementNS(NS, "path");
        p.setAttribute("d", k >= 6 ? `M${-w / 4} 0H${w / 4}M0 ${-d / 4}V${d / 4}` : `M${-w / 5} 0H${w / 5}`);
        g.appendChild(p);
      }
      svg.appendChild(g);
      if (numbers) {
        const tx = document.createElementNS(NS, "text");
        const ox = cx + (rx + 34) * Math.sin(th);
        const oy = row.upper ? row.cy - (ry + 30) * Math.cos(th) : row.cy + (ry + 30) * Math.cos(th);
        tx.setAttribute("x", ox.toFixed(1)); tx.setAttribute("y", (oy + 4).toFixed(1));
        tx.setAttribute("text-anchor", "middle");
        tx.setAttribute("class", "tooth-num");
        tx.textContent = code;
        svg.appendChild(tx);
      }
      teeth.push(g);
    });
  });
  return teeth;
}

// Navigatsiyadagi "Kirish" tugmasini foydalanuvchiga qarab almashtiramiz
async function hydrateNav() {
  const slot = document.querySelector("[data-auth-slot]");
  if (!slot) return null;
  try {
    const { user } = await api("/me");
    if (user) {
      slot.href = { admin: "admin.html", doctor: "shifokor.html" }[user.role] || "kabinet.html";
      slot.textContent = { admin: "Admin panel", doctor: "Shifokor paneli" }[user.role] || "Kabinetim";
    }
    return user;
  } catch {
    return null;
  }
}

async function logout() {
  try { await api("/logout", {}); } catch {}
  location.href = "./";
}
