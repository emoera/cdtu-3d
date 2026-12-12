"""Extract eight 24-frame excerpts for independent review without source labels.

Use either a completed MP4 or the directory of native 24 fps render samples.
All checks use decoded frames. The frame numbers in a PNG source are 1-based.
"""
import argparse
import hashlib
import json
from pathlib import Path
import secrets
import shutil
import string
import subprocess


def run(args):
    return subprocess.run(args, capture_output=True, check=True, text=True).stdout


def probe(path):
    result = run(['ffprobe', '-v', 'error', '-select_streams', 'v:0',
                  '-show_entries', 'stream=width,height,r_frame_rate,nb_frames',
                  '-of', 'json', str(path)])
    return json.loads(result)['streams'][0]


def tests(source, out, offset=79, prefix='Yibin'):
    if not 1 <= offset <= 157:
        raise ValueError('Each 24-frame excerpt must stay inside one shot')
    if not source.is_dir():
        info = probe(source)
        if info['r_frame_rate'] != '24/1' or int(info['nb_frames']) != 1440:
            raise ValueError('Expected 60 seconds at 24 fps')
    target = out / 'review'
    target.mkdir(exist_ok=False, parents=True)
    records = {}
    folders = list(string.ascii_uppercase[:8])
    secrets.SystemRandom().shuffle(folders)
    for index, folder in enumerate(folders):
        first = index * 180 + offset
        dest = target / folder
        dest.mkdir()
        clip = dest / 'A.mp4'
        sequence = prefix+'-%04d.png'
        if source.is_dir() and not (source/(sequence % first)).is_file():
            if (source/('YB-%04d.jpg' % first)).is_file():
                sequence='YB-%04d.jpg'
            else:
                raise FileNotFoundError(f'No frame for {first} in {source}')
        inputs = (['-framerate', '24', '-start_number', str(first),
                   '-i', str(source / sequence)] if source.is_dir()
                  else ['-ss', str((first-1)/24), '-i', str(source)])
        run(['ffmpeg','-nostdin','-v','error',*inputs, '-map_metadata','-1',
             '-frames:v','24','-an','-pix_fmt','yuv420p','-colorspace','bt709',
             '-vf','scale=out_color_matrix=bt709:out_range=tv',
             '-c:v','libx264','-preset','medium','-crf','19','-movflags','+faststart',str(clip)])
        info = probe(clip)
        if int(info['nb_frames']) != 24 or info['r_frame_rate'] != '24/1':
            raise ValueError(f'Incomplete selection at frame {first}')
        # Decode the same bitstream a reviewer sees. Do not skip frames near cuts.
        pattern = '+'.join(f'eq(n\\,{i})' for i in (0,6,12,18,23))
        run(['ffmpeg','-nostdin','-v','error','-i',str(clip),'-vf','select='+pattern,
             '-fps_mode','passthrough','-start_number','0','-frame_pts','1',str(dest/'A-%02d.png')])
        if len(list(dest.glob('A-*.png'))) != 5:
            raise ValueError('Expected five PNGs')
        records[folder] = dict(info, shot=index+1, start=first, end=first+23,
                               sha256=hashlib.sha256(clip.read_bytes()).hexdigest())
    (out/'key.json').write_text(json.dumps(records,indent=2,sort_keys=True)+'\n')
    return records


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('--offset',type=int,default=79)
    parser.add_argument('--prefix',default='Yibin')
    args=parser.parse_args()
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'):
        parser.error('Install ffmpeg and ffprobe')
    data=tests(**vars(args))
    print(len(data),'verified one-second clips')
