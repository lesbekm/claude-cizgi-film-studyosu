#!/usr/bin/env python
"""Техническая проверка готового фильма. qc.py <slug> <video.mp4> [--no-speech]
Формат, громкость, чёрные/замёрзшие участки, тишина, речь против сценария (Whisper на компьютере). Пишет отчёт и production.json."""
import difflib, json, re, subprocess, sys, datetime as dt
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[4]; slug, vid = sys.argv[1], Path(sys.argv[2]); C = json.loads((ROOT/"config/studio.json").read_text("utf-8"))["video"]; R = []
run = lambda *c: subprocess.run(c, capture_output=True, text=True, encoding="utf-8", errors="replace")
def chk(n, ok, v, soft=False): R.append((n, "ОК" if ok else ("ВНИМАНИЕ" if soft else "ОШИБКА"), v))
j = json.loads(run("ffprobe","-v","error","-show_streams","-show_format","-of","json",str(vid)).stdout); v = next(s for s in j["streams"] if s["codec_type"]=="video"); au = [s for s in j["streams"] if s["codec_type"]=="audio"]
D = float(j["format"]["duration"]); chk("Размер", (v["width"],v["height"])==(C["width"],C["height"]), f"{v['width']}x{v['height']}"); chk("Кадров/с", v["r_frame_rate"]==f"{C['fps']}/1", v["r_frame_rate"]); chk("Кодек", v["codec_name"]=="h264" and v["pix_fmt"]=="yuv420p", v["codec_name"]+" "+v["pix_fmt"]); chk("Звук", bool(au), au[0]["codec_name"] if au else "нет")
L = run("ffmpeg","-hide_banner","-i",str(vid),"-vf","blackdetect=d=0.6:pix_th=0.06,freezedetect=n=0.0003:d=1.5","-af","silencedetect=n=-50dB:d=2.5,ebur128=peak=true","-f","null","-").stderr
I = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", L)[-1]); P = float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", L)[-1])
chk("Громкость", abs(I-C["loudness_lufs"])<=1.5, f"{I} LUFS"); chk("Пик", P<=-0.5, f"{P} dBTP")
bl = [x for x in re.findall(r"black_start:([\d.]+)", L) if 1 < float(x) < D-2]; chk("Чёрные участки внутри", not bl, bl or "нет")
fr = re.findall(r"freeze_start: ([\d.]+)", L); chk("Замёрзшая картинка", not fr, fr or "нет", True); si = re.findall(r"silence_start: ([\d.]+)", L); chk("Тишина дольше 2,5 с", not si, si or "нет", True)
if "--no-speech" not in sys.argv:
    import numpy as np; from faster_whisper import WhisperModel
    pcm = np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i",str(vid),"-ac","1","-ar","16000","-f","s16le","-"],capture_output=True).stdout, np.int16).astype(np.float32)/32768
    b = json.loads((ROOT/"storyboards"/slug/"storyboard.json").read_text("utf-8")); want = " ".join(l["text"] for s in b["shots"] for l in s.get("dialogue", []))
    seg, _ = WhisperModel("small", device="cpu", compute_type="int8").transcribe(pcm, language="tr", vad_filter=True); got = " ".join(s.text for s in seg)
    n = lambda t: re.findall(r"\w+", t.replace("İ","i").replace("I","ı").lower()); W, Gt = n(want), n(got)
    hit = sum(bool(difflib.get_close_matches(w, Gt, 1, 0.7)) for w in W)/max(1,len(W)); chk("Речь разборчива (Whisper)", hit>=0.75, f"{hit:.0%} слов найдено; услышано: {got.strip()}", True)
bad = sum(r[1]=="ОШИБКА" for r in R); out = ROOT/"quality_reports"/slug; out.mkdir(parents=True, exist_ok=True); st = dt.datetime.now()
rep = f"# Техническая проверка: {vid.name}\n\n{st:%d.%m.%Y %H:%M}, длительность {D:.2f} с. Итог: **{'ГОДЕН' if not bad else 'НЕ ГОДЕН'}**\n\n| Проверка | Итог | Значение |\n|---|---|---|\n" + "\n".join(f"| {a} | {b_} | {c} |" for a,b_,c in R) + "\n\nСкрипт не оценивает юмор, красоту и актёрскую игру: это делает агент quality-controller по кадрам и человек.\n"
(out/f"tech_{vid.stem}.md").write_text(rep, "utf-8"); print(rep)
pj = ROOT/"production.json"; d = json.loads(pj.read_text("utf-8")); e = d["episodes"][slug]; e["checks"].append({"date": st.isoformat(timespec="minutes"), "file": vid.name, "passed": not bad, "results": {a: [b_, str(c)[:160]] for a,b_,c in R}}); e["actual_seconds"] = round(D,2); pj.write_text(json.dumps(d, ensure_ascii=False, indent=2), "utf-8"); sys.exit(bool(bad))
