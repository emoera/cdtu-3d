"""Inferred wet banks of the waterway behind Yibin University's Lingang site."""
from random import Random

import numpy as np

from yibin_meadow import TERRAIN, _cover
from yibin_precinct import _inside
from yibin_southwest import _ease, _sample


def waterline(lines):
    # The derived rings no longer carry OSM ids. This survey point lies
    # 33 m inside the wide arm of 1280162906, clear of the clipped west end.
    return next((ring for ring in lines if _inside(ring, (-1148, -1032))), None)


def _strip(ring, step):
    """Signed distance on a subdivision of the original 10 m DSM triangles.

    Positive is land. A single grid keeps both edges of winding inlets
    together without crossed quads at corners or overlapping strip ends.
    """
    xy = np.asarray(ring)
    lo = np.floor((xy.min(axis=0)-9.)/step)
    hi = np.ceil((xy.max(axis=0)+9.)/step)
    x, y = (np.arange(a, b)*step for a,b in zip(lo,hi))
    distance = np.full((len(y), len(x)), 9., dtype='f')
    wet = np.zeros_like(distance, bool)
    for (a,b), (c,d) in zip(ring,ring[1:]):
        dx, dy = c-a, d-b
        if dy:
            rows = (y>b) != (y>d)
            wet[rows] ^= x < a + (y[rows,None]-b)*dx/dy
        left, right = np.searchsorted(x, (min(a,c)-9.,max(a,c)+9.))
        low, high = np.searchsorted(y, (min(b,d)-9.,max(b,d)+9.))
        u, v = x[left:right]-a, y[low:high,None]-b
        t = np.clip((u*dx + v*dy)/(dx*dx+dy*dy),0.,1.)
        tile = distance[low:high,left:right]
        np.minimum(tile, np.hypot(u-t*dx,v-t*dy), out=tile)
    distance[wet] *= -1
    active = (distance > -1.9) & (distance < 6.5)
    j,i = np.nonzero(active[:-1,:-1] | active[:-1,1:] | active[1:,:-1] | active[1:,1:])
    a = j*len(x)+i
    c = a+len(x)
    faces = np.vstack((np.stack((a,a+1,c+1),axis=1),np.stack((a,c+1,c),axis=1)))
    keep, index = np.unique(faces.ravel(),return_inverse=True)
    j,i = np.divmod(keep,len(x))
    return x[i], y[j], index.reshape(-1,3), distance[j,i]


def _surface(col, name, vertices, faces, color):
    """Use the adjacent hill's existing cover shader and aerial perspective."""
    import bpy

    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices,[],faces)
    mesh.materials.append(bpy.data.materials['mountain'])
    mesh.polygons.foreach_set('use_smooth', np.ones(len(faces),bool))
    cover = mesh.color_attributes.new(name='YB_cover',type='BYTE_COLOR',domain='POINT')
    cover.data.foreach_set('color',np.ascontiguousarray(color,dtype='f').ravel())
    mesh.update()
    obj = bpy.data.objects.new(mesh.name,mesh)
    col.objects.link(obj)
    obj['source'] = 'OSM 1280162906, inferred bank profile and vegetation.'


def build(col, lod, ring, ground):
    """Cover the mapped edge without editing the water, terrain or their shaders."""
    import bpy
    from campuskit import Kit
    from yibin_precinct_edge import _clump

    terrain = bpy.data.objects[TERRAIN].data
    rgba = _cover(terrain).reshape(601,601,4)
    x, y, faces, distance = _strip(ring, 1. if lod == 0 else 1.25)
    color = np.column_stack([_sample(channel,x,y) for channel in rgba.transpose(2,0,1)])
    base = np.fromiter((ground(a,b) for a,b in zip(x,y)),float,count=len(x))

    # Wide patches of low scrub, then the shorter wave of damp grass at
    # their feet. The original water is 69 mm above the graded substrate.
    rng = np.random.default_rng(1280162906)
    grain = rng.uniform(-1.,1.,len(x))
    stand = np.sin(.071*x-.097*y)*np.cos(.113*y+.052*x)
    patch = np.sin(.38*x+.32*y)*np.cos(.26*x-.44*y)
    growth = _ease(.46+.54*stand+.31*patch+.22*grain)
    toe = _ease((distance+1.26+.28*patch+.26*growth+.14*grain)/1.28)
    shoulder = _ease((3.04+2.12*growth+.46*patch-distance)/2.72)
    height = toe*shoulder*(.287+.51*growth**2+.044*grain)-.068
    # Keep the triangulated toe above the water edge even where a narrow
    # tongue of dry ground crosses a cell diagonal between two wet vertices.
    height = np.maximum(height, .196-.163*np.abs(distance))

    # Pick up the same cover attributes and roughness as the ground.
    # Sink both edges and fade the near-shore soil back to the original field.
    pigment = np.column_stack((.24+.43*growth, .43-.16*growth+.067*grain,
                               .18+.24*growth+.09*grain, np.ones_like(x)))
    blend = _ease(height/.13)*shoulder
    color += blend[:,None]*(pigment-color)
    _surface(col,'临港 · 山麓土岸',np.column_stack((x,y,base+height)).tolist(),faces.tolist(),color)

    # Keep shrub centres outside the mapped water. Crowns can overhang.
    b = Kit('临港 · 山麓岸边灌丛',col,lod=lod)
    plants = Random(1280162906)
    copse = _ease(.53+.44*np.sin(.036*x+.061*y)+.32*np.cos(.082*x-.029*y))
    density = (.018+.27*growth**2)*_ease((4.1+2.4*growth-distance)/3.3)*(.21+copse)
    foliage = []
    for i in np.flatnonzero((distance>.5) & (rng.random(len(x))<density)):
        u,v = x[i]+plants.uniform(-.32,.32), y[i]+plants.uniform(-.32,.32)
        size = plants.uniform(.78,2.44)
        _clump(b,plants,u,v,ground,size,size*plants.uniform(.5,1.24))
        # Darker lower branches and a change in leaf colour between stands.
        for _,_,z in b.v[len(foliage):]:
            foliage.append((.81,.43+.24*stand[i],.19+.16*(z-base[i]),1.))
    if foliage:
        _surface(col,b.name,b.v,b.f,foliage)
