"""Y03, TJAD images 9, 16 and 17. Emergent stands flanking the stepped quay.

The images constrain the *extent* of these beds and the leaf habit. The
individual clumps, colours, species and underwater planting ledge are inferred.
All tests are in horizontal metres in the same chart as the activity centre.
"""
from math import cos, hypot, radians, sin
from random import Random

from yibin_shore import Bank, ROOT


class Waterfront:
    def __init__(self, plan):
        pose=next(a['pose'] for a in plan['buildings'] if a['kind']=='activity')
        self.x,self.y,yaw=pose
        self.c,self.s=cos(radians(yaw)),sin(radians(yaw))

    def uv(self, x, y):
        x,y=x-self.x,y-self.y
        return x*self.c+y*self.s,x*self.s-y*self.c

    def world(self, u, v):
        return self.x+u*self.c+v*self.s,self.y+u*self.s-v*self.c

    @staticmethod
    def clearance(u,v):
        # Both lengths include the rounded corner, return and lamp plinths.
        return hypot(max(0.,abs(u+18.)-13.65),max(0.,abs(v-33.3)-11.3))


def stands(plan, props, stones):
    chart=Waterfront(plan)
    bank=Bank(plan)
    rng=Random(221709)
    rocks=[]
    for x,y,radius in stones:
        u,v=chart.uv(x,y)
        if -45<u<27 and 32<v<48:
            rocks.append((x,y,radius))
    # Adjoining stands change height and density together, with a narrower
    # young fringe near the water. Gaps between the stands keep open water.
    neighbours=[]
    for row in props:
        kind,x,y,z,angle,size,*_=row
        if kind not in ('reed','rushes'):continue
        u,v=chart.uv(x,y)
        if not (-45<u<27 and 32<v<48):continue
        if chart.clearance(u,v)<.75*size+.1:
            # Clear the rounded lip with the tips, retaining each anchor.
            x,y=chart.world(-31.92-.82*size if u<-18 else -4.08+.82*size,v)
            x,y=bank.seat(x,y,.57*size+.08)
            row[1:3]=x,y
        neighbours.append((x,y,.20*size))
    groups=((-35.35,3.62,1.26),(-38.9,2.1,1.03),(-1.03,3.41,1.32),
            (3.9,2.53,1.18),(9.01,2.68,.88),(12.54,2.22,.97),(18.65,2.47,.84))
    for centre,span,vigour in groups:
        for _ in range(round(89*span)):
            u=centre+span*rng.uniform(-1,1)
            # Query the coping before following its water-facing normal.
            probe=40.65+(u+6.12)*(.0298 if u < -6.12 else .0665)
            if u < -36.86:probe=38.86+(u+36.86)*1.197
            a,b,nx,ny,_=bank.nearest(*chart.world(u,probe))
            d=rng.uniform(.49,2.42)
            x,y=a+nx*d,b+ny*d
            U,V=chart.uv(x,y)
            drop=abs(u-centre)/span
            if d>2.4-.95*drop**2 or rng.random()<drop*.35:continue
            scale=vigour*rng.uniform(.73,1.14)*(1.-.10*drop-.14*(d-1.26)**2)
            if chart.clearance(U,V)<.81*scale+.14:continue
            radius=.33*scale
            if bank.nearest(x,y)[-1]<radius+.16:continue
            if any(hypot(x-a,y-b)<radius+r for a,b,r in neighbours):continue
            if any(hypot(x-a,y-b)<radius+r*1.09 for a,b,r in rocks):continue
            neighbours.append((x,y,radius))
            yield ['lanceleaf',x,y,ROOT,rng.uniform(-180.,180.),scale,0,rng.randrange(7)]
