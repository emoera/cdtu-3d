"""Wind-driven atomising jets and concentric wakes on Bocui Lake, metres."""
from math import cos,sin,radians,tau,sqrt
from random import Random
from campuskit import Kit,material


def build(plan,col,level):
    white=material('yb_foam','#dee3dd',.39,.08)
    blue=material('yb_spray','#a2bfc4',.17,.38)
    material('yb_water_ring','#739591',.29,.26)
    for x,y in [(45,116),(49,163),(65,197)]:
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
            for k in range(27 if level==0 else 18):
                t=rng.uniform(.13,1.)
                px,py,pz=pos(t,rng.uniform(-.08,.11))
                s=rng.uniform(.006,.023)
                u=t*t*.087
                b.rod((px,py,pz),(px+.016*cos(a),py+.016*sin(a),pz+.029*(1-2*t)),s,
                      white if k%4 else blue,3,r2=s*.55)
                vx,vy,_=pos(1.)
                b.face([(vx-u,vy,z0+.018),(vx+u,vy,z0+.018),
                        (vx+.4*u,vy+u,z0+.012+rng.random()*.055)],'yb_foam')
        obj=b.flush()
        place(obj)
        if level!=2:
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
