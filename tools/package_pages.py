"""Build a standalone GitHub Pages project subtree. Does not push or deploy."""
import argparse
import gzip
import hashlib
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile

from package_web import MODEL_PATH,package

ROOT=Path(__file__).resolve().parents[1]

def version_viewer(view, html, model):
    """Give the module and its model one cache key, even on a model-only update."""
    digest=hashlib.sha256(model.read_bytes())
    entry=view.with_name('viewer.js')
    source=entry.read_text(encoding='utf-8')
    for path in sorted(view.parent.glob('*.js')):
        digest.update(path.name.encode())
        digest.update(path.read_bytes())
        if path!=entry:
            key=hashlib.sha256(path.read_bytes()).hexdigest()[:16]
            source=source.replace(f"'./{path.name}'",f"'./{path.name}?v={key}'")
    assert "import('./viewer.js')" in html
    entry.write_text(source,encoding='utf-8')
    return html.replace("import('./viewer.js')",f"import('./viewer.js?v={digest.hexdigest()[:16]}')")

def encode(src,dest,w,q):
    subprocess.run(['ffmpeg','-nostdin','-loglevel','error','-y','-i',str(src),
        '-vf',f'scale=min(iw\\,{w}):-2:flags=lanczos','-map_metadata','-1',
        '-frames:v','1','-q:v',str(q),str(dest)],check=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('out',type=Path,help='An empty staging directory')
    p.add_argument('--glb',type=Path,required=True)
    p.add_argument('--stills',type=Path)
    p.add_argument('--viewer-only',action='store_true',
                   help='Stage just web/ and outputs/ for an existing Pages gallery')
    p.add_argument('--three-tgz',type=Path)
    p.add_argument('--dusk',type=Path,help='Blue-hour view of the plaza')
    p.add_argument('--film',type=Path,help='Optional Web H.264 cut, under 90 MB')
    p.add_argument('--release',action='store_true',help='Link to the published release')
    args=p.parse_args()
    if args.viewer_only:
        if any((args.stills,args.dusk,args.film,args.release)):
            p.error('Gallery options cannot be used with --viewer-only')
    elif not args.stills:
        p.error('--stills is required for the full gallery')
    dest=args.out.resolve()
    if dest.exists() and any(dest.iterdir()):
        p.error('Choose a new empty folder')
    dest.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory() as tmp:
        arc=Path(tmp)/'offline.zip'
        package(args.glb,arc,args.three_tgz)
        with zipfile.ZipFile(arc) as z:
            for f in z.namelist():
                if f.startswith('web/'):
                    z.extract(f,dest)
            assert z.read(MODEL_PATH)==args.glb.read_bytes()
    compressed=dest/(MODEL_PATH+'.gz')
    compressed.parent.mkdir(parents=True,exist_ok=True)
    compressed.write_bytes(gzip.compress(args.glb.read_bytes(),compresslevel=6,mtime=0))
    assert gzip.decompress(compressed.read_bytes())==args.glb.read_bytes()
    view=dest/'web/index.html'
    html=view.read_text(encoding='utf-8').replace('<html lang="zh-CN">','<html lang="zh-CN" data-pages="yibin">')
    assert 'data-pages="yibin"' in html and 'cdn.jsdelivr.net' not in html
    assert '../pages/mark.svg' not in html and (view.parent/'mark.svg').is_file()
    html=version_viewer(view,html,compressed)
    view.write_text(html,encoding='utf-8')
    if args.viewer_only:
        print('Packaged Pages viewer with local dependencies, crest and gzip model',dest)
        return
    (dest/'.nojekyll').touch()
    for name in ('index.html','campus.css','campus.js','mark.svg'):
        shutil.copyfile(ROOT/'pages'/name,dest/name)
    shutil.copytree(ROOT/'pages'/'compare', dest/'compare')
    atlas=(ROOT/'docs/yibin/atlas.html').read_text(encoding='utf-8')
    (dest/'atlas.html').write_text(atlas.replace('<title>', '<link rel="icon" href="mark.svg?v=cdtu"><title>',1),encoding='utf-8')
    media=dest/'media'
    media.mkdir()
    for i in range(1,9):
        src=args.stills/('Yibin-%04d.png'%(91+(i-1)*180))
        encode(src,media/f'{i}.jpg',2240,3)
        encode(src,media/f't{i}.jpg',432,4)
    home=dest/'index.html'
    html=home.read_text(encoding='utf-8')
    if args.dusk:
        encode(args.dusk,media/'dusk.jpg',2240,3)
        html=html.replace('<html lang="zh-CN">','<html lang="zh-CN" data-dusk="true">')
    if args.film:
        assert 0<args.film.stat().st_size<90_000_000
        shutil.copyfile(args.film,media/'campus.mp4')
        html=html.replace('class="film" hidden','class="film"')
    if args.release:
        html=html.replace('cdtu-3d/releases"','cdtu-3d/releases/tag/yibin-v0.1.0"')
    else:
        html=html.replace('cdtu-3d/releases">下载工程','cdtu-3d">项目源码')
    home.write_text(html,encoding='utf-8')
    print('Compressed model',compressed.stat().st_size,'bytes')
if __name__=='__main__':
    main()
