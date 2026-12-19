"""District geometry in Pidu campus AEQD metres. No geodata is fetched by Blender.

References, derivations and distinct data licences: docs/pidu/urban-context.md.
Only distant architecture uses metric façade textures. All footprints retain
their own 3D walls and triangulated roof silhouettes, including concave blocks.
"""
import gzip
import json
from collections import defaultdict
from math import ceil, cos, floor, hypot, sin, tau
from pathlib import Path
from random import Random

import bpy
import numpy as np

from campuskit import Kit, material
from pidu_environment import (_extrude_city_building, _signed_area2,
                              _triangulate_ring)

DATA = Path(__file__).resolve().parents[1] / 'data' / 'pidu' / 'survey'
EXTENT = 3000
CREDITS = (
    'Locally projected, clipped and simplified context. CMAB v2 Zhang, Zhao & Long (2025) '
    'https://doi.org/10.6084/m9.figshare.27992417.v2 aligned using CNBH-10 m Wu (2023) '
    'https://doi.org/10.5281/zenodo.7923866. Land cover derived from WorldCover v200 '
    '© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) '
    'processed by ESA WorldCover consortium https://doi.org/10.5281/zenodo.7254221. '
    'CC BY 4.0 https://creativecommons.org/licenses/by/4.0/ . '
    'See docs/pidu/urban-context.md and data/pidu/survey/urban-context*.json.gz for layers.'
)


def layers():
    def read(suffix):
        with gzip.open(DATA / ('urban-context' + suffix + '.json.gz'), 'rt', encoding='utf-8') as f:
            return json.load(f)
    osm, cc = read(''), read('.cc')
    for index, distance in osm['cmab_draw']:
        key, use, count, h, _, poly = cc['buildings'][index]
        osm['buildings'].append((key, use, count, h, distance, poly))
    cover = cc['cover']
    assert cover['origin'] == [-EXTENT, -EXTENT] and cover['step'] == 10
    raster = np.frombuffer(''.join(cover['rows']).encode('ascii'), 'u1').reshape(600, 600) - 48
    return osm, raster


def _texture(name, rgb, clamp=False):
    """Store an authored procedural sRGB array and its UVs in blend AND GLB."""
    m = material(name, '#ffffff', .87)
    h, w, _ = rgb.shape
    img = bpy.data.images.new(name + '.png', width=w, height=h, alpha=False)
    rgba = np.ones((h,w,4), 'f')
    rgba[:,:,:3] = np.clip(rgb, 0, 255) / 255.
    img.pixels.foreach_set(rgba.ravel())
    img.update()
    img.pack()
    tex = m.node_tree.nodes.new('ShaderNodeTexImage')
    tex.location = (-420, 370)
    tex.image = img
    tex.extension = 'EXTEND' if clamp else 'REPEAT'
    node = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    m.node_tree.links.new(tex.outputs[0], node.inputs['Base Color'])
    return m


def _base(plan, col, cover, lod):
    # 10 m thematic classes, not imagery. Mix across cell boundaries, keep
    # cultivated plots more variegated than the hard standing. South is row 0.
    colors = np.array([[127,131,120], [72,90,54], [98,111,66], [119,133,75],
                       [130,137,71], [143,142,136], [158,144,118], [173,174,164],
                       [78,99,95], [86,114,69]], dtype='f')
    rng = np.random.default_rng(48131)
    rgb = colors[cover]
    for axis in (0,1):
        rgb = .62*rgb + .19*(np.roll(rgb, 1, axis) + np.roll(rgb, -1, axis))
    harvest = rng.standard_normal((120,150), dtype='f').repeat(5,0).repeat(4,1)
    rgb += (np.where(cover == 4, .082, .026)*harvest +
            .041*rng.standard_normal((600,600), dtype='f'))[:,:,None]*rgb
    ground = _texture('District · 地表分类 10m', rgb, clamp=True)
    b = Kit('成都平原 · 近郊地表底板', col, lod=lod)
    bank = [point for ring in plan['shore'] for point in ring]
    x0, y0 = np.min(bank,axis=0)[:2] - 8.
    x1, y1 = np.max(bank,axis=0)[:2] + 8.
    e = EXTENT
    # Suppress the base under the actual lake bed. No plane crosses the water.
    for a,c,x,y in ((-e,-e,e,y0), (-e,y1,e,e), (-e,y0,x0,y1), (x1,y0,e,y1)):
        xy = [(a,c),(x,c),(x,y),(a,y)]
        b.print_uv[len(b.f)] = [(u/(2*e)+.5, v/(2*e)+.5) for u,v in xy]
        b.face([(u,v,-.16) for u,v in xy],ground)
    # No geometry claims beyond the six kilometre square, only a ground
    # datum below the lake and a muted continuation under the horizon mist.
    b.define('District · 天际地色','#898d7b',.98)
    b.face([(-9800,-9800,-3.42),(9800,-9800,-3.42),(9800,9800,-3.42),(-9800,9800,-3.42)],
           'District · 天际地色')
    b.flush()


def _façade(index):
    # Mipmapped bay variation for apartment blocks outside the walking area.
    # Mortar runs, parapet shadows, frame, sill, jambs, folded blinds and
    # laundry tones are typological assumptions, never a camera projection.
    rng = np.random.default_rng(6119+index)
    facade = np.array(((188,178,165), (184,186,183), (181,170,155), (168,166,157))[index])
    rgb = np.zeros((256,256,3), 'f') + facade
    rgb += rng.normal(0, 3.4, (256,256,1))
    for r in range(0,256,32):
        rgb[r:r+2] *= .825
        for c in range(0,256,32):
            x = c + (5,7,6,8)[index]
            y = r+7
            w = (22,18,20,16)[index]
            rgb[r:r+32,c:c+32] *= 1+rng.uniform(-.024,.034)
            rgb[y:y+19,x:x+w] = [68,69,70]
            rgb[y-2:y,x-1:x+w+1] *= .57
            rgb[y:y+1,x-1:x+w+1] = facade*1.12
            for s in (0,1):
                left = x+1 + s*(w//2)
                pane = rgb[y+1:y+18, left:left+w//2-2]
                pane[:] = np.array([81,95,101])*rng.uniform(.63,1.46)
                if rng.random()<.45:
                    pane[:rng.integers(4,18)] = facade*rng.uniform(.58,.91)
                pane[12:13] *= .67
                pane[-2:] *= .56
    return _texture('District · 远景窗格 %d' % index,rgb)


def _buildings(col, lod, ctx):
    walls = [material('pd_city_%d'%i,c,.8) for i,c in enumerate(
        ('#c4b8aa','#b5b7b8','#c5bdaf','#b59f94','#b8bdb7','#c4b69f'))]
    roofs = [material(k,c,.84) for k,c in (
        ('pd_city_roof','#7d8080'),('District · 旧屋顶','#8a847c'),
        ('District · 金属顶','#72828b'),('District · 低层瓦顶','#88655a'))]
    detail = [material('pd_city_parapet','#9a9892',.82),material('pd_city_base','#85827f',.84),
              material('pd_city_win','#445562',.24,.29)]
    bays = [_façade(i) for i in range(4)]
    tiles = defaultdict(list)
    for data in ctx['buildings']:
        key,use,levels,h,dist,ring = data
        if lod==2 and h<12 and dist>580 and abs(_signed_area2(ring)) < 440:
            continue
        x, y = ring[0]
        step = 1500 if lod==2 else 750
        tiles[(floor(x/step),floor(y/step))].append(data)
    count = near = 0
    for tile in sorted(tiles):
        b = Kit('郫都城区 · 街坊 %+d %+d' % tile,col,lod=lod)
        sources = []
        for key,use,levels,h,dist,ring in tiles[tile]:
            rng = Random(key & 0xffffffff)
            industrial = use in {'industrial','warehouse','factory'}
            roof = roofs[2 if industrial and rng.random()<.45 else
                         3 if h<10 and rng.random()<.18 else rng.randint(0,1)]
            wall = walls[rng.randrange(len(walls))]
            base = float(ctx.get('building_min_levels',{}).get(str(key),0)) * (h-1.1)/max(1,levels)
            z0 = min(h-.8,base) if base>0 else -.24
            if key in (605620012,941476085):
                # Toll canopies. The clearance is an estimate, not a survey.
                h, z0 = 6.1,5.35
            if dist < (184 if lod==2 else 430) and z0<0:
                _extrude_city_building(b,ring,z0,h,dist,wall,roof,*detail,lod,rng)
                near+=1
            else:
                pts, tris = _triangulate_ring(ring)
                if not tris:
                    raise ValueError('Invalid envelope %r' % (key,))
                b.mesh([(x,y,h) for x,y in pts],tris,roof)
                if z0>0:
                    b.mesh([(x,y,z0) for x,y in pts], [tuple(reversed(t)) for t in tris],detail[1])
                finish = bays[rng.randrange(len(bays))]
                pitch = rng.uniform(3.15,4.32)
                stories = max(1,levels or round(h/3.16))
                for a,c in zip(pts,pts[1:]+pts[:1]):
                    length = hypot(c[0]-a[0],c[1]-a[1])
                    windowed = not industrial and length>2.47 and h-z0>4.6
                    if windowed:
                        u,v = rng.randrange(8)/8, rng.randrange(8)/8
                        r = u+max(1,round(length/pitch))*.125
                        t = v+max(1,round(stories*(h-z0)/h))*.125
                        b.print_uv[len(b.f)] = [(u,v),(r,v),(r,t),(u,t)]
                    b.face([(*a,z0),(*c,z0),(*c,h),(*a,h)],finish if windowed else wall)
            count += 1
            sources.append(key)
        block=b.flush()
        block['footprints'] = len(sources)
        block['source_ids'] = ','.join(map(str,sources))
        block['sources'] = 'OSM (+), CMAB (−). Heights, facade details and roof treatment partly inferred.'
    return count, near


class Occupied:
    """2.5 m scratch mask for pruning inferred stands. Not stored in the model."""
    def __init__(self):
        self.a = np.zeros((2400,2400),bool)

    def block(self, poly):
        # Scanline parity also handles concave footprints. Mark boundary
        # pixels explicitly so subpixel rail and path segments aren't lost.
        rows = defaultdict(list)
        for (x0,y0),(x1,y1) in zip(poly,poly[1:]+poly[:1]):
            x0,y0,x1,y1 = (v/2.5+1199.5 for v in (x0,y0,x1,y1))
            if y0>y1:
                x0,x1,y0,y1 = x1,x0,y1,y0
            if 0<=round(y0)<2400:
                self.a[round(y0),max(0,round(x0)):min(2400,round(x0)+1)] = True
            if y1-y0 < 1.e-6:
                if 0<=round(y0)<2400:
                    self.a[round(y0),max(0,round(min(x0,x1))):min(2400,round(max(x0,x1))+1)] = True
                continue
            step = (x1-x0)/(y1-y0)
            for r in range(max(0,ceil(y0)),min(2400,ceil(y1))):
                rows[r].append(x0+step*(r-y0))
        for row, spans in rows.items():
            spans.sort()
            for left,right in zip(spans[::2],spans[1::2]):
                self.a[row,max(0,floor(left)):min(2400,ceil(right)+1)] = True

    def dilate(self, radius):
        # Axis-aligned radius with occupied outside edges.
        for axis in (0,1):
            for _ in range(radius):
                self.a |= np.roll(self.a,1,axis)|np.roll(self.a,-1,axis)


def _infrastructure(col,lod,ctx,occupied):
    b = Kit('郫都城区 · 市政路网', col, lod=lod)
    asphalt = b.define('pd_city_road','#595b5a',.81)
    trail = b.define('District · 人行与非机动车道','#a69f95',.83)
    shoulder = b.define('District · 路肩','#97948c',.84)
    ballast = b.define('District · 道床','#726e67',.86)
    stripe = b.define('District · 道边线','#b8b8ac',.76)
    water = Kit('郫都城区 · 周边水系', col, lod=lod)
    streams = water.define('District · 城区河道','#425f57',.25,.13)
    for ring in ctx['water']:
        occupied.block(ring)
        pts,tris = _triangulate_ring(ring)
        if not tris:
            raise ValueError('Cannot triangulate district water')
        water.mesh([(x,y,.004) for x,y in pts],tris,streams)
    water.flush()
    bridges=set(ctx.get('bridge_ids',()))
    for group,mat,level in (('paths',trail,.012),('roads',asphalt,.028),('rail',ballast,.043)):
        for key,width,kind,points in ctx[group]:
            w = width/2
            if len(points)<2:
                continue
            # Unit-offset miter joins, capped on reversals and tight bends.
            normals=[]
            for (x,y),(a,c) in zip(points,points[1:]):
                d=max(1.e-7,hypot(x-a,y-c))
                normals.append(((y-c)/d,(a-x)/d))
            ends = [normals[0]]
            for (u,v),(s,t) in zip(normals,normals[1:]):
                k=1/max(.72,1+u*s+v*t)
                ends.append(((u+s)*k,(v+t)*k))
            ends.append(normals[-1])
            z = level + (.036 if key in bridges else 0.)
            trunk = kind in ('motorway','trunk','primary','secondary')
            for (x,y),(a,c),(u,v),(s,t) in zip(points,points[1:],ends,ends[1:]):
                def strip(left,right,h,surf):
                    ring=[(x+u*left,y+v*left),(a+s*left,c+t*left),
                          (a+s*right,c+t*right),(x+u*right,y+v*right)]
                    b.face([(px,py,h) for px,py in ring],surf)
                    return ring
                occupied.block(strip(-w,w,z,mat))
                if trunk or (group=='roads' and not lod and width>=6):
                    for side in (-w,w):
                        strip(side-.38,side+.38,z+.004,shoulder)
                        if not lod:
                            strip(side*.85-.068,side*.85+.068,z+.009,stripe)
                if group=='rail':
                    for side in (-.718,.718):
                        strip(side-.052,side+.052,z+.015,'steel')
    b.flush()


def _web_crowns(col, xyz, scale, rot, ids):
    # A handful of asymmetric shared 3D canopies with vertex colours. Do
    # not introduce one draw per material per tree. Older GLB clients can
    # reuse the meshes without implementing any custom nodes.
    stock=[]
    m=material('District · 树色','#ffffff',.92)
    bsdf = next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    attr=m.node_tree.nodes.new('ShaderNodeVertexColor')
    attr.layer_name='Color'
    m.node_tree.links.new(attr.outputs['Color'],bsdf.inputs['Base Color'])
    for i in range(4):
        b=Kit('城外复层林 · 母本',col,lod=2,uv=False)
        rng=Random(i+182)
        b.cylinder((0,0,2.2),.19,4.9,m,n=5,r2=.09)
        stem=len(b.v)
        for j in range(4):
            a=tau*j/3+.31
            r=0 if j==3 else rng.uniform(.83,1.65)
            b.sphere((cos(a)*r,sin(a)*r,7.3 if j==3 else rng.uniform(4.,5.6)),
                     (2.42,2.22,rng.uniform(2.1,3.3)),m,n=6,rings=3)
        obj=b.flush()
        mesh=obj.data
        mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),bool))
        ca=mesh.color_attributes.new(name='Color',type='BYTE_COLOR',domain='POINT')
        for j,pt in enumerate(mesh.vertices):
            shade=.54+.62*pt.co.z/10 if j>=stem else 1.
            if j>=stem:
                pt.co.x+=rng.uniform(-.64,.64)
                pt.co.y+=rng.uniform(-.54,.54)
                pt.co.z+=rng.uniform(-.48,.48)
            rgb=[.065,.049,.031] if j<stem else [.055+i*.013,.108+i*.012,.037+i*.004]
            ca.data[j].color=tuple(shade*c for c in rgb)+(1.,)
        mesh.update()
        stock.append(mesh)
        bpy.data.objects.remove(obj,do_unlink=True)
    for p,sz,r,s in zip(xyz,scale,rot,ids):
        ob=bpy.data.objects.new('郫都近郊林',stock[s%4])
        ob.location=p
        ob.scale=sz
        ob.rotation_euler=r
        col.objects.link(ob)


def _woods(col,lod,cover,occupied):
    # Irregular stand centres inside observed wooded cells, never on campus
    # or on the clipped transport and building polygons. Reuse the detailed
    # tree library, without importing Yibin placements/elevations into Pidu.
    rng=np.random.default_rng(910785)
    rows,cols=np.nonzero(cover==1)
    x=(cols+.5)*10-EXTENT+rng.uniform(-4.9,4.9,len(cols))
    y=(rows+.5)*10-EXTENT+rng.uniform(-4.9,4.9,len(rows))
    live=~occupied.a[((y+EXTENT)/2.5).astype('i'),((x+EXTENT)/2.5).astype('i')]
    if lod==2:
        live &= rng.random(len(rows)) < .021+.47*np.exp(-np.maximum(0,np.hypot(x,y)-480)/450)
    elif lod:
        live &= rng.random(len(rows)) < .68
    x,y=x[live],y[live]
    count=len(x)
    z=np.full(count,-.182)
    xyz=np.column_stack((x,y,z))
    f=rng.uniform(.87,1.53,count)
    scale=rng.uniform(.84,1.11,(count,3))*f[:,None]
    rot=np.column_stack((rng.uniform(-.03,.03,(count,2)),rng.uniform(0,tau,count)))
    ids=rng.integers(0,12,count)
    if lod==2:
        _web_crowns(col,xyz,scale,rot,ids)
    else:
        from yibin_ridge_canopy import Crown
        from yibin_ridge_wood import _instances
        stock=bpy.data.collections.new('郫都 · 林缘树种')
        for i in range(12):
            name='林盘 · 树形 %02d' % i
            mesh=Crown(('upright','spreading','forked','flush')[i%4],7859+93*i).build(name)
            stock.objects.link(bpy.data.objects.new(name,mesh))
        _instances(col,'郫都 · 校外防护林与林盘（推定）',stock,(xyz,scale,rot,ids))
    return count


def build_context(plan,col,lod):
    ctx,cover=layers()
    scene=bpy.context.scene
    scene['cover']=CREDITS
    _base(plan,col,cover,lod)
    count,near=_buildings(col,lod,ctx)
    blocked=Occupied()
    blocked.block(plan['outline'])
    blocked.dilate(28)
    for row in ctx['buildings']:
        blocked.block(row[-1])
    _infrastructure(col,lod,ctx,blocked)
    blocked.dilate(2)
    trees=_woods(col,lod,cover,blocked)
    summary={'footprints':count,'near':near,'inferredTrees':trees,
             **{k:len(ctx[k]) for k in ('roads','paths','rail','water')}}
    scene['district']=json.dumps(summary)
    print('PIDU • district',summary,flush=True)
    return summary
