"""toon3d: библиотека игрушечного 3D для Blender 5.x (EEVEE). Подключать из animation/<slug>/scene.py.
Кадр = чистая функция времени: на каждом кадре сцена выставляется заново, поэтому любой кадр можно перерендерить отдельно.
Лицо персонажа смотрит на -Y (в камеру)."""
import bpy, math, os, sys, json, random
from mathutils import Vector
TAU = math.tau

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ss(t, a, b):
    x = clamp((t - a) / (b - a)); return x * x * (3 - 2 * x)
def lerp(a, b, k): return a + (b - a) * k
def back(t, a, b, s=1.7):
    x = clamp((t - a) / (b - a)) - 1; return x * x * ((s + 1) * x + s) + 1
def pulse(t, at, up=0.08, down=0.5):
    d = t - at
    return 0.0 if d < 0 else (d / up if d < up else math.exp(-(d - up) / down * 3.2) * math.cos((d - up) * 11))
def blink(t, seed=0):
    r = random.Random(seed); at = 0.9 + r.random()
    while at < t + 1:
        if 0 <= t - at < 0.16: return abs((t - at) / 0.08 - 1)
        at += 2.1 + r.random() * 2
    return 1.0

def reset(w, h, fps, samples=24):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene
    s.render.engine = "BLENDER_EEVEE"; s.render.resolution_x, s.render.resolution_y, s.render.fps = w, h, fps
    s.eevee.taa_render_samples = samples; s.view_settings.view_transform = "Standard"
    s.render.image_settings.file_format = "JPEG"; s.render.image_settings.quality = 95; return s

def mat(name, color, rough=0.6, emit=0.0, alpha=1.0, sheen=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Emission Color"].default_value = (*color, 1); b.inputs["Emission Strength"].default_value = emit
    if sheen: b.inputs["Sheen Weight"].default_value = sheen
    if alpha < 1: b.inputs["Alpha"].default_value = alpha
    return m
def glow(m, v): m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = v
def sky(top, bottom):
    w = bpy.data.worlds.new("sky"); bpy.context.scene.world = w; w.use_nodes = True; n = w.node_tree
    bg = n.nodes["Background"]; r = n.nodes.new("ShaderNodeValToRGB"); g = n.nodes.new("ShaderNodeSeparateXYZ"); c = n.nodes.new("ShaderNodeTexCoord")
    mr = n.nodes.new("ShaderNodeMapRange"); mr.inputs[1].default_value = -0.25; mr.inputs[2].default_value = 0.45
    n.links.new(c.outputs["Generated"], g.inputs[0]); n.links.new(g.outputs["Z"], mr.inputs[0]); n.links.new(mr.outputs[0], r.inputs[0]); n.links.new(r.outputs[0], bg.inputs[0])
    r.color_ramp.elements[0].color = (*bottom, 1); r.color_ramp.elements[1].color = (*top, 1); return bg

def empty(name="e", parent=None, loc=(0, 0, 0)):
    o = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(o); o.parent = parent; o.location = loc; return o
def _fin(o, m, parent, smooth=True):
    if m: o.data.materials.append(m)
    o.parent = parent
    if smooth and o.type == "MESH": o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
    return o
def ball(r, m, parent=None, loc=(0, 0, 0), scale=(1, 1, 1), seg=40):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=r); o = bpy.context.object; o.location = loc; o.scale = scale; return _fin(o, m, parent)
def box(size, m, parent=None, loc=(0, 0, 0), bevel=0.03):
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.scale = size; bpy.ops.object.transform_apply(location=False, rotation=False); o.location = loc
    if bevel: b = o.modifiers.new("b", "BEVEL"); b.width = bevel; b.segments = 3
    return _fin(o, m, parent)
def cone(r, h, m, parent=None, loc=(0, 0, 0), verts=32, r2=0.0):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=h); o = bpy.context.object; o.location = loc; return _fin(o, m, parent, verts > 8)
def tube(points, r, m, parent=None, taper=None):
    c = bpy.data.curves.new("tube", "CURVE"); c.dimensions = "3D"; c.bevel_depth = r; c.bevel_resolution = 5; c.use_fill_caps = True
    s = c.splines.new("NURBS"); s.points.add(len(points) - 1); s.use_endpoint_u = True; s.order_u = 4
    for i, p in enumerate(points): s.points[i].co = (*p, 1); s.points[i].radius = taper[i] if taper else 1
    o = bpy.data.objects.new("tube", c); bpy.context.collection.objects.link(o); c.materials.append(m); o.parent = parent; return o
def star(r, depth, m, parent=None, inner=0.56, bevel=0.2):
    v = [(r * (1 if i % 2 == 0 else inner) * math.sin(i * TAU / 10), 0, r * (1 if i % 2 == 0 else inner) * math.cos(i * TAU / 10)) for i in range(10)]
    me = bpy.data.meshes.new("star"); me.from_pydata([(x, -depth / 2, z) for x, _, z in v] + [(x, depth / 2, z) for x, _, z in v], [], [list(range(10)), list(range(19, 9, -1))] + [[i, i + 10, (i + 1) % 10 + 10, (i + 1) % 10] for i in range(10)])
    o = bpy.data.objects.new("star", me); bpy.context.collection.objects.link(o); b = o.modifiers.new("b", "BEVEL"); b.width = bevel * r; b.segments = 5; b.limit_method = "NONE"
    s = o.modifiers.new("s", "SUBSURF"); s.levels = s.render_levels = 2; return _fin(o, m, parent)
def cloud(m, parent=None, loc=(0, 0, 0), size=1.0, seed=0):
    r = random.Random(seed); e = empty("cloud", parent, loc)
    for i in range(6): x = (i - 2.5) * 0.42; ball(size * (0.52 - abs(i - 2.5) * 0.1 + r.random() * 0.08), m, e, (x * size, r.uniform(-.1, .1) * size, r.uniform(-.04, .12) * size), (1, .8, .82), 28)
    return e
def light(kind, loc, energy, color=(1, 1, 1), size=3.0, target=(0, 0, 0)):
    d = bpy.data.lights.new("l", kind); d.energy = energy; d.color = color
    if kind == "AREA": d.size = size
    o = bpy.data.objects.new("l", d); bpy.context.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); return o

def halo(r, color, strength, parent=None, loc=(0, 0, 0)):
    """Мягкое сияние: плоскость, повёрнутая к камере (-Y), с радиальной прозрачностью"""
    bpy.ops.mesh.primitive_plane_add(size=2 * r); o = bpy.context.object; o.rotation_euler.x = math.pi / 2; o.location = loc; o.parent = parent; o.visible_shadow = False
    m = bpy.data.materials.new("halo"); m.use_nodes = True; n = m.node_tree; n.nodes.clear(); N = n.nodes.new; L = n.links.new
    c = N("ShaderNodeTexCoord"); g = N("ShaderNodeTexGradient"); g.gradient_type = "QUADRATIC_SPHERE"; mp = N("ShaderNodeMapping"); mp.vector_type = "TEXTURE"; em = N("ShaderNodeEmission"); tr = N("ShaderNodeBsdfTransparent"); mx = N("ShaderNodeMixShader"); mu = N("ShaderNodeMath"); mu.operation = "MULTIPLY"; mu.inputs[1].default_value = strength; o_ = N("ShaderNodeOutputMaterial")
    mp.inputs["Scale"].default_value = (r, r, r); em.inputs[0].default_value = (*color, 1); L(c.outputs["Object"], mp.inputs[0]); L(mp.outputs[0], g.inputs[0]); L(g.outputs["Fac"], mu.inputs[0]); L(mu.outputs[0], mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(em.outputs[0], mx.inputs[2]); L(mx.outputs[0], o_.inputs[0])
    m.surface_render_method = "BLENDED"; o.data.materials.append(m); return o

class Face:
    """Лицо на шаре/звезде. surf(x,z) -> y поверхности. s — масштаб деталей."""
    def __init__(f, parent, surf, s=1.0, gap=0.5, eye_z=0.12, mouth_z=-0.36, brow=None):
        ink = mat("ink", (.025, .02, .05), .18); white = mat("white", (1, 1, 1), .3, 1.0); pink = mat("cheek", (1, .33, .36), .8); red = mat("mouth", (.22, .015, .04), .5); tong = mat("tongue", (.95, .28, .32), .5)
        f.s, f.surf, f.gap, f.ez, f.mz = s, surf, gap, eye_z, mouth_z; f.root = empty("face", parent); f.eyes, f.lids, f.brows = [], [], []
        for d in (-1, 1):
            x = d * gap; e = empty("eye", f.root, (x, surf(x, eye_z), eye_z)); ball(.17 * s, ink, e, scale=(.82, .38, 1.12)); ball(.055 * s, white, e, (-.045 * s, -.062 * s, .075 * s), (1, .5, 1), 16); ball(.028 * s, white, e, (.05 * s, -.062 * s, -.06 * s), (1, .5, 1), 12); f.eyes.append(e)
            l = tube([(math.cos(a) * .17 * s, 0, -math.sin(a) * .1 * s) for a in [math.pi * i / 8 for i in range(9)]], .026 * s, ink, f.root); l.location = (x, surf(x, eye_z) - .02, eye_z); f.lids.append(l)
            cx, cz, h = d * (gap + .24 * s), eye_z - .3 * s, .01; ch = ball(.125 * s, pink, f.root, (cx, surf(cx, cz), cz), (1.15, .75, .14), 32)
            ch.rotation_euler = Vector(((surf(cx + h, cz) - surf(cx - h, cz)) / (2 * h), -1, (surf(cx, cz + h) - surf(cx, cz - h)) / (2 * h))).to_track_quat("Z", "Y").to_euler()
            if brow: b = tube([(-.17 * s, 0, -.03 * s), (0, -.02, .05 * s), (.17 * s, 0, -.03 * s)], .045 * s, brow, f.root, [.5, 1, .5]); b.location = (x, surf(x, eye_z + .36 * s) - .02, eye_z + .36 * s); f.brows.append(b)
        y = surf(0, mouth_z); f.open = empty("mo", f.root, (0, y, mouth_z)); ball(.2 * s, red, f.open, scale=(1, .22, 1)); f.tong = ball(.12 * s, tong, f.open, (0, -.024 * s, -.1 * s), (1, .25, .62), 24)
        f.smile = tube([(math.cos(a) * .2 * s, 0, -math.sin(a) * .1 * s) for a in [math.pi * i / 8 for i in range(9)]], .024 * s, ink, f.root); f.smile.location = (0, y - .02, mouth_z + .03 * s)
    def set(f, eye=1.0, mouth=0.0, smile=1.0, look=(0, 0), wide=1.0, brow=0.0, tilt=0.0, round_=0.0):
        """eye 0..1.3; mouth 0..1.6 раскрытие; smile -1..1; look -1..1; round_ 0..1 рот буквой «О»"""
        s = f.s
        for i, d in enumerate((-1, 1)):
            x = d * f.gap + look[0] * .09 * s; z = f.ez + look[1] * .08 * s; e = f.eyes[i]; hide = eye < .14
            e.location = (x, f.surf(x, z), z); e.scale = (1, 1, max(.05, eye))
            for c in e.children: c.hide_render = hide
            f.lids[i].hide_render = not hide
            if f.brows: b = f.brows[i]; b.location.z = f.ez + (.36 + brow * .1) * s; b.rotation_euler = (0, d * tilt, 0)
        op = mouth > .09
        for c in f.open.children: c.hide_render = not op
        f.open.scale = (lerp(wide * (.75 + .25 * mouth), .62 + .2 * mouth, round_), 1, max(.05, mouth * .85)); f.smile.hide_render = op; f.smile.scale = (wide, 1, smile if abs(smile) > .08 else .08)

class Camera:
    def __init__(c, fov=38):
        d = bpy.data.cameras.new("cam"); c.o = bpy.data.objects.new("cam", d); bpy.context.collection.objects.link(c.o); bpy.context.scene.camera = c.o; d.sensor_fit = "HORIZONTAL"; d.angle = math.radians(fov)
    def set(c, pos, at, fov=None, roll=0.0):
        c.o.location = pos; c.o.rotation_euler = (Vector(at) - Vector(pos)).to_track_quat("-Z", "Y").to_euler(); c.o.rotation_euler.rotate_axis("Z", roll)
        if fov: c.o.data.angle = math.radians(fov)

class Track:
    """Доступ к timeline.json: раскрытие рта и моменты реплик внутри кадра."""
    def __init__(k, path): d = json.load(open(path, encoding="utf-8")); k.fps = d["fps"]; k.shots = {s["id"]: s for s in d["shots"]}
    def mouth(k, shot, who, t):
        for l in k.shots[shot]["lines"]:
            if l["who"] == who and l["at"] <= t < l["at"] + l["seconds"]:
                i = (t - l["at"]) * k.fps; m = l["mouth"]; a = m[min(int(i), len(m) - 1)]; b = m[min(int(i) + 1, len(m) - 1)]; return .12 + .8 * lerp(a, b, i % 1) if a + b > .15 else 0.0
        return 0.0
    def talking(k, shot, who, t): return any(l["who"] == who and l["at"] <= t < l["at"] + l["seconds"] for l in k.shots[shot]["lines"])

def render(pose, track, out, shots=None, stills=False, step=1):
    """pose(shot_id, t) выставляет сцену. Готовые кадры пропускаются, прерванный рендер продолжается."""
    s = bpy.context.scene
    for sid, sh in track.shots.items():
        if shots and sid not in shots: continue
        os.makedirs(out if stills else f"{out}/{sid}", exist_ok=True); fr = [int(sh["frames"] * .55)] if stills else range(0, sh["frames"], step)
        for i in fr:
            p = f"{out}/{sid}.jpg" if stills else f"{out}/{sid}/{i:05d}.jpg"
            if not stills and os.path.exists(p) and os.path.getsize(p) > 1000: continue
            pose(sid, i / track.fps); s.render.filepath = p; bpy.ops.render.render(write_still=True)
        print("ГОТОВО", sid, flush=True)
