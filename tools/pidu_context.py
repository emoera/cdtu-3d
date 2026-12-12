"""Derive Pidu background massing and streets from local OSM XML, without user tags."""
from pathlib import Path
import hashlib, json, sys, xml.etree.ElementTree as ET
import numpy as np
from pyproj import Transformer
import shapely as sh
from shapely.geometry import LineString, Polygon, box
from shapely.geometry.polygon import orient

OUT=Path(__file__).resolve().parents[1]/'data/pidu/context.json'
CRS='+proj=aeqd +lat_0=30.7902409 +lon_0=103.8842376 +datum=WGS84 +units=m'
xy=Transformer.from_crs('EPSG:4326',CRS,always_xy=True).transform
widths={'primary':8.2,'secondary':7.6,'tertiary':7.2,'residential':5.6,'unclassified':5.5,'primary_link':4.8,'secondary_link':4.5,'service':4.1}
def flatten(g):
    if hasattr(g,'geoms'):
        for sub in g.geoms:yield from flatten(sub)
    elif not g.is_empty:yield g
def pairs(ring):return [[round(x,2),round(y,2)] for x,y in ring.coords]
def compile_map(f):
    doc=ET.parse(f)
    nodes={int(n.get('id')):(float(n.get('lon')),float(n.get('lat'))) for n in doc.findall('node')}
    points=dict(zip(nodes,zip(*xy(*zip(*nodes.values())))))
    ways={}
    for w in doc.findall('way'):
        ps=[points[int(n.get('ref'))] for n in w.findall('nd')]
        tags={t.get('k'):t.get('v') for t in w.findall('tag')}
        ways[int(w.get('id'))]=ps,tags
    boundary=Polygon(ways[430133627][0])
    region=boundary.buffer(900).intersection(box(-1440,-1340,1410,1290))
    masses=[];roads=[];water=[]
    for i,(ps,t) in ways.items():
        use=t.get('building')
        way=t.get('highway')
        if use and use!='no' and len(ps)>3 and ps[0]==ps[-1]:
            footprint=Polygon(ps).buffer(0)
            if not region.intersects(footprint) or boundary.intersects(footprint):continue
            floors=t.get('building:levels','')
            n=int(floors) if floors.isdecimal() and int(floors)>0 else 0
            default={'industrial':2,'retail':2,'school':5,'residential':7,'house':3}
            floor=5.4 if use=='industrial' else 3.75 if use in ('school','retail','commercial') else 3.08
            h=round((n or default.get(use,4))*floor+1.1,1)
            for p in flatten(footprint.simplify(.36)):
                if isinstance(p,Polygon) and p.area>16:
                    masses.append([i,use,n,h,round(p.distance(boundary)),pairs(orient(p).exterior)[:-1]])
        if way in widths and t.get('tunnel')!='yes':
            line=LineString(ps)
            if not region.intersects(line) or line.within(boundary.buffer(1)):continue
            w=widths[way]
            if t.get('lanes','').isdecimal():w=max(w,min(22.,int(t['lanes'])*3.45+1))
            for g in flatten(line.intersection(region).difference(boundary.buffer(.22)).simplify(.35)):
                if isinstance(g,LineString) and g.length>2:roads.append([i,w,way,pairs(g)])
        if t.get('natural')=='water' and ps[0]==ps[-1] and len(ps)>3:
            for g in flatten(Polygon(ps).buffer(0).intersection(region).difference(boundary.buffer(1)).simplify(.7)):
                if isinstance(g,Polygon) and g.area>60:water.append(pairs(orient(g).exterior)[:-1])
    data={'source':'© OpenStreetMap contributors, ODbL 1.0. https://www.openstreetmap.org/copyright',
          'bbox':[103.869,30.778,103.899,30.802],'date':'2026-12-12',
          'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'crs':CRS,
          'buildings':masses,'roads':roads,'water':water}
    OUT.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n')
    print('Buildings',len(masses),'with floor counts',sum(m[2]>0 for m in masses),'streets',len(roads),'water',len(water))
if __name__=='__main__':compile_map(Path(sys.argv[1]))
