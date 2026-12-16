"""Ssenariy gaplarini "O'zbekcha Gapir" ilovasi (127.0.0.1:8790) orqali o'qitadi.
Natija: video/ovoz/<video>_<NN>.wav. Bor fayllar qayta yasalmaydi."""
import json, sys, time, urllib.request
from pathlib import Path

API = "http://127.0.0.1:8790"
HERE = Path(__file__).parent
VOICE = sys.argv[1] if len(sys.argv) > 1 else "mening_ovozim"
OUT = HERE / ("ovoz" if VOICE == "mening_ovozim" else "ovoz_" + VOICE)
OUT.mkdir(exist_ok=True)


def call(path, data=None):
    req = urllib.request.Request(API + path, method="POST" if data is not None else "GET",
                                 data=json.dumps(data).encode() if data is not None else None,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


script = json.loads((HERE / "ssenariy.json").read_text(encoding="utf-8"))
for vid, lines in script.items():
    for i, text in enumerate(lines, 1):
        dst = OUT / f"{vid}_{i:02d}.wav"
        if dst.exists():
            continue
        jid = json.loads(call("/api/tts", {"text": text, "voice": VOICE, "seed": 42}))["id"]
        while True:
            j = json.loads(call(f"/api/job/{jid}"))
            if j["status"] in ("done", "error"):
                break
            time.sleep(2)
        if j["status"] == "error":
            print("XATO", dst.name, j.get("error"), flush=True)
            continue
        dst.write_bytes(call("/audio/" + urllib.request.quote(j["file"])))
        print("OK", dst.name, j.get("duration"), flush=True)
print("TAYYOR", flush=True)
