# Wazig, warm buitenbeeld voor het grote raam (straat met gevels en bomen, overbelicht zoals op een foto)
import random
from PIL import Image, ImageDraw, ImageFilter
W, H = 1600, 460
R = random.Random(5)
im = Image.new("RGB", (W, H))
d = ImageDraw.Draw(im)
for y in range(H):  # warme lucht -> straat
    t = y / H
    top, bot = (255, 244, 226), (238, 222, 200)
    d.line([(0, y), (W, y)], fill=tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3)))
x = 0
while x < W:  # gevels aan de overkant
    w = R.randint(120, 260); h = R.randint(150, 260)
    c = R.choice([(214, 196, 178), (196, 170, 150), (226, 214, 200), (188, 160, 140)])
    d.rectangle([x, H - 120 - h, x + w, H - 120], fill=c)
    for wy in range(H - 120 - h + 20, H - 140, 46):
        for wx in range(x + 14, x + w - 24, 40):
            d.rectangle([wx, wy, wx + 20, wy + 28], fill=(170, 150, 135))
    x += w + R.randint(0, 20)
for k in range(9):  # bomen
    cx = R.randint(0, W); cy = H - 200 + R.randint(-30, 20); r = R.randint(55, 95)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(150, 170, 120))
d.rectangle([0, H - 120, W, H - 70], fill=(205, 196, 186))   # stoep
d.rectangle([0, H - 70, W, H], fill=(178, 172, 166))         # straat
im = im.filter(ImageFilter.GaussianBlur(14))
# overbelichting: alles richting licht trekken
im = Image.blend(im, Image.new("RGB", (W, H), (255, 246, 232)), 0.45)
im.save("/home/user/totalbeauty/3d/buiten.jpg", quality=80)
