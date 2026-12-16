"""Yo'riqnoma videolari uchun sayt kadrlarini oladi (Chrome headless + CDP, faqat stdlib).
Ishlatish: python video/suratlar.py   (server.py 8775-portda ishlab turishi kerak)
Natija: video/kadr/<video>_<NN>.png, har bir ssenariy gapi uchun bittadan."""
import base64, json, os, socket, struct, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent
OUT = HERE / "kadr"
OUT.mkdir(exist_ok=True)
SITE = "http://127.0.0.1:8775"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
PORT = 9333
CFG = json.loads((ROOT / "data" / "admin_sozlama.json").read_text(encoding="utf-8"))


class WS:
    def __init__(self, url):
        host, rest = url[5:].split("/", 1)
        h, p = host.split(":")
        self.s = socket.create_connection((h, int(p)))
        key = base64.b64encode(os.urandom(16)).decode()
        self.s.sendall((f"GET /{rest} HTTP/1.1\r\nHost: {host}\r\nUpgrade: websocket\r\n"
                        f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            buf += self.s.recv(4096)
        self.buf = buf.split(b"\r\n\r\n", 1)[1]
        self.n = 0

    def _read(self, k):
        while len(self.buf) < k:
            self.buf += self.s.recv(1 << 20)
        d, self.buf = self.buf[:k], self.buf[k:]
        return d

    def send(self, obj):
        data = json.dumps(obj).encode()
        hdr = bytearray([0x81])
        L = len(data)
        if L < 126: hdr.append(0x80 | L)
        elif L < 65536: hdr += bytes([0x80 | 126]) + struct.pack(">H", L)
        else: hdr += bytes([0x80 | 127]) + struct.pack(">Q", L)
        mask = os.urandom(4)
        self.s.sendall(bytes(hdr) + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

    def recv(self):
        msg = b""
        while True:
            b1, b2 = self._read(2)
            L = b2 & 0x7F
            if L == 126: L = struct.unpack(">H", self._read(2))[0]
            elif L == 127: L = struct.unpack(">Q", self._read(8))[0]
            msg += self._read(L)
            if b1 & 0x80:
                return json.loads(msg)

    def call(self, method, **params):
        self.n += 1
        self.send({"id": self.n, "method": method, "params": params})
        while True:
            m = self.recv()
            if m.get("id") == self.n:
                if "error" in m:
                    raise RuntimeError(f"{method}: {m['error']}")
                return m.get("result", {})


def js(ws, code):
    r = ws.call("Runtime.evaluate", expression=f"(async()=>{{{code}}})()", awaitPromise=True, returnByValue=True)
    if r.get("exceptionDetails"):
        print("  JS xato:", r["exceptionDetails"].get("exception", {}).get("description", "")[:200])
    return r.get("result", {}).get("value")


def go(ws, path, wait=1.8):
    ws.call("Page.navigate", url=SITE + path)
    time.sleep(wait)


def shot(ws, name):
    d = ws.call("Page.captureScreenshot", format="png")["data"]
    (OUT / f"{name}.png").write_bytes(base64.b64decode(d))
    print("kadr", name, flush=True)


def login(ws, phone, pw):
    js(ws, f"await fetch('/api/logout',{{method:'POST'}}); const r=await fetch('/api/login',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{phone:{json.dumps(phone)},password:{json.dumps(pw)}}})}}); return r.status;")


def scroll_to(sel, off=-90):
    return f"const el=document.querySelector({json.dumps(sel)}); window.scrollTo(0, el.getBoundingClientRect().top+scrollY+({off})); await new Promise(r=>setTimeout(r,900));"


NO_ANIM = "document.documentElement.style.scrollBehavior='auto';"


def run(ws):
    demo_phone, demo_pw = "+998901119988", "namuna-parol-2026"
    go(ws, "/")
    js(ws, f"await fetch('/api/register',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{name:'Namuna Bemor',phone:{json.dumps(demo_phone)},password:{json.dumps(demo_pw)}}})}});")
    login(ws, demo_phone, demo_pw)
    # namuna bemorga bitta qabul (agar yo'q bo'lsa)
    js(ws, """const m=await (await fetch('/api/my/appointments')).json(); const list=m.appointments||m.items||m;
      if(!Array.isArray(list)||!list.length){ const d=new Date(Date.now()+2*864e5).toISOString().slice(0,10);
        const sv=(await (await fetch('/api/services')).json()); const s=(sv.services||sv)[0];
        const sl=await (await fetch('/api/slots?day='+d+'&service_id='+s.id)).json(); const free=(sl.slots||[]).find(x=>!x.busy&&!x.taken)||{time:'10:00'};
        await fetch('/api/appointments',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name:'Namuna Bemor',phone:'+998901119988',service_id:s.id,day:d,time:free.time||free,note:'Sovuqdan og\\'riyapti',teeth:'36'})}); }
      return 1;""")
    js(ws, "await fetch('/api/logout',{method:'POST'}); return 1;")

    # ---------- BEMOR ----------
    go(ws, "/", 2.6); js(ws, NO_ANIM); shot(ws, "bemor_01")
    js(ws, "const t=[...document.querySelectorAll('#arch .tooth')]; [13,14].forEach(i=>t[i]&&t[i].dispatchEvent(new MouseEvent('click',{bubbles:true}))); await new Promise(r=>setTimeout(r,900));")
    shot(ws, "bemor_02")
    js(ws, scroll_to("#ai") + "const a=document.querySelector('#aiText'); a.value='Ikki kundan beri pastki chap tishim sovuqdan og\\'riyapti'; a.dispatchEvent(new Event('input',{bubbles:true}));")
    shot(ws, "bemor_03")
    js(ws, "document.querySelector('#aiBtn').click(); await new Promise(r=>setTimeout(r,2600)); document.querySelector('#aiOut').scrollIntoView({block:'center'}); await new Promise(r=>setTimeout(r,700));")
    shot(ws, "bemor_04")
    js(ws, scroll_to("#narxlar") + "const c=[...document.querySelectorAll('#priceList input')]; [0,2].forEach(i=>{if(c[i]){c[i].checked=true;c[i].dispatchEvent(new Event('change',{bubbles:true}))}}); await new Promise(r=>setTimeout(r,700));")
    shot(ws, "bemor_05")
    js(ws, scroll_to("#qabul", -40) + """document.querySelector('#bName').value='Namuna Bemor'; document.querySelector('#bPhone').value='+998 90 111 99 88';
      const d=document.querySelector('#bDay'); d.value=new Date(Date.now()+3*864e5).toISOString().slice(0,10); d.dispatchEvent(new Event('change',{bubbles:true}));
      await new Promise(r=>setTimeout(r,1500)); const s=document.querySelector('#slots .slot:not(:disabled)'); s&&s.click(); await new Promise(r=>setTimeout(r,500));""")
    shot(ws, "bemor_06")
    login(ws, demo_phone, demo_pw)
    go(ws, "/kabinet", 2.2); shot(ws, "bemor_07")
    js(ws, "await fetch('/api/logout',{method:'POST'}); return 1;")
    go(ws, "/", 2.6); js(ws, "document.querySelector('footer').scrollIntoView({block:'end'}); await new Promise(r=>setTimeout(r,1200));")
    shot(ws, "bemor_08")

    # ---------- ADMIN ----------
    go(ws, "/kirish", 1.8)
    js(ws, f"document.querySelector('#lPhone').value={json.dumps(CFG['telefon'])}; document.querySelector('#lPw').value='••••••••••';")
    shot(ws, "admin_01")
    login(ws, CFG["telefon"], CFG["parol"])
    go(ws, "/admin", 2.4); shot(ws, "admin_02")
    js(ws, scroll_to("#week", -120)); shot(ws, "admin_03")
    for k, view in ((4, "appts"), (5, "patients"), (6, "doctors"), (7, "services")):
        js(ws, f"window.scrollTo(0,0); document.querySelector('[data-view=\"{view}\"]').click(); await new Promise(r=>setTimeout(r,1300));")
        shot(ws, f"admin_{k:02d}")
    js(ws, "await fetch('/api/logout',{method:'POST'}); return 1;")

    # ---------- SHIFOKOR ----------
    doc = CFG["shifokorlar"][0]
    go(ws, "/kirish", 1.8)
    js(ws, f"document.querySelector('#lPhone').value={json.dumps(doc['telefon'])}; document.querySelector('#lPw').value='••••••••••';")
    shot(ws, "shifokor_01")
    login(ws, doc["telefon"], doc["parol"])
    go(ws, "/shifokor", 2.4)
    # navbat bo'sh bo'lsa, birinchi qabuli bor kunni tanlaymiz
    js(ws, """if(!document.querySelector('.q-item')){ const r=await (await fetch('/api/doctor/appointments')).json();
        const w=(r.week||[]).find(x=>x.day||x.date); const d=document.querySelector('#day'); if(w&&d){ d.value=w.day||w.date; d.dispatchEvent(new Event('change',{bubbles:true})); await new Promise(r=>setTimeout(r,1500)); } } return 1;""")
    shot(ws, "shifokor_02")
    js(ws, "const q=document.querySelector('.q-item'); q&&q.click(); await new Promise(r=>setTimeout(r,1200));")
    shot(ws, "shifokor_03")
    js(ws, """const dx=document.querySelector('#dx'), pl=document.querySelector('#plan');
      if(dx){dx.value='Pastki va yuqori jag\\'da tishlar qiyshiqligi, II daraja.'; dx.dispatchEvent(new Event('input',{bubbles:true}));}
      if(pl){pl.value='Elaynerlar bilan 12 oylik davolash. Har 6 haftada ko\\'rik.'; pl.dispatchEvent(new Event('input',{bubbles:true}));}
      dx&&dx.scrollIntoView({block:'center'}); await new Promise(r=>setTimeout(r,600));""")
    shot(ws, "shifokor_04")
    js(ws, "const b=document.querySelector('#aiSum'); b&&b.click(); await new Promise(r=>setTimeout(r,3000)); const s=document.querySelector('#sum'); s&&s.scrollIntoView({block:'center'}); await new Promise(r=>setTimeout(r,500));")
    shot(ws, "shifokor_05")
    js(ws, "const b=document.querySelector('#save'); b&&b.click(); await new Promise(r=>setTimeout(r,900));")
    shot(ws, "shifokor_06")
    js(ws, "window.scrollTo(0,0); document.querySelector('[data-view=week]').click(); await new Promise(r=>setTimeout(r,1300));"); shot(ws, "shifokor_07")
    js(ws, "await fetch('/api/logout',{method:'POST'}); return 1;")


def main():
    prof = tempfile.mkdtemp(prefix="aqlli_cdp_")
    p = subprocess.Popen([CHROME, "--headless=new", f"--remote-debugging-port={PORT}", f"--user-data-dir={prof}",
                          "--window-size=1280,720", "--hide-scrollbars", "--no-first-run", "--mute-audio", "about:blank"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(40):
            try:
                tabs = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json").read())
                break
            except Exception:
                time.sleep(0.5)
        page = next(t for t in tabs if t["type"] == "page")
        ws = WS(page["webSocketDebuggerUrl"])
        ws.call("Page.enable"); ws.call("Runtime.enable")
        ws.call("Emulation.setDeviceMetricsOverride", width=1280, height=720, deviceScaleFactor=1.5, mobile=False)
        run(ws)
    finally:
        p.terminate()


if __name__ == "__main__":
    main()
