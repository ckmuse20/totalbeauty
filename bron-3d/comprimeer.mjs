import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { weld, quantize, prune, dedup, join, flatten } from '@gltf-transform/functions';
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
const [src, dst] = process.argv.slice(2);
const doc = await io.read(src);
await doc.transform(dedup(), flatten(), join(), weld(), prune(), quantize({ quantizePosition: 14, quantizeNormal: 10 }));
await io.write(dst, doc);
