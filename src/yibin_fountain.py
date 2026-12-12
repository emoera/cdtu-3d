"""Wind-driven atomising jets and concentric wakes on Bocui Lake, metres."""
from math import cos,sin,radians,tau,sqrt
from random import Random
from campuskit import Kit,material


# Radius of the average impact band, from the triangular nozzle speeds.
RIM=.21+(2.05+4.78+3.4)/3
# Mean drift under the acceleration used for the individual jets.
MEAN_T2=(2/9.81)**2*(4.27**2+4.27*6+6**2)/3
AERATORS=((45,116),(49,163),(65,197))


def _burst(col,level,z0,sites,y,place):
    """Phase-staggered packets of spray hit the lake, splash and submerge.

    The initial state of each bubble is below the surface. Horizontal motion
    is linear, the second relative shape key supplies the ballistic vertical
    term. The instant of each cyclic reset is underwater and invisible.
    """
    r=Random(301+y)
    for group in range(7):
        b=Kit('博翠湖 · 入水与回溅',col,lod=level,uv=False)
        travel=[];rise=[]
        period=8+group%4
        height=9.81*(period/24)**2/8
        for j,(x1,y1) in enumerate(sites):
            if (j%7)!=group:continue
            for _ in range(8 if level==0 else 6):
                a=r.uniform(0,tau)
                radius=r.uniform(.011,.036)
                speed=r.uniform(.61,1.62)
                px=x1+r.gauss(0,.12)
                py=y1+r.gauss(0,.12)
                h=z0-r.uniform(.048,.10)
                k=len(b.v)
                b.rod((px,py,h-.026),(px+.034*cos(a),py+.034*sin(a),h+.011),
                      radius,'yb_foam' if r.random()<.71 else 'yb_spray',3,r2=radius*.32)
                count=len(b.v)-k
                run=speed*period/24
                travel.extend([(run*cos(a),run*sin(a))]*count)
                rise.extend([height]*count)
        obj=b.flush()
        place(obj)
        obj.shape_key_add(name='Basis')
        v=obj.shape_key_add(name='飞沫 · 水平速度')
        h=obj.shape_key_add(name='飞沫 · 弹道')
        for i,(dx,dy) in enumerate(travel):
            v.data[i].co.x+=dx
            v.data[i].co.y+=dy
            h.data[i].co.z+=rise[i]
        f=f'(((frame-1+{group*1.681+y*.037})%{period})/{period})'
        v.driver_add('value').driver.expression=f
        h.driver_add('value').driver.expression=f'4*{f}*(1-{f})'


def build(plan,col,level):
    white=material('yb_foam','#dee3dd',.39,.08)
    blue=material('yb_spray','#a2bfc4',.17,.38)
    material('yb_water_ring','#739591',.29,.26)
    for x,y in AERATORS:
        sites=[]
        b=Kit('博翠湖 · 曝气水花',col,lod=level)
        rng=Random(y+1913)
        z0=-1.58
        def place(obj):
            obj.location=(*plan['origin'],0)
            obj.rotation_euler.z=radians(plan['yaw'])
        b.cylinder((x,y,z0+.036),.32,.112,'steel',16)
        # Break the jet into discrete droplets after a short, continuous stem.
        # Sample each parcel uniformly in flight time under gravity so the
        # crest is more densely populated. Small droplets drift further.
        parts=(132,112,34)[level]
        for j in range(parts):
            a=j*tau/parts+rng.uniform(-.023,.023)
            v0=rng.uniform(4.27,6.0)
            T=2*v0/9.81
            r=rng.triangular(2.05,4.78,3.4)
            def pos(t,s=0.):
                h=T*t
                return (x+cos(a)*(.21+r*t)+(.17+s)*h*h,
                        y+sin(a)*(.21+r*t)+(.074-s*.5)*h*h,
                        z0+v0*h-4.905*h*h)
            end=rng.uniform(.12,.41)
            for k in range(4):
                b.rod(pos(end*k/4),pos(end*(k+1)/4),.013-.002*k,
                      (white if j%4 else blue),4,r2=.011-.002*k)
            if level==2:continue
            sites.append(pos(1.)[:2])
            for k in range(39 if level==0 else 29):
                t=rng.uniform(.13,1.)
                px,py,pz=pos(t,rng.uniform(-.08,.11))
                s=rng.uniform(.006,.023)
                b.rod((px,py,pz),(px+.016*cos(a),py+.016*sin(a),pz+.029*(1-2*t)),s,
                      white if k%4 else blue,3,r2=s*.55)
        obj=b.flush()
        place(obj)
        if level!=2:
            _burst(col,level,z0,sites,y,place)
            # Continuous, non-rigid vibration of the water sheet. Stable
            # topology and deterministic positions also support motion blur.
            obj.shape_key_add(name='Basis')
            for i in range(2):
                key=obj.shape_key_add(name='水柱起伏 '+str(i+1))
                for vertex in key.data:
                    p=vertex.co;h=max(0,p.z-z0)
                    u=(p.x-x)*7+(p.y-y)*3.25+i*3.13
                    if h>.11:
                        p.z+=h*.108*sin(u+i*3.5)+.033*cos(h*9+u)
                        p.x+=h*.04*cos(u+i*2.1)
                        p.y+=h*.037*sin(h*12+u)
                key.value=.5
                key.driver_add('value').driver.expression=f'0.5+0.49*sin(frame*{(.59,.88)[i]}+{y+i})'
        if level!=2:
            # Crest reflections now come from the animated water BSDF.
            continue
        b=Kit('博翠湖 · 喷淋扰动',col,lod=level)
        for j in range(32 if level!=2 else 9):
            r=rng.uniform(1.9,6.9)
            n=29 if level!=2 else 15
            a=rng.uniform(0,tau);length=rng.uniform(.06,1.15)
            def pt(i,k):
                t=a+length*i/n
                rad=r+.032*sin(18*t)+.018*sin(31*t)+.021*k*sin(i/n*3.14159)
                return (x+rad*cos(t)+.14,y+rad*sin(t),z0+.009+sin(t*47.)*.006)
            for i in range(n):b.face([pt(i,0),pt(i,1),pt(i+1,1),pt(i+1,0)],'yb_water_ring')
        place(b.flush())
