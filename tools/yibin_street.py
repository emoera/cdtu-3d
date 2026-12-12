"""Alternate lenses for inspecting the built exterior by daylight. Blender 5.2."""
import argparse
from pathlib import Path
import sys
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import lookdev, render_yibin

# Camera, optical axis target, lens (mm), focus (m), f-number, CST decimal hours.
VIEWS={
    '01-bike':((297.7,-138.4,1.24),(293.4,-134.6,1.09),38,5.6,3.2,8.9),
    '02-news':((301.5,-128,1.54),(297.7,-123.9,1.42),43,5.6,4.0,9.7),
    '03-dorm':((113,207,2.3),(145,222,7.2),29,36,6.3,8.45),
    '04-dining':((269,141.5,1.82),(244,160,6),27,28,4.5,8.2),
    '05-teaching':((314,-79,2.1),(248,-119,9.3),36,54,7.1,8.75),
    '06-shore':((-148,4.3,1.72),(-171,19.5,1.6),30,16,5.6,8.4),
    '07-stadium':((-155,228,2.25),(-131,320,5.6),27,52,6.3,17.3),
    '08-hall':((-171,191,7),(-237,139,8),30,64,6.3,8.4),
    '09-court':((318,127,1.7),(281,162,4),28,27,5.6,9),
    '10-road':((304,-92,2.0),(214,-62,4.6),42,72,6.3,17.8),
    '11-lab':((-258,-229,9),(-328,-180,8),29,57,6.3,8.4),
    '12-lake':((15,102,1.66),(-44,20,6.2),42,80,6.3,17.65),
}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--metal',action='store_true')
    p.add_argument('--width',type=int,default=3840)
    p.add_argument('--samples',type=int,default=24)
    p.add_argument('--views',default=','.join(VIEWS))
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.out=args.out.resolve()
    args.out.mkdir(parents=True,exist_ok=True)
    args.denoise=True
    args.engine='CYCLES'
    args.quality='final'
    sc=bpy.context.scene
    assert '宜宾' in sc.name
    render_yibin.configure(sc,args)
    cam=sc.camera
    cam.animation_data_clear()
    cam.data.animation_data_clear()
    cam.data.sensor_width=36
    cam.data.dof.use_dof=True
    cam.data.dof.aperture_blades=9
    for name in args.views.split(','):
        eye,aim,lens,dist,aperture,hour=VIEWS[name]
        cam.location=Vector(eye)
        cam.rotation_euler=(Vector(aim)-cam.location).to_track_quat('-Z','Y').to_euler()
        cam.data.lens=lens
        cam.data.dof.focus_distance=dist
        cam.data.dof.aperture_fstop=aperture
        lookdev._daylight(sc,hour,'final')
        sc.render.filepath=str(args.out/('Yibin-'+name+'.png'))
        bpy.ops.render.render(write_still=True)

if __name__=='__main__':main()
