"""Total Beauty – scrollytelling-salon voor Blender (headless, 4.x/5.x).
Bouwt een low-poly luxe salon met 4 stops, een camerarit van 240 frames (30 fps)
met Track To op een meebewegende Empty, bakt de camera naar gewone keyframes,
bakt het licht in vertex-kleuren (Cycles) en exporteert naar .glb voor three.js.
Gebruik: python salon.py <uitmap> [samples]
"""
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix

OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].endswith(".py") else "out"
for a in sys.argv[1:]:
    if not a.endswith(".py") and not a.isdigit():
        OUT = a
SAMPLES = int(next((a for a in sys.argv[1:] if a.isdigit()), "48"))
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
col = scene.collection


def srgb(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)


MATS = {}


def mat(name, hexcol, metal=0.0, rough=0.6, emit=0.0):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*srgb(hexcol), 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = (*srgb(hexcol), 1)
        b.inputs["Emission Strength"].default_value = emit
    MATS[name] = m
    return m


# kleurenpalet van de site
FLOOR = lambda: mat("Vloer", "#cdb293", 0, 0.5)
WALL = lambda: mat("Muur", "#eedfd5", 0, 0.9)
WALL2 = lambda: mat("Muur2", "#e6d0c2", 0, 0.9)
SAND = lambda: mat("Zand", "#efe4d6", 0, 0.8)
ROSE = lambda: mat("Roze", "#c98b7b", 0, 0.85)
BLUSH = lambda: mat("Blush", "#d9a99a", 0, 0.85)
CREAM = lambda: mat("Creme", "#fbf6ef", 0, 0.6)
WOOD = lambda: mat("Hout", "#a57c5b", 0, 0.6)
ESP = lambda: mat("Espresso", "#3a2c25", 0, 0.5)
GREEN = lambda: mat("Blad", "#7f9a77", 0, 0.8)
GOLD = lambda: mat("Goud", "#e2bd84", 1, 0.25)
MIRROR = lambda: mat("Spiegel", "#eef0f2", 1, 0.03)
GLOW = lambda: mat("Licht", "#fff1d8", 0, 0.5, emit=6)
SKY = lambda: mat("Lucht", "#ffe9cf", 0, 0.5, emit=2.2)


def link(ob):
    col.objects.link(ob)
    return ob


def mesh_ob(bm, name, m, smooth=False):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    me.materials.append(m)
    return link(bpy.data.objects.new(name, me))


def box(name, m, size, loc, rot=0.0, bevel=0.0, seg=1):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=seg, affect="EDGES", profile=0.5)
    ob = mesh_ob(bm, name, m)
    ob.location = loc
    ob.rotation_euler.z = rot
    return ob


def grid(name, m, sx, sy, cell, loc, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=max(1, round(sx / cell)), y_segments=max(1, round(sy / cell)), size=0.5)
    bmesh.ops.scale(bm, vec=(sx, sy, 1), verts=bm.verts)
    ob = mesh_ob(bm, name, m)
    ob.location = loc
    ob.rotation_euler = rot
    return ob


def cyl(name, m, r, h, loc, seg=24, r2=None, smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h)
    ob = mesh_ob(bm, name, m, smooth)
    ob.location = loc
    return ob


def ball(name, m, r, loc, sub=2, scale=(1, 1, 1)):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    ob = mesh_ob(bm, name, m, True)
    ob.location = loc
    ob.scale = scale
    return ob


def lathe(name, m, prof, loc, seg=32):
    bm = bmesh.new()
    vs = [bm.verts.new((r, 0, z)) for r, z in prof]
    es = [bm.edges.new((vs[i], vs[i + 1])) for i in range(len(vs) - 1)]
    bmesh.ops.spin(bm, geom=vs + es, cent=(0, 0, 0), axis=(0, 0, 1), angle=math.tau, steps=seg, use_merge=True)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = mesh_ob(bm, name, m, True)
    ob.location = loc
    return ob


def torus(name, m, R, r, loc, rot=(0, 0, 0), arc=math.tau, major=32, minor=10):
    bm = bmesh.new()
    closed = arc >= math.tau - 1e-6
    n = major if closed else major + 1
    rings = []
    for i in range(n):
        a = arc * i / major
        rings.append([bm.verts.new(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b)))
                      for b in (math.tau * j / minor for j in range(minor))])
    for i in range(n if closed else n - 1):
        A, B = rings[i], rings[(i + 1) % n]
        for j in range(minor):
            bm.faces.new((A[j], B[j], B[(j + 1) % minor], A[(j + 1) % minor]))
    if not closed:
        bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = mesh_ob(bm, name, m, True)
    ob.location = loc
    ob.rotation_euler = rot
    return ob


def arch(name, m, w, h, depth, t, loc, rotz=0.0):
    """Boog (twee pijlers + halve ring) als één object, opening w breed, h hoog."""
    R = w / 2 + t / 2
    parts = []
    bm = bmesh.new()
    # halve ring met rechthoekige doorsnede
    segs = 24
    for i in range(segs):
        a0, a1 = math.pi * i / segs, math.pi * (i + 1) / segs
        quad = []
        for a in (a0, a1):
            for rr in (R - t / 2, R + t / 2):
                for y in (-depth / 2, depth / 2):
                    quad.append(bm.verts.new((rr * math.cos(a), y, h - w / 2 + rr * math.sin(a))))
        v = quad
        # 8 hoekpunten -> 4 zijvlakken
        bm.faces.new((v[0], v[1], v[5], v[4]))
        bm.faces.new((v[2], v[6], v[7], v[3]))
        bm.faces.new((v[0], v[4], v[6], v[2]))
        bm.faces.new((v[1], v[3], v[7], v[5]))
    for sx in (-1, 1):
        x = sx * R
        bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation((x, 0, (h - w / 2) / 2)) @ Matrix.Diagonal((t, depth, h - w / 2, 1)))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = mesh_ob(bm, name, m)
    ob.location = loc
    ob.rotation_euler.z = rotz
    return ob


def text(name, body, m, size, loc, rot=(math.pi / 2, 0, 0), extrude=0.03):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.size = size
    cu.extrude = extrude
    cu.bevel_depth = 0.004
    cu.resolution_u = 3
    cu.align_x = "CENTER"
    ob = link(bpy.data.objects.new(name, cu))
    ob.location = loc
    ob.rotation_euler = rot
    cu.materials.append(m)
    return ob


def pampas(base, n, hgt):
    """Pampasgras: dunne stelen met zachte pluimen (luxe-salon look)."""
    PL = mat("Pampas", "#ead9bf", 0, 0.95)
    for k in range(n):
        a = k / n * math.tau + 0.4 * (k % 2)
        tilt = 0.12 + 0.1 * (k % 3)
        h = hgt * (0.75 + 0.25 * ((k * 5) % 4) / 3)
        d = Vector((math.sin(tilt) * math.cos(a), math.sin(tilt) * math.sin(a), math.cos(tilt)))
        top = base + d * h
        st = cyl("steel", SAND(), 0.008, h, base + d * h / 2, 5, smooth=False)
        st.rotation_euler = Vector((0, 0, 1)).rotation_difference(d).to_euler()
        pl = ball("pluim", PL, 0.07, top, 1, (1, 1, 3.2))
        pl.rotation_euler = st.rotation_euler


# =============================================================== RUIMTE
W, D = 12.0, 21.0  # breedte (x), diepte (y), van y=-2 tot 19
grid("vloer", FLOOR(), W, D, 0.5, (0, 8.5, 0))
# visgraat-accent: loper in het midden
grid("loper", SAND(), 2.2, 13, 0.5, (0, 7.5, 0.005))
grid("muur_l", WALL(), D, 4.5, 0.5, (-W / 2, 8.5, 2.25), (math.pi / 2, 0, math.pi / 2))
grid("muur_r", WALL(), D, 4.5, 0.5, (W / 2, 8.5, 2.25), (math.pi / 2, 0, -math.pi / 2))
grid("muur_a", WALL2(), W, 4.5, 0.5, (0, 19, 2.25), (math.pi / 2, 0, 0))
# lambrisering-lijsten
for x, r in ((-W / 2 + 0.03, 0), (W / 2 - 0.03, 0)):
    box("plint", CREAM(), (0.06, D, 0.14), (x, 8.5, 0.07))
    box("lijst", GOLD(), (0.04, D, 0.03), (x, 8.5, 1.05))

# ============================================================ STOP 1 – entree
S1 = Vector((0, 2.0, 0))
arch("entree", CREAM(), 2.6, 3.4, 0.5, 0.35, S1)
torus("entree_goud", GOLD(), 1.475, 0.025, S1 + Vector((0, -0.27, 3.4 - 1.3)), rot=(math.pi / 2, 0, 0), arc=math.pi, major=32, minor=8)
# frontwand naast de boog
for sx in (-1, 1):
    grid("front", WALL2(), 4.4, 4.5, 0.4, (sx * 3.8, 1.8, 2.25), (math.pi / 2, 0, 0))
    grid("front_in", WALL2(), 4.4, 4.5, 0.5, (sx * 3.8, 2.2, 2.25), (-math.pi / 2, 0, 0))
grid("front_top", WALL2(), 3.2, 1.1, 0.4, (0, 1.8, 3.95), (math.pi / 2, 0, 0))
grid("plafond", mat("Plafond", "#f7efe6", 0, 0.9), W, D, 0.75, (0, 8.5, 4.5), (math.pi, 0, 0))
text("naam", "Total Beauty", mat("GoudTekst", "#b8894a", 1, 0.38), 0.42, (0, 1.76, 3.72), extrude=0.025)
# plantenbakken bij de deur
for sx in (-1, 1):
    p = Vector((sx * 2.1, 1.3, 0))
    lathe("pot", CREAM(), [(0, 0.6), (0.26, 0.6), (0.3, 0.5), (0.22, 0.0), (0, 0)][::-1], p, 20)
    pampas(p + Vector((0, 0, 0.55)), 9, 1.3)

# ======================================================== STOP 2 – diensten
S2 = Vector((-4.6, 7.5, 0))
# kaptafel tegen linkermuur: ronde spiegel, console, stoel, trolley
torus("spiegel_lijst", GOLD(), 0.62, 0.05, S2 + Vector((-1.3, 0, 1.75)), rot=(math.pi / 2, 0, math.pi / 2), major=40, minor=10)
sp = cyl("spiegel", MIRROR(), 0.6, 0.02, S2 + Vector((-1.36, 0, 1.75)), seg=40, smooth=False)
sp.rotation_euler = (0, math.pi / 2, 0)
box("console", CREAM(), (0.55, 1.6, 0.08), S2 + Vector((-1.1, 0, 0.82)), bevel=0.02, seg=2)
for dy in (-0.7, 0.7):
    cyl("poot", GOLD(), 0.025, 0.82, S2 + Vector((-0.95, dy, 0.41)), 10)
for i, c in enumerate(("#c98a6a", "#f2e6d8", "#e2bd84")):
    lathe("fles", mat("Fles" + str(i), c, 0, 0.3), [(0, 0), (0.05, 0), (0.055, 0.16), (0.03, 0.2), (0.02, 0.26), (0, 0.26)][::-1],
          S2 + Vector((-1.15, -0.5 + i * 0.16, 0.86)), 14)
# kappersstoel (roze velours)
chair = S2 + Vector((0.2, 0, 0))
cyl("voet", GOLD(), 0.36, 0.06, chair + Vector((0, 0, 0.03)), 28)
cyl("kolom", GOLD(), 0.06, 0.45, chair + Vector((0, 0, 0.28)), 12)
box("zit", ROSE(), (0.62, 0.62, 0.18), chair + Vector((0, 0, 0.58)), bevel=0.07, seg=3)
box("rug", ROSE(), (0.16, 0.62, 0.72), chair + Vector((0.3, 0, 0.98)), bevel=0.07, seg=3)
for dy in (-0.33, 0.33):
    box("leuning", ROSE(), (0.5, 0.1, 0.1), chair + Vector((0.05, dy, 0.78)), bevel=0.04, seg=2)
# trolley
tr = S2 + Vector((-0.2, 1.15, 0))
for z in (0.2, 0.55, 0.9):
    cyl("blad_tr", CREAM(), 0.24, 0.04, tr + Vector((0, 0, z)), 20)
cyl("stang", GOLD(), 0.02, 0.9, tr + Vector((0, 0, 0.47)), 8)
ball("haardroger", ESP(), 0.09, tr + Vector((0.05, 0, 0.99)), 1, (1.6, 0.8, 0.8))
# hanglamp boven de stoel
cyl("snoer", ESP(), 0.008, 1.4, chair + Vector((0, 0, 3.8)), 6)
lathe("kap", GOLD(), [(0, 0.3), (0.05, 0.3), (0.28, 0.0), (0.27, -0.01), (0, -0.01)], chair + Vector((0, 0, 2.8)), 28)
ball("lamp", GLOW(), 0.08, chair + Vector((0, 0, 2.82)), 1)

# =================================================== STOP 3 – kwaliteit/over ons
S3 = Vector((4.3, 11.5, 0.3))
box("podium3", SAND(), (3.4, 4.2, 0.3), S3 + Vector((0.0, 0, -0.15)), bevel=0.03, seg=2)
# wandkast met producten
box("kast", CREAM(), (0.45, 3.0, 2.4), S3 + Vector((1.45, 0, 1.2)), bevel=0.02)
for z in (0.55, 1.15, 1.75):
    box("plank", GOLD(), (0.5, 2.9, 0.03), S3 + Vector((1.2, 0, z)))
    for k in range(7):
        c = ("#c98a6a", "#fbf6ef", "#d9a99a", "#e2bd84")[k % 4]
        h = 0.2 + 0.08 * ((k * 7) % 3)
        lathe("product", mat("Prod" + c, c, 0, 0.35), [(0, h), (0.045, h), (0.06, h - 0.05), (0.06, 0), (0, 0)][::-1],
              S3 + Vector((1.2, -1.2 + k * 0.4, z + 0.015)), 12)
# wasstoel (backwash): kom + stoel
ws = S3 + Vector((-0.4, -1.0, 0))
box("wasstoel_zit", BLUSH(), (1.2, 0.6, 0.35), ws + Vector((-0.3, 0, 0.45)), bevel=0.1, seg=3)
box("wasstoel_rug", BLUSH(), (0.5, 0.6, 0.18), ws + Vector((0.35, 0, 0.75)), bevel=0.08, seg=3).rotation_euler.y = -0.6
lathe("waskom", CREAM(), [(0, 0.0), (0.3, 0.0), (0.33, 0.25), (0.31, 0.27), (0.27, 0.06), (0, 0.06)][::-1], ws + Vector((0.8, 0, 0.75)), 28)
cyl("waszuil", CREAM(), 0.12, 0.75, ws + Vector((0.8, 0, 0.375)), 16)
# grote plant
pl = S3 + Vector((-0.9, 1.5, 0))
lathe("pot3", ESP(), [(0, 0.55), (0.3, 0.55), (0.28, 0.0), (0, 0)][::-1], pl, 20)
pampas(pl + Vector((0, 0, 0.55)), 13, 1.6)
# "erkend leerbedrijf" medaille aan de muur
torus("medaille", GOLD(), 0.32, 0.03, S3 + Vector((1.68 - 0.02, 0, 3.0)), rot=(math.pi / 2, 0, math.pi / 2), major=32, minor=8)
text("ster", "✦", GOLD(), 0.4, S3 + Vector((1.64, 0, 2.86)), rot=(math.pi / 2, 0, math.pi / 2))

# ==================================================== STOP 4 – contact/afspraak
S4 = Vector((0, 16.2, 0.6))
box("podium4", SAND(), (6.0, 5.6, 0.6), Vector((0, 16.2, 0.3)), bevel=0.03, seg=2)
for i in range(3):  # treden
    box("trede", CREAM(), (2.4, 0.35, 0.2 * (i + 1)), Vector((0, 13.4 - 0.35 * (2 - i) + 0.35, 0.1 * (i + 1))))
# boogvenster met lucht
arch("venster", CREAM(), 2.4, 3.6, 0.3, 0.25, Vector((0, 18.85, 0.6)))
grid("lucht", SKY(), 2.4, 2.6, 2.6, Vector((0, 18.97, 0.6 + 1.3)), (math.pi / 2, 0, 0))
ball("lucht_boog", SKY(), 1.2, Vector((0, 18.97, 0.6 + 2.4)), 2, (1, 0.02, 1))
# ronde balie
torus("balie", CREAM(), 1.25, 0.22, S4 + Vector((0, 0.2, 0.5)), rot=(0, 0, math.pi), arc=math.pi, major=28, minor=10).scale = (1, 1, 2.3)
torus("balie_rand", GOLD(), 1.25, 0.035, S4 + Vector((0, 0.2, 1.02)), rot=(0, 0, math.pi), arc=math.pi, major=28, minor=8)
# vaas met bloemen
v = S4 + Vector((0.9, -0.55, 1.0))
lathe("vaas", CREAM(), [(0, 0.4), (0.08, 0.4), (0.06, 0.3), (0.12, 0.12), (0.08, 0.0), (0, 0)][::-1], v, 18)
for k in range(9):
    a = k * 2.4
    rr = 0.05 + 0.03 * (k % 3)
    ball("bloem", mat("Bloem" + str(k % 2), ("#e7a9a0", "#f5dcd3")[k % 2], 0, 0.8), 0.07,
         v + Vector((rr * 2.2 * math.cos(a), rr * 2.2 * math.sin(a), 0.45 + 0.05 * (k % 3))), 1)
# hanglampen boven de balie
for dx in (-0.9, 0, 0.9):
    p = S4 + Vector((dx, 0.2, 0))
    cyl("snoer", ESP(), 0.008, 1.0, p + Vector((0, 0, 3.4)), 6)
    ball("bol_lamp", GOLD(), 0.16, p + Vector((0, 0, 2.75)), 2, (1, 1, 0.8))
    ball("lampje", GLOW(), 0.06, p + Vector((0, 0, 2.66)), 1)


# ================================================================ LICHT
world = bpy.data.worlds.new("wereld")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (*srgb("#f6efe6"), 1)
bg.inputs["Strength"].default_value = 0.35


def area(loc, size, energy, color="#fff1dc", rot=(0, 0, 0)):
    ld = bpy.data.lights.new("vlak", "AREA")
    ld.size = size
    ld.energy = energy
    ld.color = srgb(color)
    ob = link(bpy.data.objects.new("vlak", ld))
    ob.location = loc
    ob.rotation_euler = rot
    return ob


area((0, 6, 4.35), 5, 260)
area((0, 13, 4.35), 5, 240)
area((0, -6, 2.5), 8, 900, rot=(math.radians(85), 0, 0))
area((0, 18.6, 2.4), 2.4, 160, "#ffe3c4", rot=(math.radians(-90), 0, 0))
for p in (Vector((-4.4, 7.5, 2.7)), Vector((0, 16.4, 3.2))):
    pl_ = bpy.data.lights.new("punt", "POINT"); pl_.energy = 45; pl_.color = srgb("#ffd9a8"); pl_.shadow_soft_size = 0.3
    link(bpy.data.objects.new("punt", pl_)).location = p

# ================================================================ CAMERA
scene.render.fps = 30
scene.frame_start, scene.frame_end = 1, 240
camd = bpy.data.cameras.new("Camera")
camd.lens = 24
camd.clip_start, camd.clip_end = 0.1, 60
cam = link(bpy.data.objects.new("Camera", camd))
scene.camera = cam
target = link(bpy.data.objects.new("Doel", None))
tt = cam.constraints.new("TRACK_TO")
tt.target = target
tt.track_axis = "TRACK_NEGATIVE_Z"
tt.up_axis = "UP_Y"

KEYS = [  # frame, camera, doel
    (1, (0.0, -4.2, 1.75), (0.0, 4.0, 1.9)),
    (80, (-0.6, 4.6, 1.65), (-5.3, 7.5, 1.25)),
    (160, (0.6, 8.6, 2.0), (5.2, 11.6, 1.45)),
    (240, (0.0, 12.2, 2.1), (0.0, 17.5, 2.0)),
]
for f, c, t in KEYS:
    cam.location = c; cam.keyframe_insert("location", frame=f)
    target.location = t; target.keyframe_insert("location", frame=f)
# zachte Bezier-curven (auto-clamped = geen doorschieten)
for ob in (cam, target):
    for fc in ob.animation_data.action.fcurves if hasattr(ob.animation_data.action, "fcurves") else []:
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"; kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"

# bakken naar gewone keyframes (locatie + rotatie), constraint eraf
bpy.ops.object.select_all(action="DESELECT")
cam.select_set(True)
bpy.context.view_layer.objects.active = cam
bpy.ops.nla.bake(frame_start=1, frame_end=240, step=1, only_selected=True, visual_keying=True,
                 clear_constraints=True, use_current_action=True, bake_types={"OBJECT"})
cam.rotation_mode = "QUATERNION" if False else cam.rotation_mode

# ================================================== TEKST -> MESH, LICHT BAKKEN
bpy.ops.object.select_all(action="DESELECT")
for ob in list(col.objects):
    if ob.type == "FONT":
        ob.select_set(True); bpy.context.view_layer.objects.active = ob
bpy.ops.object.convert(target="MESH")

NOBAKE = {"Goud", "GoudTekst", "Spiegel", "Licht", "Lucht"}
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = False
scene.render.bake.target = "VERTEX_COLORS"
scene.render.bake.use_pass_direct = True
scene.render.bake.use_pass_indirect = True
scene.render.bake.use_pass_color = True

meshes = [o for o in col.objects if o.type == "MESH"]
bake = [o for o in meshes if o.data.materials and o.data.materials[0].name not in NOBAKE]
for o in bake:
    o.data.color_attributes.new("Licht", "BYTE_COLOR", "CORNER")
    o.data.color_attributes.active_color = o.data.color_attributes["Licht"]
bpy.ops.object.select_all(action="DESELECT")
for o in bake:
    o.select_set(True)
bpy.context.view_layer.objects.active = bake[0]
print("bakken:", len(bake), "objecten,", sum(len(o.data.vertices) for o in bake), "vertices")
bpy.ops.object.bake(type="DIFFUSE", target="VERTEX_COLORS")

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes)
print("driehoeken totaal:", tris)

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "salon.blend"))
bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "salon.glb"), export_format="GLB",
                          export_cameras=True, export_lights=False, export_animations=True,
                          export_frame_range=True, export_force_sampling=True, export_frame_step=1,
                          export_texcoords=False, export_normals=True, export_apply=True,
                          export_vertex_color="ACTIVE", export_yup=True)
print("klaar")
