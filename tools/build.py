"""Build, save, inspect and render the shared campus, using Blender's Python API."""
from pathlib import Path
import argparse,json,sys,time,os,math
import bpy
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import campuskit as kit
import botany,props,importlib
t0=time.monotonic()
def report(*msg):print('CDTU | %6.1f'%(time.monotonic()-t0),*msg,flush=True)
pa=argparse.ArgumentParser()
pa.add_argument('--quality',choices=('preview','web','movie','final'),default='final')
pa.add_argument('--out',type=Path)
pa.add_argument('--campus',choices=('yibin','pidu'),default='yibin')
pa.add_argument('--save',action='store_true')
pa.add_argument('--glb',action='store_true')
pa.add_argument('--traffic', choices=('live','original'), default='live',
                help='Use the shared simulation, or reproduce the earlier film and static road props.')
pa.add_argument('--hour',type=float,default=10.1)
pa.add_argument('--render',default='')
pa.add_argument('--width',type=int,default=3840)
pa.add_argument('--samples',type=int,default=12)
pa.add_argument('--engine',choices=('CYCLES','BLENDER_EEVEE_NEXT','BLENDER_EEVEE'),default='CYCLES')
pa.add_argument('--metal',action='store_true')
pa.add_argument('--denoise',action='store_true')
args=pa.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
pidu=args.campus=='pidu'
if pidu:import pidu_botany as botany
code=args.campus.title()
name='郫都' if pidu else '宜宾'
directory=ROOT/'data'/args.campus
camera,facade,site,landmarks,sports=(importlib.import_module(args.campus+'_'+m) for m in ('camera','facades','environment','landmarks','sports'))
lookdev=importlib.import_module('pidu_look' if pidu else 'lookdev')
args.out=(args.out or ROOT/'outputs'/args.campus).resolve();args.out.mkdir(parents=True,exist_ok=True)
web=args.quality=='web';full=args.quality=='final'
lod=2 if web else 0 if full else 1
plan=json.loads((directory/'site.json').read_text())
if pidu:
    import hashlib
    dressing=json.loads((directory/'dressing.json').read_text())
    if dressing['plan_sha256']!=hashlib.sha256((directory/'site.json').read_bytes()).hexdigest():
        raise ValueError('Pidu streets changed. Rebuild with tools/dress_pidu.py')
    plan['props']=dressing['props']
    plan['surfaces'].extend(dressing['extra'])
    plan['markings'].extend(dressing['marks'])
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;sc.name=f'CDTU · {name}校区';sc['campus']=args.campus
sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=1
sc['attribution']='© OpenStreetMap contributors · ODbL 1.0 · https://www.openstreetmap.org/copyright'
sc['dem']='' if pidu else json.loads((ROOT/'data/yibin/survey/dsm.json').read_text())['attribution']
sc['CRS']='+proj=aeqd +lat_0=30.7902409 +lon_0=103.8842376 +ellps=WGS84 +units=m' if pidu else '+proj=aeqd +lat_0=28.8321458 +lon_0=104.6910081 +ellps=WGS84 +units=m'
sc['site']=f'成都工业学院{name}校区 · 公开资料复建。高度及遮挡面为推定。详见 data/{args.campus}/inventory.csv'
def collection(name,parent=None):
    c=bpy.data.collections.new(name);(parent or sc.collection).children.link(c);return c
cols=[collection(c) for c in ('01 · 地形 水岸 广场','02 · 图书馆 校门 纪念园' if pidu else '02 · 图书馆 校门 校徽','03 · 教学 实验 活动','04 · 食堂 宿舍 公寓','05 · 运动场馆','06 · 行道树 林木','07 · 花境 草木','08 · 车辆 非机动车','09 · 路灯 公告 休憩','10 · 城市背景' if pidu else '10 · 校外林地')]
kit.base_palette()
if not pidu:
    import yibin_life,yibin_outskirts
    yibin_outskirts.prepare(plan)
    sc['cover']='Derived from ESA WorldCover 2021 v200 © ESA WorldCover project / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium. https://doi.org/10.5281/zenodo.7254221 CC BY 4.0.'
    yibin_life.build(plan,cols[8],lod)
    import yibin_north_terrace,yibin_lake_walk
    yibin_north_terrace.build(plan,cols[0],lod)
    yibin_lake_walk.build(plan,cols[0],lod)
    import yibin_zhonghong_plaza
    yibin_zhonghong_plaza.prepare(plan)
site.surfaces(plan,cols[0],lod)
if not pidu:
    yibin_zhonghong_plaza.build(plan,cols[0],lod)
if pidu:
    site.city(plan,cols[9],lod)
    site.axis(plan,cols[1],lod)
else:
    yibin_north_terrace.clear_approach(plan)
    if args.quality in ('movie','final'):
        import yibin_gate_planting
        report('校门灌木避让铺装',yibin_gate_planting.seat(plan))
    site.axis(plan,cols[0],lod)
    yibin_outskirts.build(plan,cols[9],lod)
    import yibin_roadside
    yibin_roadside.build(plan,cols[9],lod)
    import yibin_street_fixtures
    report('室外消火栓',yibin_street_fixtures.place(plan))
    report('减速带模块',yibin_street_fixtures.bumps(plan,cols[9],lod))
    if not web:
        import yibin_weather_light as cloud_light
        cloud_light.rootbeds(plan,cols[6],lod)
report('Terrain and material coordinates')
for j,part in enumerate(plan['buildings']):
    label=part['name'];what=part['kind'];x,y,a=part['pose'];w,d,h=part['size'];n=part['floors']
    idx=1 if what in ('library','gate','emblem','memorial') else 3 if what.startswith('dorm') or what in ('apartment','canteen') else 2
    col=cols[idx]
    root=bpy.data.objects.new(part['id']+' · '+label,None)
    col.objects.link(root);root.empty_display_size=.65
    root.location=(x,y,.074 if pidu and what=='gate' else .193 if what=='emblem' else .134)
    root.rotation_euler.z=math.radians(a)
    root['source_id']=part['id'];root['height_estimate_m']=h;root['storeys_estimate']=n
    b=kit.Kit(label,col,lod,root,uv=not web)
    if what=='training' and not pidu:
        # The workshop and teaching wings share textured plaster with the interiors.
        b.uv = True
        import yibin_training, yibin_training_hall, yibin_training_fitout
        if part['id']=='S08':
            yibin_training_hall.build(b)
        else:
            yibin_training.build(b,part['id'])
            yibin_training_fitout.build(b,part['id'])
    elif what=='library':landmarks.library(b,w,d,h,n)
    elif what=='gate':landmarks.gate(b,w,d,h)
    elif what=='memorial':landmarks.memorial(b,w,d,h,n)
    elif what=='emblem':landmarks.emblem(b,w)
    else:facade.build(b,what,w,d,h,n,seed=100+j,entrance=part['entry'],courtyard=part['court'])
    if what=='waterside':
        import yibin_zhonghong
        yibin_zhonghong.build(b,what,w,d,h,n)
    b.flush()
    if not pidu and what=='activity':
        import yibin_theatre
        yibin_theatre.build(root,col,lod)
    # Provide a low footing to keep foundations continuous across the pavement edge.
    if what not in ('training','bridge','gate','emblem','rotunda','memorial','curved_teaching'):
        b.name=label+' · 勒脚'
        b.box((0,0,-.105),(w-.6,d-.6,.204),'concrete')
        b.flush()
    if j%10==0:report(j+1,label)
if not pidu:
    import yibin_roofs
    yibin_roofs.build(plan,cols[2],lod)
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
cycle_seeds={}
if not pidu and not web:
    import yibin_cycles
    cycle_seeds=yibin_cycles.fleet(plan['props'])
def asset(kind,level,seed):
    key=(kind,level,seed)
    if key not in cache:
        b=kit.Kit(kind+'.L'+str(level)+'.'+str(seed),storage,level,uv=not web)
        if not pidu and not web and kind in yibin_cycles.PAINT:
            yibin_cycles.prototype(b,kind,seed)
        else:
            (botany if kind in botany.KINDS else props).build(b,kind,seed)
            b.flush()
        cache[key]=b.objects
    return cache[key]
planting_gaps = plan.get('planting_gaps', {})
skipped = 0
original_props = len(plan['props'])
if not pidu:
    # Zhonghong plaza beds go last, so every earlier row keeps its seed.
    import yibin_zhonghong
    plan['props'] += yibin_zhonghong.props(plan)
for row,(kind,x,y,z,a,s,level,seed) in enumerate(plan['props']):
    if row in cycle_seeds:seed=cycle_seeds[row]
    skipped += planting_gaps.get(row, 0)
    i = row + skipped
    if not pidu and row<original_props and yibin_zhonghong.clears(plan,x,y):continue
    if not pidu and kind in botany.KINDS:
        if z>4 and kind in botany.TREES:continue
        # Filter after enumeration, preserving every other plant's seed.
        if yibin_north_terrace.contains(x,y,.88):continue
        if yibin_lake_walk.contains(x,y,1.10*s):continue
        if not web:seed=(i*5+seed)%7
    if web and abs(z)>6 and i%3:continue
    if kind in botany.TREES:cc=9 if z>5 else 5
    elif kind in botany.KINDS:cc=6
    elif kind in ('car','bike','scooter','rack','shelter'):cc=7
    else:cc=8
    if pidu and i<dressing['city_count']:
        cc=9
    if full and not pidu and math.hypot(x-111,y-1.7)<220 and z<4 and kind in botany.TREES:level=0
    level=max(level,lod)
    for template in asset(kind,level,seed):
        obj=bpy.data.objects.new(kind+' · %04d'%i,template.data)
        if template.type=='MESH':
            obj.location=(x,y,z);obj.rotation_euler.z=math.radians(a);obj.scale=(s,)*3
            if not pidu and kind in botany.TREES and not web:
                # Same ground positions, individual growth and branch spread.
                obj.scale=(s*(1+.169*math.sin(i*8.613)),s*(1+.176*math.sin(i*.363)),s*(1+.104*math.cos(i*7.115)))
        else:
            obj.matrix_world=Matrix.Translation((x,y,z))@Matrix.Rotation(math.radians(a),4,'Z')@Matrix.Scale(s,4)@Matrix.LocRotScale(template.location,template.rotation_euler,template.scale)
        cols[cc].objects.link(obj)
for o in list(storage.objects):bpy.data.objects.remove(o,do_unlink=True)
bpy.data.collections.remove(storage)
bpy.context.view_layer.update()
if pidu:
    import pidu_ground_detail
    report('校内路缘地被',pidu_ground_detail.build(sc,plan,cols[6],lod))
    import pidu_canopy
    report('郫都乔木',pidu_canopy.build(sc,plan,cols[5],lod))
else:
    import town_streets
    report('大学城路缘和路灯',town_streets.build(sc,plan,cols[9],lod))
report('Prototypes',len(cache),'objects',len(sc.objects))
# Preserve all parked vehicles. Only the 62 low road stand-ins in the previous
# Yibin layout are replaced, after stable IDs have been assigned to the props.
def install_traffic():
    if args.traffic != 'live':
        return None
    if not pidu:
        for ob in list(sc.objects):
            if (ob.name.startswith('car · ') and ob.location.z < .13) or ob.name == '校外公路 · 静帧车流':
                bpy.data.objects.remove(ob, do_unlink=True)
    import mobility_blender
    return mobility_blender.install(sc, args.campus, web)

if args.glb and web:
    import web_export
    web_export.export(str(args.out/f'CDTU-{code}.glb'), traffic=install_traffic())
    report('GLB saved')
if not web:
    camera.install(sc)
    import render_yibin
    render_yibin.configure(sc,args)
    lookdev.apply(sc,quality=args.quality,hour=args.hour)
    if not pidu:
        import yibin_emergents
        report("湖岸水草避让",yibin_emergents.seat(sc))
        import yibin_foliage
        report("叶片",yibin_foliage.apply(sc))
        import photography
        photography.apply(sc,quality=args.quality,hour=args.hour)
        cloud_light.install(sc)
        import yibin_soils
        yibin_soils.install(plan)
        yibin_soils.sport_finishes()
        import yibin_parked
        yibin_parked.install(sc,plan)
        import yibin_wind
        report('风动',yibin_wind.install(sc))
        if args.quality=='movie':
            if args.traffic == 'original':
                import yibin_traffic
                yibin_traffic.animate(sc,plan)
            import yibin_shutter
            yibin_shutter.install(sc)
    traffic = install_traffic()
    if args.glb:
        import web_export
        sc.frame_set(sc.frame_start)
        web_export.export(str(args.out/f'CDTU-{code}.glb'), traffic=traffic)
    sc.frame_set(271)
    for area in (bpy.context.screen.areas if bpy.context.screen else ()):
        if area.type=='VIEW_3D':
            space=area.spaces.active;space.clip_end=7000;space.clip_start=.05
            space.region_3d.view_perspective='CAMERA';space.overlay.show_overlays=False
            space.shading.color_type='MATERIAL'
    txt=bpy.data.texts.new('读我 · README')
    txt.write(f'成都工业学院{name}校区 | CDTU {code}\nBlender · 米制 · +X 东 +Y 北 +Z 高\nNumpad 0 切换电影相机，Shift + 反引号进入漫游。按时间线标记选镜头。\n工程含公开数据与推定，不能用于测绘。建筑层数为估计。\nhttps://github.com/emoera/cdtu-3d\n'+sc['attribution']+'\n'+sc['dem'])
    if 'cover' in sc:
        txt.write('\n'+sc['cover']+'\n光照与实拍扫描材质来自 Poly Haven，按 CC0 发布。')
        bpy.data.texts.new('材质 · Poly Haven.json').write((ROOT/'assets/realism/sources.json').read_text())
    if pidu:
        bpy.data.texts.new('郫都 · 城区图层与依据.md').write((ROOT/'docs/pidu/urban-context.md').read_text())
        txt.write('\n院落、展厅与主轴广场的未核准雕塑区有意留空。教室、车间、宿舍布置为示意。')
    bpy.data.texts.new('分翼资料 · Inventory.csv').write((directory/'inventory.csv').read_text())
    bpy.data.texts.new('许可 · Noto OFL 1.1').write((ROOT/'assets/fonts/OFL.txt').read_text())
    if traffic:
        txt.write('\n车辆沿现有路面按模拟时刻表行驶。动画为可编辑的位移、转向和车轮旋转关键帧。')
    if args.save:
        bpy.ops.file.pack_all()
        for f in bpy.data.fonts:
            if f.packed_file:
                f.filepath='//assets/fonts/'+Path(f.filepath).name
        for image in bpy.data.images:
            if image.packed_file:
                asset_name=Path(image.filepath_raw).name or image.name
                asset_folder=next((d for d in ('realism','stationery','botany')
                                   if (ROOT/'assets'/d/asset_name).is_file()),'generated')
                image.filepath_raw=f'//assets/{asset_folder}/{asset_name}'
                for item in image.packed_files:
                    item.filepath=image.filepath_raw
        for screen in bpy.data.screens:
            for area in screen.areas:
                for sp in area.spaces:
                    if sp.type=='FILE_BROWSER' and sp.params:
                        sp.params.directory=b'//'
        # Deliver the project with full output settings, even after a test pass.
        sc.render.resolution_x,sc.render.resolution_y=3840,2160
        sc.render.filepath=f'//frames/{code}-'
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(args.out/(f'CDTU-{code}'+('' if full else '-'+args.quality)+'.blend')),compress=True)
        report('Saved blend')
    sc.render.resolution_x,sc.render.resolution_y=args.width,round(args.width*9/16)
    render_yibin.render(sc,args)
report('Done')
