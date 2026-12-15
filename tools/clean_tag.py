"""Engångsverktyg: tar bort den handskrivna sällsynhetslappen (nere till vänster) från Junis bilder
och beskär bilden. Rör inte själva figuren.
Användning:  python tools/clean_tag.py in.png ut.png   (kräver pillow, numpy, scipy)"""
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi


def clean(src, dst):
    im = Image.open(src).convert("RGBA")
    a = np.array(im)
    alpha = a[:, :, 3] > 20
    h, w = alpha.shape
    # tunna delar (snöret) försvinner vid erosion, själva lappen och figuren finns kvar
    er = ndi.binary_erosion(alpha, iterations=9)
    lab, n = ndi.label(er)
    sizes = ndi.sum(er, lab, range(1, n + 1))
    body = lab == (1 + int(np.argmax(sizes)))
    keep = ndi.binary_dilation(body, iterations=12) & alpha          # figuren, litet bredare
    box = np.zeros_like(alpha)
    box[int(h * 0.74):, :int(w * 0.36)] = True                         # lappens område
    out = np.where(box, keep, alpha)
    lab, n = ndi.label(out)                  # släng lösa rester av lappen/snöret och dammkorn, men behåll figurens delar
    sizes = ndi.sum(out, lab, range(1, n + 1))
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        in_box = sl[0].start >= int(h * 0.74) and sl[1].stop <= int(w * 0.36)
        if in_box or sizes[i - 1] < 200:
            out[lab == i] = False
    a[:, :, 3] = np.where(out, a[:, :, 3], 0)
    res = Image.fromarray(a)
    res = res.crop(res.getbbox())
    res.save(dst, optimize=True)
    return res.size


if __name__ == "__main__":
    print(clean(sys.argv[1], sys.argv[2]))
