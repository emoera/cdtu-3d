"""Y48: independent ground-control fit, campus fit and traffic clearance in metres."""
from pathlib import Path
import json
import sys

import numpy as np
from pyproj import Transformer
from shapely.geometry import LineString, Polygon, shape
from shapely.ops import unary_union

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT / 'src'))
import yibin_training_site as model  # noqa: E402

SURVEY=ROOT / 'data/yibin/survey'
refs=json.loads((SURVEY / 'training-fit.json').read_text())
src=json.loads((SURVEY / 'campus_m.geojson').read_text())
raw={f['properties']['osm_id']:shape(f['geometry']) for f in src['features']}
survey=refs['image']
transform=Transformer.from_crs('EPSG:4326','EPSG:3857',always_xy=True)
back=Transformer.from_crs('EPSG:3857',src['coordinate_frame'],always_xy=True)
a,b,c,d=survey['bbox_4326']
low,top=np.array(transform.transform(a,b)),np.array(transform.transform(c,d))
size=np.array(survey['size_px'])
scale=max((top-low)/size)*np.array([1,-1])


def project(uv):
    points=(np.asarray(uv)-size/2)*scale+(low+top)/2
    return np.array(back.transform(*points.T)).T


def rms(vectors):
    return np.sqrt(np.mean(np.sum(np.square(vectors),axis=-1)))


def main():
    controls=refs['external']['controls']
    assert len(controls)==16
    def site(ctrl):
        poly,idx=raw[ctrl['way']],ctrl['vertex']
        if idx is None:
            return poly.centroid.coords[0]
        return (poly.exterior if poly.geom_type=='Polygon' else poly).coords[idx]
    difference=np.array([site(row) for row in controls])-project([row['observed_px'] for row in controls])
    shift=difference.mean(0)
    print('16 external controls. XY shift, residual RMS (m)',shift.round(3),rms(difference-shift).round(3))
    assert np.linalg.norm(shift)<.4
    x=np.array([p['local_m'] for p in refs['pairs']])
    y=project([p['px'] for p in refs['pairs']])
    assert np.allclose(y,[p['projected_m'] for p in refs['pairs']],rtol=0,atol=1e-5)
    u,_,v=np.linalg.svd((x-x.mean(0)).T@(y-y.mean(0)))
    rot=u@v
    assert np.linalg.det(rot)>.99999
    offset=y.mean(0)-x.mean(0)@rot
    measured=rms(x@rot+offset-y)
    bound=rms(np.array([model.world(*p) for p in x])-y)
    print('11 roof anchors, image-only XY, yaw, RMS',offset.round(3),
          round(np.degrees(np.arctan2(rot[0,1],rot[0,0])),3),round(measured,3))
    print('Boundary-constrained XY, yaw, RMS',model.ORIGIN,model.YAW,round(bound,3))
    assert abs(measured-refs['image_fit']['rms_m'])<.001
    assert abs(bound-refs['site_fit']['rms_m'])<.001
    campus=raw[849081801]
    corridor=LineString(model.road(raw[1240078039].coords))
    assert np.isclose(np.linalg.norm(np.array(corridor.coords[2])-raw[1240078039].coords[2]),4.701,atol=.002)
    surfaces=unary_union([corridor.buffer(3),raw[1240078037].buffer(4),LineString(model.WALK).buffer(1.45)])
    original=Polygon(np.array(model.FOOTPRINTS['S08'])@rot+offset)
    print('Unconstrained workshop outside site (square metres)',round(original.difference(campus).area,2))
    for zone in model.WINGS:
        footprint=Polygon(model.outline(zone))
        assert campus.contains(footprint) and footprint.disjoint(surfaces),zone
        print(zone,'ground body clearance to road / path',round(footprint.distance(surfaces),3))
    print('No source polygons or OSM nodes changed.')


if __name__=='__main__':
    main()
