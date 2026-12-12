"""Build, save, inspect and render the shared campus, using Blender's Python API."""
from pathlib import Path
import argparse,json,sys,time,os,math
import bpy
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import campuskit as kit
import yibin_camera as camera
import yibin_facades as facade
import yibin_environment as site
import yibin_landmarks as landmarks
import yibin_sports as sports
import botany,props,lookdev
t0=time.monotonic()
def report(*msg):print('CDTU | %6.1f'%(time.monotonic()-t0),*msg,flush=True)
pa=argparse.ArgumentParser()
pa.add_argument('--quality',choices=('preview','web','movie','final'),default='final')
pa.add_argument('--out',type=Path,default=ROOT/'outputs'/'yibin')
pa.add_argument('--save',action='store_true')
pa.add_argument('--glb',action='store_true')
pa.add_argument('--hour',type=float,default=10.1)
pa.add_argument('--render',default='')
pa.add_argument('--width',type=int,default=3840)
pa.add_argument('--samples',type=int,default=12)
pa.add_argument('--engine',choices=('CYCLES','BLENDER_EEVEE_NEXT','BLENDER_EEVEE'),default='CYCLES')
pa.add_argument('--metal',action='store_true')
pa.add_argument('--denoise',action='store_true')
args=pa.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
args.out=args.out.resolve();args.out.mkdir(parents=True,exist_ok=True)
web=args.quality=='web';full=args.quality=='final'
lod=2 if web else 0 if full else 1
plan=json.loads((ROOT/'data/yibin/site.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;sc.name='CDTU · 宜宾校区'
sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=1
sc['attribution']='© OpenStreetMap contributors · ODbL 1.0 · https://www.openstreetmap.org/copyright'
sc['dem']=json.loads((ROOT/'data/yibin/survey/dsm.json').read_text())['attribution']
sc['CRS']='+proj=aeqd +lat_0=28.8321458 +lon_0=104.6910081 +ellps=WGS84 +units=m'
sc['site']='成都工业学院宜宾校区 · 公开资料复建；高度及遮挡面为推定。详见 data/yibin/inventory.csv'
def collection(name,parent=None):
    c=bpy.data.collections.new(name);(parent or sc.collection).children.link(c);return c
cols=[collection(c) for c in ('01 · 地形 水岸 广场','02 · 图书馆 校门 校徽','03 · 教学 实验 活动','04 · 食堂 宿舍 公寓','05 · 运动场馆','06 · 行道树 林木','07 · 花境 草木','08 · 车辆 非机动车','09 · 路灯 公告 休憩','10 · 校外林地')]
kit.base_palette()
site.surfaces(plan,cols[0],lod)
site.axis(plan,cols[0],lod)
report('Terrain and material coordinates')
for j,part in enumerate(plan['buildings']):
    label=part['name'];what=part['kind'];x,y,a=part['pose'];w,d,h=part['size'];n=part['floors']
    idx=1 if what in ('library','gate','emblem') else 3 if what in ('dorm','apartment','canteen') else 2
    col=cols[idx]
    root=bpy.data.objects.new(part['id']+' · '+label,None)
    col.objects.link(root);root.empty_display_size=.65
    root.location=(x,y,.193 if what=='emblem' else .134)
    root.rotation_euler.z=math.radians(a)
    root['source_id']=part['id'];root['height_estimate_m']=h;root['storeys_estimate']=n
    b=kit.Kit(label,col,lod,root,uv=not web)
    if what=='library':landmarks.library(b,w,d,h,n)
    elif what=='gate':landmarks.gate(b,w,d,h)
    elif what=='emblem':landmarks.emblem(b,w)
    else:facade.build(b,what,w,d,h,n,seed=100+j,entrance=part['entry'],courtyard=part['court'])
    b.flush()
    # Provide a low footing to keep foundations continuous across the pavement edge.
    if what not in ('bridge','gate','emblem','rotunda'):
        b.name=label+' · 勒脚'
        b.box((0,0,-.105),(w-.6,d-.6,.204),'concrete')
        b.flush()
    if j%10==0:report(j+1,label)
for i,x,y in plan['sports']:
    name='体育设施 '+str(i)
    root=bpy.data.objects.new(name,None);cols[4].objects.link(root)
    root.location=(x,y,.012)
    b=kit.Kit(name,cols[4],lod,root,uv=not web)
    sports.build(b,i);b.flush()
report('Wings and sports',len(plan['buildings']),len(plan['sports']))
# Off-scene linked prototype meshes. A copy of object data is never made per tree.
storage=bpy.data.collections.new('_prototype_cache')
cache={}
def asset(kind,level,seed):
    key=(kind,level,seed)
    if key not in cache:
        b=kit.Kit(kind+'.L'+str(level)+'.'+str(seed),storage,level,uv=not web)
        (botany if kind in botany.KINDS else props).build(b,kind,seed)
        b.flush()
        cache[key]=b.objects
    return cache[key]
for i,(kind,x,y,z,a,s,level,seed) in enumerate(plan['props']):
    if web and abs(z)>6 and i%3:continue
    if kind in botany.TREES:cc=9 if z>5 else 5
    elif kind in botany.KINDS:cc=6
    elif kind in ('car','bike','scooter','rack','shelter'):cc=7
    else:cc=8
    if full and math.hypot(x-111,y-1.7)<220 and z<4 and kind in botany.TREES:level=0
    level=max(level,lod)
    for template in asset(kind,level,seed):
        obj=bpy.data.objects.new(kind+' · %04d'%i,template.data)
        if template.type=='MESH':
            obj.location=(x,y,z);obj.rotation_euler.z=math.radians(a);obj.scale=(s,)*3
        else:
            obj.matrix_world=Matrix.Translation((x,y,z))@Matrix.Rotation(math.radians(a),4,'Z')@Matrix.Scale(s,4)@Matrix.LocRotScale(template.location,template.rotation_euler,template.scale)
        cols[cc].objects.link(obj)
for o in list(storage.objects):bpy.data.objects.remove(o,do_unlink=True)
bpy.data.collections.remove(storage)
bpy.context.view_layer.update()
report('Prototypes',len(cache),'objects',len(sc.objects))
if args.glb:
    import web_export
    web_export.export(str(args.out/'CDTU-Yibin.glb'))
    report('GLB saved')
if not web:
    camera.install(sc)
    import render_yibin
    render_yibin.configure(sc,args)
    lookdev.apply(sc,quality=args.quality,hour=args.hour)
    sc.frame_set(271)
    for area in (bpy.context.screen.areas if bpy.context.screen else ()):
        if area.type=='VIEW_3D':
            space=area.spaces.active;space.clip_end=7000;space.clip_start=.05
            space.region_3d.view_perspective='CAMERA';space.overlay.show_overlays=False
            space.shading.color_type='MATERIAL'
    txt=bpy.data.texts.new('读我 · README')
    txt.write('成都工业学院宜宾校区 | CDTU Yibin\nBlender · 米制 · +X 东 +Y 北 +Z 高\nNumpad 0 切换电影相机，Shift + 反引号进入漫游。按时间线标记选镜头。\n工程含公开数据与推定，不能用于测绘。建筑层数为估计。\nhttps://github.com/emoera/cdtu-3d\n'+sc['attribution']+'\n'+sc['dem'])
    bpy.data.texts.new('分翼资料 · Inventory.csv').write((ROOT/'data/yibin/inventory.csv').read_text())
    bpy.data.texts.new('许可 · Noto OFL 1.1').write((ROOT/'assets/fonts/OFL.txt').read_text())
    if args.save:
        bpy.ops.file.pack_all()
        for f in bpy.data.fonts:
            if f.packed_file:
                f.filepath='//assets/fonts/'+Path(f.filepath).name
        for image in bpy.data.images:
            if image.packed_file:
                image.filepath_raw='//assets/botany/'+Path(image.filepath_raw).name
                for item in image.packed_files:
                    item.filepath=image.filepath_raw
        for screen in bpy.data.screens:
            for area in screen.areas:
                for sp in area.spaces:
                    if sp.type=='FILE_BROWSER' and sp.params:
                        sp.params.directory=b'//'
        # Deliver the project with full output settings, even after a test pass.
        sc.render.resolution_x,sc.render.resolution_y=3840,2160
        sc.render.filepath='//frames/Yibin-'
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(args.out/('CDTU-Yibin'+('' if full else '-'+args.quality)+'.blend')),compress=True)
        report('Saved blend')
    sc.render.resolution_x,sc.render.resolution_y=args.width,round(args.width*9/16)
    render_yibin.render(sc,args)
report('Done')
