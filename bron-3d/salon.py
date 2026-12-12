"""Total Beauty Enschede – 3D-salon volgens de echte plattegrond (Blender, headless).
Bouwt de ruimte + inrichting, bakt het licht (Cycles) in een lightmap en exporteert .glb voor three.js.
Gebruik: python salon3.py <uitmap> <lightmap-px> <samples>
Assen (Blender): x = links->rechts (0..8 m), y = voor->achter (0..9 m), z = omhoog.
"""
import bpy, bmesh, math, sys, os
import numpy as np
from mathutils import Vector, Matrix

args = [a for a in sys.argv[1:] if not a.endswith(".py")]
OUT = args[0] if args else "out3"
LM = int(args[1]) if len(args) > 1 else 2048
SAMPLES = int(args[2]) if len(args) > 2 else 128
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
col = scene.collection
W, D, H = 8.0, 9.0, 2.8


def lin(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1,)


M = {}


def mat(name, color, rough=0.6, metal=0.0, emit=0.0):
    """Materiaal; de naam bepaalt in three.js welke textuur/instelling het krijgt."""
    if name in M:
        return M[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(color)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = lin(color)
        b.inputs["Emission Strength"].default_value = emit
    M[name] = m
    return m


# materialen (kleuren uit de beschrijving van de echte salon)
FLOOR = mat("Vloer", "#c9ad8a", 0.45)
WALL = mat("Muur", "#eae7e2", 0.9)
CEIL = mat("Plafond", "#f4f3f0", 0.9)
GRID = mat("Plafondrooster", "#dcdad6", 0.6)
LED = mat("Ledpaneel", "#fff8ee", 0.5, emit=9.0)
BLACK = mat("Zwartmetaal", "#1a1a1a", 0.45)
LEATHER = mat("Leer", "#8b5a2b", 0.55)
BLEATHER = mat("ZwartLeer", "#202020", 0.5)
WOOD = mat("Hout", "#4a3525", 0.55)
MIRROR = mat("Spiegel", "#dfe3e6", 0.03, 1.0)
CERAMIC_B = mat("ZwartKeramiek", "#151515", 0.2)
WHITE = mat("Wit", "#f5f5f2", 0.4)
DOOR = mat("Deur", "#e3e0db", 0.5)
PLANTWALL = mat("Plantenwand", "#4c7a3c", 0.8)
POSTER = [mat(f"Poster{i}", "#9a9a9a", 0.5) for i in (1, 2, 3)]
DAY = mat("Daglicht", "#fdf8f0", 0.5, emit=4.0)
GLOWW = mat("Logolicht", "#ffe2b8", 0.5, emit=3.0)
# kleine spullen (niet in de lightmap)
LEAF = mat("Blad", "#4f8a3c", 0.7)
CUP = mat("Kopje", "#fbfbf9", 0.25)
COFFEE = mat("Koffie", "#3b2416", 0.2)
COOKIE = mat("Koekje", "#c98d4f", 0.8)
BOTTLES = [mat("Fles" + c, c, 0.3) for c in ("#f1ece6", "#1d1d1d", "#b9875a", "#d9c7b0", "#3a3a3a")]
COATS = [mat("Jas" + c, c, 0.85) for c in ("#a9805a", "#2a2a2a", "#8c8f93")]
PLANT_POT = mat("Pot", "#e9e6e1", 0.5)
GOLD = mat("Goud", "#c9a45c", 0.3, 0.9)
TUBES = [mat("Tube" + c, c, 0.35) for c in ("#b23a48", "#e0a43a", "#5b3a8c", "#2f7f6f")]
TOWEL = mat("Handdoek", "#f7f5f1", 0.9)
HANGWOOD = mat("Hangerhout", "#a97c50", 0.5)
HOUT_DONKER = HANGWOOD
RAAM = mat("Raamlicht", "#fff1dc", 0.5, emit=4.0)


def link(ob):
    col.objects.link(ob)
    return ob


def from_bm(bm, name, m):
    me = bpy.data.meshes.new(name)
    if not bm.loops.layers.uv:
        bm.loops.layers.uv.new("UVMap")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(m)
    ob = link(bpy.data.objects.new(name, me))
    return ob


def box(name, m, sx, sy, sz, x, y, z, rz=0.0, bevel=0.0, seg=2, prop=False):
    """Blok met midden-onder op (x,y,z)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1, calc_uvs=True)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(0, 0, sz / 2), verts=bm.verts)
    ob = from_bm(bm, name, m)
    ob.location = (x, y, z)
    ob.rotation_euler.z = rz
    if bevel:
        bv = ob.modifiers.new("b", "BEVEL"); bv.width = bevel; bv.segments = seg; bv.harden_normals = True
    ob["prop"] = prop
    return ob


def plane(name, m, sx, sy, loc, rot=(0, 0, 0), cell=None, prop=False):
    bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")
    nx = max(1, round(sx / cell)) if cell else 1
    ny = max(1, round(sy / cell)) if cell else 1
    bmesh.ops.create_grid(bm, x_segments=nx, y_segments=ny, size=0.5, calc_uvs=True)
    bmesh.ops.scale(bm, vec=(sx, sy, 1), verts=bm.verts)
    ob = from_bm(bm, name, m)
    ob.location = loc
    ob.rotation_euler = rot
    ob["prop"] = prop
    ob["vlak"] = True
    return ob


def cyl(name, m, r, h, x, y, z, seg=32, r2=None, prop=False, rot=(0, 0, 0), smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h, calc_uvs=True)
    bmesh.ops.translate(bm, vec=(0, 0, h / 2), verts=bm.verts)
    ob = from_bm(bm, name, m)
    ob.location = (x, y, z)
    ob.rotation_euler = rot
    if smooth:
        for p in ob.data.polygons:
            p.use_smooth = len(p.vertices) == 4
    ob["prop"] = prop
    return ob


def lathe(name, m, prof, x, y, z, seg=40, prop=False):
    bm = bmesh.new()
    vs = [bm.verts.new((r, 0, h)) for r, h in prof]
    es = [bm.edges.new((vs[i], vs[i + 1])) for i in range(len(vs) - 1)]
    bmesh.ops.spin(bm, geom=vs + es, cent=(0, 0, 0), axis=(0, 0, 1), angle=math.tau, steps=seg, use_merge=True)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = from_bm(bm, name, m)
    ob.location = (x, y, z)
    for p in ob.data.polygons:
        p.use_smooth = True
    ob["prop"] = prop
    return ob


def sphere(name, m, r, x, y, z, scale=(1, 1, 1), prop=False):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=r, calc_uvs=True)
    ob = from_bm(bm, name, m)
    ob.location = (x, y, z); ob.scale = scale
    for p in ob.data.polygons:
        p.use_smooth = True
    ob["prop"] = prop
    return ob


def rod(name, m, a, b, r=0.012, prop=False):
    a, b = Vector(a), Vector(b)
    d = b - a
    ob = cyl(name, m, r, d.length, 0, 0, 0, 10, prop=prop)
    ob.rotation_euler = Vector((0, 0, 1)).rotation_difference(d).to_euler()
    ob.location = a
    return ob


def text(name, body, m, size, loc, rot, extrude=0.02):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body; cu.size = size; cu.extrude = extrude; cu.align_x = "CENTER"; cu.bevel_depth = 0.002
    ob = link(bpy.data.objects.new(name, cu)); ob.location = loc; ob.rotation_euler = rot
    cu.materials.append(m)
    ob["prop"] = False
    return ob


# ============================================================ RUIMTE
plane("vloer", FLOOR, W, D, (W / 2, D / 2, 0), cell=0.5)
plane("plafond", CEIL, W, D, (W / 2, D / 2, H), (math.pi, 0, 0), cell=0.6)
plane("muur_links", WALL, D, H, (0, D / 2, H / 2), (math.pi / 2, 0, math.pi / 2), cell=0.5)
PX0_, PX1_, PH_ = 0.425, 1.375, 2.1
BR = (math.pi / 2, 0, math.pi)
plane("muur_achter_l", WALL, PX0_, H, (PX0_ / 2, D, H / 2), BR, cell=0.5)
plane("muur_achter_r", WALL, W - PX1_, H, ((PX1_ + W) / 2, D, H / 2), BR, cell=0.5)
plane("muur_achter_b", WALL, PX1_ - PX0_, H - PH_, ((PX0_ + PX1_) / 2, D, (PH_ + H) / 2), BR)
# berging achter de doorgang (camera gaat er niet in)
BX0, BX1, BD, BH = 0.1, 1.9, 1.4, 2.4
plane("berging_vloer", FLOOR, BX1 - BX0, BD, ((BX0 + BX1) / 2, D + BD / 2, 0), cell=0.5)
plane("berging_plafond", CEIL, BX1 - BX0, BD, ((BX0 + BX1) / 2, D + BD / 2, BH), (math.pi, 0, 0))
plane("berging_achter", WALL, BX1 - BX0, BH, ((BX0 + BX1) / 2, D + BD, BH / 2), (math.pi / 2, 0, 0), cell=0.5)
plane("berging_l", WALL, BD, BH, (BX0, D + BD / 2, BH / 2), (math.pi / 2, 0, math.pi / 2), cell=0.5)
plane("berging_r", WALL, BD, BH, (BX1, D + BD / 2, BH / 2), (math.pi / 2, 0, math.pi / 2), cell=0.5)
plane("berging_voor_l", WALL, PX0_ - BX0, BH, ((BX0 + PX0_) / 2, D + 0.002, BH / 2), (math.pi / 2, 0, 0))
plane("berging_voor_r", WALL, BX1 - PX1_, BH, ((PX1_ + BX1) / 2, D + 0.002, BH / 2), (math.pi / 2, 0, 0))
plane("berging_voor_b", WALL, PX1_ - PX0_, BH - PH_, ((PX0_ + PX1_) / 2, D + 0.002, (PH_ + BH) / 2), (math.pi / 2, 0, 0))
box("berging_led", LED, 0.5, 0.5, 0.012, 1.0, D + 0.8, BH - 0.015)
# voorgevel met groot breed raam (van de koffiehoek tot de kapstok): x 0.7..7.5, z 0.45..2.4
FX0, FX1, FZ0, FZ1 = 0.7, 7.5, 0.45, 2.4
FR = (math.pi / 2, 0, 0)
plane("muur_voor_onder", WALL, W, FZ0, (W / 2, 0, FZ0 / 2), FR, cell=0.5)
plane("muur_voor_boven", WALL, W, H - FZ1, (W / 2, 0, (FZ1 + H) / 2), FR, cell=0.5)
plane("muur_voor_links", WALL, FX0, FZ1 - FZ0, (FX0 / 2, 0, (FZ0 + FZ1) / 2), FR, cell=0.5)
plane("muur_voor_rechts", WALL, W - FX1, FZ1 - FZ0, ((FX1 + W) / 2, 0, (FZ0 + FZ1) / 2), FR, cell=0.5)
plane("raamlicht", RAAM, FX1 - FX0, FZ1 - FZ0, ((FX0 + FX1) / 2, -0.14, (FZ0 + FZ1) / 2), FR)
plane("dag_onder", WALL, FX1 - FX0, 0.14, ((FX0 + FX1) / 2, -0.07, FZ0), (0, 0, 0))
plane("dag_boven", WALL, FX1 - FX0, 0.14, ((FX0 + FX1) / 2, -0.07, FZ1), (math.pi, 0, 0))
plane("dag_links", WALL, FZ1 - FZ0, 0.14, (FX0, -0.07, (FZ0 + FZ1) / 2), (0, math.pi / 2, 0))
plane("dag_rechts", WALL, FZ1 - FZ0, 0.14, (FX1, -0.07, (FZ0 + FZ1) / 2), (0, -math.pi / 2, 0))
# zwarte kozijnen: omlijsting, 4 staanders, kalf
NV = 5
for k in range(NV + 1):
    x = FX0 + (FX1 - FX0) * k / NV
    box("raamkozijn", BLACK, 0.06, 0.08, FZ1 - FZ0, x, -0.05, FZ0)
for zz in (FZ0, FZ1 - 0.06, FZ0 + 1.45):
    box("raamkozijn", BLACK, FX1 - FX0 + 0.06, 0.08, 0.06, (FX0 + FX1) / 2, -0.05, zz)
box("vensterbank", WALL, FX1 - FX0 + 0.1, 0.18, 0.03, (FX0 + FX1) / 2, 0.02, FZ0 - 0.03)
# rechtermuur met deuropening (y 1.6..2.9, tot 2.2 hoog)
EY0, EY1, EH = 1.6, 2.9, 2.25
plane("muur_rechts_a", WALL, EY0, H, (W, EY0 / 2, H / 2), (math.pi / 2, 0, -math.pi / 2), cell=0.5)
plane("muur_rechts_b", WALL, D - EY1, H, (W, (EY1 + D) / 2, H / 2), (math.pi / 2, 0, -math.pi / 2), cell=0.5)
plane("muur_rechts_c", WALL, EY1 - EY0, H - EH, (W, (EY0 + EY1) / 2, (EH + H) / 2), (math.pi / 2, 0, -math.pi / 2), cell=0.5)
# entreenis
NX = 1.3
plane("nis_vloer", FLOOR, NX, EY1 - EY0, (W + NX / 2, (EY0 + EY1) / 2, 0), cell=0.5)
plane("nis_plafond", CEIL, NX, EY1 - EY0, (W + NX / 2, (EY0 + EY1) / 2, EH), (math.pi, 0, 0))
plane("nis_l", WALL, NX, EH, (W + NX / 2, EY0, EH / 2), (math.pi / 2, 0, 0), cell=0.4)
plane("nis_r", WALL, NX, EH, (W + NX / 2, EY1, EH / 2), (math.pi / 2, 0, math.pi), cell=0.4)
plane("buitenlicht", DAY, EY1 - EY0, EH, (W + NX, (EY0 + EY1) / 2, EH / 2), (math.pi / 2, 0, math.pi / 2))
# glazen deur: zwart kozijn
for yy in (EY0 + 0.03, EY1 - 0.03):
    box("kozijn", BLACK, 0.05, 0.05, EH, W + NX - 0.05, yy, 0)
box("kozijn_boven", BLACK, 0.05, EY1 - EY0, 0.06, W + NX - 0.05, (EY0 + EY1) / 2, EH - 0.06)
box("deurgreep", BLACK, 0.04, 0.03, 0.6, W + NX - 0.1, EY0 + 0.25, 0.8)
# plinten
for (sx, sy, x, y) in ((0.015, D, 0.008, D / 2), (PX0_, 0.015, PX0_ / 2, D - 0.008), (W - PX1_, 0.015, (PX1_ + W) / 2, D - 0.008), (W, 0.015, W / 2, 0.008),
                       (0.015, EY0, W - 0.008, EY0 / 2), (0.015, D - EY1, W - 0.008, (D + EY1) / 2)):
    box("plint", WALL, sx, sy, 0.08, x, y, 0)
# systeemplafond: rooster + ledpanelen
for i in range(1, int(W / 0.6) + 1):
    box("rooster", GRID, 0.025, D, 0.01, i * 0.6 - 0.2, D / 2, H - 0.01)
for j in range(1, int(D / 0.6) + 1):
    box("rooster", GRID, W, 0.025, 0.01, W / 2, j * 0.6 - 0.1, H - 0.01)
LEDS = [(1.6, 1.2), (4.6, 1.2), (1.6, 3.6), (4.6, 3.6), (1.6, 6.0), (4.6, 6.0), (1.6, 8.0), (6.4, 7.5), (6.4, 4.8), (6.4, 2.4)]
for (x, y) in LEDS:
    box("led", LED, 0.58, 0.58, 0.012, x, y, H - 0.02)

# ============================================================ V – voorraaddeur (linksachter)
dx = (PX0_ + PX1_) / 2
for xx in (PX0_ + 0.025, PX1_ - 0.025):
    box("doorgang_kozijn", BLACK, 0.05, 0.14, PH_, xx, D + 0.02, 0)
box("doorgang_kozijn", BLACK, PX1_ - PX0_, 0.14, 0.05, dx, D + 0.02, PH_ - 0.05)
# in de berging: houten stellingkast met opgevouwen handdoeken, kappers-trolley, plant
for zz in (0.0, 0.45, 0.9, 1.35, 1.8):
    box("stelling_plank", WOOD, 0.75, 0.38, 0.025, 0.55, D + BD - 0.2, zz)
for xx in (0.19, 0.91):
    box("stelling_staander", WOOD, 0.03, 0.38, 1.83, xx, D + BD - 0.2, 0.0)
for zz in (0.47, 0.92, 1.37):
    for k in range(3):
        box("handdoek_gevouwen", TOWEL, 0.2, 0.28, 0.05, 0.3 + k * 0.24, D + BD - 0.22, zz + 0.025, bevel=0.015, prop=True)
        box("handdoek_gevouwen", TOWEL, 0.2, 0.28, 0.05, 0.3 + k * 0.24, D + BD - 0.22, zz + 0.075, bevel=0.015, prop=True)
lathe("berging_pot", PLANT_POT, [(0, 0), (0.15, 0), (0.18, 0.38), (0, 0.37)], 1.6, D + BD - 0.25, 0, 24)

# ============================================================ C – zithoek (linksvoor)
tx, ty = 1.8, 1.3
cyl("tafel_voet", BLACK, 0.18, 0.03, tx, ty, 0, 32)
cyl("tafel_poot", BLACK, 0.035, 0.42, tx, ty, 0.03, 16)
cyl("tafel_blad", WOOD, 0.42, 0.035, tx, ty, 0.45, 48)
cyl("tafel_rand", BLACK, 0.425, 0.012, tx, ty, 0.448, 48)


def kuipstoel(x, y, face):
    """Cognac leren kuipstoel met zwarte metalen pootjes, gericht naar 'face' (radialen)."""
    g = []
    for k in range(4):
        a = face + math.pi / 4 + k * math.pi / 2
        g.append(rod("stoelpoot", BLACK, (x + 0.2 * math.cos(a), y + 0.2 * math.sin(a), 0),
                     (x + 0.16 * math.cos(a), y + 0.16 * math.sin(a), 0.22), 0.012))
    g.append(cyl("zitting", LEATHER, 0.3, 0.12, x, y, 0.22, 40))
    sphere("kussen", LEATHER, 0.27, x, y, 0.36, (1, 1, 0.22))
    # kuip: halve ring, hoger achter
    bm = bmesh.new()
    segs = 28
    arc = math.radians(250)
    ring = []
    for i in range(segs + 1):
        a = face + math.pi - arc / 2 + arc * i / segs
        hgt = 0.34 + 0.16 * math.cos((i / segs - 0.5) * math.pi)
        for (r, z) in ((0.25, 0.3), (0.33, 0.3), (0.33, 0.3 + hgt), (0.25, 0.3 + hgt)):
            ring.append(bm.verts.new((x + r * math.cos(a), y + r * math.sin(a), z)))
    for i in range(segs):
        A = ring[i * 4:(i + 1) * 4]; B = ring[(i + 1) * 4:(i + 2) * 4]
        for j in range(4):
            bm.faces.new((A[j], A[(j + 1) % 4], B[(j + 1) % 4], B[j]))
    bm.faces.new(ring[0:4][::-1]); bm.faces.new(ring[-4:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = from_bm(bm, "kuip", LEATHER)
    bv = ob.modifiers.new("b", "BEVEL"); bv.width = 0.03; bv.segments = 3
    for p in ob.data.polygons:
        p.use_smooth = True
    ob["prop"] = False


for k in range(4):
    a = math.pi / 4 + k * math.pi / 2
    cx, cy = tx + 0.95 * math.cos(a), ty + 0.95 * math.sin(a)
    kuipstoel(cx, cy, math.atan2(ty - cy, tx - cx))
# koffie en koekjes
for k, (ox, oy) in enumerate(((-0.18, 0.1), (0.2, -0.12), (0.05, 0.22))):
    cyl("schotel", CUP, 0.07, 0.01, tx + ox, ty + oy, 0.485, 24, prop=True)
    lathe("kopje", CUP, [(0, 0), (0.033, 0), (0.042, 0.06), (0.038, 0.06), (0.03, 0.006), (0, 0.006)], tx + ox, ty + oy, 0.495, 24, prop=True)
    cyl("koffie", COFFEE, 0.035, 0.002, tx + ox, ty + oy, 0.545, 20, prop=True)
cyl("schaal", CUP, 0.11, 0.02, tx - 0.05, ty - 0.15, 0.485, 32, prop=True)
for k in range(6):
    a = k * 1.05
    c = cyl("koekje", COOKIE, 0.028, 0.01, tx - 0.05 + 0.05 * math.cos(a), ty - 0.15 + 0.05 * math.sin(a), 0.505 + 0.004 * (k % 2), 16, prop=True)
    c.rotation_euler = (0.15 * math.sin(k), 0.15 * math.cos(k), 0)
# tijdschrift op tafel
mag = box("tijdschrift", mat("Tijdschrift", "#d9c4b0", 0.5), 0.21, 0.28, 0.008, tx + 0.16, ty + 0.12, 0.485, rz=0.35, prop=True)
box("tijdschrift_cover", mat("Cover", "#2b2b2b", 0.4), 0.19, 0.12, 0.002, tx + 0.16 - 0.03, ty + 0.12 + 0.05, 0.493, rz=0.35, prop=True)
# grote plant in de hoek van de zithoek
lathe("plantpot", PLANT_POT, [(0, 0), (0.18, 0), (0.22, 0.45), (0.2, 0.46), (0, 0.44)], 0.35, 0.35, 0, 32)

# ============================================================ KA – kapstok (naast de ingang)
kx, ky = 3.55, 0.45
box("kap_voet", BLACK, 1.12, 0.42, 0.03, kx, ky, 0)
for sx in (-0.54, 0.54):
    box("kap_staander", BLACK, 0.03, 0.03, 1.75, kx + sx, ky, 0.03)
box("kap_stang", BLACK, 1.1, 0.025, 0.025, kx, ky, 1.7)
lathe("paraplubak", BLACK, [(0, 0), (0.12, 0), (0.12, 0.5), (0.11, 0.5), (0.11, 0.02), (0, 0.02)], kx + 0.78, ky + 0.06, 0, 24)
rod("paraplu", COATS[1], (kx + 0.76, ky + 0.04, 0.05), (kx + 0.82, ky + 0.08, 0.85), 0.018, prop=True)
cyl("paraplu_greep", HOUT_DONKER, 0.016, 0.1, kx + 0.82, ky + 0.08, 0.85, 10, prop=True)


def superring(w, d, n=32, p=2.6):
    """Doorsnede van een jas: afgeronde rechthoek (voorkant +y)."""
    pts = []
    for i in range(n):
        a = math.tau * i / n
        c, s = math.cos(a), math.sin(a)
        pts.append((w * math.copysign(abs(c) ** (2 / p), c), d * math.copysign(abs(s) ** (2 / p), s)))
    return pts


def loft(bm, rings, close_bottom=True, close_top=True):
    """rings: lijst van [(x,y,z), ...] met gelijke lengte -> gesloten buis."""
    vs = [[bm.verts.new(p) for p in r] for r in rings]
    n = len(rings[0])
    for a, b_ in zip(vs, vs[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b_[(i + 1) % n], b_[i]))
    if close_bottom:
        bm.faces.new(list(reversed(vs[0])))
    if close_top:
        bm.faces.new(vs[-1])


def front_y(w, d, x, p=2.6):
    t = min(1.0, abs(x) / w)
    return d * (1 - t ** p) ** (1 / p)


def jas(cx, cy, yaw, m, kind):
    """Echte jas aan een hanger: lijf met schouders, mouwen, revers, knopen/rits, zakken."""
    puffer = kind == "puffer"
    zh = {"trench": 0.62, "wol": 0.8, "puffer": 1.0}[kind]
    zs, zn = 1.555, 1.63
    bm = bmesh.new()
    rings, zs_list = [], []
    nz = 46
    for k in range(nz + 1):
        z = zh + (zn - zh) * k / nz
        t = (z - zh) / (zs - zh)
        if z <= zs:
            w = 0.215 + (0.03 if kind == "trench" else 0.012) * (1 - t) ** 2 - 0.018 * math.sin(math.pi * min(1, t * 1.25)) ** 2 * (0 if puffer else 1)
            d = 0.085 - 0.02 * t
        else:  # schouders lopen schuin op naar de hals, zoals de hanger
            u = (z - zs) / (zn - zs)
            w = 0.215 - 0.14 * u ** 0.8
            d = 0.065 - 0.012 * u
        if puffer:
            band = ((z - zh) / 0.085) % 1.0
            f = 1 + 0.13 * math.sin(math.pi * band) ** 0.6
            w *= f; d *= f
        rings.append([(x, y, z) for x, y in superring(w, d)])
        zs_list.append((z, w, d))
    loft(bm, rings)
    # mouwen: hangen langs het lijf, licht naar voren, met manchet
    zc = {"trench": 0.86, "wol": 0.88, "puffer": 0.98}[kind]
    for s in (-1, 1):
        pr = []
        nseg = 26
        for k in range(nseg + 1):
            t = k / nseg
            z = 1.53 - (1.53 - zc) * t
            r = (0.07 if puffer else 0.062) - 0.014 * t
            if puffer:
                r *= 1 + 0.12 * math.sin(math.pi * ((t * nseg / 3.0) % 1.0)) ** 0.7
            xx = s * (0.205 + 0.03 * t + 0.035 * math.sin(math.pi * t) * 0.6)
            yy = 0.012 + 0.028 * math.sin(math.pi * min(1, t * 1.3))
            pr.append([(xx + r * 0.8 * math.cos(a), yy + r * math.sin(a), z) for a in [math.tau * i / 14 for i in range(14)]])
        loft(bm, pr)
        if not puffer:  # omslag aan de mouw
            cz = zc + 0.05
            pr2 = []
            for z in (cz - 0.05, cz):
                xx = s * (0.205 + 0.03 + 0.003)
                pr2.append([(xx + 0.054 * 0.8 * math.cos(a), 0.016 + 0.054 * math.sin(a), z) for a in [math.tau * i / 14 for i in range(14)]])
            loft(bm, pr2)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = from_bm(bm, "jas", m)
    for pol in ob.data.polygons:
        pol.use_smooth = True
    ob.location = (cx, cy, 0); ob.rotation_euler.z = yaw
    ob["prop"] = False
    parts = [ob]

    def on_front(name, mm, x, z, sx, sz, th=0.008, out=0.004):
        # klein blokje op het voorpand (volgt de bolling van de jas)
        zz, w, d = min(zs_list, key=lambda r: abs(r[0] - z))
        o = box(name, mm, sx, th, sz, x, front_y(w, d, x) + out, z - sz / 2)
        return o

    if not puffer:
        # revers: twee schuine flappen + donkere V (sjaal) ertussen
        for s in (-1, 1):
            bm2 = bmesh.new()
            pts = [(s * 0.06, zn - 0.005), (s * 0.15, 1.46), (s * 0.115, 1.40), (s * 0.02, 1.2 if kind == "trench" else 1.24), (s * 0.0, 1.25 if kind == "trench" else 1.29)]
            def fy(x, z):
                zz, w, d = min(zs_list, key=lambda r: abs(r[0] - z))
                return front_y(w, d, x)
            top = [bm2.verts.new((x, fy(x, z) + 0.012, z)) for x, z in pts]
            bot = [bm2.verts.new((x, fy(x, z) + 0.002, z)) for x, z in pts]
            bm2.faces.new(top if s > 0 else list(reversed(top)))
            bm2.faces.new(list(reversed(bot)) if s > 0 else bot)
            for i in range(len(pts)):
                j = (i + 1) % len(pts)
                bm2.faces.new((top[i], top[j], bot[j], bot[i]) if s < 0 else (bot[i], bot[j], top[j], top[i]))
            bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces)
            parts.append(from_bm(bm2, "revers", m))
        bm3 = bmesh.new()
        vpts = [(-0.06, zn - 0.01), (0.06, zn - 0.01), (0.0, 1.27 if kind == "trench" else 1.31)]
        vv = []
        for x, z in vpts:
            zz, w, d = min(zs_list, key=lambda r: abs(r[0] - z))
            vv.append(bm3.verts.new((x, front_y(w, d, x) + 0.0015, z)))
        bm3.faces.new(vv)
        sjaal = mat("Sjaal", "#7a2e2e" if kind == "trench" else "#e9e2d6", 0.9)
        parts.append(from_bm(bm3, "sjaal", sjaal if kind == "trench" else WHITE))
        # knopen
        rows = [(-0.055, 0.055), ] if kind == "trench" else [(0.012,)]
        zs_b = (1.2, 1.06, 0.92) if kind == "trench" else (1.22, 1.08, 0.94)
        for xs in rows:
            for x in xs:
                for z in zs_b:
                    zz, w, d = min(zs_list, key=lambda r: abs(r[0] - z))
                    parts.append(cyl("knoop", HANGWOOD if kind == "trench" else BLACK, 0.013, 0.008, x, front_y(w, d, x) + 0.001, z, 12, rot=(-math.pi / 2, 0, 0)))
        # zakklepjes
        for s in (-1, 1):
            parts.append(on_front("zakklep", m, s * 0.12, 0.9 if kind == "wol" else 0.82, 0.12, 0.04, 0.01, 0.006))
        if kind == "trench":  # ceintuur met gesp
            zb = 1.1
            zz, w, d = min(zs_list, key=lambda r: abs(r[0] - zb))
            bm4 = bmesh.new()
            loft(bm4, [[(x * 1.04, y * 1.12, z) for x, y in superring(w, d)] for z in (zb - 0.022, zb + 0.022)], False, False)
            for f in bm4.faces:
                pass
            parts.append(from_bm(bm4, "ceintuur", m))
            parts.append(box("gesp", HANGWOOD, 0.05, 0.012, 0.05, 0.0, front_y(w, d, 0) * 1.12 + 0.004, zb - 0.025))
            parts.append(box("ceintuur_eind", m, 0.04, 0.012, 0.2, 0.07, front_y(w, d, 0.07) * 1.12 + 0.002, zb - 0.22, rz=0.0))
    else:
        # rits over de hele voorkant + capuchon aan de achterkant + borstzak
        for k in range(nz):
            z0, w, d = zs_list[k]
            if z0 > zn - 0.03:
                break
        parts.append(box("rits", BLACK, 0.012, 0.012, zn - 0.03 - zh, 0.0, 0.1, zh))
        parts.append(sphere("capuchon", m, 1.0, 0.0, -0.06, 1.6, (0.15, 0.09, 0.13)))
        parts.append(on_front("borstzak", BLACK, 0.11, 1.38, 0.008, 0.12, 0.01, 0.006))
    for o in parts[1:]:
        o.parent = ob
        o.matrix_parent_inverse = Matrix.Identity(4)
        o["prop"] = False
    bpy.context.view_layer.update()
    for o in parts[1:]:
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mw


YAW = -0.95   # voorkant van de jassen draait naar de zithoek/ingang (waar de camera staat)
for k, (off, cm, kind) in enumerate(((-0.33, COATS[0], "trench"), (0.0, COATS[2], "wol"), (0.33, COATS[1], "puffer"))):
    rod("haak", BLACK, (kx + off, ky, 1.72), (kx + off, ky, 1.655), 0.004, prop=True)
    # houten hanger in het vlak van de jas
    c_, s_ = math.cos(YAW), math.sin(YAW)
    for sgn in (-1, 1):
        rod("hanger", HANGWOOD, (kx + off + sgn * 0.2 * c_, ky + sgn * 0.2 * s_, 1.565), (kx + off, ky, 1.65), 0.012, prop=True)
    jas(kx + off, ky, YAW, cm, kind)

# ============================================================ Z – 4 kappersplekken (linkermuur)
STATIONS = [3.2, 4.5, 5.8, 7.1]


def kappersstoel(x, y):
    cyl("voet", BLACK, 0.3, 0.04, x, y, 0, 40)
    cyl("pomp", BLACK, 0.06, 0.38, x, y, 0.04, 20)
    box("zit", BLEATHER, 0.5, 0.5, 0.12, x, y, 0.42, bevel=0.04, seg=3)
    box("rug", BLEATHER, 0.1, 0.48, 0.55, x + 0.24, y, 0.52, bevel=0.04, seg=3)
    for s in (-1, 1):
        box("arm", BLEATHER, 0.42, 0.07, 0.06, x + 0.02, y + s * 0.26, 0.65, bevel=0.025, seg=2)
        rod("armsteun", BLACK, (x + 0.15, y + s * 0.26, 0.5), (x + 0.15, y + s * 0.26, 0.65), 0.012)
    # voetsteun
    rod("voetsteun_a", BLACK, (x - 0.05, y, 0.3), (x - 0.38, y, 0.18), 0.015)
    box("voetsteun", BLACK, 0.12, 0.36, 0.02, x - 0.4, y, 0.16)


for i, y in enumerate(STATIONS):
    # warme led-gloed achter de spiegel (licht op de muur eromheen)
    box("spiegelgloed", GLOWW, 0.01, 0.9, 1.7, 0.006, y, 0.8)
    # spiegel met matzwarte lijst (iets van de muur af, zodat de gloed erachter zichtbaar is)
    box("spiegellijst", BLACK, 0.04, 0.86, 1.66, 0.032, y, 0.82)
    box("spiegel", MIRROR, 0.01, 0.78, 1.58, 0.045, y, 0.86)
    box("plankje", BLACK, 0.3, 0.7, 0.025, 0.15, y, 0.82)
    kappersstoel(1.15, y)
    # flesjes en spullen op het plankje
    for k in range(3):
        mm = BOTTLES[(i + k) % len(BOTTLES)]
        h = 0.14 + 0.05 * ((i + k) % 3)
        lathe("fles", mm, [(0, 0), (0.028, 0), (0.03, h * 0.8), (0.014, h * 0.9), (0.012, h), (0, h)],
              0.15, y - 0.25 + k * 0.09, 0.845, 16, prop=True)
    sphere("borstel", BLACK, 0.035, 0.17, y + 0.22, 0.87, (1, 3.2, 0.7), prop=True)
    # gouden kappersschaar op het plankje
    for sgn in (-1, 1):
        bl_ = box("schaar_blad", GOLD, 0.012, 0.14, 0.004, 0.2, y + 0.08, 0.848, rz=sgn * 0.18, prop=True)
        cyl("schaar_oog", GOLD, 0.016, 0.004, 0.2 + sgn * 0.018, y + 0.005, 0.848, 16, r2=0.016, prop=True)


# wandrekjes tussen de spiegels met producten, föhn en hangplantjes
for j, y in enumerate([2.55, 3.85, 5.15, 6.45, 7.75]):
    for z in (1.15, 1.55):
        box("wandrek", BLACK, 0.2, 0.34, 0.015, 0.1, y, z)
        for k in range(3):
            mm = BOTTLES[(j + k + int(z * 3)) % len(BOTTLES)]
            h = 0.11 + 0.04 * ((j + k) % 3)
            lathe("product", mm, [(0, 0), (0.024, 0), (0.026, h * 0.85), (0.012, h * 0.92), (0.01, h), (0, h)],
                  0.1, y - 0.1 + k * 0.1, z + 0.015, 14, prop=True)
    for k, c in enumerate(("#b23a48", "#e0a43a", "#5b3a8c", "#2f7f6f")):
        t = cyl("verftube", TUBES[k], 0.014, 0.1, 0.13, y - 0.12 + k * 0.08, 1.565, 12, rot=(0, 0, 0), prop=True)
    rod("beugel", BLACK, (0.0, y - 0.16, 1.15), (0.2, y - 0.16, 1.15), 0.006)
    rod("beugel", BLACK, (0.0, y + 0.16, 1.15), (0.2, y + 0.16, 1.15), 0.006)
    if j % 2 == 0:  # föhn aan een haakje
        rod("haak", BLACK, (0.0, y, 0.95), (0.08, y, 0.95), 0.006)
        cyl("fohn_body", BLACK, 0.045, 0.2, 0.1, y - 0.1, 0.85, 20, rot=(-math.pi / 2, 0, 0), prop=True)
        cyl("fohn_greep", BLACK, 0.022, 0.15, 0.1, y, 0.72, 12, prop=True)
        cyl("fohn_mondstuk", BLACK, 0.045, 0.06, 0.1, y - 0.1 + 0.2, 0.85, 20, r2=0.02, rot=(-math.pi / 2, 0, 0), prop=True)

# kappers-rolwagen met verfschaaltje en kwast tussen plek 1 en 2
tx2, ty2 = 1.75, 3.85
for zz in (0.12, 0.45, 0.78):
    box("trolley_lade", BLACK, 0.36, 0.36, 0.06 if zz > 0.2 else 0.03, tx2, ty2, zz, bevel=0.01)
for sx in (-0.16, 0.16):
    for sy in (-0.16, 0.16):
        rod("trolley_poot", BLACK, (tx2 + sx, ty2 + sy, 0.06), (tx2 + sx, ty2 + sy, 0.84), 0.01)
        sphere("trolley_wiel", BLACK, 0.03, tx2 + sx, ty2 + sy, 0.03)
lathe("verfschaal", WHITE, [(0, 0), (0.06, 0), (0.075, 0.045), (0.07, 0.045), (0.055, 0.006), (0, 0.006)], tx2 - 0.06, ty2, 0.84, 24, prop=True)
cyl("verf", TUBES[0], 0.06, 0.004, tx2 - 0.06, ty2, 0.87, 20, prop=True)
kw = box("kwast", BLACK, 0.02, 0.2, 0.012, tx2 + 0.08, ty2 + 0.02, 0.845, rz=0.5, prop=True)
box("kwast_haar", WHITE, 0.03, 0.04, 0.012, tx2 + 0.08 - 0.05, ty2 + 0.02 - 0.08, 0.845, rz=0.5, prop=True)
# staande booglamp (zwart/goud) in de hoek bij de zithoek
lx, ly = 0.35, 2.15
cyl("lamp_voet", BLACK, 0.17, 0.04, lx, ly, 0, 32)
pts = [(lx, ly, 0.04), (lx, ly, 1.15), (lx + 0.15, ly - 0.08, 1.55), (lx + 0.5, ly - 0.25, 1.74), (lx + 0.95, ly - 0.45, 1.72), (lx + 1.25, ly - 0.6, 1.6)]
for a_, b_ in zip(pts, pts[1:]):
    rod("lamp_boog", GOLD, a_, b_, 0.012, prop=True)
lathe("lamp_kap", GOLD, [(0, 0.16), (0.04, 0.16), (0.17, 0.0), (0.16, -0.005), (0.035, 0.15), (0, 0.15)], lx + 1.25, ly - 0.6, 1.42, 32, prop=True)
sphere("lamp_peer", GLOWW, 0.045, lx + 1.25, ly - 0.6, 1.48)

# ============================================================ W – wasruimte (rechtsachter)
WX0 = 4.6
box("scheiding", WALL, 0.12, 2.0, 2.1, WX0, 7.9, 0)          # halve tussenwand links van de washoek
box("scheiding_kap", BLACK, 0.14, 2.02, 0.03, WX0, 7.9, 2.1)
# plantenwand + poster op de achterwand
PX0, PX1 = 4.75, 7.9
box("plantenwand_kader", BLACK, PX1 - PX0 + 0.06, 0.05, 1.86, (PX0 + PX1) / 2, D - 0.03, 0.82)
pw = plane("plantenwand", PLANTWALL, PX1 - PX0, 1.8, ((PX0 + PX1) / 2, D - 0.06, 0.85 + 0.9), (math.pi / 2, 0, math.pi), cell=0.3)
box("poster_lijst", BLACK, 0.78, 0.04, 1.08, 6.3, D - 0.09, 1.22)
plane("poster", POSTER[0], 0.7, 1.0, (6.3, D - 0.115, 1.76), (math.pi / 2, 0, math.pi))
for k, wx in enumerate((5.4, 7.2)):
    # zwarte wasunit: kast + keramische bak + ligstoel ervoor
    box("waskast", BLACK, 0.62, 0.5, 0.78, wx, D - 0.28, 0, bevel=0.01)
    lathe("wasbak", CERAMIC_B, [(0, 0.0), (0.2, 0.0), (0.27, 0.16), (0.26, 0.18), (0.18, 0.04), (0, 0.03)], wx, D - 0.42, 0.78, 40)
    box("kraan", BLACK, 0.03, 0.12, 0.03, wx, D - 0.2, 1.0)
    rod("kraan_staaf", BLACK, (wx, D - 0.15, 0.78), (wx, D - 0.15, 1.0), 0.012)
    # ligstoel (zwart leer) met de rug naar de wasbak
    box("wasstoel_basis", BLACK, 0.55, 1.0, 0.36, wx, D - 1.35, 0, bevel=0.03)
    box("wasstoel_zit", BLEATHER, 0.58, 1.05, 0.14, wx, D - 1.38, 0.36, bevel=0.05, seg=3)
    r = box("wasstoel_rug", BLEATHER, 0.58, 0.14, 0.62, wx, D - 0.85, 0.42, bevel=0.05, seg=3)
    r.rotation_euler.x = -0.45
    box("wasstoel_voet", BLEATHER, 0.56, 0.45, 0.12, wx, D - 2.0, 0.26, bevel=0.04, seg=3).rotation_euler.x = 0.25
    for s in (-1, 1):
        box("wasstoel_arm", BLEATHER, 0.08, 0.6, 0.18, wx + s * 0.31, D - 1.25, 0.4, bevel=0.03, seg=2)

# handdoekenrek met opgerolde handdoeken tussen de wasunits + shampooflessen
box("handdoekrek", BLACK, 0.5, 0.3, 0.02, 6.3, D - 0.22, 0.0)
for zz in (0.3, 0.62):
    box("handdoekrek_plank", BLACK, 0.5, 0.3, 0.02, 6.3, D - 0.22, zz)
for sx in (-0.24, 0.24):
    box("handdoekrek_poot", BLACK, 0.02, 0.3, 0.66, 6.3 + sx, D - 0.22, 0.0)
for zz in (0.32, 0.64):
    for k in range(3):
        cyl("handdoek", TOWEL, 0.06, 0.28, 6.3 - 0.13 + k * 0.13, D - 0.36, zz + 0.06, 20, rot=(-math.pi / 2, 0, 0), prop=True)
    for k in range(2):
        cyl("handdoek", TOWEL, 0.06, 0.28, 6.3 - 0.065 + k * 0.13, D - 0.36, zz + 0.17, 20, rot=(-math.pi / 2, 0, 0), prop=True)
for wx in (5.4, 7.2):
    for k, mm in enumerate((BOTTLES[1], BOTTLES[0], BOTTLES[2])):
        h = 0.2 + 0.03 * k
        lathe("shampoo", mm, [(0, 0), (0.035, 0), (0.037, h * 0.8), (0.016, h * 0.9), (0.014, h), (0, h)],
              wx + 0.2 + (k % 2) * 0.03, D - 0.12 - k * 0.08, 0.78, 16, prop=True)

# ============================================================ K – kassa (rechtermuur)
kx0, ky0 = 7.35, 5.25
box("balie_front", WOOD, 0.08, 1.5, 1.02, kx0 - 0.32, ky0, 0)
for yy in (ky0 - 0.73, ky0 + 0.73):
    box("balie_zij", WOOD, 0.6, 0.06, 1.02, kx0, yy, 0)
box("balie_blad", WOOD, 0.75, 1.62, 0.04, kx0 - 0.02, ky0, 1.02, bevel=0.005)
for yy in (ky0 - 0.76, ky0 + 0.76):  # zwart metalen frame
    box("frame", BLACK, 0.05, 0.03, 1.06, kx0 - 0.37, yy, 0)
box("frame_onder", BLACK, 0.05, 1.55, 0.04, kx0 - 0.37, ky0, 0.05)
box("frame_boven", BLACK, 0.05, 1.55, 0.03, kx0 - 0.37, ky0, 0.98)
box("achterwand_balie", WOOD, 0.04, 1.8, 0.55, W - 0.03, ky0, 1.35)
# op de balie: ipad-kassa, pinautomaat, visitekaartjes, plantje
box("ipad_voet", BLACK, 0.1, 0.1, 0.01, kx0 - 0.05, ky0 - 0.3, 1.06, prop=True)
rod("ipad_arm", BLACK, (kx0 - 0.05, ky0 - 0.3, 1.06), (kx0 - 0.05, ky0 - 0.3, 1.2), 0.01, prop=True)
ip = box("ipad", BLACK, 0.015, 0.25, 0.18, kx0 - 0.06, ky0 - 0.3, 1.16, prop=True)
ip.rotation_euler.y = 0.35
box("pin", BLACK, 0.08, 0.15, 0.04, kx0 - 0.12, ky0 + 0.05, 1.06, bevel=0.01, prop=True)
box("pin_scherm", mat("Scherm", "#5a7a8a", 0.2), 0.06, 0.05, 0.002, kx0 - 0.12, ky0 + 0.02, 1.1, prop=True)
box("kaartjes", WHITE, 0.06, 0.09, 0.02, kx0 - 0.2, ky0 + 0.3, 1.06, prop=True)
lathe("bloempot", PLANT_POT, [(0, 0), (0.05, 0), (0.06, 0.1), (0, 0.1)], kx0 - 0.05, ky0 + 0.55, 1.06, 20, prop=True)

bl = text("balie_logo", "Total Beauty", GOLD, 0.16, (W - 0.06, ky0, 1.56), (math.pi / 2, 0, -math.pi / 2), 0.01)
bl["prop"] = True
# ============================================================ posters + logo
# twee zwart-wit posters op de rechtermuur tussen ingang en kassa en op de voormuur
box("poster2_lijst", BLACK, 0.03, 0.62, 0.86, W - 0.015, 3.65, 1.05)
plane("poster2", POSTER[1], 0.56, 0.8, (W - 0.035, 3.65, 1.48), (math.pi / 2, 0, -math.pi / 2))
# logo 'Total Beauty' op de voormuur boven de zithoek, met warm licht erachter
box("logolicht", GLOWW, 0.01, 1.8, 0.06, 0.012, 1.45, 2.3)
text("logo", "Total Beauty", BLACK, 0.28, (0.05, 1.45, 1.92), (math.pi / 2, 0, math.pi / 2), 0.02)

# ============================================================ PLANTEN (losse blaadjes)
import random
R = random.Random(11)


def leaves(cx, cy, cz, n, spread, drop, size=0.09):
    """Hangende/volle plant: losse blad-vlakjes (textuur met transparantie in three.js)."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    for k in range(n):
        a = R.uniform(0, math.tau)
        r = spread * math.sqrt(R.random())
        z = cz - drop * R.random() ** 1.5
        p = Vector((cx + r * math.cos(a), cy + r * math.sin(a), z))
        rot = Matrix.Rotation(R.uniform(0, math.tau), 3, "Z") @ Matrix.Rotation(R.uniform(-0.9, 0.9), 3, "X")
        s = size * R.uniform(0.7, 1.3)
        cs = [rot @ Vector(v) * s + p for v in ((-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1))]
        vs = [bm.verts.new(c) for c in cs]
        f = bm.faces.new(vs)
        for l, t in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
            l[uv].uv = t
    ob = from_bm(bm, "plant", LEAF)
    ob["prop"] = True
    return ob


for y in (3.85, 6.45):  # hangplanten bij de spiegels
    rod("plant_koord", BLACK, (0.35, y, H), (0.35, y, 2.2), 0.004, prop=True)
    lathe("hangpot", PLANT_POT, [(0, 0), (0.1, 0), (0.12, 0.13), (0, 0.13)], 0.35, y, 2.08, 20, prop=True)
    leaves(0.35, y, 2.25, 70, 0.22, 0.75, 0.06)
leaves(0.35, 0.35, 1.25, 120, 0.4, 0.75, 0.1)          # grote plant in de zithoek
leaves(7.35 - 0.05, 5.25 + 0.55, 1.28, 25, 0.1, 0.12, 0.05)  # plantje op de balie
leaves(4.62, 7.0, 2.25, 40, 0.18, 0.5, 0.06)          # klimop over de tussenwand
leaves(1.6, D + BD - 0.25, 0.8, 70, 0.25, 0.4, 0.08)  # plant in de berging
for y in STATIONS:                                     # klimop-ranken langs de spiegels
    for side in (-1, 1):
        leaves(0.08, y + side * 0.47, 2.45, 22, 0.04, 1.2, 0.055)

# ============================================================ LICHT (voor het bakken)
world = bpy.data.worlds.new("w"); scene.world = world; world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = lin("#f2efe9")
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.15


def spot(loc, target, energy, color="#ffe9d0", size=0.1, angle=50):
    ld = bpy.data.lights.new("spot", "SPOT"); ld.energy = energy; ld.color = lin(color)[:3]
    ld.spot_size = math.radians(angle); ld.spot_blend = 0.6; ld.shadow_soft_size = size
    o = link(bpy.data.objects.new("spot", ld)); o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


for y in STATIONS:
    spot((0.9, y, H - 0.05), (0.05, y, 1.4), 90)
spot((6.3, 7.6, H - 0.05), (6.3, D, 1.6), 140, angle=70)
spot((6.9, 5.25, H - 0.05), (7.3, 5.25, 1.05), 70)
spot((1.8, 1.3, H - 0.05), (1.8, 1.3, 0.5), 80, angle=70)

# ============================================================ samenvoegen + lightmap bakken
bpy.ops.object.select_all(action="DESELECT")
for o in list(col.objects):
    if o.type == "FONT":
        o.select_set(True); bpy.context.view_layer.objects.active = o
if bpy.context.selected_objects:
    bpy.ops.object.convert(target="MESH")
    for o in bpy.context.selected_objects:
        o["prop"] = o.name.startswith("balie_logo")
        if not o.data.uv_layers:
            o.data.uv_layers.new(name="UVMap")

meshes = [o for o in col.objects if o.type == "MESH"]
NOBAKE = {"Spiegel", "Ledpaneel", "Daglicht", "Logolicht"}
static = [o for o in meshes if not o.get("prop")]
props = [o for o in meshes if o.get("prop")]
# UV0 per object: kubusprojectie in meters (voor hout/leer/vloer) behalve vlakken met eigen 0..1 UV
keep_uv = {"plantenwand", "poster", "poster2", "poster3", "raamlicht"}
for o in static:
    for m_ in o.modifiers:
        pass
bpy.ops.object.select_all(action="DESELECT")
for o in static:
    o.select_set(True)
bpy.context.view_layer.objects.active = static[0]
bpy.ops.object.convert(target="MESH")  # modifiers toepassen
for o in static:
    if o.name.split(".")[0] in keep_uv:
        continue
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.cube_project(cube_size=1.0, correct_aspect=False, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")
# vlakken (muren, posters, plantenwand) altijd naar de kamer laten wijzen
for o in static:
    if not o.get("vlak"):
        continue
    mw = o.matrix_world
    c = Vector((W + 0.65, 2.25, 1.1)) if (o.name.startswith("nis") or o.name.startswith("buitenlicht")) else Vector((W / 2, D / 2, 1.4))
    if o.name.startswith("berging"):
        c = Vector((1.0, D + 0.7, 1.2))
    p0 = o.data.polygons[0]
    n = (mw.to_3x3() @ p0.normal).normalized()
    if n.dot(c - mw @ p0.center) < 0:
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.to_mesh(o.data); bm.free()
        print("omgedraaid:", o.name, flush=True)
# alle vaste delen tot één object
bpy.ops.object.select_all(action="DESELECT")
for o in static:
    o.select_set(True)
bpy.context.view_layer.objects.active = static[0]
bpy.ops.object.join()
salon = bpy.context.view_layer.objects.active
salon.name = "Salon"
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
# tweede UV-map voor de lightmap
me = salon.data
lm_uv = me.uv_layers.new(name="Licht")
me.uv_layers.active = lm_uv
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.0025, area_weight=1.0, scale_to_bounds=False)
bpy.ops.uv.pack_islands(margin=0.0025, rotate=True)
bpy.ops.object.mode_set(mode="OBJECT")
print("salon:", len(me.vertices), "vertices,", len(me.polygons), "vlakken; props:", len(props), flush=True)

img = bpy.data.images.new("lightmap", LM, LM, float_buffer=True)
for m_ in me.materials:
    nt = m_.node_tree
    n = nt.nodes.new("ShaderNodeTexImage"); n.image = img
    nt.nodes.active = n
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = SAMPLES
scene.render.bake.use_pass_direct = True
scene.render.bake.use_pass_indirect = True
scene.render.bake.use_pass_color = False
scene.render.bake.margin = 6
scene.render.bake.target = "IMAGE_TEXTURES"
bpy.ops.object.select_all(action="DESELECT")
salon.select_set(True); bpy.context.view_layer.objects.active = salon
import time
t0 = time.time()
bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, use_clear=True, margin=6)
print("bakken klaar in", round(time.time() - t0), "s", flush=True)
px = np.array(img.pixels[:], dtype=np.float32).reshape(LM, LM, 4)[::-1, :, :3]
np.save(os.path.join(OUT, "lightmap.npy"), px)

# UV0 blijft actief voor de export; lightmap-UV gaat mee als TEXCOORD_1
me.uv_layers.active = me.uv_layers["UVMap"]
for m_ in me.materials:  # bake-node weer weg
    for n in list(m_.node_tree.nodes):
        if n.type == "TEX_IMAGE":
            m_.node_tree.nodes.remove(n)
bpy.ops.object.select_all(action="SELECT")
for o in col.objects:
    if o.type != "MESH":
        o.select_set(False)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "salon.glb"), export_format="GLB", use_selection=True,
                          export_texcoords=True, export_normals=True, export_apply=True, export_yup=True,
                          export_cameras=False, export_lights=False, export_materials="EXPORT", export_image_format="NONE")
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "salon3.blend"))
print("klaar", flush=True)
