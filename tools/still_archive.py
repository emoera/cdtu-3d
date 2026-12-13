"""Build a 4K archive with identifiers, attribution and unmodified PNG pixel data.

Drops Blender's application text chunks (they include machine-local paths).
Never decompresses or transcodes the image stream. Checks the CRC and IDAT
byte identity before writing the package.
"""
from pathlib import Path
import argparse,binascii,hashlib,json,struct,zipfile
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from yibin_camera import shots, SHOTS, FRONTAL_SHOTS
def parts(b):
    assert b.startswith(b'\x89PNG\r\n\x1a\n')
    p=8
    while p<len(b):
        n,=struct.unpack_from('>I',b,p)
        end=p+12+n
        tag=b[p+4:p+8]
        assert binascii.crc32(b[p+4:end-4])==struct.unpack_from('>I',b,end-4)[0]
        yield tag,b[p:end]
        p=end
    assert p==len(b) and tag==b'IEND'
def chunk(typ,b):
    return struct.pack('>I',len(b))+typ+b+struct.pack('>I',binascii.crc32(typ+b))
def product(source):
    data=source.read_bytes()
    out=bytearray(data[:8])
    raw=hashlib.sha256()
    for tag,p in parts(data):
        if tag==b'IHDR':
            assert struct.unpack_from('>II',p,8)==(3840,2160)
        if tag==b'IDAT':raw.update(p)
        if tag==b'IEND':
            out+=chunk(b'tEXt',b'Copyright\0Map data (c) OpenStreetMap contributors, ODbL. https://www.openstreetmap.org/copyright')
        if tag not in (b'tEXt',b'iTXt',b'zTXt',b'eXIf'):out+=p
    check=hashlib.sha256()
    for tag,p in parts(out):
        if tag==b'IDAT':check.update(p)
    assert raw.digest()==check.digest()
    return out
STREET=[
    ('两轮车停放区','01-bike'),('公告栏','02-news'),('知行苑','03-dorm'),
    ('教学楼与行道树','05-teaching'),('拱桥','06-shore'),('田径场','07-stadium'),
    ('广场回望','10-road'),('临水庭院','12-lake'),
]

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('source',type=Path)
    parser.add_argument('destination',type=Path)
    parser.add_argument('--partial',action='store_true')
    parser.add_argument('--frontal-library',action='store_true',
                        help='Label stills from the original 25 mm frontal camera')
    parser.add_argument('--street',action='store_true')
    parser.add_argument('--dusk',action='store_true',help='Convert a single source PNG to a standalone delivery PNG')
    args=parser.parse_args()
    if args.dusk:
        if args.destination.resolve()==args.source.resolve():
            parser.error('Choose a separate destination')
        args.destination.write_bytes(product(args.source))
        return
    cuts=FRONTAL_SHOTS if args.frontal_library else SHOTS
    items=STREET if args.street else [(title,'%04d'%frame) for title,frame in shots(cuts=cuts)]
    records=[]
    with zipfile.ZipFile(args.destination,'w',compression=zipfile.ZIP_STORED) as z:
        for title,suffix in items:
            name='Yibin-'+suffix+'.png'
            src=args.source/name
            if not src.exists() and args.partial:continue
            data=product(src)
            records.append({'view':title,'file':name,'sha256':hashlib.sha256(data).hexdigest()})
            z.writestr(name,data)
        assert len(records)>0
        z.writestr('index.json',json.dumps(records,indent=2,ensure_ascii=False))
        z.writestr('CREDITS.txt','CDTU Yibin · 3D reconstruction · https://github.com/emoera/cdtu-3d\nMap data © OpenStreetMap contributors, https://www.openstreetmap.org/copyright\nProduced using Copernicus WorldDEM™-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA. All rights reserved.\n')
    with zipfile.ZipFile(args.destination) as z:assert not z.testzip()
    print(len(records),'native 3840x2160 PNGs',args.destination.stat().st_size,'bytes')
if __name__=='__main__':main()
