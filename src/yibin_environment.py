"""Site details built as physical 3D elements. All lengths in metres."""
from math import sin,cos,pi,tau,atan2,hypot,radians
from random import Random
from campuskit import material,Kit

def surfaces(plan,col,level):
    for k,c in [('kerb','#bbb6ac'),('mountain','#425d39'),('sandstone','#a69b80'),('slate','#787d7e'),('roadpaint','#e1ded4'),('yellowline','#ebbb57')]:
        material(k,c,.86,0)
    for item in plan['surfaces']:
        b=Kit(item['label'],col,lod=level)
        z=item['z'];d=item['bottom']
        v=[(x,y,z) for x,y in item['v']]
        b.mesh(v,item['f'],item['mat'])
        for ring in item['rings']:
            for i,j in zip(ring,ring[1:]):
                x,y,_=v[i];xx,yy,_=v[j]
                if i!=j:b.face([(x,y,d),(xx,yy,d),v[j],v[i]],item['mat'])
        b.flush()
    b=Kit('交通标线与拼缝',col,lod=level)
    for x,y,w,h,a,m,z in plan['markings']:b.box((x,y,z),(w,h,.005),m,radians(a))
    b.flush()
    # Low-resolution outer relief uses the surveyed 30 m samples with additional
    # deterministic midpoint variance on slopes. The site proper is cut away.
    grid=plan['relief']['z'];mask=plan['relief']['mask']
    # Preserve the 30 m anchors, refine the silhouettes on a 10 m grid.
    import bpy, numpy as np
    res=1 if level==2 else 3
    n=(len(grid)-1)*res+1
    v=[];f=[]
    u=np.linspace(0,len(grid)-1,n)
    q=np.arange(len(grid))
    heights=np.array([np.interp(u,q,row) for row in grid])
    heights=np.array([np.interp(u,q,col) for col in heights.T]).T
    j,i=np.mgrid[:n,:n]
    if res>1:
        delta=np.random.default_rng(1937).normal(0,.82,(n,n))
        delta=(delta+np.roll(delta,1,0)*.6+np.roll(delta,-1,1)*.7)
        delta[::res,::res]=0
        heights+=np.clip(heights/22,0,1)*delta
    v=np.stack((i*30/res-3000,j*30/res-3000,heights-.112),axis=-1).reshape(-1,3)
    hidden=np.array([[v=='1' for v in row] for row in mask])
    hidden=hidden[j//res,i//res]
    cut=hidden[1:,1:]&hidden[:-1,:-1]&hidden[1:,:-1]&hidden[:-1,1:]
    a=(i+j*n)[1:,1:][~cut]
    f=np.vstack((np.stack((a-n-1,a-n,a),axis=-1),np.stack((a-n-1,a,a-1),axis=-1)))
    b=Kit('宜宾 · 远山与地形 GLO-30',col,lod=level)
    m=bpy.data.meshes.new(b.name)
    m.from_pydata(v.tolist(),[],f.tolist())
    m.materials.append(b.mat('mountain'));m.update()
    o=b.link(bpy.data.objects.new(b.name,m))
    o.data.polygons.foreach_set('use_smooth',[True]*len(f))
    # A broken, multi-layer canopy over the foothills follows the same height
    # field from all viewpoints. Far vegetation is a low-poly continuous mass.
    if level!=2:
        b=Kit('山林 · 林冠簇群',col,lod=level,uv=False)
        rng=Random(429)
        for _ in range(16250):
            x,y=rng.uniform(-1300,100),rng.uniform(-800,965)
            h=heights[round((y+3000)/10),round((x+3000)/10)]
            if h<13 or rng.random()>.73+.15*sin(x*.016)+.24*sin(y*.028):continue
            r=rng.uniform(3.5,9)
            b.sphere((x,y,h-1),(r,r*.92,1.15*r),'mountain',6,3)
        b.v=[(x+rng.uniform(-.47,.47),y+rng.uniform(-.48,.48),z+rng.uniform(-.61,.71)) for x,y,z in b.v]
        forest=b.flush()
        forest.data.polygons.foreach_set('use_smooth',[True]*len(forest.data.polygons))
    for p in plan['bridges']:stone_bridge(p,col,level)

def stone_bridge(p,col,level):
    b=Kit('博翠湖 · 双池拱桥',col,lod=level)
    (x,y),(u,v)=p[0],p[-1];length=hypot(u-x,v-y)+2
    a=atan2(v-y,u-x);span=length*.5
    def z(r):return .074+.61*(1-(r/span)**2)
    def arch(r):return min(z(r)-.26,-1.94+2.12*max(0,1-abs(r/(span*.62))**2)**.54)
    count=48
    for i in range(count):
        x0=span*(2*i/count-1);x1=x0+length/count
        x=(x0+x1)/2;d=x1-x0
        deck=[(u,v,z(u)+dz) for dz in (-.196,0.) for u,v in [(x0,-4.5),(x1,-4.5),(x1,4.5),(x0,4.5)]]
        b.mesh(deck,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],'paving')
        for s in (-1,1):
            b.face([(x0,4.45*s,arch(x0)),(x1,4.45*s,arch(x1)),(x1,4.45*s,z(x1)),(x0,4.45*s,z(x0))][::(-s)],'stone')
            b.box((x,4.3*s,z(x)+.085),(d+.005,.42,.17),'stone')
            b.rod((x0,4.3*s,z(x0)+1.05),(x1,4.3*s,z(x1)+1.05),.074,'stone',8)
            b.rod((x0,4.3*s,z(x0)+.38),(x1,4.3*s,z(x1)+.38),.052,'stone',8)
            b.rod((x,4.3*s,z(x)+.2),(x,4.3*s,z(x)+1.05),.055,'stone',8)
            if i%4==0:
                b.box((x0,4.3*s,z(x0)+.56),(.28,.31,1.12),'stone')
                b.sphere((x0,4.3*s,z(x0)+1.18),.165,'stone')
        b.face([(x0,-4.45,arch(x0)),(x0,4.45,arch(x0)),(x1,4.45,arch(x1)),(x1,-4.45,arch(x1))],'concrete')
    o=b.flush();o.location=((p[0][0]+u)/2,(p[0][1]+v)/2,0);o.rotation_euler.z=a

def axis(plan,col,level):
    b=Kit('旗台与广场地景',col,lod=level)
    for i in range(4):b.box((0,-46,.19+.105*i),(15.2-i*.67,5.55-i*.61,.106),'stone')
    for x in [0]:
        b.cylinder((x,-46,9.6),.125,18,'silver',20,.068)
        b.cylinder((x,-46,.95),.27,.85,'steel',16,.16)
        b.sphere((x,-46,18.69),.12,'gold')
        b.rod((x+.13,-46,.85),(x+.08,-46,18.54),.009,'silver')
    # Raised stone planters and linear drains sit on the paved square.
    c=Kit('入口花箱与排水',col,lod=level)
    for side in (-1,1):
        for j in range(10):
            x=side*(29+3.5*j)
            c.box((x,-47.3,.36),(2.44,2.35,.445),'stone')
            c.box((x,-47.3,.59),(2.24,2.15,.04),'soil')
        c.box((side*19,-41,.141),(34,.134,.016),'slate')
        for j in range(52):
            c.box((side*(2.08+.65*j),-41,.152),(.48,.06,.008),'black')
    obj=c.flush();obj.location=(*plan['origin'],0);obj.rotation_euler.z=radians(plan['yaw'])
    # Flag is a double-curved mesh with a procedural flutter shape key.
    o=b.flush();o.location=(*plan['origin'],0);o.rotation_euler.z=radians(plan['yaw'])
    b=Kit('升旗台 · 旗面',col,lod=level)
    material('carmine','#c21820',.73,0)
    def flagpt(t,q,dz=0):
        return (.1+t*2.88,-46+sin(10*t+1.1*q)*(.075+.18*t)+dz,18.55-q*1.92-.35*t*t+.064*sin(12*t)*t)
    for i in range(36):
        for j in range(24):
            b.face([flagpt((i+u)/36,(j+v)/24) for u,v in [(0,0),(0,1),(1,1),(1,0)]],'carmine')
    for x,y,r,ang in [(5,5,3,0),(10,2,1,3.68),(12,4,1,4.57),(12,7,1,4.99),(10,9,1,5.35)]:
        for i in range(10):
            def point(k):
                a=k*pi/5+ang
                return flagpt((x+r*sin(a)*(1 if k%2==0 else .382))/30,(y-r*cos(a)*(1 if k%2==0 else .382))/20,-.025)
            b.face([flagpt(x/30,y/20,-.025),point(i+1),point(i)],'yellowline')
    o=b.flush();o.location=(*plan['origin'],0);o.rotation_euler.z=radians(plan['yaw'])
    if level!=2:
        o.shape_key_add(name='Basis')
        key=o.shape_key_add(name='微风')
        for p in key.data:
            t=p.co.x/3
            p.co.y+=.27*t*sin(t*11+p.co.z*.45)
            p.co.z+=.14*t*cos(t*9)
        key.driver_add('value').driver.expression='0.5+0.45*sin(frame*0.115)'
    # Circular quay and sheltered seating steps, backed by a curved retaining
    # wall. The opening faces the lake, and a central gap connects to the path.
    b=Kit('仲弘楼 · 亲水圆台与弧形座阶',col,lod=level)
    def arc(r0,r1,z0,z1,a,c,mat):
        m=max(3,round(42*(c-a)/pi))
        for i in range(m):
            t=a+(c-a)*i/m;u=a+(c-a)*(i+1)/m
            def pt(r,angle,h):return (12+r*cos(angle),146+r*sin(angle),h)
            v=[pt(r,angle,z) for z in (z0,z1) for r,angle in ((r0,t),(r1,t),(r1,u),(r0,u))]
            b.mesh(v,[(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)
    for j in range(6):
        arc(3.48+j*.42,3.92+j*.42,-.78,-.58+j*.143,pi*.5,pi*1.5,'stone')
    for j in range(3):
        for a,c in [(pi*.58,pi*.92),(pi*1.08,pi*1.4)]:
            arc(6.1+j*.97,7.1+j*.97,-.2,.42+.31*j,a,c,'stone')
            arc(6.1+j*.97,6.9+j*.97,.417+.31*j,.48+.31*j,a,c,'wood')
    arc(5.62,6.04,-2.4,-.67,-pi/2,pi/2,'stone')
    o=b.flush();o.location=(*plan['origin'],0);o.rotation_euler.z=radians(plan['yaw'])
    # Layered rock and sedge shelves break up the vertical edge of the pond.
    b=Kit('博翠湖 · 岸石',col,lod=level)
    rng=Random(710)
    for ring in plan['shore']:
        for one,two in zip(ring,ring[1:]):
            length=hypot(one[0]-two[0],one[1]-two[1])
            n=round(length/.97)
            for j in range(n):
                u=(j+rng.random())/n
                x,y=[a0+(a1-a0)*u for a0,a1 in zip(one,two)]
                if (abs(x+88.91)<10.5 and abs(y-108.38)<16.5) or hypot(x+21.44,y-64.30)<8.5:continue
                rr=rng.uniform(.38,1.06)
                b.sphere((x,y,-1.22+(.16*sin(x*.48)+rng.uniform(-.21,.19))),(rr,rr*.78,rr*.6),'sandstone',8,4)
    b.v=[(x+rng.uniform(-.11,.11),y+rng.uniform(-.1,.1),z+rng.uniform(-.12,.12)) for x,y,z in b.v]
    b.flush()
    # Lake fountains. Distinct water arcs and a fine mist of glints at the jet tips.
    material('spray','#bedce1',.18,.27)
    for x,y,z0 in [(45,116,-1.58),(49,163,-1.58),(65,197,-1.58)]:
        b=Kit('博翠湖 · 喷泉',col,lod=level)
        rng=Random(y)
        for j in range(30 if level==2 else 96):
            a=tau*rng.random();speed=rng.uniform(.52,1);r=4*speed
            def jet(t):return (x+cos(a)*r*t,y+sin(a)*r*t,z0+8*speed*(1-t)*t)
            for i in range(7):
                b.rod(jet(i/7),jet((i+1)/7),.023,'spray',4)
            if level!=2:
                for k in range(6):
                    u,v,w=jet(rng.random())
                    b.sphere((u+.3*rng.random(),v+.3*rng.random(),w+rng.uniform(-.15,.19)),rng.uniform(.025,.048),'spray',4,2)
        o=b.flush();o.location=(*plan['origin'],0);o.rotation_euler.z=radians(plan['yaw'])
