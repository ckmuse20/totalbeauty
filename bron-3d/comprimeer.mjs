import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { weld, quantize, prune, dedup, join, flatten, resample } from '@gltf-transform/functions';
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
const [src, dst] = process.argv.slice(2);
const doc = await io.read(src);
// ingebakken licht -> normals niet nodig (scheelt ruimte)
for (const mesh of doc.getRoot().listMeshes()) for (const prim of mesh.listPrimitives())
  if (prim.getAttribute('COLOR_0')) { const n = prim.getAttribute('NORMAL'); if (n) prim.setAttribute('NORMAL', null); }
// camera-node niet samenvoegen; join() voegt alleen meshes met hetzelfde materiaal samen
await doc.transform(dedup(), flatten(), join({ keepNamed: false }), weld(), resample(), prune(),
  quantize({ quantizePosition: 14, quantizeNormal: 8, quantizeColor: 8 }));
await io.write(dst, doc);
