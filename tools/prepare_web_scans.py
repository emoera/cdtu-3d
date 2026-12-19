"""Transcode local CC0 lighting + surfaces for the web bundle with Blender and ImageMagick.
Run blender --background --factory-startup -P tools/prepare_web_scans.py.
Attribution, original files and metric repeats are tracked in assets/realism/sources.json.
"""
from pathlib import Path
import shutil
import subprocess
import bpy
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
ASSETS=ROOT/'assets/realism'
OUT=ROOT/'web/finishes'
OUT.mkdir(exist_ok=True)
image=bpy.data.images.load(str(ASSETS/'kloofendal_48d_partly_cloudy_puresky_4k.hdr'))
image.scale(1536,768)
linear=np.empty(1536*768*4,dtype=np.float32)
image.pixels.foreach_get(linear)
rgb=linear.reshape(768,1536,4)[:,:,:3]
im=rgb.mean(axis=2)
print('Hemisphere luminance',im[:384,:].mean(),im[384:,:].mean(),np.percentile(im,[5,50,95,99,100]),np.unravel_index(im.argmax(),im.shape))
image.filepath_raw=str(OUT/'sky.hdr')
image.file_format='HDR'
image.save()
exe=shutil.which('magick') or shutil.which('convert')
if not exe:
    raise RuntimeError('ImageMagick is needed to transcode the material scans')
for name,stem,width in (('grass','grass_ground',1024),('road','asphalt_04',1024),
                       ('paving','concrete_tiles_02',768),('wall','concrete_wall_009',768)):
    for key,tag,quality in [('diff','color',86),('nor_gl','normal',89)]:
        src=ASSETS/f'{stem}_{key}_2k.jpg'
        dst=OUT/f'{name}-{tag}.webp'
        subprocess.run([exe,str(src),'-resize',str(width)+'x'+str(width),'-strip',
                        '-quality',str(quality),'-define','webp:method=6',str(dst)],check=True)
        print(dst.name,dst.stat().st_size)
