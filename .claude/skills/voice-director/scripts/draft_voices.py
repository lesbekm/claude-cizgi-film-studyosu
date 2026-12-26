#!/usr/bin/env python
"""Черновая озвучка (edge-tts, бесплатно) и точный тайминг. draft_voices.py <slug>
Читает storyboard.json и characters[].draft_voice {voice,pitch,rate}. Создаёт voices/<slug>/draft/*.wav и voices/<slug>/timeline.json
(начало кадров, реплик и громкость по кадрам для открывания рта). Текст реплик уходит на сервер Microsoft."""
import asyncio, json, subprocess, sys, wave
from pathlib import Path
import edge_tts, numpy as np
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[4]; slug = sys.argv[1]; FPS = json.loads((ROOT/"config/studio.json").read_text("utf-8"))["video"]["fps"]
b = json.loads((ROOT/"storyboards"/slug/"storyboard.json").read_text("utf-8")); out = ROOT/"voices"/slug/"draft"; out.mkdir(parents=True, exist_ok=True)
V = {c["id"]: c["draft_voice"] for c in b["characters"]}
V.setdefault("NARRATOR", {"voice": "tr-TR-EmelNeural", "pitch": "+0Hz", "rate": "-5%"})
jobs = [(f"{s['id']}_{i}", l) for s in b["shots"] for i, l in enumerate(s.get("dialogue", []))]
async def say(k, l):
    v = V[l["who"]]; mp3 = out/f"{k}.mp3"
    await edge_tts.Communicate(l["text"], v["voice"], pitch=v["pitch"], rate=v["rate"]).save(str(mp3))
    subprocess.run(["ffmpeg","-v","error","-y","-i",str(mp3),"-af","silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse","-ar","48000","-ac","1",str(out/f"{k}.wav")], check=True); mp3.unlink()
async def main(): await asyncio.gather(*(say(k, l) for k, l in jobs))
asyncio.run(main())
T, shots = 0.0, []
for s in b["shots"]:
    lines, end = [], 0.0
    for i, l in enumerate(s.get("dialogue", [])):
        with wave.open(str(out/f"{s['id']}_{i}.wav")) as w: x = np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32768
        dur = len(x)/48000; at = max(l.get("at", 0.4), end + 0.15 if lines else 0)
        n = 48000//FPS; e = np.array([np.sqrt(np.mean(x[j:j+n]**2)) for j in range(0, len(x), n)]); e = np.clip(e/(np.percentile(e, 92)+1e-6), 0, 1)
        lines.append({"file": f"{s['id']}_{i}.wav", "who": l["who"], "text": l["text"], "at": round(at,3), "seconds": round(dur,3), "mouth": [round(float(v),2) for v in e]}); end = at+dur
    sec = round(max(s["seconds"], end + s.get("tail", 0.4))*FPS)/FPS
    if sec > s["seconds"]: print(f"{s['id']}: речь длиннее плана, кадр {s['seconds']} → {sec:.2f} с")
    shots.append({"id": s["id"], "start": round(T,4), "seconds": sec, "frames": round(sec*FPS), "lines": lines}); T += sec
(ROOT/"voices"/slug/"timeline.json").write_text(json.dumps({"fps": FPS, "seconds": T, "shots": shots}, ensure_ascii=False, indent=1), "utf-8")
print(f"{len(jobs)} реплик, фильм {T:.2f} с")
