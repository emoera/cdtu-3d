"""Produce an H.264 Web viewing copy without touching the UHD master."""
from pathlib import Path
import argparse,json,subprocess

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('master',type=Path)
    p.add_argument('out',type=Path)
    args=p.parse_args()
    if args.out.exists():p.error('Choose a new output path.')
    info=['ffprobe','-v','error','-select_streams','v:0','-show_entries',
          'stream=width,height,nb_frames,r_frame_rate,duration,codec_name','-of','json']
    def check(movie,w,h):
        meta=json.loads(subprocess.check_output(info+[str(movie)]))['streams'][0]
        if (meta['width'],meta['height'],meta['r_frame_rate'],float(meta['duration']),int(meta['nb_frames']),meta['codec_name'])!=(w,h,'24/1',60.,1440,'h264'):
            raise ValueError(meta)
    check(args.master,3840,2160)
    tmp=args.out.with_suffix('.preview.partial.mp4')
    subprocess.run(['ffmpeg','-nostdin','-loglevel','error','-n','-i',str(args.master),
                    '-an','-vf','scale=1920:1080:flags=lanczos','-c:v','libx264','-preset','fast',
                    '-crf','19','-maxrate','8M','-bufsize','16M','-g','48','-pix_fmt','yuv420p',
                    '-bsf:v','h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0',
                    '-movflags','+faststart+write_colr','-color_trc','bt709','-colorspace','bt709',
                    '-color_primaries','bt709',str(tmp)],check=True)
    check(tmp,1920,1080)
    if tmp.stat().st_size>=90_000_000:raise ValueError('Preview too large for the site')
    tmp.rename(args.out)
    print(args.out.name,args.out.stat().st_size,'bytes',flush=True)

if __name__=='__main__':main()
