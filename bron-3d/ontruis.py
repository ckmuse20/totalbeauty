import bpy, numpy as np, sys
a = np.load(sys.argv[-2]).astype(np.float32); h, w, _ = a.shape
img = bpy.data.images.new("lm", w, h, float_buffer=True)
px = np.ones((h, w, 4), np.float32); px[..., :3] = a[::-1]
img.pixels.foreach_set(px.ravel())
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
tree = bpy.data.node_groups.new("dn", "CompositorNodeTree")
sc.compositing_node_group = tree
n_img = tree.nodes.new("CompositorNodeImage"); n_img.image = img
n_dn = tree.nodes.new("CompositorNodeDenoise")
out = tree.nodes.new("NodeGroupOutput")
tree.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
tree.links.new(n_img.outputs[0], n_dn.inputs[0]); tree.links.new(n_dn.outputs[0], out.inputs[0])
sc.render.engine = "CYCLES"; sc.cycles.samples = 1; sc.cycles.device = "CPU"; sc.render.compositor_device = "CPU"
sc.render.image_settings.file_format = "OPEN_EXR"
sc.render.filepath = "/tmp/dn.exr"
sc.render.use_compositing = True
bpy.ops.render.render(write_still=True)
r = bpy.data.images.load("/tmp/dn.exr")
o = np.array(r.pixels[:], np.float32).reshape(r.size[1], r.size[0], 4)[::-1, :, :3]
np.save(sys.argv[-1], o); print("dn ok", o.shape, o.mean(), a.mean())
