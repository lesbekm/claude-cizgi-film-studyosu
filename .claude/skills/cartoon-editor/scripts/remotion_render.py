#!/usr/bin/env python
"""remotion_render.py <TitleCard|Lyrics> <props.json> <выход.mp4|.mov>   (.mov = прозрачный фон)
Исходники: editing/remotion/src. Пакеты лежат вне OneDrive (runtime), чтобы не синхронизировать тысячи файлов."""
import json, shutil, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]; RT = Path(json.loads((ROOT/"config/studio.json").read_text("utf-8"))["paths"]["runtime"])/"remotion"
comp, props, out = sys.argv[1], Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve(); shutil.copytree(ROOT/"editing/remotion/src", RT/"src", dirs_exist_ok=True)
x = ["--codec=prores","--prores-profile=4444","--pixel-format=yuva444p10le","--image-format=png"] if out.suffix == ".mov" else ["--codec=h264","--crf=16"]
sys.exit(subprocess.run(["node", str(RT/"node_modules/@remotion/cli/remotion-cli.js"), "render", "src/index.tsx", comp, str(out), f"--props={props}", "--log=error", *x], cwd=RT).returncode)
