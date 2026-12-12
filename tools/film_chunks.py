"""Render Yibin's Cycles film in bounded jobs. Run with system Python on macOS.

    python3 tools/film_chunks.py campus-movie.blend --metal --out film --samples 16
    python3 tools/film_chunks.py campus-movie.blend --metal --out film --end 3

The second command alone renders the opening three frames. To continue, omit
--end and retain the scene and settings. Choose a fresh output directory on
the first run. Re-running the same command resumes after a crash. Chunk size
and CPU thread count may change. Each worker exits before the next starts.
Use --review 1 8 7 4 6 2 3 5 to do one second from each take before rendering
the full sequence. Omit --review on resume to complete the same frameset.
"""

import argparse
import fcntl
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve()
RENDER = HERE.parents[1] / 'src' / 'render_yibin.py'
MAC = Path('/Applications/Blender.app/Contents/MacOS/Blender')
LENGTH = 1440
SHOT = 180


def worker(folder, samples, metal, *numbers):
    """Blender entry point. Keep build.py's movie sampling and compositor."""
    import bpy
    sys.path.insert(0, str(RENDER.parent))
    import render_yibin

    sc = bpy.context.scene
    if sc.get('campus') != 'yibin' or sc.get('Yibin look profile') != 'movie':
        raise ValueError('Expected the Yibin movie blend made by tools/build.py')
    r = sc.render
    if not sc.camera or r.frame_map_old != r.frame_map_new:
        raise ValueError('Camera missing or time remapping enabled')
    opts = argparse.Namespace(engine='CYCLES', quality='movie', width=3840,
                              samples=int(samples), metal=bool(int(metal)), denoise=True)
    render_yibin.configure(sc, opts)
    r.fps, r.fps_base = 24, 1.0
    r.use_motion_blur = False
    r.use_border = False
    r.use_file_extension = True
    r.image_settings.file_format = 'JPEG'
    r.image_settings.quality = 97
    shutter = sc.compositing_node_group.nodes['YB · Vector shutter']
    if not r.use_compositing or shutter.mute:
        raise ValueError('The movie compositor must be active')
    for n in map(int, numbers):
        sc.frame_set(n)
        if (shutter.inputs['Shutter'].default_value == 0) != (n % SHOT in (0, 1)):
            raise ValueError(f'Unexpected shutter at frame {n}')
        f = Path(folder) / f'YB-{n:04d}.jpg'
        if f.exists():
            raise FileExistsError(f)
        r.filepath = str(f)
        start = time.monotonic()
        if 'FINISHED' not in bpy.ops.render.render(write_still=True):
            raise RuntimeError(f'Blender cancelled frame {n}')
        print(f'CDTU | {n:04d} {time.monotonic()-start:.2f}s', flush=True)


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def verified(f):
    """Fully decode each JPEG and check its native dimensions."""
    if f.stat().st_size < 1024:
        return False
    with f.open('rb') as src:
        if src.read(2) != b'\xff\xd8':
            return False
        src.seek(-2, 2)
        if src.read() != b'\xff\xd9':
            return False
    dec = subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-xerror',
                          '-err_detect', 'explode', '-threads', '1', '-i', str(f),
                          '-frames:v', '1', '-threads', '1', '-f', 'framecrc', '-'],
                         stdout=subprocess.PIPE)
    return (not dec.returncode and b'#dimensions 0: 3840x2160' in dec.stdout
            and re.search(rb'(?m)^0,', dec.stdout) is not None)


def aside(f):
    moved = f.with_suffix(f.suffix + f'.incomplete-{time.time_ns()}')
    print('Preserving incomplete file', moved, flush=True)
    f.rename(moved)


def groups(args):
    if args.review:
        for shot in args.review:
            first = (shot - 1)*SHOT + 79
            for start in range(first, first + 24, args.chunk):
                yield range(start, min(start + args.chunk, first + 24))
    else:
        for start in range(args.start, args.end + 1, args.chunk):
            yield range(start, min(start + args.chunk, args.end + 1))


def run(args, lock):
    out = args.out
    frames, work = out / 'frames', out / 'pending'
    for directory in (frames, work):
        directory.mkdir(exist_ok=True)
    scene = args.blend.resolve(strict=True)
    info = scene.stat()
    version = subprocess.check_output([args.blender, '--version'], text=True).splitlines()[0]
    conf = dict(scene=scene.name, scene_sha256=sha(scene), blender=version,
                renderer_sha256=sha(RENDER), scheduler_sha256=sha(HERE),
                engine='CYCLES', samples=args.samples, metal=args.metal,
                width=3840, height=2160, fps=24, frames=LENGTH, jpeg_quality=97)
    manifest = out / 'render.json'
    movie = out / 'CDTU-Yibin-4K.mp4'
    if manifest.exists():
        if json.loads(manifest.read_text()) != conf:
            raise ValueError('Different scene or settings. Use a new output directory.')
    else:
        if movie.exists() or any(frames.iterdir()) or any(work.iterdir()):
            raise ValueError('Files without a matching render.json. Choose a fresh directory.')
        tmp = manifest.with_suffix('.tmp')
        tmp.write_text(json.dumps(conf, indent=2) + '\n')
        tmp.replace(manifest)
    if movie.exists():
        meta = subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0',
            '-show_entries', 'stream=width,height,duration,nb_frames,r_frame_rate',
            '-of', 'json', str(movie)])
        stream = json.loads(meta)['streams'][0]
        if (stream['width'], stream['height'], float(stream['duration']),
                int(stream['nb_frames']), stream['r_frame_rate']) != (3840, 2160, 60., LENGTH, '24/1'):
            raise ValueError(f'Invalid existing movie. Inspect before resuming: {movie}')
        print('Already encoded', movie)
        return

    def ready(n):
        dest = frames / f'YB-{n:04d}.jpg'
        for f in (dest, work / dest.name):
            if f.exists():
                if not verified(f):
                    aside(f)
                    continue
                if f != dest:
                    f.rename(dest)
                return True
        return False

    for numbers in groups(args):
        missing = [n for n in numbers if not ready(n)]
        if not missing:
            continue
        if sha(RENDER) != conf['renderer_sha256'] or sha(HERE) != conf['scheduler_sha256']:
            raise RuntimeError('Rendering code changed during the run')
        current = scene.stat()
        if (current.st_size, current.st_mtime_ns) != (info.st_size, info.st_mtime_ns):
            raise RuntimeError('Scene changed during rendering')
        print(f'CDTU | starting {missing[0]}..{missing[-1]} ({len(missing)} frames)', flush=True)
        cmd = [args.blender, '-b', '--factory-startup', str(scene), '-t', str(args.threads),
               '--python-exit-code', '1', '-P', str(HERE), '--', str(work), str(args.samples),
               str(int(args.metal)), *map(str, missing)]
        job = subprocess.run(cmd, pass_fds=(lock.fileno(),))
        failed = [n for n in missing if not ready(n)]
        if job.returncode or failed:
            raise RuntimeError(f'Blender exit {job.returncode}, missing {failed}. Rerun to resume.')
        print(f'CDTU | verified through {numbers[-1]}', flush=True)

    if not args.review and args.start == 1 and args.end == LENGTH and not args.skip_encode:
        partial = movie.with_suffix('.partial.mp4')
        if partial.exists():
            aside(partial)
        subprocess.run([sys.executable, str(HERE.with_name('encode.py')), str(out)],
                       check=True, pass_fds=(lock.fileno(),))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('blend', type=Path)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--blender', default=str(MAC) if MAC.exists() else 'blender')
    parser.add_argument('--samples', type=int, default=16)
    parser.add_argument('--metal', action='store_true')
    parser.add_argument('--chunk', type=int, default=12)
    parser.add_argument('--threads', type=int, default=6)
    parser.add_argument('--start', type=int, default=1)
    parser.add_argument('--end', type=int, default=LENGTH)
    parser.add_argument('--skip-encode', action='store_true')
    parser.add_argument('--review', type=int, choices=range(1, 9), nargs='+',
                        help='Render 24 central frames from each requested shot, in order.')
    args = parser.parse_args()
    if args.review and (args.start != 1 or args.end != LENGTH or len(set(args.review)) != len(args.review)):
        parser.error('Use each shot once and omit --start/--end for --review.')
    if not 1 <= args.start <= args.end <= LENGTH or min(args.chunk, args.samples, args.threads) < 1:
        parser.error('Require 1 <= start <= end <= 1440 and positive chunk, samples and threads.')
    for tool in ('ffmpeg', 'ffprobe', args.blender):
        if not shutil.which(tool):
            parser.error(f'Missing executable {tool}')
    args.out = args.out.resolve()
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / '.render.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        run(args, lock)


if __name__ == '__main__':
    if '--' in sys.argv and 'bpy' in sys.modules:
        worker(*sys.argv[sys.argv.index('--') + 1:])
    else:
        main()
