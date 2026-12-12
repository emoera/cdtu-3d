"""Encode using a local FFmpeg installation. Preserve exact shot timings."""
import json,sys,subprocess
from pathlib import Path
base=Path(sys.argv[1]).resolve()
frames=base/'frames'
pidu=(frames/'PD-0001.jpg').exists()
prefix='PD' if pidu else 'YB'
name='Pidu' if pidu else 'Yibin'
title='郫都' if pidu else '宜宾'
dest=base/f'CDTU-{name}-4K.mp4'
assert all((frames/(prefix+'-%04d.jpg'%i)).is_file() for i in range(1,1441))
temp=base/f'CDTU-{name}-4K.partial.mp4'
subprocess.run(['ffmpeg','-hide_banner','-loglevel','warning','-nostdin','-n',
    '-framerate','24','-start_number','1','-i',str(frames/(prefix+'-%04d.jpg')),'-frames:v','1440',
    '-vf','scale=in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p',
    '-c:v','libx264','-preset','fast','-crf','16','-pix_fmt','yuv420p','-g','48','-an',
    '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-bsf:v','h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0',
    '-movflags','+faststart+write_colr',
    '-metadata',f'title=成都工业学院 · {title}校区 | CDTU {name}',
    '-metadata','comment=3D reconstruction. Map data © OpenStreetMap contributors, ODbL. https://www.openstreetmap.org/copyright'+('' if pidu else ' | Produced using Copernicus WorldDEM-30, DLR and Airbus, provided by the EU and ESA.'),
    str(temp)],check=True)
report=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries',
    'stream=codec_name,width,height,duration,nb_frames,r_frame_rate,pix_fmt','-of','json',str(temp)]))
st=report['streams'][0]
assert (st['width'],st['height'],int(st['nb_frames']),float(st['duration']),st['r_frame_rate'])==(3840,2160,1440,60.0,'24/1'),report
if dest.exists():raise FileExistsError(dest)
temp.rename(dest)
(base/'ffprobe.json').write_text(json.dumps(report,indent=2))
print(report)
