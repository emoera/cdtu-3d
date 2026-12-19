"""Typeset unbranded S05 lightboxes with Pillow and the local OFL Noto fonts.

The categories come from the 2024 video. The colours and lettering are a
reconstruction, not current vendor information. No prices or contact details.
Run from the project root, optionally supply NotoSansCJK-Bold.ttc, -Regular.ttc.
"""
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

BASE=Path(__file__).resolve().parents[1]/'assets/stationery'
WIDTH, HEIGHT=1536,144
DESIGNS=(
    ('#b12523','#fffbde','热 食','请按序排队',2),
    ('#f4e6bd','#63241b','隆江猪脚饭','取餐区',0),
    ('#b82836','#fffaf0','手工面','请按序排队',1),
    ('#ffcf32','#2e384b','拌 粉','文明用餐',2),
    ('#f3f5ec','#212d36','土豆泥拌粉　拌饭','取餐区',1),
    ('#a6241d','#fff8ee','米 粉','请按序排队',0),
    ('#a25034','#fff4df','手工面包','轻拿轻放',2),
    ('#ebece8','#244133','面 点','按需取餐',1),
)
def build(fonts):
    dest=Image.new('RGB',(WIDTH,HEIGHT*8))
    for i,(bg,ink,title,subtitle,kind) in enumerate(DESIGNS):
        img=Image.new('RGB',(WIDTH,HEIGHT), bg)
        d=ImageDraw.Draw(img)
        # No model or photo frames appear on the menu boards.
        line=ImageFont.truetype(fonts[0],86,index=2)
        fine=ImageFont.truetype(fonts[1],34,index=2)
        x=775 if kind==2 else 574 if kind==1 else 869
        d.text((x,66),title,fill=ink,font=line,anchor='mm',stroke_width=(i%2))
        h=72
        for cx in (99,1435):
            if kind==0:
                for w in (1,3): d.ellipse((cx-41-w,h-41-w,cx+41+w,h+41+w),outline=ink,width=1)
            elif kind==1:
                d.rounded_rectangle((cx-56,h-44,cx+56,h+44),radius=9,outline=ink,width=2)
            else:
                d.line((cx-33,h-36,cx+33,h-36),ink,width=2)
                d.line((cx-33,h+36,cx+33,h+36),ink,width=2)
            d.arc((cx-30,h-10,cx+30,h+26),0,180,fill=ink,width=4)
            d.line((cx-34,h+8,cx+34,h+8),ink,width=4)
            for j in (-12,0,12):
                d.line((cx+j-4,h-19,cx+j+2,h-12,cx+j-2,h-5),ink,width=3)
        d.text((1130 if kind!=0 else 364,73),subtitle,fill=ink,font=fine,anchor='mm')
        if i in (0,1,2,5):
            d.line((16,132,1520,132),ink,width=2)
        dest.paste(img,(0,HEIGHT*i))
    dest.save(BASE/'s05-stalls.png',optimize=True)

if __name__=='__main__':
    fonts=sys.argv[1:] or [f'/usr/share/fonts/opentype/noto/NotoSansCJK-{n}.ttc' for n in ('Bold','Regular')]
    build(fonts)
