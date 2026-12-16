"""Kadr + ovoz + yozuvdan 3 ta yo'riqnoma videosini yig'adi.
Ishlatish: python video/yigish.py [ovoz_papka]   (standart: ovoz_gayratbek)
Natija: public/assets/video/{bemor,admin,shifokor}.mp4"""
import base64, json, subprocess, sys, tempfile, time, urllib.request, wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import suratlar as S  # noqa: E402

HERE = Path(__file__).parent
ROOT = HERE.parent
VOICE_DIR = HERE / (sys.argv[1] if len(sys.argv) > 1 else "ovoz_gayratbek")
OVER = HERE / "ustqatlam"
OVER.mkdir(exist_ok=True)
TMP = HERE / "_tmp"
TMP.mkdir(exist_ok=True)
DST = ROOT / "public" / "assets" / "video"
DST.mkdir(parents=True, exist_ok=True)
FF = r"D:\ai\VoiceStudio\data\media_tools\ffbin-df95abcb0ce6\win32\ffmpeg.exe"
SCRIPT = json.loads((HERE / "ssenariy.json").read_text(encoding="utf-8"))
TITLES = {"bemor": "Bemorlar uchun", "admin": "Administrator uchun", "shifokor": "Shifokorlar uchun"}
FONTS = ('<link href="https://fonts.googleapis.com/css2?family=Golos+Text:wght@400;500;600'
         '&family=Unbounded:wght@500;600&display=swap" rel="stylesheet">')
BASE_CSS = """*{margin:0;box-sizing:border-box}html,body{width:1280px;height:720px;background:transparent;overflow:hidden}
body{font-family:'Golos Text',sans-serif;-webkit-font-smoothing:antialiased}"""


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;")


def caption_html(text, k, n):
    return f"""{FONTS}<style>{BASE_CSS}
.cap{{position:absolute;left:40px;right:40px;bottom:30px;display:flex;gap:18px;align-items:center;
background:rgba(8,64,61,.94);color:#fff;border-radius:18px;padding:18px 26px;box-shadow:0 12px 40px rgba(8,30,30,.35)}}
.k{{flex:none;font-family:Unbounded;font-size:15px;font-weight:600;background:#DDF26B;color:#0F2A2E;border-radius:99px;padding:7px 13px}}
.t{{font-size:25px;line-height:1.35;font-weight:500}}</style>
<div class="cap"><span class="k">{k}/{n}</span><span class="t">{esc(text)}</span></div>"""


def card_html(big, small, foot):
    return f"""{FONTS}<style>{BASE_CSS}
body{{background:#08403D;color:#fff;display:grid;place-items:center}}
.w{{text-align:left;width:900px}}
.logo{{display:flex;gap:14px;align-items:center;font-family:Unbounded;font-size:26px;font-weight:600}}
.logo i{{width:46px;height:46px;border-radius:13px;background:#DDF26B;display:grid;place-items:center}}
h1{{font-family:Unbounded;font-weight:600;font-size:64px;line-height:1.08;margin:46px 0 18px;letter-spacing:-.01em}}
p{{font-size:26px;opacity:.82}} .bar{{width:120px;height:8px;border-radius:9px;background:#DDF26B;margin-top:40px}}
.f{{position:absolute;bottom:40px;left:190px;font-size:18px;opacity:.6}}</style>
<div class="w"><div class="logo"><i><svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="#08403D" stroke-width="2.2" stroke-linecap="round"><path d="M7 3c-2.5 0-4 2-4 4.5 0 3 1.5 4.5 2 8 .4 3 1 5.5 2.5 5.5s1.8-3 2.5-5 1-2 2-2 1.3 0 2 2 1 5 2.5 5 2.1-2.5 2.5-5.5c.5-3.5 2-5 2-8C21 5 19.5 3 17 3c-2 0-3 1-5 1S9 3 7 3z"/></svg></i>Aqlli Dent</div>
<h1>{esc(big)}</h1><p>{esc(small)}</p><div class="bar"></div></div><div class="f">{esc(foot)}</div>"""


def render_overlays():
    import os
    prof = tempfile.mkdtemp(prefix="aqlli_ov_")
    p = subprocess.Popen([S.CHROME, "--headless=new", f"--remote-debugging-port={S.PORT}", f"--user-data-dir={prof}",
                          "--hide-scrollbars", "--no-first-run", "about:blank"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(40):
            try:
                tabs = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{S.PORT}/json").read()); break
            except Exception:
                time.sleep(0.5)
        ws = S.WS(next(t for t in tabs if t["type"] == "page")["webSocketDebuggerUrl"])
        ws.call("Page.enable")
        ws.call("Emulation.setDeviceMetricsOverride", width=1280, height=720, deviceScaleFactor=1.5, mobile=False)
        ws.call("Emulation.setDefaultBackgroundColorOverride", color={"r": 0, "g": 0, "b": 0, "a": 0})
        ws.call("Page.navigate", url=S.SITE + "/yoriqnoma"); time.sleep(1.5)
        jobs = []
        for vid, lines in SCRIPT.items():
            for k, t in enumerate(lines, 1):
                jobs.append((f"{vid}_{k:02d}", caption_html(t, k, len(lines))))
            jobs.append((f"{vid}_bosh", card_html(TITLES[vid], "Aqlli Dent saytidan foydalanish bo'yicha qisqa yo'riqnoma", "Video yo'riqnoma")))
            jobs.append((f"{vid}_oxir", card_html("Savollar bo'lsa, qo'ng'iroq qiling", "+998 71 200 00 00", "Aqlli Dent")))
        for name, html in jobs:
            S.js(ws, f"document.open(); document.write({json.dumps(html)}); document.close(); await document.fonts.ready; await new Promise(r=>setTimeout(r,250)); return 1;")
            d = ws.call("Page.captureScreenshot", format="png")["data"]
            (OVER / f"{name}.png").write_bytes(base64.b64decode(d))
        print("ustqatlamlar:", len(jobs), flush=True)
    finally:
        p.terminate()


def dur(wav):
    with wave.open(str(wav)) as w:
        return w.getnframes() / w.getframerate()


def ff(*args):
    subprocess.run([FF, "-y", "-loglevel", "error", *args], check=True)


ENC = ["-c:v", "libx264", "-preset", "medium", "-crf", "24", "-pix_fmt", "yuv420p", "-r", "30",
       "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "1"]
FADE = "fade=t=in:st=0:d=0.35:color=0x08403D"


def card_seg(png, out, secs):
    ff("-loop", "1", "-t", f"{secs}", "-i", str(png), "-f", "lavfi", "-t", f"{secs}", "-i", "anullsrc=r=44100:cl=mono",
       "-vf", f"scale=1920:1080,{FADE}", *ENC, "-shortest", str(out))


def line_seg(frame, over, wav, out):
    secs = round(dur(wav) + 0.35 + 0.55, 2)
    ff("-loop", "1", "-t", f"{secs}", "-i", str(frame), "-loop", "1", "-t", f"{secs}", "-i", str(over), "-i", str(wav),
       "-filter_complex",
       f"[0]scale=1920:1080[b];[1]scale=1920:1080,format=rgba,fade=t=in:st=0.15:d=0.3:alpha=1[o];[b][o]overlay=0:0,{FADE}[v];"
       f"[2]adelay=350,apad,atrim=0:{secs}[a]",
       "-map", "[v]", "-map", "[a]", *ENC, "-t", f"{secs}", str(out))


def build(vid):
    segs = [TMP / f"{vid}_bosh.mp4"]
    card_seg(OVER / f"{vid}_bosh.png", segs[0], 2.4)
    for k in range(1, len(SCRIPT[vid]) + 1):
        n = f"{vid}_{k:02d}"
        seg = TMP / f"{n}.mp4"
        line_seg(HERE / "kadr" / f"{n}.png", OVER / f"{n}.png", VOICE_DIR / f"{n}.wav", seg)
        segs.append(seg)
    segs.append(TMP / f"{vid}_oxir.mp4")
    card_seg(OVER / f"{vid}_oxir.png", segs[-1], 2.6)
    lst = TMP / f"{vid}_l.txt"
    lst.write_text("".join(f"file '{s.as_posix()}'\n" for s in segs), encoding="utf-8")
    out = DST / f"{vid}.mp4"
    ff("-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", "-movflags", "+faststart", str(out))
    print("tayyor", out.name, f"{out.stat().st_size/1e6:.1f} MB", flush=True)


if __name__ == "__main__":
    render_overlays()
    for v in SCRIPT:
        build(v)
