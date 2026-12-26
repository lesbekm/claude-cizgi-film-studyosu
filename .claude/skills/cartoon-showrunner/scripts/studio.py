#!/usr/bin/env python
"""Учёт производства студии. Источник правды: production.json в корне студии.
  studio.py new <slug> "<Название>" --seconds 180 --idea "..."
  studio.py status [slug]
  studio.py stage <slug> <этап> <todo|doing|review|done|blocked> [--note ...]
  studio.py board <slug>      проверить storyboard.json, собрать HTML-раскадровку и задания ChatGPT/Gemini
  studio.py estimate <slug>   посчитать кредиты
  studio.py approve <slug> <paid|publish|script> --quote "дословные слова пользователя" [--limit "..."]
  studio.py gate <slug> <paid|publish|script>   код 1, если согласия нет
  studio.py spend <slug> <инструмент> <сколько> <единица> [--note ...]
"""
import argparse, datetime as dt, html, json, math, re, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[4]
PJ = ROOT / "production.json"
CFG = json.loads((ROOT / "config/studio.json").read_text("utf-8"))
STAGES = ["concept", "script", "drama_check", "characters", "world", "storyboard", "references", "prompts",
          "estimate", "voices", "music", "animation", "edit", "quality", "export", "youtube"]
STATUSES = ["todo", "doing", "review", "done", "blocked"]
DIRS = ["characters", "worlds", "scripts", "storyboards", "prompts", "images", "animation", "voices", "music",
        "sound_effects", "editing", "thumbnails", "exports", "quality_reports", "production"]
now = lambda: dt.datetime.now().isoformat(timespec="minutes")

def load(): return json.loads(PJ.read_text("utf-8")) if PJ.exists() else {"studio": CFG["studio"], "schema": 1, "episodes": {}}
def save(d):
    tmp = PJ.with_suffix(".tmp"); tmp.write_text(json.dumps(d, ensure_ascii=False, indent=2), "utf-8"); tmp.replace(PJ)
def ep(d, slug):
    if slug not in d["episodes"]: sys.exit(f"Нет проекта «{slug}». Есть: {', '.join(d['episodes']) or 'пусто'}")
    return d["episodes"][slug]
def board(slug):
    p = ROOT / "storyboards" / slug / "storyboard.json"
    if not p.exists(): sys.exit(f"Нет файла {p}")
    return json.loads(p.read_text("utf-8"))

def cmd_new(a):
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", a.slug): sys.exit("slug: латиница, цифры и дефис")
    d = load()
    if a.slug in d["episodes"]: sys.exit("Такой проект уже есть, перезаписывать нельзя")
    for x in DIRS: (ROOT / x / a.slug).mkdir(parents=True, exist_ok=True)
    d["episodes"][a.slug] = {"title": a.title, "idea": a.idea, "created": now(), "target_seconds": a.seconds, "actual_seconds": None,
        "stages": {s: {"status": "todo"} for s in STAGES}, "characters": [], "scenes": [], "tools_used": [],
        "estimate": None, "approvals": [], "spending": [], "checks": [], "export": None}
    save(d); print(f"Создан проект {a.slug}")

def cmd_status(a):
    d = load()
    for s, e in d["episodes"].items():
        if a.slug and s != a.slug: continue
        done = sum(v["status"] == "done" for v in e["stages"].values())
        print(f"\n{e['title']} [{s}]  {done}/{len(STAGES)} этапов  цель {e['target_seconds']} с, факт {e['actual_seconds']} с")
        for k, v in e["stages"].items(): print(f"  {k:12} {v['status']:8} {v.get('note','')}")
        print("  Расходы:", "; ".join(f"{x['tool']} {x['amount']} {x['unit']}" for x in e["spending"]) or "0")

def cmd_stage(a):
    d = load(); e = ep(d, a.slug)
    if a.stage not in STAGES or a.status not in STATUSES: sys.exit(f"Этапы: {STAGES}\nСтатусы: {STATUSES}")
    v = {"status": a.status, "updated": now()}
    if a.note: v["note"] = a.note
    e["stages"][a.stage] = v; save(d); print(a.stage, "→", a.status)

def problems(b):
    out, ids = [], [c["id"] for c in b["characters"]]
    for i, s in enumerate(b["shots"], 1):
        for k in ("id", "seconds", "size", "camera", "action", "purpose", "image_prompt", "motion_prompt", "transition"):
            if not s.get(k): out.append(f"{s.get('id', i)}: нет поля {k}")
        if s.get("seconds", 0) > CFG["costs"]["gemini_veo"]["max_clip_seconds"]: out.append(f"{s['id']}: длиннее одного клипа Veo, раздели")
        for c in s.get("characters", []):
            if c not in ids: out.append(f"{s['id']}: неизвестный персонаж {c}")
        for l in s.get("dialogue", []):
            if l["who"] not in ids + ["NARRATOR"]: out.append(f"{s['id']}: неизвестный голос {l['who']}")
            if len(l["text"]) / 13 > s["seconds"]: out.append(f"{s['id']}: реплика не помещается ({len(l['text'])} зн. за {s['seconds']} с)")
    if len({s["id"] for s in b["shots"]}) != len(b["shots"]): out.append("повторяются id кадров")
    return out

def cmd_board(a):
    d = load(); e = ep(d, a.slug); b = board(a.slug); bad = problems(b)
    if bad: print("ОШИБКИ:\n - " + "\n - ".join(bad)); sys.exit(1)
    H = html.escape; chars = {c["id"]: c for c in b["characters"]}; cards, t = "", 0
    for s in b["shots"]:
        still = ROOT / "storyboards" / a.slug / "stills" / f"{s['id']}.jpg"
        img = f'<img src="stills/{s["id"]}.jpg" alt="Кадр {s["id"]}">' if still.exists() else '<div class="none">кадр ещё не нарисован</div>'
        dl = "".join(f"<p class=d><b>{H(l['who'])}</b> {H(l['text'])}</p>" for l in s.get("dialogue", []))
        cards += f"<article>{img}<div><h2>{H(s['id'])} <small>{t:g}–{t+s['seconds']:g} с</small></h2><p>{H(s['action'])}</p>{dl}<dl><dt>План</dt><dd>{H(s['size'])}</dd><dt>Камера</dt><dd>{H(s['camera'])}</dd><dt>Звук</dt><dd>{H(s.get('sound',''))}</dd><dt>Зачем</dt><dd>{H(s['purpose'])}</dd><dt>Переход</dt><dd>{H(s['transition'])}</dd></dl></div></article>"
        t += s["seconds"]
    (ROOT / "storyboards" / a.slug / "storyboard.html").write_text(f"""<!doctype html><html lang=ru><meta charset=utf-8><meta name=viewport content="width=device-width"><title>Раскадровка: {H(b['title'])}</title>
<style>body{{font:16px/1.5 Segoe UI,sans-serif;margin:32px auto;max-width:1240px;padding:0 20px;color:#1d2340;background:#f5f6fb}}main{{display:grid;grid-template-columns:repeat(auto-fill,minmax(360px,1fr));gap:22px}}article{{background:#fff;border-radius:12px;overflow:hidden}}article>div:last-child{{padding:14px 18px}}img,.none{{width:100%;aspect-ratio:16/9;object-fit:cover;display:block}}.none{{display:grid;place-items:center;background:#dfe3f3;color:#59607e}}h2{{font-size:18px;margin:0}}small{{font-weight:400;color:#59607e}}p{{margin:8px 0}}.d{{background:#fff3d6;padding:6px 10px;border-radius:8px}}dl{{display:grid;grid-template-columns:80px 1fr;gap:2px 10px;font-size:14px;margin:10px 0 0}}dt{{color:#59607e}}dd{{margin:0}}</style>
<h1>{H(b['title'])}</h1><p>{len(b['shots'])} кадров, {t:g} с. {H(b.get('logline',''))}</p><main>{cards}</main></html>""", "utf-8")
    out = ROOT / "prompts" / a.slug; out.mkdir(parents=True, exist_ok=True); look = lambda ids: "\n".join(f"- {chars[c]['id']}: {chars[c]['look']}" for c in ids)
    g = [f"# Задания для ChatGPT: {b['title']}\n\nОдин чат на весь фильм. Сначала листы персонажей, затем кадры. К каждому кадру прикладывать утверждённые листы.\nСохранять: `images/{a.slug}/<id>.png`\n\n## Общий стиль\n```\n{b['style']}\n```\n"]
    for c in b["characters"]: g.append(f"## Лист персонажа {c['id']}\n```\nCharacter reference sheet, front, three-quarter, side and back view, plus 4 expressions (happy, worried, surprised, sleepy), plain light background, no text.\n{c['look']}\n{b['style']}\n```\n")
    v = [f"# Задания для Gemini Veo: {b['title']}\n\nИсходный кадр: `images/{a.slug}/<id>.png`. Результат: `animation/{a.slug}/clips/<id>.mp4`.\nПлатное «дополнительное использование» не включать. Перед запуском: `studio.py gate {a.slug} paid`.\n"]
    for s in b["shots"]:
        g.append(f"## Кадр {s['id']}\n```\n{s['image_prompt']}\nCharacters (must match the attached sheets exactly):\n{look(s.get('characters', []))}\nStyle: {b['style']}\n16:9, no text, no letters, no watermark.\n```\n")
        say = "\n".join(f"{l['who']} says in Turkish: \"{l['text']}\"" for l in s.get("dialogue", [])) or "No dialogue."
        v.append(f"## Клип {s['id']} ({s['seconds']} с)\n```\n{s['motion_prompt']}\nCamera: {s['camera']}\nKeep identical to the first frame:\n{look(s.get('characters', []))}\nAudio: {s.get('sound','quiet ambience')}. {say}\nNo background music, no subtitles, no text, no new characters, no cuts inside the clip.\nEnd pose: {s.get('end_pose','hold still for the last half second')}\n```\n")
    (out / "CHATGPT_zadaniya.md").write_text("\n".join(g), "utf-8"); (out / "GEMINI_VEO_zadaniya.md").write_text("\n".join(v), "utf-8")
    e["characters"] = [{"id": c["id"], "name": c["name"]} for c in b["characters"]]
    e["scenes"] = [{"id": s["id"], "seconds": s["seconds"], "status": "planned"} for s in b["shots"]]
    save(d); print(f"OK: {len(b['shots'])} кадров, {t:g} с. HTML-раскадровка и задания готовы.")

def cmd_estimate(a):
    d = load(); e = ep(d, a.slug); b = board(a.slug); c = CFG["costs"]; g = c["gemini_veo"]; n = len(b["shots"])
    ch = sum(len(l["text"]) for s in b["shots"] for l in s.get("dialogue", []))
    r = {"date": now(), "free_route": "Blender + edge-tts (черновик) + синтез звука: 0 кредитов",
         "gemini": {"clips": n, "windows_5h": math.ceil(n / g["clips_per_5h_window"]), "with_30pct_retakes": math.ceil(n * 1.3)},
         "elevenlabs": {"speech_chars": ch, "speech_credits_3_takes": round(ch * c["elevenlabs_speech"]["credits_per_char"] * 3), "music_credits": c["elevenlabs_music"]["credits_per_track"]},
         "chatgpt_images": n + len(b["characters"])}
    e["estimate"] = r; save(d); print(json.dumps(r, ensure_ascii=False, indent=2))

def cmd_approve(a):
    d = load(); ep(d, a.slug)["approvals"].append({"what": a.what, "quote": a.quote, "limit": a.limit, "date": now()}); save(d); print("Согласие записано:", a.what)
def cmd_gate(a):
    ok = [x for x in ep(load(), a.slug)["approvals"] if x["what"] == a.what]
    if not ok: print(f"СТОП: нет согласия пользователя на «{a.what}»"); sys.exit(1)
    print("Разрешено:", ok[-1]["quote"], "| предел:", ok[-1]["limit"])
def cmd_spend(a):
    d = load(); ep(d, a.slug)["spending"].append({"tool": a.tool, "amount": a.amount, "unit": a.unit, "note": a.note, "date": now()}); save(d); print("Расход записан")

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sp = p.add_subparsers(required=True)
def add(n, f, *args):
    q = sp.add_parser(n); q.set_defaults(f=f)
    for x, kw in args: q.add_argument(x, **kw)
S = ("slug", {}); G = ("what", {"choices": ["paid", "publish", "script"]}); N = ("--note", {"default": ""})
add("new", cmd_new, S, ("title", {}), ("--seconds", {"type": int, "default": 180}), ("--idea", {"default": ""}))
add("status", cmd_status, ("slug", {"nargs": "?"})); add("stage", cmd_stage, S, ("stage", {}), ("status", {}), N)
add("board", cmd_board, S); add("estimate", cmd_estimate, S)
add("approve", cmd_approve, S, G, ("--quote", {"required": True}), ("--limit", {"default": "не указан"}))
add("gate", cmd_gate, S, G); add("spend", cmd_spend, S, ("tool", {}), ("amount", {"type": float}), ("unit", {}), N)
if __name__ == "__main__": a = p.parse_args(); a.f(a)
