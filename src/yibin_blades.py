"""Thin emergent leaves, with separate geometry for the stem and lamina.

Morphology references are NC State Extension, Pontederia cordata and Thalia
dealbata. Species are proxies only. Lengths in metres. No camera dependency.
"""
from math import cos, pi, sin
from mathutils import Vector

UP = Vector((0.,0.,1.))


def rosette_leaf(b, start, heading, side, drift, height, reach, bend,
                 half_width, roll, tint, pigment, mat, age, lance, rng):
    # An adult pickerelweed leaf grows on the end of a round petiole.
    # Delineate the blade from the stalk instead of tapering a single spear.
    width = min(.114 if lance else .063, half_width * (.97 if lance else .82))
    length = min(height*.69, rng.uniform(2.9,4.6)*width*1.35)
    length = max(min(.155,.56*height),length)
    fraction = 1.-length/height
    # The blade continues the petiole tangentially, then arches out and down.
    def point(t):
        x=drift*t+heading*reach*(.36*t+.64*t*t)
        return start+x+UP*height*(t-bend*t**4)
    def tangent(t):
        return (drift+heading*reach*(.36+1.28*t)+UP*height*(1-4*bend*t**3)).normalized()

    radius=rng.uniform(.0041,.007)
    segments=6 if not b.lod else 4
    verts=[]
    faces=[]
    for i,t in enumerate((0.,fraction*.56,fraction+.012/height)):
        fwd=tangent(t)
        normal=fwd.cross(side).normalized()
        axis=normal.cross(fwd)
        scale=radius*(1.22-.26*t)
        centre=point(t)
        for j in range(segments):
            angle=2*pi*j/segments
            p=centre+(axis*cos(angle)+normal*sin(angle))*scale
            verts.append(p)
            pigment.extend([*(x*(.62+.65*t) for x in tint),1.])
            if i:
                back=(i-1)*segments
                left=back+j
                right=back+(j+1)%segments
                faces.append((left,right,right+segments,left+segments))
    faces.append(tuple(range(segments-1,-1,-1)))
    faces.append(tuple(range(segments*2,segments*3)))
    b.mesh(verts,faces,mat)
    # A basal sinus, broad shoulders and a fine central vein remain resolved
    # even in profile. The awn and both edges have independent curvature.
    phase=rng.uniform(0.,6.28)
    camber=rng.uniform(.08,.25)
    asym=rng.uniform(-.13,.14)
    curl=rng.uniform(.065,.23)
    dip=age*length*rng.uniform(.06,.24)
    rows=14 if not b.lod else 10
    spans=(-1.,-.65,-.085,0.,.085,.65,1.) if not b.lod else (-1.,-.14,0.,.14,1.)
    verts=[]
    faces=[]
    phase2=phase+1.8
    size=len(spans)
    for k in range(rows):
        s=.5-.5*cos(pi*k/rows)
        t=fraction+(1.-fraction)*s
        fwd=tangent(t)
        z=fwd.cross(side).normalized()
        a=z.cross(fwd)
        phi=roll*(.49+.51*s)+.12*sin(phase+s*4.)
        across=a*cos(phi)+z*sin(phi)
        normal=z*cos(phi)-a*sin(phi)
        c=point(t)-UP*dip*s**3+across*(width*.09*s*sin(phase2+s*3.6))
        # A young rolled leaf is narrower, and opens gradually near the tip.
        w=width*(.06*(1-s)+sin(pi*s)**(.70 if lance else .53)*(1.25-.63*s))
        for j,q in enumerate(spans):
            u=abs(q)
            ripple=(.048*sin(phase+14*s+q*1.84)+.017*sin(phase2+30*s))*u*u
            up=camber*u**1.6+.066*(1-min(1.,u*9)) + ripple - curl*s*s*u**3
            delta=.13 if lance else .35
            neck=(1.-s)**7*u*width*delta
            # Both shoulders lie below the petiole junction, not the midrib.
            shift=across*w*q*(1.+asym*q+.037*sin(8*s+q+phase))
            verts.append(c+shift+normal*(up*w)-fwd*neck)
            light=(1.+.12*s-.055*q)*(.97+.03*sin(5*s+phase))
            if u==0.:light*=1.28
            if u==1.:light*=.88+.16*age
            pigment.extend([*(x*light for x in tint),1.])
            if j and k:
                idx=k*size+j
                faces.append((idx-size-1,idx-size,idx,idx-1))
    apex=point(1.)-UP*dip+across*(width*.09*sin(phase2+3.6))
    tip=len(verts)
    verts.append(apex)
    pigment.extend([*(x*1.20 for x in tint),1.])
    faces.extend((i,i+1,tip) for i in range(tip-size,tip-1))
    b.mesh(verts,faces,mat)
