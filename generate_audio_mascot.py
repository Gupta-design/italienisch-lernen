#!/usr/bin/env python3
"""
Erzeugt die Sprachdateien fuer das Maskottchen per Azure Speech.
Terminal (eine Zeile, mit deinem Key):
  cd "ORDNER" && export AZURE_SPEECH_KEY="DEIN-KEY" && export AZURE_SPEECH_REGION="eastus" && python3 generate_audio_mascot.py
Ergebnis: neue MP3s im Ordner audio/ (Namen m_....mp3) und die Datei mascot_audio_map.json.
"""
import json, hashlib, os, sys, time
KEY = os.environ.get("AZURE_SPEECH_KEY")
REGION = os.environ.get("AZURE_SPEECH_REGION", "eastus")
URL = f"https://{REGION}.tts.speech.microsoft.com/cognitiveservices/v1"
try:
    import requests
except ImportError:
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "requests"])
    import requests
def esc(t): return t.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;").replace('"',"&quot;").replace("'","&apos;")
def ssml(x):
    inner = esc(x["text"])
    if x.get("pitch"): inner = f'<prosody pitch="{x["pitch"]}" rate="+3%">{inner}</prosody>'
    return f'<speak version="1.0" xml:lang="{x["lang"]}"><voice name="{x["voice"]}">{inner}</voice></speak>'
def fname(x): return "m_" + hashlib.md5((x["voice"] + "|" + x["text"]).encode("utf-8")).hexdigest()[:14] + ".mp3"
def main():
    if not KEY:
        print('FEHLER: AZURE_SPEECH_KEY nicht gesetzt.'); sys.exit(1)
    items = json.load(open("mascot_texts.json", encoding="utf-8"))
    os.makedirs("audio", exist_ok=True)
    manifest, ok, err = {}, 0, 0
    for x in items:
        f = fname(x); path = os.path.join("audio", f)
        if not (os.path.exists(path) and os.path.getsize(path) > 500):
            good = False
            for attempt in range(4):
                r = requests.post(URL, headers={"Ocp-Apim-Subscription-Key": KEY, "Content-Type": "application/ssml+xml",
                    "X-Microsoft-OutputFormat": "audio-24khz-48kbitrate-mono-mp3", "User-Agent": "lern-app"}, data=ssml(x).encode("utf-8"), timeout=30)
                if r.status_code == 200 and len(r.content) > 500:
                    open(path, "wb").write(r.content); good = True; break
                if r.status_code == 429: time.sleep(2 + attempt * 2); continue
                print("Fehler", r.status_code, r.text[:150], "bei:", x["text"][:50]); break
            if not good: err += 1; continue
        manifest[x["key"]] = f; ok += 1
    json.dump(manifest, open("mascot_audio_map.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"FERTIG. ok={ok} fehler={err} gesamt={len(items)}")
main()
