"""Bouwt 4 salon-modellen in Blender (headless) en exporteert ze als .glb.
Gebruik: python models.py <outdir>
"""
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix

OUT = sys.argv[-1]
os.makedirs(OUT, exist_ok=True)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mat(name, color, metal=0.0, rough=0.5, alpha=1.0, coat=0.0, emit=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if coat:
        b.inputs["Coat Weight"].default_value = coat
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
        m.blend_method = "BLEND" if hasattr(m, "blend_method") else None
    return m


def srgb(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)


GOLD = lambda: mat("Goud", srgb("#e2bd84"), 1, 0.22)
ROSE = lambda: mat("Rosegoud", srgb("#e7b39f"), 1, 0.25)


def obj_from_bm(bm, name, material):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    me.materials.append(material)
    return ob


def lathe(profile, name, material, segs=48):
    """profile: lijst (r, z) van boven naar beneden; draait om Z-as."""
    bm = bmesh.new()
    verts = [bm.verts.new((r, 0, z)) for r, z in profile]
    edges = [bm.edges.new((verts[i], verts[i + 1])) for i in range(len(verts) - 1)]
    bmesh.ops.spin(bm, geom=verts + edges, cent=(0, 0, 0), axis=(0, 0, 1),
                   angle=math.tau, steps=segs, use_merge=True)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = obj_from_bm(bm, name, material)
    smooth(ob)
    return ob


def extrude_outline(pts, depth, name, material, bevel=0.0):
    """Gesloten 2D-omtrek (x, y) -> plaat met dikte langs Z, gecentreerd."""
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, -depth / 2)) for x, y in pts]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    top = [v for v in r["geom"] if isinstance(v, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=top, vec=(0, 0, depth))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = obj_from_bm(bm, name, material)
    if bevel:
        m = ob.modifiers.new("bev", "BEVEL")
        m.width = bevel
        m.segments = 2
        m.limit_method = "ANGLE"
    smooth(ob, by_angle=True)
    return ob


def smooth(ob, by_angle=False):
    for p in ob.data.polygons:
        p.use_smooth = True
    if by_angle:
        ob.modifiers.new("sm", "WEIGHTED_NORMAL").keep_sharp = True


def torus(R, r, name, material, major=48, minor=14, loc=(0, 0, 0), rot=(0, 0, 0), arc=math.tau):
    bm = bmesh.new()
    seg = major if arc >= math.tau else major + 1
    rings = []
    for i in range(seg):
        a = arc * i / (major if arc >= math.tau else major)
        ring = []
        for j in range(minor):
            b = math.tau * j / minor
            x = (R + r * math.cos(b)) * math.cos(a)
            y = (R + r * math.cos(b)) * math.sin(a)
            z = r * math.sin(b)
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)
    n = len(rings) if arc >= math.tau else len(rings) - 1
    for i in range(n):
        a, b2 = rings[i], rings[(i + 1) % len(rings)]
        for j in range(minor):
            bm.faces.new((a[j], b2[j], b2[(j + 1) % minor], a[(j + 1) % minor]))
    if arc < math.tau:
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = obj_from_bm(bm, name, material)
    ob.location = loc
    ob.rotation_euler = rot
    smooth(ob)
    return ob


def sphere(r, name, material, loc, subdiv=2):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=r)
    ob = obj_from_bm(bm, name, material)
    ob.location = loc
    smooth(ob)
    return ob


def finish(name):
    """Alles samenvoegen, centreren, schalen naar ~1 hoog, exporteren."""
    obs = [o for o in bpy.context.scene.objects if o.type in ("MESH", "CURVE")]
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.convert(target="MESH")  # modifiers toepassen
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    # centreren op bounding box en schalen naar max-afmeting 1
    bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    mn = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb)))
    mx = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
    c = (mn + mx) / 2
    s = 1 / max(mx - mn)
    ob.data.transform(Matrix.Translation(-c))
    ob.data.transform(Matrix.Scale(s, 4))
    ob.data.update()
    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    print(f"[{name}] driehoeken: {tris}")
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, name + ".glb"), export_format="GLB",
                              use_selection=False, export_apply=True, export_yup=True,
                              export_texcoords=False, export_normals=True,
                              export_cameras=False, export_lights=False)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, name + ".blend"))


# ---------------------------------------------------------------- schaar
def schaar():
    reset()
    gold, steel = GOLD(), mat("Staal", srgb("#dcd8d2"), 1, 0.16)
    blade = [(0.0, 0.032), (0.3, 0.04), (0.62, 0.034), (0.9, 0.014), (1.0, 0.0), (0.7, -0.006), (0.3, -0.016), (0.0, -0.03)]
    shank = [(0.03, 0.035), (-0.12, 0.045), (-0.34, 0.095), (-0.38, 0.06), (-0.12, -0.005), (0.03, -0.03)]
    for side in (1, -1):
        def m(pts, sd):
            p = [(x, sd * y) for x, y in pts]
            return p if sd > 0 else p[::-1]
        parts = [extrude_outline(m(blade, side), 0.02, "mes", steel, bevel=0.004),
                 extrude_outline(m(shank, -side), 0.03, "arm", gold, bevel=0.006),
                 torus(0.078, 0.017, "ring", gold, loc=(-0.44, -side * 0.11, 0), major=40, minor=10)]
        if side > 0:
            parts.append(torus(0.06, 0.011, "steun", gold, loc=(-0.47, -0.2, 0), rot=(0, 0, math.radians(130)),
                               arc=math.radians(150), major=16, minor=8))
        R = Matrix.Rotation(side * 0.16, 4, "Z")
        for o in parts:
            o.location.z += side * 0.013
        bpy.context.view_layer.update()
        for o in parts:
            o.matrix_world = R @ o.matrix_world
    lathe([(0.0, 0.045), (0.032, 0.045), (0.036, 0.035), (0.02, 0.0), (0.036, -0.035), (0.032, -0.045), (0.0, -0.045)],
          "schroef", gold, segs=32)
    finish("schaar")


# --------------------------------------------------------- verfkom + kwast
def verfkom():
    reset()
    cream = mat("Keramiek", srgb("#f4ece1"), 0, 0.35, coat=0.6)
    dye = mat("Verf", srgb("#8e4a3a"), 0, 0.55, coat=0.2)
    gold, black = GOLD(), mat("Zwart", srgb("#1e1815"), 0, 0.45)
    bristle = mat("Haar", srgb("#2a2220"), 0, 0.6)
    # kom (wanddikte via profiel heen en terug)
    prof = [(0.0, 0.08), (0.30, 0.10), (0.42, 0.22), (0.47, 0.36), (0.485, 0.40), (0.50, 0.405), (0.515, 0.395),
            (0.50, 0.34), (0.45, 0.19), (0.34, 0.03), (0.18, 0.0), (0.0, 0.0)]
    prof = prof[::-1]
    lathe(prof, "kom", cream, segs=64)
    gouden_rand = torus(0.502, 0.012, "rand", gold, loc=(0, 0, 0.402), major=64, minor=8)
    # verf-oppervlak
    lathe([(0.0, 0.30), (0.405, 0.30), (0.41, 0.29)], "verf", dye, segs=48)
    # kwast: steel + spitse staart + borstel, schuin over de rand
    grp = []
    steel = lathe([(0.0, 0.42), (0.035, 0.40), (0.04, 0.0), (0.035, -0.32), (0.012, -0.55), (0.0, -0.56)], "steel", black, 24)
    kraag = lathe([(0.0, 0.48), (0.05, 0.48), (0.052, 0.40), (0.04, 0.39), (0.0, 0.39)], "kraag", gold, 24)
    bor = extrude_outline([(-0.055, 0.48), (0.055, 0.48), (0.06, 0.6), (0.045, 0.66), (-0.045, 0.66), (-0.06, 0.6)],
                          0.03, "borstel", bristle, bevel=0.006)
    bor.matrix_world = Matrix.Rotation(math.pi / 2, 4, "X")
    d = Vector((0.85, 0.25, 0.75)).normalized()
    rot = Vector((0, 0, 1)).rotation_difference(-d).to_matrix().to_4x4()
    tip_world = Vector((-0.1, 0.0, 0.33))
    tip_local = rot @ Vector((0, 0, 0.66))
    mw = Matrix.Translation(tip_world - tip_local) @ rot
    for o in (steel, kraag, bor):
        o.matrix_world = mw @ o.matrix_world
    finish("verfkom")


# ------------------------------------------------------------- serumflesje
def serum():
    reset()
    glass = mat("Glas", srgb("#e9c9a0"), 0, 0.05, alpha=0.55)
    liquid = mat("Serum", srgb("#c98432"), 0, 0.1, alpha=0.9)
    gold, black = GOLD(), mat("Pipet", srgb("#2a201c"), 0, 0.35, coat=0.5)
    label = mat("Etiket", srgb("#faf6f0"), 0, 0.6)
    lathe([(0.0, 0.0), (0.2, 0.0), (0.215, 0.012), (0.22, 0.04), (0.22, 0.5), (0.2, 0.56), (0.12, 0.62), (0.08, 0.64),
           (0.08, 0.7), (0.0, 0.7)][::-1], "fles", glass, segs=64)
    lathe([(0.0, 0.42), (0.205, 0.42), (0.205, 0.02), (0.19, 0.012), (0.0, 0.012)], "vloeistof", liquid, segs=48)
    lathe([(0.0, 0.33), (0.224, 0.33), (0.224, 0.13), (0.0, 0.13)], "etiket", label, segs=64)
    torus(0.224, 0.004, "lijn1", gold, loc=(0, 0, 0.3), major=64, minor=6)
    torus(0.224, 0.004, "lijn2", gold, loc=(0, 0, 0.16), major=64, minor=6)
    lathe([(0.0, 0.86), (0.095, 0.86), (0.1, 0.84), (0.1, 0.68), (0.092, 0.66), (0.0, 0.66)], "dop", gold, segs=48)
    for i in range(24):
        a = math.tau * i / 24
    lathe([(0.0, 1.16), (0.03, 1.155), (0.06, 1.12), (0.07, 1.04), (0.065, 0.96), (0.05, 0.9), (0.055, 0.87),
           (0.07, 0.86), (0.0, 0.86)], "ballon", black, segs=32)
    lathe([(0.0, 0.66), (0.018, 0.66), (0.018, 0.12), (0.008, 0.08), (0.0, 0.08)], "pipet", glass, segs=16)
    finish("serum")


# ---------------------------------------------------------------- tiara
def tiara():
    reset()
    gold = GOLD()
    pearl = mat("Parel", srgb("#f6efe6"), 0, 0.22, coat=1)
    gem = mat("Steen", srgb("#f6dcd3"), 0.15, 0.04, coat=1)
    R = 0.5
    arc = math.radians(200)
    start = math.pi / 2 - arc / 2 + math.pi  # boog naar achter open
    # basisband
    band = torus(R, 0.014, "band", gold, major=72, minor=10, arc=arc, rot=(0, 0, start))
    band.rotation_euler = (math.pi / 2, 0, 0)
    band.rotation_euler = (0, 0, start)

    def pt(t, h):
        a = start + arc * t
        return (R * math.cos(a), R * math.sin(a), h)

    # golvende tweede band + parels
    n = 15
    for i in range(n + 1):
        t = i / n
        env = math.sin(math.pi * t)
        h = 0.05 + 0.25 * env ** 2.2
        sphere(0.022 + 0.012 * env, f"p{i}", pearl, pt(t, h))
        sphere(0.014, f"q{i}", pearl, pt(t, 0.035))
        # verticale spijl
        a = start + arc * t
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.007, radius2=0.007, depth=h - 0.02)
        sp = obj_from_bm(bm, f"s{i}", gold)
        sp.location = pt(t, (h + 0.02) / 2)
    # golvende tweede band (curve met dikte)
    cu = bpy.data.curves.new("golf", "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = 0.007; cu.bevel_resolution = 1; cu.resolution_u = 3
    sp = cu.splines.new("NURBS"); N = 61
    sp.points.add(N - 1)
    for i in range(N):
        t = i / (N - 1); env = math.sin(math.pi * t)
        h = 0.045 + 0.12 * env ** 1.4 * (0.5 + 0.5 * math.cos(t * math.tau * 5.5))
        sp.points[i].co = (*pt(t, h), 1)
    sp.use_endpoint_u = True; sp.order_u = 4
    ob = bpy.data.objects.new("golf", cu); bpy.context.collection.objects.link(ob); cu.materials.append(gold)
    # steentjes tussen de spijlen
    for i in range(n):
        t = (i + 0.5) / n; env = math.sin(math.pi * t)
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.018 + 0.01 * env)
        g = obj_from_bm(bm, f"g{i}", gem); g.location = pt(t, 0.1 + 0.1 * env ** 2); g.scale = (0.8, 0.8, 1.4)
    # middensteen
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.055)
    ob = obj_from_bm(bm, "steen", gem)
    ob.location = pt(0.5, 0.40)
    ob.scale = (0.75, 0.75, 1.25)
    sphere(0.026, "top", pearl, pt(0.5, 0.49))
    finish("tiara")


for f in (schaar, verfkom, serum, tiara):
    f()
