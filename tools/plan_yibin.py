"""Compile the evidence and the architectural estimates in a metre-based site plan.
Run outside Blender. See docs/yibin/ for the distinction between surveyed and inferred data.
"""
from pathlib import Path
from math import sin,cos,radians,degrees,atan2,hypot,tau
import shapely as sh
from shapely.geometry import Polygon as Poly, LineString as Line, Point, box, shape
from shapely.affinity import translate,rotate,scale
from shapely.ops import unary_union as union, nearest_points
import csv, json, random, sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import yibin_planting_mask  # noqa: E402
import yibin_training_site as training  # noqa: E402
import yibin_court  # noqa: E402
DATA=ROOT/'data/yibin'
SRC=DATA/'survey'
rng=random.Random(1913)
O=(111.,1.7)
A=69.4
def loc(g):return rotate(translate(g,-O[0],-O[1]),-A,(0,0))
def geo(g):return translate(rotate(g,A,(0,0)),*O)
def center(g):return list(g.centroid.coords[0])
def obj(x,y,a=0):
    p=geo(Point(x,y))
    return [round(p.x,3),round(p.y,3),round(A+a,3)]
def rect(x,y,w,d,a=0):return rotate(box(x-w/2,y-d/2,x+w/2,y+d/2),a)
def egg(x,y,rx,ry=None):return scale(Point(x,y).buffer(1,quad_segs=18),rx,ry or rx)
def line(a,width):return Line(a).buffer(width/2,quad_segs=5)
def clean(g):return sh.set_precision(sh.make_valid(g),.002)
def polys(g):
    if g.geom_type=='Polygon':
        if g.area>.003:yield g
    elif hasattr(g,'geoms'):
        for t in g.geoms:yield from polys(t)
def xyseq(coords):return [[round(x,3),round(y,3)] for x,y in coords]
def oriented(g):
    c=list(g.minimum_rotated_rectangle.exterior.coords)
    p,q,r=c[0:3]
    w,d=Point(p).distance(Point(q)),Point(q).distance(Point(r))
    a=degrees(atan2(q[1]-p[1],q[0]-p[0]))
    if w<d:w,d=d,w;a+=90
    return (*center(g.minimum_rotated_rectangle),w,d,(a+90)%180-90)
_sampling_only=globals().get('_sampling_only',False)
geojs=[]
for name in ('campus_m','supplement_m'):
    file=SRC/(name+'.geojson')
    if file.exists():geojs.extend(json.loads(file.read_text())['features'])
fs={};meta={}
for f in geojs:
    p=f['properties']; k=p.get('survey_id') or p['osm_id']
    if _sampling_only and k=='S07C':continue
    if not _sampling_only and k==1240078039:
        f['geometry']['coordinates']=training.road(f['geometry']['coordinates'])
    fs[k]=loc(shape(f['geometry']))
    meta[k]=p
if _sampling_only:
    for k,g in yibin_planting_mask.proxies():fs[k]=loc(g)
site=fs[849081801]
def geom(kind):return {i:g for i,g in fs.items() if meta[i]['kind']==kind}
def exact(g):return xyseq(geo(g).coords)
plan={'origin':O,'yaw':A,'outline':exact(site.exterior),'buildings':[],'surfaces':[],'props':[],'sports':[], 'bridges':[], 'markings':[]}
B=plan['buildings']
built=[];nonplant=[];doors=[];rows=[]
def arch(i,title,kind,x,y,w,d,h,n,a=0,court=False,entry=True,source='实景估测',note=''):
    yaw=obj(x,y,a)
    if isinstance(court,tuple):court=list(court)
    B.append(dict(id=str(i),name=title,kind=kind,pose=yaw,size=[round(t,3) for t in (w,d,h)],floors=n,court=court,entry=entry))
    rows.append([str(i),title,kind,*yaw,*[round(t,2) for t in (w,d,h)],n,'OSM + 影像分翼' if isinstance(i,int) else '据实景相对位置推定',source,note])
    built.append(rect(x,y,w,d,a))
    if entry and kind not in ('library','gate','emblem','bridge','rotunda'):
        doors.append((x+sin(radians(a))*d/2,y-cos(radians(a))*d/2,a))
# Local x is camera right at the gate. Retain the architecture's orthogonal wings,
# separating bridges from occupied volumes. Heights are estimates to the parapet.
arch(1280204336,'图书馆','library',0,0,54,58,40.2,7,source='按 Y30 导视建 1–7F，Y23 记地上 8 层',note='Y23 报道总高 42 m，建模檐高为估计。另有 −1F 书库，未建地下。含 1280204339 裙房，塔楼对齐校门轴。')
built.append(fs[1280204339])
arch('G','大学路校门','gate',2,-270,62,10,6,1)
arch('E','校徽','emblem',1.8,-221,8,8,2.65,0)
i=1280204338
arch(i,'藻青楼 A','tongbo',-56.5,-184.5,47,64,21.1,5,court=(20,29))
arch(i,'藻青楼 B','teaching',-132,-175.8,41.5,46.5,20.8,5,court=(16,18))
arch(i,'藻青楼 C','lab',-93,-96.5,51.5,46.8,21,5,180,(22,19))
arch(i,'藻青楼 AB 连廊','bridge',-95.8,-192,32,13.7,20.7,5,entry=False)
arch(i,'藻青楼 AC 连廊','bridge',-74,-136,32.5,13.6,20.9,5,90,entry=False)
i=1280204337
arch(i,'彭炳楼 A','pengbo',63.6,-184.5,49.5,72,18.4,4,court=(22,31),source='导视 1–4F + 实景估高')
arch(i,'彭炳楼 B','teaching',98,-96.5,50,52,18.4,4,180,(20,24))
arch(i,'彭炳楼 AB 连廊','bridge',81,-135.5,26.6,14.2,18.2,4,90,entry=False)
arch(1280199186,'翠竹苑食堂','canteen',195,-54,78,65,14,3,court=(31,23))
# Two facing rows, open-ended courts and narrow end returns, rather than solid bars.
arch(1280199187,'知行苑 · 东翼','dorm',224,47,77,26.5,24.8,6,-91.5,source='Y23 图688及同组层线推定，沿用估高')
arch(1280199187,'知行苑 · 东端','dorm',200,22.3,22,25,24.8,6,-1.5,entry=False,source='相连长翼层数推定，沿用估高')
arch(1280199190,'知行苑 · 西翼','dorm',156.2,54,76,25.8,24.8,6,85.2,source='Y22 首层加五排宿舍窗，沿用估高',note='Y43 店面方位由竖向格栅、斜挑雨棚比对，历史用途不代表现状')
arch(1280199190,'知行苑 · 西端','dorm',176,80,15.5,20,24.8,6,-4.8,entry=False,source="相连长翼层数推定，沿用估高")
for i in (1280199188,1280199189):
    x,y,w,d,a=oriented(fs[i])
    lake=i==1280199189
    arch(i,'知行苑 · 北区 '+str(i)[-2:],'dorm',x,y,w,d,24.8,
         6,a if lake else a+180,
         source='Y22 首层加五排宿舍窗，沿用估高' if lake else 'Y23 图688五排窗加首层推定，沿用估高')
x,y,w,d,a=oriented(fs[1280199191])
arch(1280199191,'悦彬楼（暂定）','office',x,y,w-1,d-1,24.2,6,a,(16,16),note='原轮廓切角简化')
arch(1280204331,'仲弘楼 · 湖侧','waterside',-42.754,148.229,44.8,14.5,17.7,4,66.8,entry=False,source='Y03 图005 专业实验楼 4F H=17.7 m',note='东侧长边与轴线夹角按轮廓拟合，转角分翼简化')
arch(1280204331,'仲弘楼 · 南端','waterside',-31.825,123.494,36,15.4,17.7,4,19.67,source='Y03 图005 专业实验楼 4F H=17.7 m，侧翼沿用',note='南立面长边由西向东递增，东北端凹角近似')
arch(1280204331,'仲弘楼 · 北院','waterside',-39.818,190.752,42.4,36.5,17.7,4,-23.4,(13,13),source='Y03 图005 专业实验楼 4F H=17.7 m',note='北立面长边由西向东递减，内庭尺寸推定')
# Lake-facing glazing parallel to the south-east edge of the activity centre.
arch(1280204340,'学生活动中心','activity',31,268.5,66.3,42,15,3,22.3,source='Y03 图005 礼堂最高处 20.2 m，三层主檐估高',note='1F 平台和 2F 北带的设计标注只适用于局部。')
west=(-7.2,291.4,-25)
arch(1280204340,'学生活动中心 · 西翼','office',*west[:2],*yibin_court.SIZE,2,west[2],
     source='Y03 图001、002、005、031–033 及第05节',
     note='多功能厅端面。下层庭院净距按设计取 9 m，下沉深度和上层悬挑估计。沿用 office 模板的长边。')
for i,g in geom('building').items():
    if not isinstance(i,str) or i in ('S01','S02'):continue
    x,y,w,d,a=oriented(g)
    if _sampling_only and i in training.WINGS:
        arch(i,i,'lab',x,y,w,d,20,4,a)
    elif i in training.WINGS:
        cx,cy,w,d,h,n=training.WINGS[i]
        pc=loc(Point(*training.world(cx,cy)))
        title={'S06':'甲创楼 · 实验翼','S07':'实训楼 · 横翼',
               'S07C':'实训楼 · 连廊与屋面','S08':'实训中心 · 大跨车间'}[i]
        arch(i,title,'training',pc.x,pc.y,w,d,h,n,training.YAW-A,entry=False,
             source='Y48 装饰平面图 + 实景与道路约束',note='楼名和层高待现场核实，位置为路线约束拟合')
        B[-1]['outline']=xyseq(geo(g).exterior.coords)
        rows[-1][-3]='Y48 首层外皮与大跨柱网'
        built[-1]=g
    elif i in ('S03','S04'):
        # Use the missing side of each U as a sign test.
        ox,oy,ow,od,oa=oriented(geo(g))
        angle=meta[i].get('wing_angle_deg',-43.5 if i=='S03' else -30)
        angled=angle-A
        t=rotate(g,-angled,(x,y));l,b,r,u=t.bounds
        sign=1 if t.centroid.x<x else -1
        for j in (-1,1):
            p=rotate(Point(x,(b+9.5 if j<0 else u-9.5)),angled,(x,y))
            arch(i,'二期宿舍 '+i+(' 北翼' if j>0 else ' 南翼'),'dorm',p.x,p.y,r-l,19,19.8,6,angled+(180 if j<0 else 0))
        p=rotate(Point(l+5.5 if sign>0 else r-5.5,y),angled,(x,y))
        arch(i,'二期宿舍连廊 '+i,'bridge',p.x,p.y,u-b-18.9*2,11,19.7,6,angled+90,entry=False)
    elif i in ('S09','S16'):
        # Split into two rectangles along the elbow.
        t=rotate(g,13+A,(x,y));l,b,r,u=t.bounds
        below=t.centroid.y<y
        for j,(xx,yy,ww,dd) in enumerate(((x,b+9.5 if below else u-9.5,r-l,19),(r-6.5 if below else l+6.5,u-5 if below else b+5,13,u-b-19))):
            p=rotate(Point(xx,yy),-13-A,(x,y))
            if i=='S16':
                arch(i,'知行苑 · 补绘 '+i,'dorm',p.x,p.y,ww,dd,23.9,6,-13-A,entry=not j,
                     source='Y03 图005 学生宿舍6，6F H=23.9 m',
                     note='总图套合后最可能为设计宿舍6。现用楼号未核，两个体块属同一栋。')
            else:
                arch(i,'知行苑 · 补绘 '+i,'dorm',p.x,p.y,ww,dd,24.8,8,-13-A,entry=not j)
    else:
        title,kind,h,n={
            'S05':('食堂（位置推定）','canteen',13.8,3),
            'S10':('教工公寓 · 东','apartment',34,10),
            'S11':('教工公寓 · 北','apartment',54,18),'S12':('教工公寓 · 南','apartment',54,18),
            'S13':('彭炳楼附院西','teaching',9.1,2),'S14':('彭炳楼附院东','teaching',9.1,2),
            'S15':('彭炳楼弧廊','rotunda',6.6,2)}.get(i,('补绘建筑 '+i,'service',7.8,2))
        arch(i,title,kind,x,y,w,d,h,n,a,source='照片与设计图估计，功能待核')
# Sports have their own geometry in north-up coordinates.
for i,g in fs.items():
    if meta[i]['kind']!='sport' and i not in ('S01','S02'):continue
    X,Y=center(geo(g))
    plan['sports'].append([i,round(X,3),round(Y,3)])
    nonplant.append(g.buffer(1.7))
    if i==1280204341:
        nonplant.extend([loc(translate(rotate(Line([(0,-42.2),(0,42.2)]).buffer(48.7),-8.47,(0,0)),X,Y)),loc(translate(rotate(rect(-55,0,12,108),-8.47,(0,0)),X,Y))])
    if i==1280204330:nonplant.append(loc(Poly([(-268.35,179.78),(-241.90,207.48),(-276.61,240.63),(-303.06,212.93)])))
    if i in ('S01','S02'):
        attrs = [22.6,3,'补绘','Y03 图005 体育训练中心 3F H=22.6 m','总高度为设计值，不推定均分三层'] if i=='S01' else ['见体育模块','—','补绘','实景估测','朝向包含在模块内']
        rows.append([i,'体育馆' if i=='S01' else '白色场棚','sport',round(X,2),round(Y,2),-43.5 if i=='S01' else 0,*[round(t,2) for t in oriented(g)[2:4]],*attrs])
if not _sampling_only:
    with (DATA/'inventory.csv').open('w',encoding='utf-8-sig') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['来源 ID','建筑或分翼','生成模板','东 m','北 m','绕 Z 度','面宽 m','进深 m','檐高估计 m','层数','平面依据','立面依据','备注'])
        writer.writerows(rows)

# Surface network, paths clipped against riparian edges and buildings. Height
# values are relative to the central finished lawn. No roads across open water.
water=clean(union(list(geom('water').values())).buffer(2.8).buffer(-2.8))
bridges=list(geom('bridge').values())
for g in bridges:plan['bridges'].append(exact(g))
footprint=clean(union(built))
sport=clean(union(nonplant))
roads=[];walks=[];avenues=[];paths=[]
for id_,g in geom('road').items():
    if id_==1574360284 or id_ in range(1240078040,1240078047):continue
    if meta[id_].get('highway')=='footway':
        walks.append(g.buffer(1.45,quad_segs=4));continue
    width=8 if id_ in (1240078037,1240084674) else 6
    roads.append(g.buffer(width/2,quad_segs=6));paths.append((g,width))
context=json.loads((SRC/'context_m.geojson').read_text())['features']
for f in context:
    g=loc(shape(f['geometry']))
    width=12.5 if f['properties']['highway']=='secondary' else 8
    roads.append(g.buffer(width/2,quad_segs=5))
    avenues.append((g,width))
street=clean(union(roads).difference(box(-32,-288,36,-237)).difference(footprint.buffer(.1)).difference(sport).difference(water))
# Entrance plaza and two garden ribbons frame a clear view of the library.
walks.extend([street.buffer(2.35,quad_segs=3),rect(2,-278,81,54),rect(2,-247,64,35),
    rect(2,-228,62,13),egg(1.8,-221,17),rect(1.8,-177.3,9.2,82),
    rect(1,-142,94,12),rect(0,-47,156,29),rect(0,-27,115,28),
    rect(-6,-71,225,6),footprint.buffer(3.3,quad_segs=3),sport.buffer(1.6)])
beds=[egg(1.8,-221,10.2)]
for s in (-1,1):
    walks.extend([rect(1.8+s*30.8,-179,5.6,104),rect(1+s*66,-99,6,85),rect(2+s*17,-252,6,21)])
    bank=[(1+s*(32+3.5*sin(t*.078)),t) for t in range(-138,-53,3)]
    walks.append(line(bank,2.55))
    # Free-form path for meandering pedestrians in the outer gardens.
    walks.append(line([(1+s*(51+4.1*sin(t*.121)),t) for t in range(-136,-53,3)],2))
# The two open links to the workshop share the building frame.
def link_foot(x1,y1,x2,y2):
    return loc(Poly([training.world(x,y) for x,y in box(x1,y1,x2,y2).exterior.coords]))
if not _sampling_only:walks.extend([link_foot(26.4,18.25,32.5,26.5),link_foot(88.45,44,96.16,51.2)])
for p in built[4:]:
    # Paved ring joins street; interior passage details belong to the facade.
    v,w=nearest_points(p,street)
    if v.distance(w)<42:walks.append(line([v,w],3.0))
for x,y,a in doors:
    t=radians(a)
    walks.append(line([(x,y),(x+sin(t)*7,y-cos(t)*7)],6))
# Bays beside teaching buildings, dormitories and the western workshops.
lots=[]
legacy_bay_tiles=[]
def lot(x,y,a,count):
    slots=[]
    for j in range(count):
        p=rotate(Point(x+2.65*(j-(count-1)/2),y),a,(x,y))
        tile=rect(p.x,p.y,2.65,5.35,a)
        if tile.intersects(footprint.buffer(1.25)) or tile.intersects(sport) or tile.intersects(water) or tile.intersects(street) or not site.contains(tile):continue
        slots.append((p.x,p.y,a))
        # Keep the original scatter mask, including the retired row by
        # Zaoqing B. Its tiled pad is removed before creating any mesh.
        if y==-209:legacy_bay_tiles.append(tile.buffer(.5))
        else:walks.append(tile.buffer(.5))
    lots.extend(slots)
for args in [(-119,-209,0,13),(-133,-142,180,9),(-53,-91,90,11),(109,-59,180,9),(144,-62,-90,13),(190,-101,0,14),(133,80,90,9),(182,133,90,9),(-161,-118,74,11),(-96,25,56,8),(-244,308,-25,12),(-280,356,-25,8),(-86,392,-23,9)]:
    lot(*args)
walks_without_old_bays=walks.copy()
walks.extend(legacy_bay_tiles)
# Widened paved margins around the library, assembly flagstand and entrance steps.
walks.extend((rect(0,-59,39,14),rect(0,-33,34,18),rect(-50,8,12,82),rect(55,2,14,72)))
walkway=clean(union(walks).difference(street).difference(water.buffer(.25)).difference(sport.buffer(-1.)).difference(union(beds)))
# Avoid coplanar geometry with the podium, leave paved courtyards.
walkway=clean(walkway.difference(footprint.buffer(-.065)))
for b in B:
    if b['court']:
        x,y,a=b['pose']
        court=loc(rect(x,y,*b['court'],a))
        walkway=clean(walkway.union(court))
# Carve terraces before meshing, and connect the lakeside amphitheatre.
activity_cut=rotate(rect(31-18,268.5-38.5,25.6,11),22.3,(31,268.5))
landing=egg(12,146,6)
terrace=rotate(rect(31-18,268.5-32,28,25),22.3,(31,268.5))
cut=union([activity_cut,landing])
walkway=clean(walkway.union(line([(-22,150),(1,146),(12,146)],3.2)).difference(cut).difference(water))
plan['shore']=[]
for g in polys(geo(water)):
    plan['shore'].append(xyseq(g.exterior.coords))
def simplified(g):
    return clean(g).simplify(.044,preserve_topology=True)
def surface(name,mat,g,z,bottom=None,*,prepared=False):
    if not prepared:g=simplified(g)
    if g.is_empty:return
    g=geo(g)
    coords=[];inds=[];sides=[];lookup={}
    def v(pt):
        p=tuple(round(i,3) for i in pt)
        if p not in lookup:
            lookup[p]=len(coords);coords.append(p)
        return lookup[p]
    for q in polys(g):
        for tri in sh.constrained_delaunay_triangles(q).geoms:
            vv=[v(x) for x in list(tri.exterior.coords)[:3]]
            if len(set(vv))==3:inds.append(vv if tri.exterior.is_ccw else vv[::-1])
        if bottom is not None:
            for ring in (q.exterior,*q.interiors):
                sides.append([v(x) for x in ring.coords])
    plan['surfaces'].append(dict(label=name,mat=mat,z=z,bottom=bottom,v=coords,f=inds,rings=sides))
# Terrain extends beyond the boundary as a continuous ground, with wells under water.
flat=union([site.buffer(59,quad_segs=6),street.buffer(10)])
# The sunken court below the projecting end of the multifunction hall.
# Use the same rectangle in the lawn and upper walk, including under the soffit.
def in_west(g):
    return translate(rotate(g,west[2],(0,0)),*west[:2])
sunken=in_west(box(*yibin_court.CUT))
assert sunken.disjoint(union([water,street,sport]))
lawn=simplified(flat.difference(water).difference(cut))
surface('草地与市政退界','grass',lawn.difference(sunken),0,prepared=True)
surface('活动中心前 · 岸台基座','concrete',activity_cut,-1.1,-2.95)
surface('仲弘楼亲水圆台','stone',landing,-.73,-2.85)
surface('亲水步道','paving',line([(12,146),(5,146),(-15,150)],3.2).difference(landing).difference(walkway.buffer(.03)),.124,.015)
surface('博翠湖 · 双池','water',water.buffer(.1),-1.58)
surface('湖床','soil',water.buffer(.22),-3.15)
surface('滨岸','sandstone',water.buffer(.28).difference(water.buffer(-.03)).difference(cut),.046,-2.8)
# The median ends at the university crossing. Keep the original seeded
# planting and parking sequence, then reconcile it against the new pavement.
# The actual intersection, double crosswalk, aprons and footways are traced
# from the north-up orthophoto rotated into the library basis.
junction=box(-28.7,-337,33.4,-317)
road_finish=street.union(junction)
apron=Poly([(-38.5,-301),(42.5,-301),(42.5,-310),(45,-314),(-41,-314),(-38.5,-310)])
# P18 was a coarse centreline over the same lawn. Replace that single
# trace, preserving all overlapping road footways and the pitch perimeter.
# Keep the old placement mask for deterministic scatter outside this lawn.
def curve(nodes,w=1.96):
    anchors=[nodes[0],*nodes,nodes[-1]]
    samples=[]
    for i in range(1,len(nodes)):
        for j in range(10):
            t=j/10
            def cm(a,b,c,d):
                return b+.5*t*((c-a)+t*((2*a-5*b+4*c-d)+t*(3*b-a-3*c+d)))
            samples.append(tuple(cm(*axis) for axis in zip(*anchors[i-1:i+3])))
    return line(samples+[nodes[-1]],w)
# In the rotated aerial, separate limbs run back to the tree strip at
# the field and a lateral link crosses the loop at the return bend.
corner_walk=union([
    curve([(112,-237),(117,-247),(124,-255),(136,-258),(148,-256),
           (158,-257),(163,-264),(172,-266),(184,-266),(195,-269),
           (219,-274),(229,-267),(240,-254),(234,-244),(230,-230),(227,-212)]),
    curve([(158,-257),(162,-249),(168,-242),(169,-232),(169,-213)]),
    curve([(184,-266),(184,-258),(188,-252),(194,-250),(199,-252),
           (205,-258),(212,-260),(218,-257),(220,-249),(217,-242),
           (209,-239),(202,-233),(202,-213)]),
    curve([(218,-257),(224,-262),(229,-267)],1.85),
])
mask18=fs['P18'].buffer(1.51).difference(street.buffer(2.35)).difference(sport.buffer(1.6))
garden_paths=walkway.difference(mask18).union(corner_walk)
# Broad apron outside Zhonghong Hall and the two smaller courts flanking
# the road, traced at the same scale as the revised three-wing footprint.
# Blend pedestrian paving locally, preserving the terrain under the bridge.
north_apron=Poly([(-82,190),(-65,226),(-53,225),(-14,209),(-6,200),(-11,187),
                  (-21,190),(-52,180),(-68,171),(-78,179)]).buffer(2.1)
prefunction=Poly([(-83,187),(-61,193),(-49,171),(-41,153),(-52,134),
                  (-62,126),(-68,144),(-82,156),(-87,169)])
grove_bed=Poly([(-68,169),(-53,162),(-57,145),(-69,150)]).buffer(.9)
forecourt=union([north_apron,prefunction,
    curve([(-86,145),(-91,136),(-86,126),(-78,126)],5.9),
    curve([(-76,157),(-64,132),(-60,106),(-47,106)],4.7),
    curve([(-18,177),(-22,168),(-28,153),(-21,147)],4.1),
    curve([(-11,209),(-5,198),(-9,188)],3.23)])
forecourt=forecourt.buffer(1.71).buffer(-1.71).difference(grove_bed).difference(footprint.buffer(-.04)).difference(water.buffer(.59))
garden_paths=garden_paths.union(forecourt)
verge=box(-237,-314,245,-307).union(box(-205,-348,232,-343))
foot_finish=garden_paths.union(apron).union(verge).difference(road_finish)
# The oblique Y22 shot and the rotated aerial resolve separate islands along
# the bend. Keep foot_finish as the original mask for the seeded campus-wide
# scatter below. Only this court and its planted edges are redrawn.
hall_setback=road_finish.intersection(box(-112,91,-50,234)).buffer(2.42)
def rounded_bed(nodes,r):
    return Poly(nodes).difference(hall_setback).buffer(-r).buffer(r,quad_segs=6)

# A narrow border parallel to the west wall of the north court, with room
# for pedestrians on the building side. Stop short of the bicycle stands.
hall_border=rect(-63.13,201.07,2.95,32.7,-23.4)
hall_border=hall_border.buffer(-.7).buffer(.7,quad_segs=5)
hall_grove=rounded_bed([(-69.9,170.9),(-51.7,163.25),(-57.1,144.4),
                        (-68.1,148.4),(-70.3,158.5)],1.35)
# The broad northern lawn ends at the junction. Retain the diagonal path
# to the bridge and the two openings on either side of the middle island.
hall_lawn=rounded_bed([(-86.5,196.5),(-82.4,209.2),(-73.3,223.5),
                       (-65.3,224.4),(-75.3,196.4),(-80.2,186.5),
                       (-87.3,188.4)],2.1)
hall_middle=rounded_bed([(-89.1,180.1),(-82.2,179.7),(-76.8,157.4),
                         (-80.9,154.3)],1.1)
hall_south=rounded_bed([(-78.1,145.5),(-71.4,142.3),(-63.6,125.9),
                        (-61.8,110.1),(-67.2,107.6),(-71.8,125.9)],1.3)
hall_dropoff=rounded_bed([(-90.2,132.25),(-88.1,140.1),(-83.4,131.1)],1.14)
hall_islands=simplified(union([hall_border,hall_grove,hall_middle,hall_south,hall_dropoff]))
# Align walks with both doors and smooth the narrow spurs left by the
# automatic nearest-street connectors. Preserve clear, paved kerb margins.
hall_paving=union([prefunction,grove_bed,rect(-46.1,167.95,2.8,5.3,-23.4),
    Poly([(-89.7,183.7),(-83.2,183.5),(-76,178),(-64,161),(-73.9,147),(-81.6,147)]),
    Poly([(-79,148),(-66,148),(-49,126),(-60.5,120),(-60.2,107),
          (-69,105),(-76,124)]),
    Poly([(-94,144.9),(-88.7,149.85),(-79,126.1),(-87.2,125.3),
          (-93.2,135)]).buffer(-2.45).buffer(2.45)])
hall_paving=hall_paving.difference(footprint.buffer(.1)).difference(road_finish.buffer(.5))
# Simplifying after the cut can change distant paths as polygon starting
# vertices move. Simplify first and reuse the same ring on paving and stone.
court_finish=simplified(foot_finish).union(simplified(hall_paving)).difference(
    hall_islands.union(simplified(hall_lawn)))
hall_rims=hall_islands.buffer(.19,quad_segs=2).difference(hall_islands)
surface('车行路','asphalt',road_finish,.074,-.025)
# Preserve the original walks at both sides. The outer edge turns behind
# the guardrail, and the stair opens onto the northern return.
bypass=in_west(box(yibin_court.WALL-2.32,-15.41,yibin_court.END+.02,15.41))
assert bypass.disjoint(road_finish) and bypass.distance(in_west(Point(*yibin_court.TREE)))>2.5
upper_walk=court_finish.union(bypass).difference(sunken)
# World Imagery shows the transverse apron south of Zaoqing B. Y21,
# left edge, shows planting along the glazing and a walk by the arcade.
# Keep the door and old bays in the scatter mask, then remove the blind
# projection of the generic door pad beyond the 3.3 m frontage walk.
old_bay_pad=union(legacy_bay_tiles).difference(union(walks_without_old_bays))
door_tip=box(-136,-210,-128,-202.35)
# Widen the walk beside the bicycle racks and the noticeboard to
# leave room for pedestrians. The offset around the planting notch and
# the widths are inferred. Overlap both walks before triangulation.
arcade_link=Poly([(-136,-201.7),(-133.5,-204.1),(-115.1,-204.1),
                 (-120.9,-224.4),(-116.1,-224.4),(-109.6,-201.7)])
south_apron=union([box(-176,-232.7,-80,-224.2),
    box(-171.5,-227.8,-152.2,-216.7),box(-142,-226,-116,-221.8)])
south_apron=south_apron.difference(union([egg(-148,-224.2,2.6,3.8),
    egg(-112.6,-224.5,3.2,4.4),egg(-97.8,-224,2.5,4.1)]))
south_apron=south_apron.buffer(-.85).buffer(.85).difference(road_finish.buffer(.23))
south_apron=simplified(south_apron).union(arcade_link)
assert south_apron.disjoint(footprint) and south_apron.intersects(upper_walk)
upper_walk=clean(upper_walk.difference(old_bay_pad.buffer(.065)).difference(door_tip)
                 .union(south_apron))
# Check a continuous 2 m route from the door, around the three
# planting notches and onto the existing 3 m path beside Zaoqing A.
front_route=Line([(-132,-200.2),(-132,-202.95),(-112.4,-202.95),
                  (-118.5,-224.4),(-118.5,-230.6),(-80,-230.6),(-80,-218)])
assert upper_walk.covers(front_route.buffer(1.))
assert not upper_walk.intersects(Line([(-132,-205),(-132,-221)]))
surface('石材广场及步道','paving',upper_walk,.134,.008,prepared=True)
surface('仲弘楼 · 种植池压边石','kerb',hall_rims,.207,.118,prepared=True)
surface('花池','grass',union(beds),.215,.01)
surface('校徽下植被','grass',egg(1.8,-221,6.74),.342,.2)
surface('路缘石','kerb',road_finish.buffer(.19).difference(road_finish).difference(box(-31,-280,35,-215))
        .difference(box(-38,-314,42,-309)).difference(box(-30,-347,35,-343)).difference(water),.162,.018)
# Markings use thin raised paint rather than a single camera-facing overlay.
def mark(x,y,w,d,a=0,mat='roadpaint',z=.082):
    X,Y,A0=obj(x,y,a)
    plan['markings'].append([X,Y,round(w,3),round(d,3),A0,mat,z])
def prop(kind,x,y,a=0,s=1,z=.14,level=1,variant=None):
    X,Y,a0=obj(x,y,a)
    if variant is None:variant=rng.randrange(3 if kind in ('bike','scooter','car') else 2 if kind in ('sapling','camphor','plum','willow','shrub') else 1)
    plan['props'].append([kind,X,Y,round(z,3),a0,round(s,3),level,variant])
def offset(x,y,a,dx=0,dy=0):
    s=sin(radians(a));c=cos(radians(a))
    return x+dx*c-dy*s,y+dx*s+dy*c
def along(g,interval,margin=0):
    for t in range(int((g.length-2*margin)/interval)+1):
        q=margin+t*interval
        u,v=g.interpolate(max(0,q-.3)),g.interpolate(q+.3)
        p=g.interpolate(q)
        yield p.x,p.y,degrees(atan2(v.y-u.y,v.x-u.x))
for g,w in paths+avenues:
    if g.geom_type!='LineString':continue
    lanes=[0] if w<=8 else [-2.05,2.05]
    for x,y,a in along(g,8,3):
        for offset_y in lanes:
            u,v=offset(x,y,a,0,offset_y)
            if street.contains(rect(u,v,3.45,.21,a)):mark(u,v,3.3,.135,a,'yellowline' if w==8 else 'roadpaint')
    for x,y,a in along(g,23,9):
        if not street.contains(Point(x,y)):continue
        if rng.random()<(.43 if w>8 else .12):
            u,v=offset(x,y,a,0,-1.7)
            if street.contains(rect(u,v,4.9,2.3,a)):prop('car',u,v,a+90,1,.075)
for x,y,a in lots:
    if abs(y+209)<.001:
        # Consume exactly the old occupancy and paint choices. Teachers'
        # bikes, lamp posts and planting elsewhere must not jump between builds.
        if rng.random()<.53:
            rng.uniform(-2,2);rng.uniform(.9,1.06);rng.randrange(3)
        continue
    for s in (-1,1):mark(*offset(x,y,a,1.29*s,0),.066,5.28,a,z=.142)
    mark(*offset(x,y,a,0,2.57),2.6,.063,a,z=.142)
    if rng.random()<.53:prop('car',x,y,a+rng.uniform(-2,2),rng.uniform(.9,1.06),.14)
for x,y in ((-33,-252),(37,-252),(123,-56),(121,-6),(-95,52),(146,183),(-181,-169),(-180,188)):
    for j in range(-5,6):
        p=Point(x,y+j*.69)
        if street.contains(p):mark(p.x,p.y,3.85,.36,0)
# Expansion joints across entrance plaza and edge bands.
for x in (-22,-14,-6,2,10,18,26):
    mark(x,-251,.13,33,mat='slate',z=.141)
for j in range(11):
    y=-268+j*3.2;mark(2,y,60,.084,mat='slate',z=.142)
for j in range(9):
    mark(1.8,-206+j*7.35,9,.26,mat='slate',z=.142)
for j in range(32):
    for s in (-1,1):
        mark(1.8+s*4.3,-207+j*2.15,.26,2.14,mat='slate',z=.142)
# A geometrically layered, symmetrical parterre with serpentine ribbons visible in the aerial.
for s in (-1,1):
    for j in range(10):
        y=-207+j*6.35
        prop('topiary',1.8+s*8.6,y,15*j,.75+rng.random()*.16,0,0)
        prop('sapling',1.8+s*29.25,y-1,rng.randrange(360),rng.uniform(.86,1.09),.015,0)
    for j in range(30):
        y=-205+j*1.97
        v=1.8+s*(18+3.6*sin((y+205)*.108))
        a=degrees(atan2(1,s*.39*cos((y+205)*.108)))
        prop('purplehedge',v,y,a,.99,.0,0)
        prop('goldbed',v+1.75*s,y,a,1,.0,0)
        prop('purplehedge',v-.92*s,y,a,1.03,.0,0)
        prop('goldbed',v+.9*s,y,a,1.04,.0,0)
        prop('goldbed',v+2.53*s,y,a,1.05,.0,0)
        prop('hedge',1.8+s*26.7,y,90,1,0,0)
        prop('hedge',1.8+s*6.95,y,90,.94,0,0)
    for j in range(12):
        prop('bamboo',2+s*(34+1.65*j),-271+sin(j*.34)*1.8,rng.uniform(-5,5),rng.uniform(.7,1.15),.09,0)
    for j in range(8):
        prop('sapling',s*42,-125+j*9,rng.uniform(0,360),rng.uniform(.9,1.36),.01,0)
        prop('ginkgo',s*60,-125+j*9,rng.uniform(0,360),rng.uniform(.59,.82),.01,1)
    for j in range(4):
        y=-201+j*16
        prop('lamp',1.8+s*27.6,y,90*s,.96,.035,0)
        prop('bench',1.8+s*32.6,y-4,-90*s,1,.14,0)
        prop('bin',1.8+s*32.6,y-5.6,-90*s,1,.14,0)
    for j in range(7):prop('bollard',2+s*(8.6+2.31*j),-263,0,1,.14,0)
for j in range(40):
    a=tau*j/40
    for rad,kind in [(9.7,'goldbed'),(8.8,'goldbed'),(7.9,'purplehedge'),(7.,'hedge'),(6.2,'goldbed')]:
        prop(kind,1.8+rad*cos(a),-221+rad*sin(a),degrees(a)+90,1 if rad>8 else .81,.218,0)
for j in range(18):
    a=tau*j/18
    prop('shrub',1.8+5.4*cos(a),-221+5.4*sin(a),degrees(a),.33,.18,0)

# Avoid planting into buildings, sports surfaces, lawns on axis or parking.
from collections import Counter
from shapely.prepared import prep
safe=prep(clean(site.difference(union([water.buffer(.46),street.buffer(.8),walkway.buffer(.25),footprint.buffer(1.8),sport.buffer(.3),rect(1,-154,84,223),rect(2,-280,112,36)]))))
occupied=set()
def reserve(x,y,r=2.5):
    gx,gy=int(round(x/2)),int(round(y/2))
    if any((gx+i,gy+j) in occupied for i in range(-1,2) for j in range(-1,2)):return False
    occupied.add((gx,gy));return True
paved=prep(clean(walkway.difference(footprint.buffer(1.2)).difference(sport.buffer(1.2))))
for g,w in paths+avenues:
    if g.geom_type!='LineString':continue
    for s in (1,-1):
        for j,(x,y,a) in enumerate(along(g,8.35,4)):
            u,v=offset(x,y,a,0,s*(w/2+3.4+rng.uniform(-.25,.5)))
            if safe.contains(Point(u,v)) and reserve(u,v):
                prop(rng.choice(('sapling','sapling','ginkgo','camphor')),u,v,rng.randrange(360),rng.uniform(.75,1.12),0,1)
            k,l=offset(x,y,a,0,s*(w/2+1.55))
            if not paved.contains(Point(k,l)) or not site.contains(Point(k,l)):continue
            if j%4==0:prop('lamp',k,l,a+(180 if s<0 else 0),1,.14)
            elif j%9==0:prop('bin',k,l,a+(180 if s<0 else 0),1,.14)
            elif j%7==0:prop('bench',k,l,a+(180 if s<0 else 0),1,.14)
# Loosely spaced landscape clusters and border trees, both sides of the lake.
for p in polys(water):
    for j,(x,y,a) in enumerate(along(p.exterior,1.34)):
        if rng.random()<.53:
            prop('reed',x,y,rng.uniform(0,360),rng.uniform(.75,1.52),-.12,1)
        if j%5==0:
            for s in (-1,1):
                u,v=offset(x,y,a,0,s*rng.uniform(2.6,6.7))
                if safe.contains(Point(u,v)) and reserve(u,v):
                    prop(rng.choice(('willow','camphor','plum','topiary')),u,v,rng.randrange(360),rng.uniform(.82,1.24),0,1)
                    break
for i in range(490):
    x,y=rng.uniform(-414,265),rng.uniform(-284,493)
    if not safe.contains(Point(x,y)):continue
    if -65<x<65 and -133<y<-48:continue
    for j in range(rng.randint(3,12)):
        u,v=x+rng.gauss(0,9),y+rng.gauss(0,9)
        if not safe.contains(Point(u,v)) or not reserve(u,v):continue
        if -68<u<68 and -142<v<-44:continue
        k=rng.choice(('camphor','plum','shrub','sapling','camphor','shrub','ginkgo','bamboo'))
        prop(k,u,v,rng.randrange(360),rng.uniform(.66,1.26),0,1 if abs(v)<245 else 2)
for i in range(550):
    x,y=rng.uniform(-90,95),rng.uniform(-214,211)
    if safe.contains(Point(x,y)) and not (-34<x<34 and -150<y<-52):
        prop('grass' if i%3 else 'shrub',x,y,rng.randrange(360),rng.uniform(.5,1.25),0,1)
# Each bike group has a rack, small variations in yaw and several vacant spaces.
usedcycle=[]
for x,y,a in doors:
    if abs(x)<40 and y<0:continue
    for side in (-1,1):
        for dist in (7.4,11.4,15.4):
            u,v=offset(x,y,a,dist*side,-1.7)
            if not paved.contains(Point(u,v)) or not walkway.contains(rect(u,v,3.6,1.84,a)):continue
            if any(Point(u,v).distance(t)<3.8 for t in usedcycle):continue
            usedcycle.append(Point(u,v))
            prop('rack',*offset(u,v,a,0,-.54),a,1,.14)
            for j in range(-2,3):
                if rng.random()<.85:
                    prop('bike' if rng.random()<.65 else 'scooter',*offset(u,v,a,j*.72,rng.uniform(-.08,.08)),a+rng.uniform(-7.2,7.2),rng.uniform(.89,1.04),.14,0)
        u,v=offset(x,y,a,side*4.6,-2.45)
        if paved.contains(Point(u,v)):prop('notice' if side==1 else 'bin',u,v,a,1,.14,1)
# Hard-surface cut-ins beside the teaching buildings provide a sheltered cycle parking cluster.
for x,y,a in [(-126,-125,0),(-95,-125,0),(183,-93,0),(198,-93,0),(214,-93,0),(112,-128,180),(-19,-262,0)]:
    if footprint.distance(Point(x,y))<3 or sport.distance(Point(x,y))<3:continue
    if y>-260:prop('shelter',x,y,a,1,.14 if walkway.contains(Point(x,y)) else .01)
    for j in range(-3,4):
        u,v=offset(x,y,a,j*.8,-.12)
        prop(rng.choice(('bike','scooter')),u,v,a+rng.uniform(-7,7),1,.14 if walkway.contains(Point(u,v)) else .01,0)
# The western hills use measured off-site relief. The construction platform gets
# a separate flat grading, lake elevations and three-dimensional shoreline.
def prepare_relief():
    import numpy as np
    dsm=json.loads((SRC/'dsm.json').read_text())
    grid=np.array(dsm['z_m'])
    ys,xs=np.meshgrid(np.arange(-3000,3001,30),np.arange(-3000,3001,30),indexing='ij')
    dist=sh.distance(sh.points(xs,ys),geo(site))
    r=np.clip((dist-52)/215,0,1)
    heights=np.clip(grid,-16,450)*r*r*(3-2*r)
    # clip out the site and transition to zero at the plaza verge
    mask=sh.contains_xy(geo(site.buffer(24)),xs,ys)
    plan['relief']={'z':np.round(heights,2).tolist(),'mask':[''.join('1' if c else '0' for c in row) for row in mask]}
    return mask,heights
mask,heights=prepare_relief()
# Off-campus clusters on the forest slopes are scenery, with no assumed building footprints.
out=geo(site)
for i in range(3500):
    x,y=rng.uniform(-1050,380),rng.uniform(-550,820)
    u,v=(x+3000)/30,(y+3000)/30
    ix,iy=int(u),int(v)
    if mask[iy,ix] or out.distance(Point(x,y))<65:continue
    fx,fy=u-ix,v-iy
    h=(1-fy)*((1-fx)*heights[iy,ix]+fx*heights[iy,ix+1])+fy*((1-fx)*heights[iy+1,ix]+fx*heights[iy+1,ix+1])
    if h<4 or h>rng.uniform(15,122) or rng.random()<.76:continue
    plan['props'].append(['camphor',round(x,2),round(y,2),round(h-1.2,2),rng.randrange(360),round(rng.uniform(.78,1.17),2),2,0])
# Check against the occupied ground floor, not a screen-space mask.
for i in range(1,23):
    for side in (-1,1):
        if i%2==0:
            prop('ginkgo',side*(44+i*4.8),-278+rng.uniform(-5,5),i*33,.85,.01,1)
        prop('hedge',side*(33+i*2),-258+side*.25,0,1,.015,1)
for s in (-1,1):
    for i in range(20):
        y=-192+i*7
        prop('shrub',1.8+s*(33.25+sin(i*.82)),y,i*19,.82,.02,1)
    for j in range(14):
        x=1.8+s*(8+j*1.45)
        prop('goldbed',x,-209.75,0,.8,.03,0)
        prop('goldbed',x,-145.25,0,.8,.03,0)
    for i in range(10):
        prop('topiary',s*(29+3.5*i),-47.3,18*i,.61,.13,0)
    for i in range(9):
        prop('sapling',s*70,-126+i*7,34*i,1.05,.015,0)
# Site furniture is secondary to fixed entrances and clearances.
block=prep(geo(union([footprint.buffer(.75),terrace,egg(12,146,10.1)])))
keep=[]
for item in plan['props']:
    k,x,y,z,a,s,l,v=item
    if k=='car' and any(hypot(x-u,y-w)<.035 for u,w in ((53.02,217.925),(50.539,218.858),(40.617,222.587))):continue
    if block.contains(Point(x,y)) and not (k=='bamboo' and z==.09):continue
    if k=='reed':item[3]=-.23
    if k=='plum' and (int(abs(x)*10)%5):item[0]='camphor';item[5]=round(.71*s,3)
    if k=='hedge' and street.contains(loc(Point(x,y))):continue
    keep.append(item)
plan['props']=keep
# Shrubs and high-relief garden accents along the entrance. The photos place
# palms and young trees here; individual species and spacing are approximations.
for side in (-1,1):
    for j in range(16):
        x=side*(35+j*3.6)
        prop('shrub',x,-266+rng.uniform(-1.8,1.8),j*37,rng.uniform(.82,1.41),.015,1)
    for j in range(30):
        x=side*(15+j*1.64);y=-57.8
        prop('hedge',x,y,0,.92,.133,0)
    for j in range(5):
        x=side*(32+j*6.9)
        prop('sapling',x,-51.6,j*33,1.02,.13,0)
        prop('treepit',x,-51.6,0,1,.133,0)
    for j in range(9):
        prop('topiary',side*(12+2*j),-223,.0,.7,.06,0)
# Perimeter tree belt. Vary the spacing, with gaps at streets and sports fields.
outside=flat.difference(site.buffer(3)).difference(street.buffer(4)).difference(rect(0,-294,165,68))
for _ in range(1760):
    x,y=rng.uniform(-491,307),rng.uniform(-338,548)
    if outside.contains(Point(x,y)) and reserve(x,y):
        for j in range(rng.randrange(2,7)):
            u,v=x+rng.gauss(0,5.4),y+rng.gauss(0,5.4)
            if outside.contains(Point(u,v)) and reserve(u,v):
                prop(rng.choice(('camphor','ginkgo','camphor','sapling')),u,v,rng.randrange(360),rng.uniform(.77,1.56),.01,2)
# Vegetation along the waterline and low slopes. Broad areas remain open at
# the semicircular stand and steps leading to the activity centre.
for polygon in polys(water):
    for x,y,a in along(polygon.exterior,2.1):
        if terrace.buffer(2).contains(Point(x,y)) or Point(x,y).distance(Point(12,146))<10:continue
        for side in (-1,1):
            u,v=offset(x,y,a,0,side*.72)
            if water.contains(Point(u,v)):
                prop('reed',u,v,a,rng.uniform(1.12,1.7),-1.65,1)
            elif not walkway.contains(Point(u,v)):
                prop('shrub',u,v,a,rng.uniform(.38,.94),-.085,1)

# Last-pass clearance check for bank plants. Do this after generating all
# positions so the seeded garden layout remains unchanged elsewhere.
keep_clear=prep(geo(street.buffer(.04).union(union([bridge.buffer(4.66) for bridge in bridges]))))
near_path=prep(geo(walkway.union(line([(12,146),(5,146),(-15,150)],3.2)).buffer(.035)))
def blocks_path(item):
    k,x,y,z,*extra=item
    if k not in ('shrub','reed'):return False
    p=Point(x,y)
    return keep_clear.contains(p) or (z<.01 and near_path.contains(p))
plan['props']=[item for item in plan['props'] if not blocks_path(item)]
# Blend the municipal road cut back into the DEM. The radius covers the
# diagonal of one 30 m cell plus pavement on the coarsest terrain mesh.
def grade_verges():
    import numpy as np
    z=np.array(plan['relief']['z'])
    x,y=np.meshgrid(np.arange(-3000,3001,30),np.arange(-3000,3001,30))
    near=sh.distance(sh.points(x,y),geo(street))
    ramp=np.clip((near-47)/83,0,1)
    plan['relief']['z']=np.round(z*(ramp*ramp*(3-2*ramp)),2).tolist()
grade_verges()
# Access, shade and stop bars on University Road. Keep paint under the
# wheels, do not extend lane dashes through either zebra crossing.
plan['markings']=[m for m in plan['markings'] if not box(-35,-345,39,-311).contains(loc(Point(*m[:2])))]
for x in (-25.3,29.3):
    for i in range(33):
        mark(x,-312.94-i*.943,5.15,.469,0,z=.077)
for x,y in ((-30.5,-337.9),(34.55,-318.52)):
    mark(x,y,.46,12.25,0,z=.077)
for x in (-19,22.5):
    for j in range(9):mark(x,-310.3+.64*j,.42,.27,0,'yellowline',.136)
for bottom in (-304.78,-347.6):
    for j in range(53):
        x=-222+j*8.67
        y=bottom+.0038*x
        if -46<x<47 or not 4.1<Point(x,y).distance(street)<7.6:continue
        if walkway.contains(Point(x,y)) or not flat.contains(Point(x,y)):continue
        prop('camphor' if j%6 else 'ginkgo',x,y,rng.randrange(360),rng.uniform(.71,1.12),0.,1)
for i in range(111):
    x=-222+4.1*i
    if -31<x<37:continue
    y=-328.176+.004*x
    if Point(x,y).distance(street)<2.89:continue
    prop('hedge',x,y,0,1.10,.027,1)
    if i%3==1:prop('sapling',x,y,rng.randrange(360),rng.uniform(.66,.98),0.,1)
delta=prep(geo(foot_finish.union(road_finish).difference(street.union(walkway)).buffer(.05)))
plan['props']=[p for p in plan['props'] if p[0] not in
    ('camphor','sapling','ginkgo','hedge','plum','shrub','bamboo','topiary','willow','grass') or not delta.contains(Point(*p[1:3]))]
# Verify against the final paving, not the scatter mask. At each gatehouse
# the first four clumps were inside the stone apron and others floated 9 cm
# above the verge. A crossing also ended between two benches.
keep=[]
soft=random.Random(10425)
planting_cut=prep(geo(south_apron.buffer(.42)))
for item in plan['props']:
    k,x,y,z,a,s,l,v=item
    if k=='bamboo' and z==.09:
        q=loc(Point(x,y))
        u,w=q.x+soft.uniform(-.22,.22),q.y+soft.uniform(-.8,.8)
        if upper_walk.distance(Point(u,w))<.72:continue
        X,Y,A0=obj(u,w,soft.uniform(-180,180))
        item=[k,X,Y,-.012,A0,s,l,soft.randrange(3)]
    elif k in ('bench','bin','lamp'):
        q=loc(Point(x,y))
        if abs(q.y+252)<7.4 and min(abs(q.x+33),abs(q.x-37))<3.0:continue
    elif k in ('sapling','ginkgo','camphor','willow','plum','grass','shrub','topiary'):
        if z<=.03 and planting_cut.contains(Point(x,y)):continue
    keep.append(item)
plan['props']=keep
# The Y22 overflight resolves a swathe of crown-height planting on the
# shoulders of the library, behind the lake-facing dorms and on the outside
# of the turning lane. Keep the lawn on the main axis and sightlines clear.
green=site.difference(union([water.buffer(1.95),foot_finish.buffer(.75),
    footprint.buffer(2.3),sport.buffer(1.55),road_finish.buffer(1.7),
    rect(0,-144,96,251),activity_cut.buffer(9)]))
garden=prep(green)
overstorey=prep(green.buffer(-1.2))
near_promenade=prep(foot_finish.buffer(11.9))
rng.seed(410821)
anchors=sh.points([(prop0[1],prop0[2]) for prop0 in plan['props'] if prop0[0] in
    ('camphor','willow','ginkgo','sapling','topiary','plum','bamboo')])
groves=prep(loc(union(sh.buffer(anchors,3.15,quad_segs=3))))
newtrees=[]
for i in range(4700):
    x,y=rng.uniform(-212,211),rng.uniform(-232,325)
    p=Point(x,y)
    if not garden.contains(p) or not near_promenade.contains(p):continue
    focus=-172<x<19 and 0<y<216 or 16<y<205 and 75<x<170
    if rng.random()>(.91 if focus else .26):continue
    if overstorey.contains(p) and not groves.contains(p) and not any(hypot(x-u,y-v)<4.15 for u,v in newtrees):
        kind=rng.choice(('camphor','camphor','ginkgo','sapling','plum'))
        prop(kind,x,y,rng.randrange(360),rng.uniform(.91,1.56),0.,1)
        newtrees.append((x,y))
    if not focus and rng.random()>.36:continue
    angle=rng.uniform(0,tau)
    group=rng.choice(('shrub','shrub','topiary','shrub','bamboo'))
    for h in range(rng.randint(3,7)):
        u=x+1.25*h*cos(angle)+rng.gauss(0,.44)
        v=y+1.25*h*sin(angle)+rng.gauss(0,.44)
        if garden.contains(Point(u,v)):
            prop(group if h==0 else 'shrub',u,v,rng.randrange(360),
                 rng.uniform(.68,1.42) if h==0 else rng.uniform(.59,1.09),-.005,1)
print('Y22 groves',len(newtrees))
# Clear only the replanted islands and the new paving. The neighbouring
# gardens retain their seeded positions. Tree habits and sizes, seating and
# waste bins are estimates. The aerial resolves beds, not individual species.
def plant_zhonghong():
    changed=hall_islands.union(hall_paving.difference(foot_finish)).buffer(.37)
    replaced=prep(geo(changed))
    plants={'camphor','sapling','ginkgo','plum','shrub','topiary','bamboo','grass'}
    plan['props']=[p for p in plan['props']
                   if p[0] not in plants or not replaced.contains(Point(*p[1:3]))]
    extent=box(-116,100,-40,230)
    ground=extent.difference(union([g.intersection(extent) for g in
                                   (footprint,court_finish,water,road_finish)]))
    rng.seed(220415)
    for kind,anchors in (
        # High canopies on the outer lawn, gaps at the mouths of the walks.
        ('camphor',[(-81.7,193.2,1.07),(-78.7,201.2,1.21),(-81.1,207.4,.94),
                    (-74.6,212.2,1.10),(-71.1,219.7,.88),(-104.5,146.6,1.04),
                    (-109.6,151.7,1.13),(-101.9,163.1,.91)]),
        # The middle grove runs back towards the glazed wing, leaving the
        # entrance end low. Young supported trees line both curving verges.
        ('camphor',[(-66.6,165.4,.87),(-60.4,161.9,.98),(-56.9,156.8,.76)]),
        ('ginkgo',[(-85.4,177.1,.96),(-81.4,164.8,.91),(-73.3,140.1,.89),
                   (-68.8,128.9,.81),(-64.7,116.8,.94),(-95.3,145.6,.83)]),
        ('sapling',[(-83.1,171.2,1.26),(-79.1,159.1,1.22),(-71.3,134.6,1.14),
                    (-66.4,122.6,1.25),(-64.0,112.2,1.03),(-67.2,157.8,1.03),
                    (-62.4,154.2,1.25),(-58.6,149.3,1.06),(-77.5,216.4,1.09),
                    (-75.8,206.3,1.17),(-99.7,154.3,1.13)]),
        ('topiary',[(-67.4,151.2,.79),(-66.0,149.8,.61),(-62.5,149.2,.84),
                    (-55.1,161.9,.71),(-83.1,189.6,.94),(-79.0,193.2,.72),
                    (-87.9,134.3,.64),(-97.7,147.0,.85),(-105.9,144.7,.77)])
    ):
        for x,y,s in anchors:
            assert ground.contains(Point(x,y)),(kind,x,y)
            prop(kind,x,y,rng.randrange(360),s,0)
    # A clipped border and intermittent supported trees along the west wall.
    # Keep the roof and the long bays visible above this lower garden.
    def wall(across,along):
        return offset(-63.13,201.07,-23.4,across,along)
    for i in range(17):
        prop('hedge',*wall(-.63,(i-8)*1.85),66.6,.98,0)
    for i in range(9):
        prop('sapling' if i in (1,4,7) else 'topiary',*wall(.27,(i-4)*3.46),
             rng.randrange(360),rng.uniform(.77,1.06),0)
    # Small overlapping shrub groups, clipped against the actual planting
    # edge. Leave breaks of open lawn between groups rather than isolated dots.
    interior=prep(ground.buffer(-.72))
    for nodes in [
        [(-82,188.4),(-79.9,191),(-79.2,194.5),(-77.4,197.3)],
        [(-78.8,205.7),(-75.6,208.8),(-74.1,214.2),(-71.2,216)],
        [(-79.6,215.2),(-75.6,219),(-73.5,222.8)],
        [(-86.8,178.6),(-83.9,177.6),(-82.6,174.8)],
        [(-82.7,168.2),(-80.7,164.7),(-80.1,160.7)],
        [(-73.6,141.9),(-72,137.8),(-71.8,135.6)],
        [(-69.5,128.1),(-66.7,125.9),(-66.4,120.6)],
        [(-65.3,115.0),(-63.7,112.1)],
        [(-67.9,167.5),(-64.9,165.8),(-61.7,164.9),(-58.2,162.3)],
        [(-60.6,163.3),(-57.8,161.3),(-55.5,157.9),(-57.3,153.9)],
        [(-68.8,159.4),(-68.2,155.3),(-65.4,152.6),(-63.2,152.1)],
        [(-63.3,149.9),(-60.4,148.2),(-58.2,148.1)],
        [(-89.1,133.3),(-87.5,132.9),(-87.3,134.7),(-88.5,135.6)],
        [(-99,166.6),(-99.2,161.5),(-97.1,157.5)],
        [(-95.3,147.1),(-97.2,144.8),(-100.5,143.5),(-105,144.6)]
    ]:
        for x,y,a in along(Line(nodes),1.07):
            for dy in (-.45,.45):
                u,v=offset(x,y,a,rng.uniform(-.26,.26),dy+rng.uniform(-.24,.24))
                if interior.contains(Point(u,v)):
                    prop('shrub',u,v,rng.randrange(360),rng.uniform(.54,.89),0)
    # Benches face the promenade, with their backs to the low border.
    for d in (-10.5,-7.8,5.6,8.3):
        prop('bench',*wall(-2.31,d),-113.4)
    prop('bin',*wall(-2.31,11.4),-113.4)
    prop('notice',*wall(-2.31,-13.9),-113.4,.91)
    for x,y,a in [(-71.45,164.9,-90),(-71.49,162.1,-90),(-80.5,176.9,103.5)]:
        prop('bench',x,y,a)
    prop('bin',-71.54,159.2,-90)
    prop('bin',-79.9,174.4,103.5)
    # Short cycle stands at the lawn edges. Occupancy is illustrative.
    # The carriageway itself remains clear for the vehicles in yibin_traffic.
    for x,y,a,slots in [(-71,203,-109.6,'bb..s'),(-69.64,206.8,-109.6,'bs.bb'),
                        (-91.6,142.9,-83,'.s.b.')]:
        assert court_finish.contains(rect(x,y,4.05,2.5,a))
        prop('rack',*offset(x,y,a,0,-.54),a)
        for j,slot in enumerate(slots):
            if slot=='.':continue
            prop('bike' if slot=='b' else 'scooter',
                 *offset(x,y,a,(j-2)*.72,rng.uniform(-.06,.06)),
                 a+rng.uniform(-5,5),rng.uniform(.93,1.03),.14)
    # Short slotted inlets against both kerbs, in the same material and
    # scale as the metalwork at the lakeside landing. Positions inferred.
    bend=fs[1240078037].intersection(box(-95,113,-65,175))
    for x,y,a in along(bend,21.7,7):
        for side in (-1,1):
            u,v=offset(x,y,a,0,side*3.77)
            if not road_finish.contains(rect(u,v,.82,.36,a)):continue
            mark(u,v,.78,.33,a,'steel',.077)
            for j in range(-4,5):
                mark(*offset(u,v,a,.078*j),.042,.257,a,'frame',.081)
plant_zhonghong()
# Roads meet at two short links. Their independent spacing schedules
# otherwise put two luminaires on the same pad. Reconcile only after
# generating all seeded placements, with the main street taking priority.
lamp_bases=[]
def unique_luminaire(item):
    name,x,y,*rest=item
    if name!='lamp':return True
    if any(hypot(x-u,y-v)<5.5 for u,v in lamp_bases):return False
    lamp_bases.append((x,y))
    return True
plan['props']=[p for p in plan['props'] if unique_luminaire(p)]
# Keep the seeded placements elsewhere unchanged. Bamboo starts on the low
# planting beds. The multistemmed fig belongs to the wing's geometry.
for i,(x,y,scale0) in enumerate(yibin_court.planting()):
    prop('bamboo',*offset(*west,x,y),i*137,scale0,yibin_court.FLOOR+.134+.075,1,variant=i%3)
if not _sampling_only:
    plan['props']=yibin_planting_mask.outside(plan)
    (DATA/'site.json').write_text(json.dumps(plan,ensure_ascii=False,separators=(',',':'))+'\n')
    print(len(B),'architecture',len(plan['props']),'instances',Counter(o[0] for o in plan['props']))
    print('terrain',len(plan['surfaces']),'layers,',sum(len(s['f']) for s in plan['surfaces']),'surface triangles')
