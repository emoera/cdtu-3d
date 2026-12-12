"""Locate the longitudinal and staggered transverse joints in the CC0 stone scan.

Run in CPython with numpy and Pillow. Coordinates use Blender's bottom-left
image origin. This measures the image, not the manufactured size on campus.
"""
from pathlib import Path

import numpy as np
from PIL import Image


def measure(scan):
    pixels=np.asarray(Image.open(scan).convert('L'),dtype=float)[::-1]
    height,width=pixels.shape
    assert width==height==2048

    def trough(signal,t):
        origin=round(t*len(signal))
        xs=np.arange(origin-48,origin+49)
        strip=signal[xs%len(signal)]
        i=strip.argmin()
        assert 0<i<len(xs)-1 and strip.mean()-strip[i]>6, (t,i,strip.mean(),strip[i])
        return round(xs[i]-t*len(signal),3)

    # Six columns, three rows. The first column is split at the UV boundary.
    vertical=[trough(pixels.mean(axis=0),(i+.5)/6) for i in range(6)]
    cross=[]
    for i in range(6):
        center=round(i*width/6)
        signal=pixels[:,np.arange(center-100,center+101)%width].mean(axis=1)
        for j in range(3):
            cross.append(trough(signal,(j+.30+.5*(i%2))/3))
    return np.asarray(vertical),np.asarray(cross)


if __name__=='__main__':
    root=Path(__file__).resolve().parents[1]
    columns,rows=measure(root/'assets/realism/concrete_tiles_02_diff_2k.jpg')
    for name,errors in [('longitudinal',columns),('transverse',rows)]:
        print(name,len(errors),'lines. RMS {:.2f} px, max {:.2f} px'.format(
            np.sqrt(np.mean(errors**2)),np.max(np.abs(errors))))
        assert np.max(np.abs(errors))<18
