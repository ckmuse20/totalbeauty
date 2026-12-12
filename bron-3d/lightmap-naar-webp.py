import sys, numpy as np
from PIL import Image, ImageFilter
a=np.load(sys.argv[1]); S=float(sys.argv[3])
v=np.clip(a/S,0,1)**(1/2.2)
im=Image.fromarray((v*255+0.5).astype(np.uint8))
if len(sys.argv)>4: im=im.filter(ImageFilter.GaussianBlur(float(sys.argv[4])))
im.save(sys.argv[2], quality=92) if sys.argv[2].endswith('webp') else im.save(sys.argv[2])
