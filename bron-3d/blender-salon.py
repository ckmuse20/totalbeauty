"""Total Beauty – fotorealistische salon-rondleiding (Blender/Cycles, headless).
Bouwt een luxe salon met 4 stops, een camerarit van 240 frames (Track To op een Empty,
gebakken naar keyframes) en rendert een beeldreeks die op de site met de scroll meeloopt.
Gebruik: python salon2.py <uitmap> <breed|staand> <samples> <stap> [frames...]
"""
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix

args = [a for a in sys.argv[1:] if not a.endswith(".py")]
OUT = args[0] if args else "out2"
MODE = args[1] if len(args) > 1 else "breed"
SAMPLES = int(args[2]) if len(args) > 2 else 64
STEP = int(args[3]) if len(args) > 3 else 2
ONLY = [int(a) for a in args[4:]]
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
col = scene.collection


def lin(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1,)


# ------------------------------------------------------------ materialen
M = {}


def principled(name, color, rough=0.5, metal=0.0, **kw):
    if name in M:
        return M[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(color)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    for k, v in kw.items():
        b.inputs[k].default_value = v
    M[name] = m
    return m


def marble(name="Marmer", base="#f4efe9", vein="#cbb9a5", scale=0.55, rough=0.1):
    if name in M:
        return M[name]
    m = principled(name, base, rough)
    nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale, scale * 0.6, scale)
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.2; nz.inputs["Detail"].default_value = 10
    nz.inputs["Distortion"].default_value = 1.6
    wv = N.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = 1.4; wv.inputs["Distortion"].default_value = 5
    wv.inputs["Detail"].default_value = 6
    cr = N.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.0; cr.color_ramp.elements[0].color = lin(vein)
    cr.color_ramp.elements[1].position = 0.055; cr.color_ramp.elements[1].color = lin(base)
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    L.new(mp.outputs["Vector"], nz.inputs["Vector"])
    L.new(nz.outputs["Color"], wv.inputs["Vector"])
    L.new(wv.outputs["Fac"], cr.inputs["Fac"])
    L.new(cr.outputs["Color"], b.inputs["Base Color"])
    return m


def plaster(name, color):
    if name in M:
        return M[name]
    m = principled(name, color, 0.85)
    nt = m.node_tree; N = nt.nodes
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 18; nz.inputs["Detail"].default_value = 6
    bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.06
    nt.links.new(nz.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], N["Principled BSDF"].inputs["Normal"])
    return m


def emit(name, color, strength):
    if name in M:
        return M[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = lin(color); e.inputs["Strength"].default_value = strength
    nt.links.new(e.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    M[name] = m
    return m


GOLD = principled("Goud", "#e9c27e", 0.2, 1.0)
GOLD_B = principled("GoudGeborsteld", "#d8b077", 0.35, 1.0)
MARBLE = marble()
MARBLE_D = marble("MarmerDonker", "#e2d5c6", "#a48f7a", 1.4, 0.16)
WALL = plaster("Muur", "#e8d9cb")
WALL_ACC = plaster("MuurAccent", "#dcc3b0")
TRIM = principled("Lijstwerk", "#f1e8dd", 0.55)
CEIL = principled("Plafond", "#f6f0e8", 0.9)
VELVET = principled("Velours", "#b57768", 0.75, 0, **{"Sheen Weight": 1.0, "Sheen Roughness": 0.35})
VELVET2 = principled("VeloursCreme", "#e9d7c3", 0.8, 0, **{"Sheen Weight": 0.8, "Sheen Roughness": 0.4})
WOOD = principled("Noten", "#5d4130", 0.45, 0, **{"Coat Weight": 0.3})
CERAMIC = principled("Keramiek", "#f5efe8", 0.25, 0, **{"Coat Weight": 0.6})
GLASS = principled("Glas", "#ffffff", 0.02, 0, **{"Transmission Weight": 1.0, "IOR": 1.45})
AMBER = principled("Amber", "#c98432", 0.05, 0, **{"Transmission Weight": 0.9, "IOR": 1.4})
ROSEGL = principled("RozeGlas", "#e8b6a8", 0.05, 0, **{"Transmission Weight": 0.85, "IOR": 1.45})
MIRROR = principled("Spiegel", "#f4f4f4", 0.01, 1.0)
PAMPAS = principled("Pampas", "#e7d6bd", 0.9, 0, **{"Sheen Weight": 1.0, "Subsurface Weight": 0.3})
STEM = principled("Steel", "#b49a78", 0.7)
LEAF = principled("Blad", "#5f7a55", 0.55, 0, **{"Subsurface Weight": 0.15})
COVE = emit("Lichtlijn", "#ffd9a8", 6)
GLOBE = emit("Lampglas", "#fff0da", 9)
SKY = emit("Lucht", "#fbe8d2", 2.3)
SHELF_LED = emit("Ledstrip", "#ffe1b8", 5)


# ------------------------------------------------------------ hulpjes
def link(ob):
    col.objects.link(ob)
    return ob


def finish(ob, m, bevel=0.0, seg=3, smooth=True):
    ob.data.materials.append(m)
    if smooth:
        for p in ob.data.polygons:
            p.use_smooth = True
    if bevel:
        bv = ob.modifiers.new("bevel", "BEVEL")
        bv.width = bevel; bv.segments = seg; bv.limit_method = "ANGLE"; bv.harden_normals = True
    elif smooth:
        try:
            ob.data.set_sharp_from_angle(angle=math.radians(40))
        except Exception:
            pass
    return ob


def from_bm(bm, name):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    return link(bpy.data.objects.new(name, me))


def box(name, m, size, loc, rz=0.0, bevel=0.012, seg=3):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    ob = from_bm(bm, name); ob.location = loc; ob.rotation_euler.z = rz
    return finish(ob, m, bevel, seg)


def plane(name, m, sx, sy, loc, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    bmesh.ops.scale(bm, vec=(sx, sy, 1), verts=bm.verts)
    ob = from_bm(bm, name); ob.location = loc; ob.rotation_euler = rot
    return finish(ob, m, smooth=False)


def cyl(name, m, r, h, loc, seg=48, r2=None, bevel=0.0, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h)
    ob = from_bm(bm, name); ob.location = loc; ob.rotation_euler = rot
    return finish(ob, m, bevel)


def sphere(name, m, r, loc, scale=(1, 1, 1), sub=4):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=r)
    ob = from_bm(bm, name); ob.location = loc; ob.scale = scale
    return finish(ob, m)


def lathe(name, m, prof, loc, seg=64):
    bm = bmesh.new()
    vs = [bm.verts.new((r, 0, z)) for r, z in prof]
    es = [bm.edges.new((vs[i], vs[i + 1])) for i in range(len(vs) - 1)]
    bmesh.ops.spin(bm, geom=vs + es, cent=(0, 0, 0), axis=(0, 0, 1), angle=math.tau, steps=seg, use_merge=True)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = from_bm(bm, name); ob.location = loc
    ob.data.materials.append(m)
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def torus(name, m, R, r, loc, rot=(0, 0, 0), arc=math.tau, major=96, minor=16):
    bm = bmesh.new()
    closed = arc >= math.tau - 1e-6
    n = major if closed else major + 1
    rings = [[bm.verts.new(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b)))
              for b in (math.tau * j / minor for j in range(minor))] for a in (arc * i / major for i in range(n))]
    for i in range(n if closed else n - 1):
        A, B = rings[i], rings[(i + 1) % n]
        for j in range(minor):
            bm.faces.new((A[j], B[j], B[(j + 1) % minor], A[(j + 1) % minor]))
    if not closed:
        bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = from_bm(bm, name); ob.location = loc; ob.rotation_euler = rot
    ob.data.materials.append(m)
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def arch_outline(w, h, n=40):
    """Omtrek van een boogvorm (breedte w, totale hoogte h), onderkant op z=0, in XZ."""
    r = w / 2
    pts = [(-r, 0)]
    for i in range(n + 1):
        a = math.pi - math.pi * i / n
        pts.append((r * math.cos(a), h - r + r * math.sin(a)))
    pts.append((r, 0))
    return pts


def slab(name, m, outline, depth, loc, rz=0.0, bevel=0.01):
    """Vlakke vorm (x,z-omtrek) met dikte langs y."""
    bm = bmesh.new()
    vs = [bm.verts.new((x, -depth / 2, z)) for x, z in outline]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, verts=[v for v in r["geom"] if isinstance(v, bmesh.types.BMVert)], vec=(0, depth, 0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = from_bm(bm, name); ob.location = loc; ob.rotation_euler.z = rz
    return finish(ob, m, bevel)


def arch_frame(name, m, w, h, t, depth, loc, rz=0.0):
    """Boogvormig kader (rand) – voor spiegels, nissen en doorgangen."""
    bm = bmesh.new()
    outer = arch_outline(w + 2 * t, h + t, 48)
    inner = arch_outline(w, h, 48)
    # buitenkant en binnenkant als ringen van quads
    def ring(pts, y):
        return [bm.verts.new((x, y, z)) for x, z in pts]
    oa, ob_ = ring(outer, -depth / 2), ring(outer, depth / 2)
    ia, ib = ring(inner, -depth / 2), ring(inner, depth / 2)
    n = len(outer)
    for i in range(n - 1):
        bm.faces.new((oa[i], oa[i + 1], ob_[i + 1], ob_[i]))
        bm.faces.new((ia[i + 1], ia[i], ib[i], ib[i + 1]))
        bm.faces.new((oa[i + 1], oa[i], ia[i], ia[i + 1]))
        bm.faces.new((ob_[i], ob_[i + 1], ib[i + 1], ib[i]))
    for a, b, c, d in ((oa[0], ia[0], ib[0], ob_[0]), (ob_[-1], ib[-1], ia[-1], oa[-1])):
        bm.faces.new((a, b, c, d))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = from_bm(bm, name); o.location = loc; o.rotation_euler.z = rz
    return finish(o, m, 0.006, 2, smooth=False)


def text(name, body, m, size, loc, rot=(math.pi / 2, 0, 0), extrude=0.02):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body; cu.size = size; cu.extrude = extrude; cu.bevel_depth = 0.003; cu.align_x = "CENTER"
    o = link(bpy.data.objects.new(name, cu)); o.location = loc; o.rotation_euler = rot
    cu.materials.append(m)
    return o


def pampas(base, n, hgt, seed=0):
    for k in range(n):
        a = k / n * math.tau + 0.37 * seed
        tilt = 0.1 + 0.09 * ((k * 3 + seed) % 4)
        h = hgt * (0.78 + 0.22 * ((k * 5 + seed) % 4) / 3)
        d = Vector((math.sin(tilt) * math.cos(a), math.sin(tilt) * math.sin(a), math.cos(tilt)))
        q = Vector((0, 0, 1)).rotation_difference(d).to_euler()
        cyl("steel", STEM, 0.005, h, base + d * h / 2, 6, rot=q)
        sphere("pluim", PAMPAS, 0.055, base + d * (h + 0.12), (1, 1, 3.6)).rotation_euler = q


def vase(loc, h=0.55, r=0.2, m=CERAMIC):
    lathe("vaas", m, [(0, 0), (r * 0.7, 0), (r, h * 0.35), (r * 0.9, h * 0.75), (r * 0.45, h * 0.95), (r * 0.5, h),
                      (r * 0.42, h), (r * 0.38, h * 0.9), (0, h * 0.9)], loc)
    return loc + Vector((0, 0, h * 0.95))


# =============================================================== RUIMTE
X0, X1, Y0, Y1, H = -6.0, 6.0, -4.5, 19.5, 4.2
plane("vloer", MARBLE, X1 - X0, Y1 - Y0, (0, (Y0 + Y1) / 2, 0))
plane("plafond", CEIL, X1 - X0, Y1 - Y0, (0, (Y0 + Y1) / 2, H), (math.pi, 0, 0))
plane("muur_l", WALL, Y1 - Y0, H, (X0, (Y0 + Y1) / 2, H / 2), (math.pi / 2, 0, -math.pi / 2))
plane("muur_r", WALL, Y1 - Y0, H, (X1, (Y0 + Y1) / 2, H / 2), (math.pi / 2, 0, math.pi / 2))
plane("muur_achter", WALL_ACC, X1 - X0, H, (0, Y1, H / 2), (math.pi / 2, 0, math.pi))
plane("muur_voor", WALL, X1 - X0, H, (0, Y0, H / 2), (math.pi / 2, 0, 0))
# plinten, kroonlijst en lichtlijnen (cove) langs de zijmuren
for sx in (-1, 1):
    x = sx * (X1 - 0.03)
    box("plint", TRIM, (0.06, Y1 - Y0, 0.16), (x, (Y0 + Y1) / 2, 0.08), bevel=0.01)
    box("kroon", TRIM, (0.16, Y1 - Y0, 0.12), (sx * (X1 - 0.08), (Y0 + Y1) / 2, H - 0.32))
    box("cove", COVE, (0.02, Y1 - Y0, 0.03), (sx * (X1 - 0.17), (Y0 + Y1) / 2, H - 0.24), bevel=0)
    # wandpanelen (klassiek lijstwerk)
    for i in range(12):
        yc = Y0 + 1.2 + i * 1.95
        if 1.0 < yc < 3.0:
            continue
        for (dy, dz, sy_, sz_) in ((0, 0.55, 1.5, 0.035), (0, 2.95, 1.5, 0.035), (-0.73, 1.75, 0.035, 2.43), (0.73, 1.75, 0.035, 2.43)):
            box("paneel", TRIM, (0.03, sy_, sz_), (sx * (X1 - 0.015), yc + dy, dz), bevel=0.008, seg=2)

# ============================================== STOP 1 – foyer met boog naar de salon
YA = 2.2
# scheidingswand met grote boog
wall_pts = [(-6, 0), (6, 0), (6, H), (-6, H)]
for sx in (-1, 1):
    box("tussenwand", WALL_ACC, (4.45, 0.4, H), (sx * 3.775, YA, H / 2), bevel=0.0)
box("boven_boog", WALL_ACC, (3.1, 0.4, H - 3.6), (0, YA, 3.6 + (H - 3.6) / 2), bevel=0.0)
slab("boogvulling_l", WALL_ACC, [(-1.55, 0), (-1.55, 3.6), (-1.5, 3.6), (-1.5, 0)], 0.4, (0, YA, 0), bevel=0)
# zwikken: muur tussen de ronding van de boog en de rechthoekige opening (geen open hoekjes)
for sx in (-1, 1):
    Ro, zc = 1.30 + 0.26, 3.45 + 0.26 - 1.56
    curve = [(sx * Ro * math.cos(math.radians(d)), min(3.66, zc + Ro * math.sin(math.radians(d)))) for d in range(0, 91, 3)]
    pts = [(sx * 1.6, zc - 0.05), (sx * 1.6, 3.66)] + curve[::-1][:-1] + [curve[0]]
    pts = [(sx * 1.6, zc - 0.05), (sx * 1.6, 3.66), (0.0, 3.66)] + [p for p in curve[::-1] if abs(p[0]) > 1e-4]
    if sx < 0:
        pts = pts[::-1]
    slab("zwik", WALL_ACC, pts, 0.42, (0, YA, 0), bevel=0)
# de doorgang zelf: boog in lijstwerk + goudrand
arch_frame("boog", TRIM, 2.6, 3.45, 0.26, 0.5, (0, YA, 0))
arch_frame("boog_goud", GOLD, 2.62, 3.46, 0.025, 0.52, (0, YA, 0))
# boogvulling (muur boven de ronding)
bm = bmesh.new()
outer = [(-1.55, 2.15), (-1.55, 3.95), (1.55, 3.95), (1.55, 2.15)]
inner = arch_outline(2.6 + 0.44, 3.45 + 0.22, 48)
pts = [p for p in inner if p[1] >= 2.15] [::-1]
o = from_bm(bm, "x"); bpy.data.objects.remove(o)
text("naam", "Total Beauty", GOLD, 0.36, (0, YA - 0.21, 3.72), extrude=0.015)
# foyer: marmeren console met spiegel, pampas
for sx in (-1, 1):
    x = sx * 3.3
    box("console", MARBLE_D, (1.4, 0.42, 0.06), (x, YA - 0.42, 0.86), bevel=0.01)
    for dx in (-0.6, 0.6):
        cyl("consolepoot", GOLD_B, 0.02, 0.83, (x + dx, YA - 0.5, 0.415), 16)
    arch_frame("foyerspiegel_lijst", GOLD, 0.9, 1.5, 0.04, 0.04, (x, YA - 0.22, 1.25))
    slab("foyerspiegel", MIRROR, arch_outline(0.9, 1.5), 0.01, (x, YA - 0.21, 1.25), bevel=0)
    top = vase(Vector((x + sx * 0.45, YA - 0.42, 0.89)), 0.42, 0.13)
    pampas(top, 9, 0.75, 1 if sx > 0 else 2)
# lopers/vloerkleed
box("kleed", VELVET2, (2.0, 3.6, 0.012), (0, -1.2, 0.006), bevel=0.004)

# ======================================================== STOP 2 – diensten
def station(y):
    x = X0 + 0.02
    arch_frame("spiegel_lijst", GOLD, 1.05, 2.0, 0.05, 0.05, (x + 0.05, y, 0.95), rz=math.pi / 2)
    slab("spiegel", MIRROR, arch_outline(1.05, 2.0), 0.01, (x + 0.04, y, 0.95), rz=math.pi / 2, bevel=0)
    box("blad", MARBLE_D, (0.5, 1.5, 0.05), (x + 0.27, y, 0.85), bevel=0.01)
    box("lade", WOOD, (0.42, 1.3, 0.14), (x + 0.24, y, 0.74), bevel=0.012)
    for dy in (-0.62, 0.62):
        cyl("poot", GOLD_B, 0.018, 0.67, (x + 0.42, y + dy, 0.335), 16)
    # flesjes op het blad
    for i, (mm, h) in enumerate(((AMBER, 0.2), (CERAMIC, 0.16), (ROSEGL, 0.22))):
        lathe("fles", mm, [(0, 0), (0.045, 0), (0.05, h * 0.8), (0.022, h * 0.9), (0.02, h), (0, h)],
              (x + 0.3, y - 0.5 + i * 0.12, 0.875), 32)
        cyl("dop", GOLD, 0.022, 0.04, (x + 0.3, y - 0.5 + i * 0.12, 0.875 + h + 0.02), 24)
    # stoel
    c = Vector((x + 1.15, y, 0))
    cyl("voet", GOLD, 0.32, 0.035, c + Vector((0, 0, 0.018)), 64, bevel=0.01)
    cyl("kolom", GOLD, 0.05, 0.36, c + Vector((0, 0, 0.21)), 32)
    lathe("zitting", VELVET, [(0, 0.0), (0.3, 0.0), (0.33, 0.06), (0.32, 0.15), (0.28, 0.18), (0, 0.19)], c + Vector((0, 0, 0.42)), 64)
    # schelp-rugleuning: halve ring, dik
    r = torus("rug", VELVET, 0.27, 0.075, c + Vector((0, 0, 0.66)), rot=(0, 0, math.pi / 2), arc=math.pi, major=48, minor=20)
    r.scale = (1, 1, 2.4)
    torus("rugrand", GOLD, 0.27, 0.01, c + Vector((0, 0, 0.66 + 0.19)), rot=(0, 0, math.pi / 2), arc=math.pi, major=48, minor=8)
    # hanglamp
    cyl("snoer", WOOD, 0.004, 1.6, c + Vector((0, 0, H - 0.8)), 8)
    sphere("bol", GLOBE, 0.16, c + Vector((0, 0, H - 1.75)))
    torus("bolring", GOLD, 0.12, 0.012, c + Vector((0, 0, H - 1.62)))


station(6.4)
station(9.0)
# trolley tussen de stations
t = Vector(( X0 + 1.4, 7.7, 0))
for z in (0.22, 0.55, 0.88):
    cyl("tr_blad", MARBLE_D, 0.22, 0.03, t + Vector((0, 0, z)), 48, bevel=0.006)
    torus("tr_rand", GOLD, 0.22, 0.008, t + Vector((0, 0, z + 0.016)))
cyl("tr_stang", GOLD, 0.012, 0.9, t + Vector((0.16, 0, 0.45)), 12)
sphere("borstel", WOOD, 0.08, t + Vector((-0.05, 0.04, 0.93)), (1.7, 0.7, 0.6))

# =================================================== STOP 3 – kwaliteit/producten
xr = X1 - 0.02
for k, yc in enumerate((10.6, 12.4)):
    # verlichte boognis met glazen planken en producten
    arch_frame("nis_lijst", TRIM, 1.3, 2.7, 0.12, 0.2, (xr - 0.1, yc, 0.4), rz=math.pi / 2)
    slab("nis_achter", WALL_ACC, arch_outline(1.3, 2.7), 0.02, (xr - 0.005, yc, 0.4), rz=math.pi / 2, bevel=0)
    box("nis_sokkel", MARBLE_D, (0.42, 1.54, 0.4), (xr - 0.2, yc, 0.2), bevel=0.012)
    for z in (1.0, 1.6, 2.2):
        box("plank", GLASS, (0.3, 1.25, 0.02), (xr - 0.16, yc, 0.4 + z), bevel=0.004)
        box("led", SHELF_LED, (0.01, 1.2, 0.012), (xr - 0.03, yc, 0.4 + z + 0.35), bevel=0)
        for i in range(5):
            mm = (AMBER, CERAMIC, ROSEGL, CERAMIC, AMBER)[(i + k) % 5]
            h = (0.24, 0.18, 0.26, 0.2, 0.16)[(i + int(z * 3)) % 5]
            yy = yc - 0.48 + i * 0.24
            lathe("product", mm, [(0, 0), (0.05, 0), (0.055, h * 0.85), (0.03, h * 0.92), (0.025, h), (0, h)],
                  (xr - 0.16, yy, 0.4 + z + 0.01), 32)
            cyl("dop", GOLD if i % 2 else WOOD, 0.028, 0.05, (xr - 0.16, yy, 0.4 + z + 0.01 + h + 0.025), 24)
# wasstoel
w = Vector((3.4, 11.5, 0))
box("was_basis", VELVET2, (1.1, 0.62, 0.42), w + Vector((-0.35, 0, 0.21)), bevel=0.08, seg=5)
box("was_zit", VELVET, (1.15, 0.6, 0.16), w + Vector((-0.35, 0, 0.5)), bevel=0.07, seg=5)
rb = box("was_rug", VELVET, (0.16, 0.6, 0.7), w + Vector((0.3, 0, 0.82)), bevel=0.07, seg=5)
rb.rotation_euler.y = -0.35
lathe("waskom", CERAMIC, [(0, 0.0), (0.32, 0.0), (0.35, 0.22), (0.33, 0.24), (0.3, 0.07), (0, 0.06)], w + Vector((0.78, 0, 0.82)), 64)
cyl("waszuil", MARBLE_D, 0.14, 0.82, w + Vector((0.78, 0, 0.41)), 48, bevel=0.01)
cyl("kraan", GOLD, 0.012, 0.3, w + Vector((1.05, 0, 1.15)), 16, rot=(0, 0.7, 0))
# grote olijfboom-achtige plant in pot
p = Vector((4.9, 14.2, 0))
lathe("pot", MARBLE_D, [(0, 0), (0.28, 0), (0.34, 0.55), (0.36, 0.6), (0, 0.58)], p, 48)
cyl("stam", WOOD, 0.035, 1.3, p + Vector((0, 0, 1.2)), 12, r2=0.02)
for k in range(260):
    a = k * 2.399
    rr = 0.08 + 0.5 * (((k * 37) % 100) / 100) ** 0.7
    z = 1.55 + 1.0 * ((k * 53) % 100) / 100 * (1 - 0.5 * rr)
    leaf = sphere("blad", LEAF, 0.075, p + Vector((rr * math.cos(a), rr * math.sin(a), z)), (1, 0.35, 0.12))
    leaf.rotation_euler = (0.4 * math.sin(k), 0.6 * math.cos(k * 1.3), a)

# ==================================================== STOP 4 – balie/afspraak
YB = 16.6
box("podium", MARBLE_D, (7.0, 5.8, 0.18), (0, YB + 0.0, 0.09), bevel=0.01)
# boogvenster met lucht
arch_frame("venster", TRIM, 2.5, 3.4, 0.16, 0.3, (0, Y1 - 0.12, 0.18))
slab("lucht", SKY, arch_outline(2.5, 3.4), 0.02, (0, Y1 - 0.02, 0.18), bevel=0)
for z in (1.0, 2.0):
    box("roede", GOLD, (2.5, 0.02, 0.02), (0, Y1 - 0.2, 0.18 + z), bevel=0.004)
box("stijl", GOLD, (0.02, 0.02, 3.3), (0, Y1 - 0.2, 0.18 + 1.65), bevel=0.004)
# geribbelde (fluted) ronde balie
bc = Vector((0, YB + 0.1, 0.18))
R = 1.35
nrib = 46
for i in range(nrib + 1):
    a = math.pi + math.pi * i / nrib
    cyl("rib", TRIM, 0.05, 1.0, bc + Vector((R * math.cos(a), R * math.sin(a), 0.5)), 16)
blad = torus("balieblad", MARBLE_D, R, 0.14, bc + Vector((0, 0, 1.04)), rot=(0, 0, math.pi), arc=math.pi, major=64, minor=16)
blad.scale = (1, 1, 0.25)
torus("baliegoud", GOLD, R, 0.014, bc + Vector((0, 0, 0.02)), rot=(0, 0, math.pi), arc=math.pi, major=64, minor=8)
# bloemen op de balie
top = vase(bc + Vector((0.85, -0.85, 1.07)), 0.36, 0.11, CERAMIC)
for k in range(11):
    a = k * 2.399; rr = 0.04 + 0.11 * ((k * 41) % 100) / 100
    sphere("bloem", principled("Bloem" + str(k % 3), ("#e7a99c", "#f4d9cf", "#d99484")[k % 3], 0.7, 0, **{"Sheen Weight": 0.8}),
           0.065, top + Vector((rr * math.cos(a), rr * math.sin(a), 0.18 + 0.12 * ((k * 29) % 100) / 100)), (1, 1, 0.8))

# hanglampen boven de balie
for dx in (-1.05, 1.05):
    q = bc + Vector((dx, -0.5, 0))
    cyl("snoer", WOOD, 0.004, 1.3 + abs(dx) * 0.4, q + Vector((0, 0, H - 0.18 - (1.3 + abs(dx) * 0.4) / 2)), 8)
    sphere("bol", GLOBE, 0.15, q + Vector((0, 0, H - 0.18 - (1.3 + abs(dx) * 0.4) - 0.14)))
# fauteuils bij het venster
for sx in (-1, 1):
    f = Vector((sx * 2.4, YB + 1.3, 0.18))
    lathe("fauteuil", VELVET2, [(0, 0), (0.38, 0), (0.42, 0.2), (0.4, 0.42), (0, 0.44)], f, 64)
    r = torus("fauteuil_rug", VELVET2, 0.36, 0.09, f + Vector((0, 0, 0.55)), rot=(0, 0, -sx * 0.4 + math.pi / 2 * 0 + (math.pi if sx < 0 else 0) * 0), arc=math.pi * 1.2, major=48, minor=20)
    r.rotation_euler.z = math.pi / 2 + (0.0 if sx > 0 else 0.0) - math.pi * 0.1 + math.pi * 0.5
    r.scale = (1, 1, 1.6)

# ================================================================ LICHT
world = bpy.data.worlds.new("wereld"); scene.world = world; world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = lin("#f3e7da")
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.25


def area(loc, size, energy, color="#ffe7cc", rot=(0, 0, 0), shape="SQUARE", sy=None):
    ld = bpy.data.lights.new("vlak", "AREA"); ld.size = size; ld.energy = energy; ld.color = lin(color)[:3]
    if sy:
        ld.shape = "RECTANGLE"; ld.size_y = sy
    o = link(bpy.data.objects.new("vlak", ld)); o.location = loc; o.rotation_euler = rot
    return o


area((0, -1.5, H - 0.05), 3.5, 380)
area((0, 7.5, H - 0.05), 4, 520, sy=8)
area((0, 13.5, H - 0.05), 4, 460, sy=5)
area((0, Y1 - 0.4, 2.0), 2.4, 420, "#fff2e2", rot=(math.radians(90), 0, 0), sy=3.2)  # licht door het venster
area((0, 17.5, H - 0.05), 3, 220)
sun = bpy.data.lights.new("zon", "SUN"); sun.energy = 2.2; sun.angle = math.radians(3); sun.color = lin("#ffe2bd")[:3]
so = link(bpy.data.objects.new("zon", sun)); so.rotation_euler = (math.radians(60), 0, math.radians(180 + 25))

# ================================================================ CAMERA
scene.render.fps = 30
scene.frame_start, scene.frame_end = 1, 240
camd = bpy.data.cameras.new("Camera"); camd.lens = 26; camd.clip_start = 0.05; camd.clip_end = 80
camd.sensor_fit = "HORIZONTAL" if MODE == "breed" else "VERTICAL"
camd.sensor_width = 36
if MODE == "staand":
    camd.sensor_fit = "VERTICAL"; camd.sensor_height = 24; camd.lens = 16
cam = link(bpy.data.objects.new("Camera", camd)); scene.camera = cam
doel = link(bpy.data.objects.new("Doel", None))
tt = cam.constraints.new("TRACK_TO"); tt.target = doel; tt.track_axis = "TRACK_NEGATIVE_Z"; tt.up_axis = "UP_Y"
camd.dof.use_dof = True; camd.dof.focus_object = doel; camd.dof.aperture_fstop = 4.0

KEYS = [  # frame, camera, doel
    (1, (0.0, -3.6, 1.6), (0.0, 3.0, 2.05)),
    (40, (0.0, -0.2, 1.6), (-0.6, 6.0, 1.5)),
    (80, (-2.3, 5.4, 1.55), (-5.4, 7.7, 1.15)),
    (120, (-1.0, 8.6, 1.6), (3.0, 11.8, 1.3)),
    (160, (1.0, 9.4, 1.7), (5.6, 11.6, 1.45)),
    (200, (0.5, 11.5, 1.75), (0.0, 17.0, 1.6)),
    (240, (0.0, 12.9, 1.75), (0.0, 17.2, 1.45)),
]
if MODE == "staand":  # op een telefoon iets verder terug zodat het onderwerp in beeld past
    KEYS = [(f, (c[0] * 0.85, c[1] - 0.6, c[2] + 0.05), t) for f, c, t in KEYS]
for f, c, t_ in KEYS:
    cam.location = c; cam.keyframe_insert("location", frame=f)
    doel.location = t_; doel.keyframe_insert("location", frame=f)

bpy.ops.object.select_all(action="DESELECT"); cam.select_set(True); bpy.context.view_layer.objects.active = cam
bpy.ops.nla.bake(frame_start=1, frame_end=240, step=1, only_selected=True, visual_keying=True,
                 clear_constraints=True, use_current_action=True, bake_types={"OBJECT"})
# focus blijft de (geanimeerde) Empty volgen
camd.dof.focus_object = doel

# ================================================================ RENDER
r = scene.render
r.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = SAMPLES
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.03
scene.cycles.use_denoising = True
scene.cycles.denoiser = "OPENIMAGEDENOISE"
scene.cycles.max_bounces = 6
scene.cycles.diffuse_bounces = 3
scene.cycles.glossy_bounces = 3
scene.cycles.transmission_bounces = 6
scene.cycles.caustics_reflective = False
scene.cycles.caustics_refractive = False
scene.cycles.blur_glossy = 1.0
r.resolution_x, r.resolution_y = (1280, 720) if MODE == "breed" else (720, 1280)
r.resolution_percentage = 100
r.film_transparent = False
try:
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
except Exception:
    pass
scene.view_settings.exposure = 0.0
r.image_settings.file_format = "JPEG"
r.image_settings.quality = 92

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"salon-{MODE}.blend"))
frames = ONLY or ([round(1 + i * 239 / (STEP - 1)) for i in range(STEP)] if STEP > 2 else list(range(1, 241, STEP)))
for f in frames:
    scene.frame_set(f)
    r.filepath = os.path.join(OUT, f"{MODE}-{f:03d}.jpg")
    bpy.ops.render.render(write_still=True)
    print("frame", f, "klaar", flush=True)
