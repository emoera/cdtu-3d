"""Decode and audit one of the eight-shot, 24p CDTU films with FFmpeg 6+."""
import argparse, hashlib, json, statistics, subprocess
from pathlib import Path

def audit(path):
    stream = json.loads(subprocess.check_output([
        'ffprobe','-v','error','-select_streams','v','-show_entries',
        'stream=codec_name,width,height,duration,nb_frames,r_frame_rate,avg_frame_rate,pix_fmt,color_space,color_primaries,color_transfer',
        '-of','json',str(path)]))['streams']
    if len(stream)!=1:
        raise ValueError('Expected one video stream')
    s=stream[0]
    if not (s['width']==3840 and s['height']==2160 and s['nb_frames']=='1440'
            and s['avg_frame_rate']==s['r_frame_rate']=='24/1' and float(s['duration'])==60.
            and all(s.get(k)=='bt709' for k in ('color_space','color_primaries','color_transfer'))):
        raise ValueError(s)
    # Passthrough is important. A CFR conversion could mask missing frames.
    raw=subprocess.check_output(['ffmpeg','-nostdin','-loglevel','error','-xerror',
        '-i',str(path),'-map','0:v:0','-an','-vf','scale=128:72:flags=area,format=gray',
        '-fps_mode','passthrough','-f','rawvideo','-'])
    n=128*72
    if len(raw)!=n*1440:
        raise ValueError('Incomplete sequence after decoding')
    frames=[raw[i:i+n] for i in range(0,len(raw),n)]
    errors=[]
    for i,frame in enumerate(frames):
        if max(frame)-min(frame)<10:
            errors.append(['flat',i+1])
        if i and frame==frames[i-1]:
            errors.append(['repeat',i+1])
    diffs=[0.]+[round(sum(abs(a-b) for a,b in zip(frames[i-1],frames[i]))/n,4) for i in range(1,1440)]
    chapters=[]
    for k in range(0,1440,180):
        segment=diffs[k+1:k+180]
        peak=max(segment)
        med=statistics.median(segment)
        if k and diffs[k]<med*2:
            errors.append(['unexpectedly weak cut',k+1])
        if peak>max(7.*med,9):
            errors.append(['check motion',k+segment.index(peak)+2])
        chapters.append(dict(start=k+1,last=k+180,cut_delta=diffs[k],
                       median_delta=med,peak_delta=peak,peak_frame=k+segment.index(peak)+2,
                       first_mean=round(sum(frames[k])/n,2),last_mean=round(sum(frames[k+179])/n,2)))
    with path.open('rb') as f:
        h=hashlib.sha256()
        for chunk in iter(lambda:f.read(1024**2),b''):
            h.update(chunk)
    return dict(file=path.name,sha256=h.hexdigest(),bytes=path.stat().st_size,stream=s,
                decoded_frames=len(frames),motion_metric='128x72 mean absolute luma difference 0–255',
                shots=chapters,review=errors)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('movie',type=Path)
    p.add_argument('--report',type=Path)
    args=p.parse_args()
    result=audit(args.movie)
    data=json.dumps(result,indent=2,ensure_ascii=False)
    if args.report:
        args.report.write_text(data+'\n',encoding='utf-8')
    print(data)
    if result['review']:
        raise SystemExit(1)
