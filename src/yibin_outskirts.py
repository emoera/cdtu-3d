"""Off-campus Yibin context in metre AEQD coordinates, derived from OSM.
prepare() and exclude() can also run outside Blender without spatial packages.
"""
import json
from functools import lru_cache
from math import atan2, cos, floor, hypot, radians, sin, tau
from pathlib import Path
from random import Random

DATA = Path(__file__).resolve().parents[1] / 'data/yibin/survey/outskirts.json'


@lru_cache(maxsize=1)
def _model():
    return json.loads(DATA.read_text(encoding='utf8'))


def prepare(plan):
    """Blend the DSM to the building and traffic aprons before surfaces()."""
    z = plan['relief']['z']
    for i, j, h in _model()['grade']:
        z[i][j] = h
    return plan


def exclude(x, y):
    """Vegetation exclusion, including a nominal 2 m setback for trunks."""
    for x0, x1 in _model()['avoid'].get(str(round(y)), ()):
        if x < x0:
            return False
        if x <= x1:
            return True
    return False


def _grade(y):
    return min(0, (y+600)*.008)


def _dsm(z, x, y):
    u, v = x/30+100, y/30+100
    i,j = floor(u),floor(v)
    s,t = u-i,v-j
    return (1-t)*(z[j][i]*(1-s)+z[j][i+1]*s)+t*(z[j+1][i]*(1-s)+z[j+1][i+1]*s)


def _face(b, tri, m, z):
    b.face([(x,y,_grade(y)+z) for x,y in tri],m)


def _layers(b,d):
    for key, z, m in (('streams',-.043,'water'),('yards',.007,'yo_sand'),
                      ('walks',.134,'yo_slab'), ('roads',.074,'asphalt')):
        for tri in d[key]:
            _face(b,tri,m,z)


def _buildings(b, d, z):
    rng = Random(7521)
    for ident, kind, g, roof in d['blocks']:
        x0,y0 = [sum(q)/len(g) for q in zip(*g)]
        ground = [_dsm(z,x,y) for x,y in g]
        base = max(ground)+.12
        bottom = min(ground)-1.
        n = (rng.choice((1,2)) if kind=='hamlet' else 1 if kind=='shed' else
             6 if kind=='dormitory' else 3 if kind in ('stadium','yes') else rng.choice((4,5,5,6)))
        h = base+n*3.68
        wall = rng.choice(('yo_cloud','yo_chalk','yo_cloud','yo_taupe'))
        top = 'yo_slate' if kind not in ('shed','hamlet') else rng.choice(('yo_slate','yo_sky','yo_tile'))
        for tri in roof:
            b.face([(x,y,h) for x,y in tri],top)
        # Clockwise exterior orientation for the wall strips.
        if sum(a[0]*c[1]-a[1]*c[0] for a,c in zip(g,g[1:]+g[:1]))<0:
            g = g[::-1]
        for (x,y),(u,v) in zip(g,g[1:]+g[:1]):
            b.face([(x,y,bottom),(u,v,bottom),(u,v,h),(x,y,h)],wall)
            l=hypot(u-x,v-y)
            if l<5 or kind in ('shed','hamlet'):
                continue
            a = atan2(v-y,u-x)
            cx,cy=(x+u)/2,(y+v)/2
            for k in range(n):
                b.box((cx+.046*sin(a),cy-.046*cos(a),base+2+k*3.68),
                      (l-.84,.10,1.94),'yo_window',a)
            b.box((cx,cy,h+.24),(l,.32,.48),wall,a)


def build(plan,col,lod):
    """Build separately selectable external meshes using the shared Kit."""
    from campuskit import Kit,material
    d = _model()
    for key, tint in (('sand','#948f81'),('slab','#a6a297'),('slate','#888a87'),
                      ('sky','#5e8293'),('cloud','#cccac1'),('chalk','#b5b4a5'),
                      ('taupe','#a79682'),('tile','#774436'),('window','#465960')):
        material('yo_'+key,tint,.84 if key!='window' else .29,.22 if key=='window' else 0)
    b = Kit('宜宾周边 · 外延路网与滨水',col,lod=lod)
    _layers(b,d)
    b.flush()
    b = Kit('宜宾周边 · 科研院落与毗邻校舍',col,lod=lod)
    _buildings(b,d,plan['relief']['z'])
    b.flush()
