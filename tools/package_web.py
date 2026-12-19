#!/usr/bin/env python3
"""Build a self-contained ZIP of the static campus viewer and a validated GLB.

Usage: python3 tools/package_web.py path/to/campus.glb path/to/viewer.zip [--campus yibin|pidu]
Use --three-tgz for an offline build from the pinned npm source archive.
"""
from argparse import ArgumentParser
from base64 import b64decode
from hashlib import sha512
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
import shutil
import tarfile

from check_glb import check

ROOT = Path(__file__).resolve().parents[1]
VERSION = '0.180.0'
TARBALL = f'https://registry.npmjs.org/three/-/three-{VERSION}.tgz'
# npm three@0.180.0 dist.integrity (sha512)
INTEGRITY = b64decode('o+qycAMZrh+TsE01GqWUxUIKR1AL0S8pq7zDkYOQw8GqfX8b8VoCKYUoHbhiX5j+7hr8XsuHDVU6+gkQJQKg9w==')
MODULES = (
    'LICENSE',
    'build/three.core.min.js',
    'build/three.module.min.js',
    'examples/jsm/loaders/GLTFLoader.js',
    'examples/jsm/loaders/HDRLoader.js',
    'examples/jsm/utils/BufferGeometryUtils.js',
)
MODEL_PATH = 'outputs/yibin/CDTU-Yibin.glb'

LAUNCHER = '''"""Serve the extracted viewer on this computer's loopback address only."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
import sys
import webbrowser

ROOT = Path(__file__).resolve().parent
MODEL = '/{model_path}'
QUERY = '{query}'


class Handler(SimpleHTTPRequestHandler):
    extensions_map = dict(SimpleHTTPRequestHandler.extensions_map, **{{
        '.js': 'text/javascript', '.glb': 'model/gltf-binary',
        '.html': 'text/html', '.css': 'text/css', '.svg': 'image/svg+xml', '.hdr':'application/octet-stream', '.webp':'image/webp',
    }})

    def send_head(self):
        path = urlsplit(self.path).path
        valid = path in ('/web/', MODEL) or path.startswith('/web/') and path.endswith(('.js', '.css', '.html', '.svg','.hdr','.webp'))
        if not valid or any(part in path for part in ('..', '%', chr(92))):
            self.send_error(404)
            return None
        return super().send_head()

    def list_directory(self, path):
        self.send_error(404)

    def log_message(self, *args):
        pass


if __name__ == '__main__':
    if not (ROOT / MODEL[1:]).is_file() or not (ROOT / 'web/index.html').is_file():
        sys.exit('Please extract the complete ZIP archive first.')
    handler = partial(Handler, directory=str(ROOT))
    with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server:
        url = f'http://127.0.0.1:{{server.server_port}}/web/{{QUERY}}'
        print(url, flush=True)
        print('Local viewer is running. Press Ctrl+C to stop.', flush=True)
        if '--no-browser' not in sys.argv:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
'''

README = """成都工业学院宜宾校区 · 离线三维漫游

请先完整解压 ZIP，保持 start.py、web 和 outputs 在同一个文件夹中。
需要本机有 Python 3.9 或更高版本，浏览器需支持 WebGL 2 和 import maps。
可使用近期版本的 Chrome、Edge 或 Firefox。无需联网、npm 或额外 Python 包。

1. 在解压后的文件夹打开终端。
   macOS 或 Linux 执行  python3 start.py
   Windows 执行        py -3 start.py
2. 浏览器会自动打开模型。如未自动打开，复制终端显示的本机地址到浏览器。
   端口自动分配，服务仅监听本机 127.0.0.1。也可用 --no-browser 参数手动打开。
   直接双击 HTML 可能因浏览器限制无法打开本地三维模块。
3. 按 4 到校徽广场。按住 W 前进、S 后退、A 或 D 横移，拖动鼠标转向。
   切到航拍，按 E 升高、Q 降低，按住 Shift 加速。滚轮可前进或后退。
   按 1 至 9 切换机位，9 为博翠湖拱桥，按住 W 可步行过桥。
   步行默认避开主要楼体、湖面和桥栏。点「防穿越」可关闭或重新开启。
   如当前位置受限，重新开启时会移到附近可走的位置。点问号可查看详细操作。
4. 使用结束后，在终端按 Ctrl+C 关闭本地服务。

模型位于 outputs/yibin/CDTU-Yibin.glb。页面只在本机读取模型，无需上传。
本工程按公开资料重建，部分位置、立面和设施为推定，不能用于测绘或施工。
浏览器使用实时材质和光照近似，移动时最高每秒 30 帧，实际性能取决于设备。

Three.js 0.180.0 © 2010–2025 three.js authors. MIT 许可见 web/vendor/three/LICENSE。
地图 © OpenStreetMap contributors，ODbL 1.0。https://www.openstreetmap.org/copyright
Produced using Copernicus WorldDEM™-30 © DLR e.V. 2010–2014 and © Airbus Defence and
Space GmbH 2014–2018 provided under COPERNICUS by the European Union and ESA.
All rights reserved.
"""

PIDU_README = """成都工业学院郫都校区 · 离线三维漫游

请先完整解压 ZIP，保持 start.py、web 和 outputs 在同一个文件夹中。
需要本机有 Python 3.9 或更高版本，浏览器需支持 WebGL 2 和 import maps。
可使用近期版本的 Chrome、Edge 或 Firefox。无需联网、npm 或额外 Python 包。

1. 在解压后的文件夹打开终端。
   macOS 或 Linux 执行  python3 start.py
   Windows 执行        py -3 start.py
2. 浏览器会自动打开模型。如未自动打开，复制终端显示的本机地址到浏览器。
   端口自动分配，服务仅监听本机 127.0.0.1。也可用 --no-browser 参数手动打开。
   直接双击 HTML 可能因浏览器限制无法打开本地三维模块。
3. 按 2 或 3 到中信大道主校门与主轴喷泉广场。按住 W 前进、S 后退、A 或 D 横移，拖动鼠标转向。
   切到航拍，按 E 升高、Q 降低，按住 Shift 加速。滚轮可前进或后退。
   按 1 至 8 切换机位，可俯瞰中信大道主轴、图书馆、九洲湖、陈毅纪念园、甲工楼实训区、致远居与主田径场。
   步行默认避开主要楼体与九洲湖面，可沿玉带桥过湖。点「防穿越」可关闭或重新开启。点问号可查看详细操作。
4. 使用结束后，在终端按 Ctrl+C 关闭本地服务。

模型位于 outputs/pidu/CDTU-Pidu.glb。页面只在本机读取模型，无需上传。
本工程按公开资料重建，部分位置、立面和设施为推定，不能用于测绘或施工。
浏览器使用实时材质和光照近似，移动时最高每秒 30 帧，实际性能取决于设备。

Three.js 0.180.0 © 2010–2025 three.js authors. MIT 许可见 web/vendor/three/LICENSE。
地图 © OpenStreetMap contributors，ODbL 1.0。https://www.openstreetmap.org/copyright
"""

CAMPUSES = {
    'yibin': {
        'model_path': MODEL_PATH,
        'query': '',
        'readme': README,
    },
    'pidu': {
        'model_path': 'outputs/pidu/CDTU-Pidu.glb',
        'query': '?campus=pidu',
        'readme': PIDU_README,
    },
}


def launcher_script(campus='yibin'):
    cfg = CAMPUSES[campus]
    return LAUNCHER.format(model_path=cfg['model_path'], query=cfg['query'])


def modules(local):
    if local:
        raw = local.read_bytes()
    else:
        with urlopen(TARBALL, timeout=60) as src:
            raw = src.read(16 * 1024 * 1024)
    if sha512(raw).digest() != INTEGRITY:
        raise ValueError(f'Unexpected three@{VERSION} npm tarball SHA-512')
    # Never extract a whole archive or execute package scripts.
    with tarfile.open(fileobj=BytesIO(raw), mode='r:gz') as src:
        for name in MODULES:
            member = src.getmember('package/' + name)
            if not member.isfile():
                raise ValueError(f'Not a regular package file: {name}')
            with src.extractfile(member) as f:
                yield 'web/vendor/three/' + name, f.read()


def offline_html(campus='yibin'):
    html = (ROOT / 'web/index.html').read_text(encoding='utf-8')
    base = f'https://cdn.jsdelivr.net/npm/three@{VERSION}/'
    if html.count(base) != 2:
        raise ValueError('Viewer import map and package version no longer match')
    html = html.replace(base, './vendor/three/').replace('../pages/mark.svg','./mark.svg')
    if campus != 'yibin':
        html = html.replace('<html lang="zh-CN">', f'<html lang="zh-CN" data-campus="{campus}">', 1)
    # Preserve the map attribution. No remote assets, prefetches or API calls.
    html = html.replace(
        '<meta charset="UTF-8">',
        '<meta charset="UTF-8">\n  <meta http-equiv="Content-Security-Policy" '
        'content="default-src \'self\'; script-src \'self\' \'unsafe-inline\'; '
        'connect-src \'self\' data: blob:; img-src \'self\' data: blob:; object-src \'none\'">',
    )
    html = html.replace('本地 HTTP 服务打开 web/ 目录，步骤见 README。', '解压目录中的 start.py 打开离线查看器。')
    html = html.replace('检查网络和浏览器的 WebGL 2 支持', '确认已完整解压并检查浏览器的 WebGL 2 支持')
    return html


def entry(name):
    info = ZipInfo(name)  # Fixed timestamp, no local paths or machine-specific metadata.
    info.compress_type = ZIP_DEFLATED
    info.create_system = 3
    info.external_attr = 0o100644 << 16
    return info


def pidu_sources():
    # Keep ODbL+CC data acquisition independent of any published branch.
    for name in ('data/pidu/survey/urban-context.json.gz',
                 'data/pidu/survey/urban-context.cc.json.gz',
                 'docs/pidu/urban-context.md', 'tools/collect_pidu_context.py'):
        yield name, (ROOT/name).read_bytes()


def package(source, destination, three_tgz, campus='yibin'):
    if campus not in CAMPUSES:
        raise ValueError(f'Unsupported campus: {campus}')
    if source.suffix.lower() != '.glb' or destination.suffix.lower() != '.zip':
        raise ValueError('Expected an input .glb and an output .zip')
    if destination.resolve() == source.resolve():
        raise ValueError('Cannot replace the input GLB')
    cfg = CAMPUSES[campus]
    model_path = cfg['model_path']
    check(source, expect_botany=True)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent, prefix='.cdtu-zip-') as tmp:
        output = Path(tmp) / 'viewer.zip'
        with ZipFile(output, 'w') as z:
            z.writestr(entry('离线使用说明.txt'), cfg['readme'].encode('utf-8-sig'))
            if campus=='pidu':
                for source_name, contents in pidu_sources():
                    z.writestr(entry(source_name),contents)
            z.writestr(entry('start.py'), launcher_script(campus))
            z.writestr(entry('web/index.html'), offline_html(campus))
            z.writestr(entry('web/mark.svg'), (ROOT/'pages/mark.svg').read_bytes())
            for name in ('web/viewer.css', 'web/viewer.js', 'web/walking.js', 'web/indoor-walk.js', 'web/terrain.js', 'web/ambient.js',
                         'web/driving.js', 'web/traffic.js', 'web/draw-optimization.js', 'web/finishes.js'):
                z.writestr(entry(name), (ROOT / name).read_bytes())
            for scan in sorted((ROOT/'web/finishes').glob('*')):
                if scan.suffix in ('.hdr','.webp'):
                    z.writestr(entry('web/finishes/'+scan.name),scan.read_bytes())
            for name, contents in modules(three_tgz):
                z.writestr(entry(name), contents)
            with source.open('rb') as src, z.open(entry(model_path), 'w') as dest:
                shutil.copyfileobj(src, dest, length=1024 * 1024)
        with ZipFile(output) as z:
            bad = z.testzip()
            if bad or z.getinfo(model_path).file_size != source.stat().st_size:
                raise ValueError(f'Failed ZIP verification: {bad or model_path}')
        output.replace(destination)
    print(f'{destination}  {destination.stat().st_size:,} bytes')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help='Input campus GLB (e.g. CDTU-Yibin.glb or CDTU-Pidu.glb)')
    parser.add_argument('destination', type=Path, help='Output ZIP')
    parser.add_argument('--campus', choices=tuple(CAMPUSES), default='yibin', help='Target campus (default: yibin)')
    parser.add_argument('--three-tgz', type=Path, help=f'Local pinned three-{VERSION}.tgz')
    args = parser.parse_args()
    package(args.source, args.destination, args.three_tgz, campus=args.campus)
