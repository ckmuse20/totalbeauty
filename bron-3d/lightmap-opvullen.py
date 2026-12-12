"""Lege texels in de lightmap (tussen de eilanden) opvullen met de kleur van het dichtstbijzijnde eiland
(push-pull). Zonder dit mengt de GPU bij verre objecten (mipmaps) zwart in de randen: 'zwarte stukjes'."""
import sys, numpy as np
a = np.load(sys.argv[1]).astype(np.float32)
mask = (a.max(-1) > 1e-6).astype(np.float32)
def down(c, w):
    H, W = w.shape
    c = c[:H//2*2, :W//2*2]; w = w[:H//2*2, :W//2*2]
    cw = (c * w[..., None]).reshape(H//2, 2, W//2, 2, 3).sum((1, 3))
    ws = w.reshape(H//2, 2, W//2, 2).sum((1, 3))
    return np.where(ws[..., None] > 0, cw / np.maximum(ws, 1e-9)[..., None], 0), (ws > 0).astype(np.float32)
levels = [(a, mask)]
while levels[-1][1].shape[0] > 1:
    levels.append(down(*levels[-1]))
c = levels[-1][0]
for cc, w in reversed(levels[:-1]):
    up = np.repeat(np.repeat(c, 2, 0), 2, 1)[:cc.shape[0], :cc.shape[1]]
    c = np.where(w[..., None] > 0, cc, up)
print("opgevuld:", round(1 - mask.mean(), 3))
np.save(sys.argv[2], c)
