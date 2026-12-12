"""Audit a local CDTU delivery and save checksums. Works with Python 3.9+."""
import argparse, hashlib, json, struct, zipfile
from pathlib import Path

def digest(f):
    h=hashlib.sha256()
    with f.open('rb') as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b''):
            h.update(chunk)
    return h.hexdigest()

def inspect_png(data):
    if data[:8]!=b'\x89PNG\r\n\x1a\n' or struct.unpack('>II',data[16:24])!=(3840,2160):
        raise ValueError('Expected UHD PNG')
    if b'/Users/' in data or b'/workspace/' in data or b'\x00/home/' in data:
        raise ValueError('Strip local file metadata first')

def confirm(yes,why):
    if not yes:
        raise ValueError(why)

def audit(d,campus):
    stem='CDTU-'+campus
    names=[stem+s for s in ('.blend','.glb','-Web.zip','-Stills.zip','-Atlas.html','-4K.mp4')]
    names.extend(sorted(f.name for f in d.glob(stem+'-*.png')))
    if (d/(stem+'-Extras.zip')).is_file():
        names.append(stem+'-Extras.zip')
    hashes={n:digest(d/n) for n in names}
    for n in names:
        if n.endswith('.png'):
            inspect_png((d/n).read_bytes())
        if n.endswith('.zip'):
            with zipfile.ZipFile(d/n) as z:
                confirm(z.testzip() is None,n)
                if n.endswith('-Web.zip'):
                    web_models=[entry for entry in z.namelist() if entry.endswith('.glb')]
                    confirm(len(web_models)==1,web_models)
                    confirm(hashlib.sha256(z.read(web_models[0])).hexdigest()==hashes[stem+'.glb'],'Web model and GLB differ')
                    confirm('start.py' in z.namelist(),'Web launcher')
                else:
                    index=json.loads(z.read('index.json'))
                    files=[f for f in z.namelist() if f.endswith('.png')]
                    confirm(sorted(i['file'] for i in index)==sorted(files),n)
                    if n.endswith('-Stills.zip'):
                        confirm(len(files)==8,n)
                    for item in index:
                        contents=z.read(item['file'])
                        inspect_png(contents)
                        confirm(hashlib.sha256(contents).hexdigest()==item['sha256'],item['file'])
    def read(name):return json.loads((d/name).read_text(encoding='utf-8'))
    blend=read(stem+'.check.json')
    confirm(blend['sha256']==hashes[stem+'.blend'] and not blend['missing_files'],'Blender report')
    film=read(stem+'-4K.check.json')
    confirm(film['sha256']==hashes[stem+'-4K.mp4'] and film['decoded_frames']==1440 and not film['review'],'Film report')
    for record in (stem+'.check.json',stem+'-4K.check.json','GLB-report.json'):
        hashes[record]=digest(d/record)
    return hashes

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path)
    p.add_argument('--campus',choices=['Yibin','Pidu'],default='Yibin')
    a=p.parse_args()
    h=audit(a.directory,a.campus)
    manifest=''.join(h[k]+'  '+k+'\n' for k in sorted(h))
    (a.directory/'SHA256SUMS.txt').write_text(manifest,encoding='utf-8')
    print(manifest)
