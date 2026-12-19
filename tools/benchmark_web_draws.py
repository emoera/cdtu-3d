"""Compare the two viewer paths in a locally staged, dual-campus Pages build."""
import argparse
import base64
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from pathlib import Path
from threading import Thread

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

# Include all passes in the frame. Reading the canvas inside the same animation
# callback works without preserveDrawingBuffer or changes to the viewer.
PROBE = r"""
(() => {
  const proto = WebGL2RenderingContext.prototype;
  let calls=0, triangles=0, canvas;
  for (const method of ['drawArrays','drawArraysInstanced','drawElements','drawElementsInstanced']) {
    const draw = proto[method];
    proto[method] = function(...args) {
      if (this.canvas.id === 'campus') {
        canvas = this.canvas;
        calls++;
        const count = args[method.startsWith('drawElements') ? 1 : 2];
        const instances = method.endsWith('Instanced') ? args.at(-1) : 1;
        if (args[0] === this.TRIANGLES) triangles += count * instances / 3;
      }
      return draw.apply(this,args);
    };
  }
  const raf = window.requestAnimationFrame.bind(window);
  window.requestAnimationFrame = fn => raf(now => {
    fn(now);
    if (calls) {
      window.frameSample = {calls,triangles,image:canvas.toDataURL(),
        view:1+Number(document.querySelector('#view').value)};
      calls=triangles=0;
    }
  });
})();
"""


@contextmanager
def serve(folder):
    class Handler(SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, directory=str(folder))) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f'http://127.0.0.1:{server.server_port}/web/'
        finally:
            server.shutdown()
            thread.join()


def measure(browser, url, campus, enabled, views, output):
    page = browser.new_page(viewport={'width': 640, 'height': 360}, device_scale_factor=1)
    page.set_default_timeout(240000)
    page.add_init_script(PROBE)
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.goto(f'{url}?campus={campus}&view={views[0]}&paused=1&lod={int(enabled)}')
    results = {}
    for i, view in enumerate(views):
        if i:
            page.evaluate('window.frameSample=null')
            page.locator('#view').select_option(str(view-1))
        page.wait_for_function("""view => window.frameSample?.view === view &&
            document.querySelector('#message').hidden""", arg=view)
        frame = page.evaluate('window.frameSample')
        data = base64.b64decode(frame.pop('image').split(',', 1)[1])
        if output:
            (output/f'{campus}-{view}-lod{int(enabled)}.png').write_bytes(data)
        rgb = np.asarray(Image.open(BytesIO(data)).convert('RGB'), dtype=np.int16)
        assert rgb.shape == (360, 640, 3) and rgb.std() > 1, (campus, view)
        assert frame['triangles'] > 0 and not errors, (frame, errors)
        results[view] = frame, rgb
    print(campus, 'lod='+str(int(enabled)), page.locator('#stats').text_content(), flush=True)
    page.close()
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('site', type=Path, help='Staging directory with web/ and outputs/')
    parser.add_argument('--chromium', help='System executable, or omit for Playwright Chromium')
    parser.add_argument('--capture', type=Path, help='Write paired PNG files to this directory')
    parser.add_argument('--campus', choices=['yibin', 'pidu'], help='Default runs both campuses')
    args = parser.parse_args()
    if args.capture:
        args.capture.mkdir(parents=True, exist_ok=True)
    html = (args.site/'web/index.html').read_text(encoding='utf-8')
    assert 'data-dual-campus="true"' in html and './vendor/three/' in html
    with serve(args.site) as url, sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            headless=True, executable_path=args.chromium,
            args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        print('Chromium', browser.version, 'SwiftShader 640x360', flush=True)
        for campus, views in [('yibin', [1, 4, 5, 7, 18, 20]), ('pidu', [1, 3, 4, 14])]:
            if args.campus and args.campus != campus:
                continue
            old, new = [measure(browser, url, campus, mode, views, args.capture) for mode in (False, True)]
            for view in views:
                before, a = old[view]
                after, b = new[view]
                diff = np.abs(a-b)
                print(campus, view,
                      f"calls {before['calls']} -> {after['calls']}",
                      f"triangles {before['triangles']} -> {after['triangles']}",
                      f'MAE {diff.mean():.5f}/255',
                      f'changed {np.count_nonzero(diff.max(axis=2))}/{diff.shape[0]*diff.shape[1]}',
                      flush=True)
        browser.close()


if __name__ == '__main__':
    main()
