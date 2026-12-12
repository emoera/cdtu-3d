"""Restore unmodified CC0 textures if a source checkout is missing them."""
import hashlib, json, subprocess, tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
directory=Path(__file__).resolve().parents[1]/'assets/realism'
def fetch(item):
    name=item['filename']
    url=item['url']
    if name!=Path(name).name or not url.startswith('https://dl.polyhaven.org/file/ph-assets/'):
        raise ValueError('Unexpected source')
    path=directory/name
    if path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest()==item['sha256']:return
    with tempfile.TemporaryDirectory(dir=directory) as tmp:
        target=Path(tmp)/name
        subprocess.run(['curl','--fail','--silent','--show-error','--location','--retry','2',
                        '--max-time','240','--proto','=https','-A','CDTU 3D reconstruction (https://github.com/emoera/cdtu-3d)',
                        url,'-o',str(target)],check=True)
        if hashlib.sha256(target.read_bytes()).hexdigest()!=item['sha256']:raise ValueError(name)
        if path.exists():raise FileExistsError(path)
        target.replace(path)
if __name__=='__main__':
    files=json.loads((directory/'sources.json').read_text())
    with ThreadPoolExecutor(3) as pool:list(pool.map(fetch,files))
    print('Verified',len(files),'assets')
