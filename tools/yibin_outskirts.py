"""Yibin off-campus context. Input: a local OSM API map XML, never distributed.
Run after tools/plan_yibin.py. This only writes survey/outskirts.json.
"""
from pathlib import Path
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from math import hypot, radians, sin, cos
from random import Random

import numpy as np
import shapely as sh
from pyproj import Transformer
from shapely.affinity import rotate
from shapely.geometry import Point, Polygon, LineString, box

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/yibin'
SOURCE = DATA / 'survey'
CRS = '+proj=aeqd +lat_0=28.8321458 +lon_0=104.6910081 +datum=WGS84 +units=m +no_defs'
WINDOW = box(-1525, -1650, 1540, 1450)
WIDTH = dict(primary=12, secondary=12.5, tertiary=8, residential=5.6, service=4.5,
             unclassified=6.5, construction=12.2, footway=2.8, path=2.1)
SEED = 849081801


def parts(g):
    if hasattr(g, 'geoms'):
        for j in g.geoms:
            yield from parts(j)
    elif not g.is_empty:
        yield g


def coords(seq):
    return [[round(x, 2), round(y, 2)] for x, y in seq]


def hard_surface(g):
    # Split along the change of grade so triangles do not bridge the kink.
    out = []
    for bb in (box(-3000, -600, 3000, 3000), box(-3000, -3000, 3000, -600)):
        side = sh.set_precision(g.intersection(bb), .02)
        for t in sh.constrained_delaunay_triangles(side).geoms:
            if t.area > .01:
                out.append(coords(sh.orient_polygons(t).exterior.coords[:3]))
    return out


def load_osm(xml):
    root = ET.parse(xml)
    trans = Transformer.from_crs(4326, CRS, always_xy=True)
    xy = {n.get('id'): trans.transform(float(n.get('lon')), float(n.get('lat')))
          for n in root.findall('node')}
    ways = {}
    for w in root.findall('way'):
        p = LineString([xy[n.get('ref')] for n in w.findall('nd')])
        if p.intersects(WINDOW):
            tags = {t.get('k'):t.get('v') for t in w.findall('tag')}
            ways[int(w.get('id'))] = (tags, p)
    return xy, ways


def generate(xml):
    plan = json.loads((DATA / 'site.json').read_text())
    cover = json.loads((SOURCE / 'landcover.json').read_text())
    existing = json.loads((SOURCE / 'context_m.geojson').read_text())['features']
    campus = Polygon(plan['outline'])
    xy, ways = load_osm(xml)
    streets, blocks, streams, fields, paths = [], [], [], [], []
    axes = []
    rng = Random(SEED)
    result = dict(
        osm='© OpenStreetMap contributors, https://www.openstreetmap.org/copyright, ODbL 1.0',
        builtup=cover['credit'] + ' ' + cover['license'],
        elevation=json.loads((SOURCE/'dsm.json').read_text())['attribution'],
        crs=CRS, sha256=hashlib.sha256(xml.read_bytes()).hexdigest(),
        stop=coords([xy['12407592405']])[0])
    for ident, (tags, line) in sorted(ways.items()):
        if line.distance(campus) < 2 and ident not in (723631024, 860266822, 1237724621, 1237724622, 1493016113, 1574360284):
            continue
        if 'building' in tags and line.is_closed:
            g = Polygon(line).buffer(0)
            if g.area > 160 and WINDOW.contains(g.centroid):
                blocks.append((ident, tags['building'], g))
        if tags.get('natural') == 'water' and line.is_closed and ident != 685186241:
            streams.append(Polygon(line).buffer(0).intersection(WINDOW))
        if tags.get('leisure') in ('pitch', 'track') and line.is_closed:
            fields.append((ident, tags.get('sport', tags['leisure']), Polygon(line)))
        kind = tags.get('highway')
        if kind not in WIDTH:
            continue
        for l in parts(line.intersection(WINDOW)):
            if l.length < 2:
                continue
            if ident in (1493016112, 1493016113, 1574360284):
                for trail in parts(l.difference(campus.buffer(32))):
                    if trail.length > 16:
                        paths.append(coords(trail.segmentize(3).coords))
                continue
            if l.bounds[3] > 690 and kind != 'construction':
                continue
            # Rural roads in the foothills may clip an OSM campus boundary.
            if ident == 1157152274 or (l.bounds[1] > 525 and l.bounds[0] > 900):
                continue
            w = WIDTH[kind]
            streets.append(l.buffer(w/2, quad_segs=4))
            axes.append([ident, kind, w, coords(l.coords)])
    # The institute is mapped as one university parcel, without individual walls.
    # Approximate the two courtyards by offsetting from the two street edges.
    institute = Polygon(ways[1237724624][1])
    additions = []

    def add(x, y, w, d, a, kind):
        q = rotate(box(x-w/2, y-d/2, x+w/2, y+d/2), a, (x, y))
        additions.append((-len(additions)-1, kind, q))

    # Two courts, a service wing, and short blocks north of the cross street.
    for x, y, w, d in [(557,-26,27,121), (658,-59,22,98), (610,-96,84,21),
                       (625,-8,42,27), (713,-51,62,20), (705,-106,64,18),
                       (724,-79,17,40), (579,193,71,24), (652,165,56,20),
                       (648,239,80,23), (718,213,46,19), (588,261,22,43)]:
        add(x, y, w, d, -20.6, 'court')
    # The blue and grey roofs on the east bank follow two different
    # alignments. The local grid matches the site fence in yibin_east_bank.
    def roof(u,v,w,d):
        a=radians(-20.)
        add(512+u*cos(a)-v*sin(a),-211+u*sin(a)+v*cos(a),w,d,-20,'shed')
    for u,v,w,d in ((-65.8,.2,7.5,28.9),(-57.2,1.1,7.5,27.8),
                    (-46.6,-.5,8.1,29.6),(-16.,2.2,8.3,26.4)):
        roof(u,v,w,d)
    # Maintain existing IDs -17 to -20 across the valley.
    for x, y, w, d, a in [(79,-329,47,13,-42), (103,-347,27,10,-42),
                          (-44,-623,48,13,46),(-77,-603,43,12,46)]:
        add(x, y, w, d, a, 'shed')
    for u,v,w,d in ((-2.3,1.2,7.48,29.1),(8.4,.5,8.32,29.7),
                    (-52.9,-26.7,69.8,9.88),(-2.1,-26.5,29.6,9.8)):
        roof(u,v,w,d)
    street = sh.union_all(streets).buffer(0)
    # The mapped stream continues through a gap between two full pond polygons.
    gap = ways[1231620461][1].intersection(box(405,-671,545,-412))
    streams.append(gap.buffer(4.25))
    water = sh.union_all(streams).difference(street.buffer(3)).simplify(1.4)
    old = sh.union_all([LineString(f['geometry']['coordinates']).buffer(
        (6.25 if f['properties']['highway']=='secondary' else 4), quad_segs=5)
        for f in existing])
    # Footprints of the current site are kept intact, including road rounds.
    denied = sh.union_all([street.buffer(3), campus.buffer(25), water.buffer(6), old.buffer(4)])
    for ident, kind, g in additions:
        if g.intersects(denied) or any(g.intersection(other).area > 3 for _, _, other in blocks):
            continue
        blocks.append((ident, kind, g))
    # A tagged layer=1 block overlaps both of its neighbours. Keep its joint
    # intact, but end the raised bridge exactly at the lower walls.
    neighbours = sh.union_all([g for ident,kind,g in blocks if ident in (1280201973,1280201975)])
    blocks = [(i,'link',max(parts(g.difference(neighbours.buffer(.03,join_style=2))),key=lambda q:q.area).simplify(.1))
              if i == 1280201974 else (i,kind,g) for i,kind,g in blocks]
    mass = sh.union_all([g for _, _, g in blocks])
    sports = sh.union_all([g for _, _, g in fields]+[
        LineString([(520,-795),(520,-881)]).buffer(46)])
    fields = [(i,k,g)for i,k,g in fields if g.is_valid]
    street = street.difference(mass.buffer(1.25)).difference(campus.buffer(2))
    # New pavement stays clear of the five streets already in the scene.
    outer = street.difference(old.buffer(2.33))
    streetside = (street.buffer(2,quad_segs=2).difference(street)
                  .difference(old.buffer(2.36)).difference(mass.buffer(.12)))
    built = sh.union_all([mass, sports, street, old, water, institute])
    grade = built.buffer(4).simplify(.8)
    y, x = np.mgrid[-3000:3001:30, -3000:3001:30]
    pts = sh.points(x, y)
    original = np.array(plan['relief']['z'])
    dist = sh.distance(pts, grade)
    ease = np.clip((dist-45)/96, 0, 1)
    z = np.minimum(0, (y+600)*.008)
    smoothed = np.round(z+(original-z)*ease**2*(3-2*ease), 3)
    changed = np.argwhere(abs(smoothed-original)>.0001)
    result['grade'] = [[int(i),int(j),float(smoothed[i,j])] for i,j in changed]
    # The exterior mask covers water and buildings as well as the pavement.
    denied = sh.union_all([built.buffer(3.1), campus.buffer(72), old.buffer(4)])
    houses = []
    cells = [(i*10-3000,j*10-3000) for j,row in enumerate(cover['rows'])
             for i,c in enumerate(row) if c=='5' and 420<np.hypot(i-300,j-300)*10<1500]
    rng.shuffle(cells)
    sh.prepare(denied)
    for cx,cy in cells:
        if len(houses) >= 135:
            break
        if (-900<cx<850 and cy<380) or cy < -720 or cx>1300:
            continue
        x0, y0 = cx+rng.uniform(-2,2),cy+rng.uniform(-2,2)
        w, d, a = rng.uniform(10,21),rng.uniform(7,12.5),rng.uniform(-89,89)
        ix,iy = round(x0/30)+100,round(y0/30)+100
        patch = smoothed[iy-1:iy+2,ix-1:ix+2]
        if np.ptp(patch)>22 or patch[1,1]>225:
            continue
        pad = rotate(box(x0-w/2,y0-d/2,x0+w/2,y0+d/2), a, (x0,y0))
        if denied.intersects(pad.buffer(6)) or any(q.distance(pad)<5 for q in houses):
            continue
        if any(LineString(p).distance(pad)<5 for p in paths):
            continue
        houses.append(pad)
        blocks.append((-1001-len(houses), 'hamlet', pad))
    # Avoidance query uses rows of occupied 1 m grid cells, not Shapely in Blender.
    avoid = sh.union_all([mass, *houses, sports, street.buffer(1.8), old.buffer(2.2),
                          water, *[LineString(p).buffer(2) for p in paths]]).buffer(2.2)
    rows = {}
    # Scan each polygon ring once. The even-odd sweep preserves courtyards.
    for shape in parts(avoid):
        crossings = {}
        for ring in [shape.exterior,*shape.interiors]:
            for (x1,y1),(x2,y2) in zip(ring.coords,ring.coords[1:]):
                if y1>y2:
                    x1,x2,y1,y2=x2,x1,y2,y1
                for row in range(int(np.ceil(y1)),int(np.ceil(y2))):
                    crossings.setdefault(row,[]).append(x1+(x2-x1)*(row-y1)/(y2-y1))
        for row,values in crossings.items():
            values.sort()
            for left,right in zip(values[::2],values[1::2]):
                rows.setdefault(row,[]).append([int(np.floor(left)),int(np.ceil(right))])
    for spans in rows.values():
        spans.sort()
    result['pylons'] = [[-552,150,31],[-427,305,30],[-313,462,31]]
    # Keep a clear utility corridor on the hillside. Prune from the woodland
    # mask without changing the topography or disturbing central planting.
    for a,b in zip(result['pylons'],result['pylons'][1:]):
        for y0 in range(a[1],b[1]+1):
            x0=round(a[0]+(b[0]-a[0])*(y0-a[1])/(b[1]-a[1]))
            rows.setdefault(y0,[]).append([x0-10,x0+10])
            rows[y0].sort()
    result['avoid'] = rows
    result['blocks'] = [[i,kind,coords(g.exterior.coords[:-1]),hard_surface(g)]
                        for i,kind,g in blocks]
    result['inferences'] = {
        'negative_id': 'Illustrative building masses. No footprint survey.',
        'positive_id': 'OSM way plan; exterior details, materials and heights estimated.',
        'pylons': 'Y21, 2023-04-26, image rays over the smoothed DSM. Depth uncertain.',
        'grade': 'Approximate slope and local fill. Not a surveyed road profile.'}
    result['fields'] = [[i,k,coords(g.exterior.coords[:-1])] for i,k,g in fields]
    result['streams'] = hard_surface(water)
    result['waterlines'] = [coords(g.exterior.coords) for g in parts(water) if g.area>400]
    result['paths'] = paths
    result['axes'] = axes
    # Ramp over the civil road's previous half-round terminal kerb. Avoid
    # superimposing a second cap at any end that has no continuing street.
    transitions=[]
    for f in existing:
        src=f['geometry']['coordinates']
        for a,b in ((src[1],src[0]),(src[-2],src[-1])):
            dx,dy=b[0]-a[0],b[1]-a[1]
            delta=hypot(dx,dy)
            if delta<1:
                continue
            tx,ty=dx/delta,dy/delta
            v=Point(b[0]+12*tx,b[1]+12*ty)
            if outer.distance(v)<1 and (b[1]<-520 or b[0]>480):
                transitions.append([round(b[0],3),round(b[1],3),round(tx,6),round(ty,6),
                                    12.5 if f['properties']['highway']=='secondary' else 8])
    result['transitions']=transitions
    result['roads'] = hard_surface(outer)
    result['walks'] = hard_surface(streetside)
    result['existing'] = [[f['properties']['osm_id'], coords(f['geometry']['coordinates'])]
                          for f in existing]
    # Narrow concrete perimeter, service courts and institutional entrances.
    boundary = institute.buffer(-12)
    edge = boundary.difference(boundary.buffer(-6.5))
    yards = sh.union_all([mass.buffer(5),edge])
    trees = []
    # Distinct street rows, the stop and the primary entrance are kept clear.
    planting = Random(12407592405)
    internal = sh.union_all([Polygon([surface['v'][j] for j in face])
                             for surface in plan['surfaces']
                             if surface['mat'] in ('asphalt','paving','kerb')
                             for face in surface['f']])
    forbidden = sh.union_all([campus.buffer(.45),internal.buffer(.95),water.buffer(2)])
    sh.prepare(forbidden)
    for ident,kind,w,line in axes:
        if ident not in (723631024,860266822,1237724621,1237724622):
            continue
        l = LineString(line)
        verge = l.offset_curve(-w/2-4.6)
        for pos in range(10,int(verge.length)-6,12):
            q = verge.interpolate(pos+planting.uniform(-1.2,1.2))
            if abs(q.x)>750 or q.y< -740 or planting.random() < .14:
                continue
            if min(q.distance(Point(x,y)) for x,y in
                   [(412,-94),(511,134),(255,-412),(383,-207)]) < 31:
                continue
            if forbidden.contains(q) or q.distance(mass)<7 or q.distance(street)<3 or q.distance(old)<3:
                continue
            if any(hypot(q.x-u,q.y-v)<6 for u,v in trees):
                continue
            if any(hypot(q.x-u,q.y-v)<5 for tag,u,v,*_ in plan['props']
                   if tag in ('camphor','ginkgo','sapling','plum','willow','lamp')):
                continue
            trees.append([q.x,q.y])
    result['trees'] = coords(trees)
    for x0,y0 in trees:
        for row in range(round(y0)-4,round(y0)+5):
            rows.setdefault(row,[]).append([round(x0)-4,round(x0)+4])
            rows[row].sort()
    result['yards'] = hard_surface(yards.difference(street.buffer(2.1)).difference(water))
    print('Outskirts',len([i for i,k,p in blocks if i>0]),'OSM',len(houses),'hamlets',
          'additional ids',[i for i,k,g in blocks if -1000<i<0])
    print({k:len(v)for k,v in result.items() if isinstance(v, (dict,list))})
    temporary = SOURCE/'outskirts.json.tmp'
    with temporary.open('w') as f:
        json.dump(result,f,ensure_ascii=False,separators=(',',':'))
        f.write('\n')
    temporary.replace(SOURCE/'outskirts.json')


if __name__ == '__main__':
    generate(Path(sys.argv[1]))
