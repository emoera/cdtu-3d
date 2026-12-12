"""Y48. Surveyed finish extents and two proposed covered walks, in metres.

The curtain and ground finish plans give horizontal references. Door finishes,
thresholds, canopy depths, lights, colours and aging are visual estimates.
The building datum is the top of the finished slab.
"""
from yibin_training import _Wing

# 14 traced hatch bounds rounded to the nearest millimetre. These are NOT net
# paint quantities. Each individual layer has physical thickness in Blender.
COATS = (
    (109.150, 119.450, ((24.454,30.9), (31.1,37.7), (37.9,44.5))),
    (96.300, 106.150, ((18.9,24.5), (24.7,28.538), (28.738,33.7), (33.9,37.9))),
    (122.950, 132.250, ((50.85,71.45),)),
    (122.450, 132.250, ((9.1,13.7), (13.9,17.9), (18.1,24.5), (24.5,31.1),
                        (31.3,37.8), (37.9,44.3))),
)

LAYERS = (('training_screed',.030), ('training_levelling',.003),
          ('training_primer',.001), ('training_epoxy',.0005))


def ground(w,x0,y0,x1,y1):
    """Cut the concrete topping at the hatch boundaries.

    Include the whole build-up in the Blender model. The web mesh retains a
    single coat at the same elevation. The structural slab stops at -34.5mm.
    """
    for mat,colour,rough in [('screed','#8b8a80',.89), ('levelling','#adaca2',.78),
                             ('primer','#868e86',.64), ('epoxy','#96a29b',.36)]:
        w.b.define('training_'+mat,colour,rough)
    depth=sum(d for _,d in LAYERS)
    w.block(x0,y0,x1,y1,-.4,-depth,'concrete')
    cuts=sorted({x0,x1}|{x for a,b,_ in COATS for x in (a,b) if x0<x<x1})
    for a,b in zip(cuts,cuts[1:]):
        bands=sorted((max(y0,y),min(y1,t)) for left,right,zones in COATS
                     if left<=(a+b)/2<=right for y,t in zones if t>y0 and y<y1)
        start=y0
        for y,t in bands:
            w.block(a,start,b,y,-depth,0,'concrete')
            if w.lod==2:
                w.block(a,y,b,t,-depth,0,'training_epoxy')
            else:
                z=-depth
                for material,thickness in LAYERS:
                    w.block(a,y,b,t,z,z+thickness,material)
                    z+=thickness
            start=t
        w.block(a,start,b,y1,-depth,0,'concrete')


def partitions(w):
    # The four groups of rooms are read from the decoration drawing, not
    # populated as laboratories with invented apparatus. Keep the two aisles.
    z=5.65
    for x,r,rooms in COATS:
        left=x>120
        cx=x-.094 if left else r+.094
        for i,(y,t) in enumerate(rooms):
            if i==0:
                w.block(x,y-.184,r,y,0,z,'room_wash')
            if y>50:
                w.block(x-.18,y-.19,x,t,0,z,'room_wash')
                continue
            gap=.18 if i+1==len(rooms) else min(.19,max(.09,rooms[i+1][0]-t-.004))
            w.block(x,t-gap/2 if i+1<len(rooms) and t==rooms[i+1][0] else t,
                    r,t+gap/2 if i+1<len(rooms) and t==rooms[i+1][0] else t+gap,0,z,'room_wash')
            h=min(t-.94,y+1.46)
            for a,b in [(y-.08,h-.83),(h+.83,t+.08)]:
                w.block(cx-.094,a,cx+.094,b,0,z,'room_wash')
                if w.lod<2:
                    w.block(cx-.103,a,cx+.103,b,.002,.125,'room_skirt')
            w.block(cx-.094,h-.83,cx+.094,h+.83,3.0,z,'room_wash')
            for k in (-1,1):
                v=h+k*.8
                w.block(cx-.115,v-.03,cx+.115,v+.03,0,3.0,'frame')
                if w.lod<2:
                    v=h+k*.385
                    w.block(cx-.04,v-.38,cx+.04,v+.38,.012,2.22,'training_leaf')
                    w.block(cx-.049,v-.14,cx+.049,v+.14,1.36,1.94,'glass')
                    w.line((cx+.075,h+k*.096,.86),(cx+.075,h+k*.096,1.17),.016,'steel')
            w.block(cx-.036,h-.77,cx+.036,h+.77,2.22,2.27,'frame')
            w.block(cx-.017,h-.77,cx+.017,h+.77,2.27,3.0,'glass')
        if x==109.15:
            w.block(x-.188,rooms[0][0],x,rooms[-1][1],0,z,'room_wash')
    for x in (106.,109.3,119.3,122.6):
        for y in (18.,24.6,31.2,37.8,44.4,51.,57.6,64.2):
            if x in (106.,122.6) and y>51:continue
            w.block(x-.35,y-.35,x+.35,y+.35,0,z,'room_wash')


def gallery(w, north):
    # First-floor footprints give two short connections. Keep sides open
    # pending a reliable photograph. Only the terminal column pair is known.
    if north:
        a,b,l,r=18.85,26.42,26.45,32.45
        posts=(26.7,32.1)
    else:
        a,b,l,r=88.47,96.08,44.,51.2
        posts=(44.35,51.05)
    def block(u,v,p,q,z,h,mat):
        w.block(*( (p,u,q,v) if north else (u,p,v,q) ),z,h,mat)
    for v in posts:
        u=26.1 if north else 88.75
        block(u-.25,u+.25,v-.25,v+.25,-.10,5.28,'room_wash')
        block(u-.266,u+.266,v-.266,v+.266,0,.24,'room_skirt')
    block(a,b,l,r,5.28,5.53,'stone')
    block(a+.06,b-.06,l+.06,r-.06,5.53,5.58,'cdtuf_roof')
    for v in (l,r):
        block(a,b,v-.06,v+.06,5.245,5.67,'cdtuf_zinc')
        block(a,b,v-.076,v+.076,5.67,5.71,'steel')
    if w.lod<2:
        for j in range(3):
            u=a+(b-a)*(j+.5)/3
            block(u-.065,u+.065,l+.14,r-.14,5.268,5.28,'frame')
            block(u-.10,u+.10,(l+r)/2-.61,(l+r)/2+.61,5.222,5.268,'white')


def build(b,zone):
    from yibin_rooms import palette
    palette(b)
    w=_Wing(b,zone)
    if zone=='S06':
        b.define('training_leaf','#c5c6b7',.51)
        partitions(w)
        gallery(w,False)
    elif zone=='S07':
        gallery(w,True)
