#!/usr/bin/env python
"""Сборка фильма. montage.py <slug> <выход.mp4> [--intro a.mp4] [--outro b.mp4]
Для каждого кадра берёт animation/<slug>/clips/<id>.mp4 (Veo), а если его нет — кадры Blender из runtime/render/<slug>/<id>/.
Звук: editing/<slug>/mix.wav (на всю длину с заставками). Громкость приводится к норме в два прохода."""
import argparse, json, re, subprocess, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[4]; C = json.loads((ROOT/"config/studio.json").read_text("utf-8")); V = C["video"]
p = argparse.ArgumentParser(); p.add_argument("slug"); p.add_argument("out"); p.add_argument("--intro"); p.add_argument("--outro"); a = p.parse_args()
tl = json.loads((ROOT/"voices"/a.slug/"timeline.json").read_text("utf-8")); R = Path(C["paths"]["runtime"])/"render"/a.slug; inp, parts, n = [], [], 0
def add(args, trim=None):
    global n
    inp.extend(args); parts.append(f"[{n}:v]"+(f"trim=duration={trim}," if trim else "")+f"scale={V['width']}:{V['height']}:force_original_aspect_ratio=increase:flags=lanczos:out_range=tv:out_color_matrix=bt709,crop={V['width']}:{V['height']},fps={V['fps']},setsar=1,format=yuv420p,setpts=PTS-STARTPTS[v{n}]"); n += 1
if a.intro: add(["-i", a.intro])
for s in tl["shots"]:
    clip = ROOT/"animation"/a.slug/"clips"/f"{s['id']}.mp4"
    if clip.exists(): add(["-i", str(clip)], s["seconds"]); continue
    have = len(list((R/s["id"]).glob("*.jpg")))
    if have != s["frames"]: sys.exit(f"{s['id']}: {have} кадров из {s['frames']}, рендер не закончен")
    add(["-framerate", str(V["fps"]), "-i", str(R/s["id"]/"%05d.jpg")])
if a.outro: add(["-i", a.outro])
wav = str(ROOT/"editing"/a.slug/"mix.wav"); L = f"loudnorm=I={V['loudness_lufs']}:TP={V['true_peak_db']-.5}:LRA=11"
m = json.loads(re.search(r"\{[^{}]+\}", subprocess.run(["ffmpeg","-hide_banner","-i",wav,"-af",L+":print_format=json","-f","null","-"],capture_output=True,text=True).stderr).group())
L += f":measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}"
fc = ";".join(parts)+";"+"".join(f"[v{i}]" for i in range(n))+f"concat=n={n}:v=1:a=0[v];[{n}:a]{L},aresample=48000[a]"
r = subprocess.run(["ffmpeg","-v","error","-y",*inp,"-i",wav,"-filter_complex",fc,"-map","[v]","-map","[a]","-c:v","libx264","-preset","medium","-crf","17","-pix_fmt","yuv420p","-color_range","tv","-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709","-c:a","aac","-b:a","256k","-movflags","+faststart","-shortest",a.out]); sys.exit(r.returncode)
