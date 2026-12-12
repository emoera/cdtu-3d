"""Free-standing daypacks for the detailed Yibin classroom.

Local +y points towards the external front pocket. All dimensions in metres.
Deformation is a rest shape for two different loads. These are illustrative
personal belongings, not a measured inventory or a time-dependent simulation.
"""
from math import cos, sin, exp, pi, tau
from mathutils import Vector


def _materials(b, warm):
    from lookdev import Graph
    palette = {
        'shell': ('#b58154', '#365675'),
        'base': ('#744532', '#253747'),
        'edge': ('#956138', '#1b2c40'),
        'strap': ('#92613e', '#2c4057'),
        'stitch': ('#d5a369', '#617890'),
        'coil': ('#443129', '#18191e'),
        'zip': ('#d3a262', '#929da4'),
        'mesh': ('#714939', '#2d3a4b'),
        'tab': ('#5d3226', '#c17840'),
    }
    names = {}
    for key, colours in palette.items():
        name='room_bag_'+('ochre_' if warm else 'indigo_')+key
        names[key]=name
        alloy=key=='zip'
        mat=b.define(name,colours[0 if warm else 1],.36 if alloy else .76,.87 if alloy else 0.)
        if not getattr(mat,'node_tree',None) or mat.get('soft_fabric'):continue
        mat['soft_fabric']=True
        if alloy or key=='stitch':continue
        g=Graph(mat.node_tree)
        p=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        # The cloth is cut panel by panel. Anchor the yarns in the unbent
        # pattern, but vary surface wear spatially across the sewn seams.
        coords=g.node('TexCoord',-1780,0,'包面米制坐标')
        xyz=coords.outputs['Object']
        uv=coords.outputs['UV']
        texture=g.noise(xyz,31.,4.,-1490,590,'布面磨毛与积灰')
        lint=g.noise(xyz,228.,2.8,-1490,280,'局部色纱')
        wear=g.remap(texture,.24,.78,.80,1.20,-1190,640)
        dye=g.mix(mat.diffuse_color,wear,.76,-845,625,'MULTIPLY')
        rough=g.remap(lint,.22,.78,.68,.94,-850,200)
        leather=warm and key in ('base','tab')
        if leather:
            grain=g.noise(xyz,576.,2.,-1038,-193,'植鞣皮革粒面')
            g.set(p.inputs['Base Color'],dye)
            g.set(p.inputs['Roughness'],g.remap(lint,.21,.78,.42,.69,-643,280))
            g.set(p.inputs['Normal'],g.bump(grain,.37,.00023,-672,-67))
            g.set(p.inputs['Coat Weight'],.074)
            continue
        if not warm and key=='shell':
            rough=g.remap(lint,.22,.78,.39,.68,-480,200)
        scale=tau/(.0028 if key=='mesh' else .00127)
        warp=g.vec('DOT_PRODUCT',uv,(scale,0.,0.),-1450,-160)
        weft=g.vec('DOT_PRODUCT',uv,(0.,scale*1.13,0.),-1450,-404)
        a=g.op('SINE',warp,0,-1150,-160)
        c=g.op('SINE',weft,0,-1150,-404)
        weave=g.op('MULTIPLY',a,c,-915,-319)
        relief=g.mix(lint,weave,.37,-676,-135)
        fleck=g.remap(lint,.26,.77,.72,1.28,-705,400)
        colour=g.mix(dye,fleck,.88,-470,550,'MULTIPLY')
        if key in ('shell','mesh','strap'):
            # Doubled reinforcement yarns on the nylon, a diagonal twill
            # on the canvas and a much coarser open knit on each sleeve.
            if key=='shell' and not warm:
                ribs=[]
                for i,angle in enumerate((warp,weft)):
                    phase=g.op('MULTIPLY',angle,.25,-1220,-655-174*i)
                    ribs.append(g.op('COSINE',phase,0,-1000,-655-174*i))
                rib=g.op('MAXIMUM',*ribs,-770,-660)
                thread=g.remap(rib,.74,1.,0.,1.,-550,-654,'防撕格纹')
            elif key=='mesh':
                thread=g.remap(weave,-.73,.14,-1.,.34,-530,-637,'网眼')
            else:
                angle=g.op('ADD',warp,weft,-1104,-670) if key=='shell' else weft
                phase=g.op('MULTIPLY',angle,.59 if key=='shell' else .47,-891,-668)
                thread=g.op('COSINE',phase,0,-660,-675)
            accent=.74 if key=='mesh' else (.23 if warm else .31)
            shade=g.op('MULTIPLY',thread,accent,-290,-645)
            multiplier=g.op('ADD',shade,1.,-78,-642)
            colour=g.mix(colour,multiplier,1.,-156,560,'MULTIPLY')
            relief=g.mix(relief,thread,.32,-317,-204)
        g.set(p.inputs['Base Color'],colour)
        g.set(p.inputs['Roughness'],rough)
        g.set(p.inputs['Normal'],g.bump(relief,.47,.00046,-91,-170))
        g.set(p.inputs['Sheen Weight'],.21 if warm else .115)
        g.set(p.inputs['Sheen Roughness'],.78)
        g.set(p.inputs['Sheen Tint'],tuple(c**.45 for c in mat.diffuse_color))
        g.set(p.inputs['Specular IOR Level'],.19 if warm else .34)
    return names


def _bell(v):
    return exp(-v*v)


def _fold(x):
    return _bell(x)-.71*_bell(x-1.36)


def _interpolate(points, n):
    """Interpolating Catmull-Rom curves with clamped endpoints."""
    p=[Vector(pt) for pt in points]
    curve=[]
    for i in range(len(p)-1):
        a,b,c,d=p[max(0,i-1)],p[i],p[i+1],p[min(len(p)-1,i+2)]
        for j in range(n):
            s=j/n
            curve.append(b+(c-a)*(.5*s)+(2*a-5*b+4*c-d)*(.5*s*s)+
                         (-a+3*b-3*c+d)*(.5*s*s*s))
    return curve+[p[-1]]


class _Pack:
    def __init__(self, item, warm):
        self.item=item
        self.b=item.f.b
        self.mat=_materials(self.b,warm)
        self.warm=warm
        self.height=.354 if warm else .396
        self.width=.151 if warm else .153
        self.lean=-.014 if warm else .035
        self.phase=1.71 if warm else .25
        self.pattern=(42,24,58) if warm else (48,28,66)
        # One common row along which the leather/nylon sole, piping and
        # side seams meet, including at the rounded corners.
        self.base_rows=5
        self.welt=2.*self.base_rows/self.pattern[2]-1.

    def add(self, points, faces, mat, uv=None):
        # The enclosing wall basis is left-handed, so reverse the winding.
        if uv is not None and hasattr(self.b,'print_uv'):
            start=len(self.b.f)
            for i,coords in enumerate(uv):
                self.b.print_uv[start+i]=coords[::-1]
        self.b.mesh([self.item.p(*q) for q in points],
                    [tuple(reversed(face)) for face in faces],self.mat[mat])

    def sweep(self, points, mat, r, flat=None, axis=(1.,0.,0.), twist=0., sides=7,
              topstitch=False, fixed=False):
        """Parallel-transport a cord or rounded cloth tape along a centreline."""
        path=[Vector(p) for p in points]
        verts=[]
        quads=[]
        w=Vector(axis)
        selvedges=([],[])
        uv=[] if mat=='strap' and flat else None
        distance=0.
        for i,p in enumerate(path):
            t=(path[min(i+1,len(path)-1)]-path[max(0,i-1)]).normalized()
            if mat=='coil' or fixed:w=Vector(axis)
            u=w-t*t.dot(w)
            if u.length_squared<1e-10:u=t.orthogonal()
            w=u.normalized()
            v=t.cross(w)
            a=twist*(.5-i/(len(path)-1))
            across=w*cos(a)+v*sin(a)
            normal=v*cos(a)-w*sin(a)
            if topstitch:
                for edge,sign in zip(selvedges,(-1,1)):
                    edge.append(p+normal*(flat*.95)+across*((r-.0026)*sign))
            step=(p-path[i-1]).length if i else 0.
            for j in range(sides):
                theta=tau*j/sides
                x,y=cos(theta),sin(theta)
                if flat:
                    # Round the selvedges and preserve a broad woven face.
                    x=(1 if x>=0 else -1)*abs(x)**.48
                    y=(1 if y>=0 else -1)*abs(y)**.48
                x*=r
                y*=flat or r
                verts.append(p+across*x+normal*y)
                if i:
                    k=(i-1)*sides
                    m=k+(j+1)%sides
                    quads.append((k+j,m,m+sides,k+j+sides))
                    if uv is not None:
                        u=j*(4*r+4*flat)/sides
                        u1=(j+1)*(4*r+4*flat)/sides
                        uv.append(((u,distance),(u1,distance),(u1,distance+step),(u,distance+step)))
            distance+=step
        quads.extend([tuple(reversed(range(sides))),tuple(range(len(verts)-sides,len(verts)))])
        self.add(verts,quads,mat,uv)
        if topstitch:
            for edge in selvedges:self.stitch(edge,.0048,.00041)

    def stitch(self, path, spacing=.0059, r=.00034):
        """Separate bar tacks following the curved panel, in metre spacing."""
        vertices=[]
        faces=[]
        skip=.0007
        for a,b in zip(path,path[1:]):
            a,b=Vector(a),Vector(b)
            l=(b-a).length
            if l<1.e-6:continue
            t=(b-a)/l
            u=t.orthogonal().normalized()*r
            v=t.cross(u)
            while skip<l:
                k=len(vertices)
                for s in (skip,skip+.52*spacing):
                    p=a+s*t
                    vertices.extend((p+u,p-.5*u+.866*v,p-.5*u-.866*v))
                for j in range(3):
                    m=(j+1)%3
                    faces.append((k+j,k+m,k+m+3,k+j+3))
                faces.extend([(k+2,k+1,k),(k+3,k+4,k+5)])
                skip+=spacing
            skip-=l
        if faces:self.add(vertices,faces,'stitch')

    def teeth(self,path,axis,spacing=.00465):
        # The two rows meet at the centre. Each head rises out of the
        # opposite row, with the broader heel buried in the zipper tape.
        vertices=[]
        faces=[]
        carry=.001
        odd=1
        for a,b in zip(path,path[1:]):
            length=(b-a).length
            if length<.00001:continue
            tangent=(b-a)/length
            across=Vector(axis)
            across=(across-tangent*across.dot(tangent)).normalized()
            if across.length<.01:continue
            outward=tangent.cross(across)
            while carry<length:
                k=len(vertices)
                # Use the same centreline as the binding so the heel stays
                # inside the tape even as the seam turns over a shoulder.
                centre=a+carry*tangent+outward*.00157
                for top in (False,True):
                    for u,v in ((-.35,-.00076),(.35,-.00076),(.44,.00254),(-.44,.00254)):
                        dz=(.00096 if v<0 else .00039) if top else -.00094
                        along=odd*u*spacing*.5+(.00025 if v<0 else 0.)
                        vertices.append(centre+tangent*along+across*(odd*v)+outward*dz)
                faces.extend(tuple(k+r for r in q) for q in (
                    (3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)))
                carry+=spacing*.5
                odd=-odd
            carry-=length
        if faces:self.add(vertices,faces,'zip')

    def shell(self):
        """Cut six panels on a common lattice and turn up the base."""
        ids={}
        points=[]
        faces={k:[] for k in ('shell','base')}
        uv={k:[] for k in faces}
        size=(self.width*2,.148 if self.warm else .177,self.height)
        n=self.pattern
        def vertex(q):
            q=tuple(q)
            if q not in ids:
                ids[q]=len(points)
                points.append(self.shape(*(2*t/s-1 for t,s in zip(q,n))))
            return ids[q]
        for axis in range(3):
            u,v=(axis+1)%3,(axis+2)%3
            for side in (0,n[axis]):
                for i in range(n[u]):
                    for j in range(n[v]):
                        order=[]
                        coords=[]
                        base=0
                        for x,z in ((0,0),(1,0),(1,1),(0,1)):
                            q=[0,0,0]
                            q[axis]=side
                            q[u],q[v]=i+x,j+z
                            base+=q[2]
                            order.append(vertex(q))
                            coords.append(tuple(size[d]*q[d]/n[d] for d in sorted((u,v))))
                        key='base' if base<4*self.base_rows else 'shell'
                        faces[key].append(order if side else order[::-1])
                        uv[key].append(coords if side else coords[::-1])
        # Reindex to avoid leaving any unused vertices in either material.
        for key,patch in faces.items():
            used=dict.fromkeys(i for face in patch for i in face)
            idx={i:j for j,i in enumerate(used)}
            self.add([points[i] for i in idx],[tuple(idx[i] for i in f) for f in patch],key,uv[key])

    def pull(self, p, length, side, surface, gusset=False):
        """Metal slider with folded cord pull resting on the fabric."""
        up=Vector((0.,0.,1.))
        out=Vector((1.,0.,0.)) if gusset else Vector((0.,1.,0.))
        across=out.cross(up)
        def fit(x,y,z):
            pos=p+x*across+z*up
            if z>=-.01:return pos+y*out
            # Trace the bulge under the cord back to its pattern coordinates.
            # Only the tip lies flush. Leave room for the bend at the eyelet.
            offset=(surface(x,z)-p).dot(out)
            t=min(1.,(-z-.01)/(length-.014))
            return pos+out*max(offset+.0022,y+t*(offset-.0059))
        def local(points):
            return [fit(*pt) for pt in points]
        run=up if gusset else across
        width=across if gusset else up
        self.sweep([p+.003*out+t*run for t in (-.007,.004,.007)],'zip',
                   .0054,.0026,width,sides=8)
        loop=local([(-.003,.004,0),(-.003,.009,-.006),(0,.009,-.009),
                    (.003,.008,-.006),(.003,.004,0)])
        self.sweep(_interpolate(loop,3),'zip',.00127,sides=5)
        end=side*.012
        path=local([(-.001,.009,-.007),(side*.002-.003,.011,-.017),
                    (end-.003,.008,-length),(end+.003,.007,-length-.003),
                    (end+.004,.008,-length+.004),(side*.002+.003,.01,-.017),(.001,.009,-.007)])
        self.sweep(_interpolate(path,3),'edge',.0017,sides=6)
        self.sweep(local([(end,.009,-length+.008),(end,.008,-length-.005)]),
                   'tab',.0049,.0022,across,sides=8)

    def sleeves(self):
        # Gathered side sleeves. Bias tape binds the elasticated openings.
        for side in (-1,1):
            rows,cols=18,28
            rows_xyz=[]
            for j in range(rows+1):
                t=j/rows
                strip=[]
                for i in range(cols+1):
                    f=i/cols
                    v=-.769+f*1.48
                    u=-.823+t*.713+.023*t*cos(6*f+self.phase)
                    p=self.shape(side,v,u)
                    elastic=.0018*sin(38*f+.45*sin(7*t))*(.36+t*.64)
                    # Ease the sleeve into three sewn edges. The elastic
                    # rim stays free to gather above the closed bottom.
                    fullness=sin(pi*f)**.61*min(1.,4*t)**.64
                    p.x+=side*(.00043+fullness*(.007+.006*t+elastic))
                    p.z+=.0019*sin(37*f)*t-.006*sin(pi*f)*t
                    strip.append(p)
                rows_xyz.append(strip)
            points=[p for row in rows_xyz for p in row]
            faces=[]
            for j in range(rows):
                for i in range(cols):
                    k=i+j*(cols+1)
                    q=(k,k+1,k+cols+2,k+cols+1)
                    faces.append(q if side==1 else q[::-1])
            tex=[(.132*i/cols,.156*j/rows) for j in range(rows+1) for i in range(cols+1)]
            self.add(points,faces,'mesh',[tuple(tex[i] for i in face) for face in faces])
            self.sweep(rows_xyz[-1],'edge',.006,.0024,(0,0,1),sides=8)
            self.stitch([p+Vector((.001*side,0,-.009)) for p in rows_xyz[-1]])
            for col in (0,-1):
                self.sweep([row[col] for row in rows_xyz],'base',.0022)
            self.sweep(rows_xyz[0],'base',.0023,sides=5)

    def shape(self,u,v,w):
        """Map a sewn pattern to the body. Only the bottom is packed solid.

        h is the fractional height before compression. End tucks and creases
        are specified in pattern coordinates so piping and fittings follow.
        """
        warm=self.warm
        p=self.phase
        power=(7.3 if warm else 6.1)-(1.8 if warm else 3.32)*max(w,0.)**1.55
        norm=(abs(u)**power+abs(v)**power+abs(w)**power)**(-1./power)
        x,y,h=u*norm,v*norm,.5+.5*w*norm
        # A book stack spreads the floor. Ease the excess cloth above it
        # into tapering oblique folds, with shorter creases at the corners.
        seat=_bell((h-.071)/.104)
        heel=_bell((abs(x)-.874)/.252)
        foot=.013*_fold((h-.084-.032*x-.016*sin(5*x+p))/.026)*_bell((x+.34)/.67)
        foot+=.010*_fold((h-.13+.063*x+.018*sin(6*x+p))/.029)*_bell((x-.66)/.46)
        foot+=.0053*seat*heel*sin(37*x+17*h+3*y+p)
        hip=.009*_fold((h-.103-.038*y)/.036)+.006*_fold((h-.202+.111*y)/.04)
        hip+=.005*sin(18*y+15*h+p)*seat
        shift=self.lean*h**1.75
        back=-.014*h-.01*sin(pi*h)+.004*sin(5*h+p)*h
        if warm:
            # The cinched, folded mouth flattens across the shoulders.
            # Returned side gussets tuck inward along the centre crease.
            width=self.width*(1.-.126*h+.028*seat)
            hip-=.031*_bell((y-.071*sin(9*h))/.34)*(.17+.83*h*h)
            hip+=.008*_fold((h-.71+.18*y)/.053)*_bell((y-.42)/.72)
            depth=.070-.021*h*h
            front=.008*_fold((h-.398+.155*x+.016*cos(6*x))/.053)*_bell((x-.73)/.51)
            front+=.011*_fold((h-.324-.109*x-.028*sin(5*x))/.05)*_bell((x+.75)/.36)
            front+=.005*sin(10*x+4*h)*_bell((h-.466)/.32)
            front-=.008*_bell((x+.21)/.48)*_bell((h-.61)/.32)
            z=self.height*h-.016*x*h**2-.012*h**3*_bell((x+.26)/.37)
        else:
            # Soft ripstop collapses above the books. One shoulder stays up
            # against the back board, the other rolls toward the zipper.
            width=self.width*(1.-.153*h+.042*seat)
            hip+=.012*_fold((h-.54+.153*y-.037*cos(4*y))/.059)
            hip-=.017*_bell((h-.681-.139*y)/.093)*_bell((x+.85)/.47)
            hip+=.009*_fold((h-.775+.118*y)/.046)*_bell((x-.76)/.51)
            depth=.087-.044*h*h
            front=-.017*_bell((x+.12)/.51)*_bell((h-.692)/.26)
            front+=.014*_fold((h-.505-.172*x+.04*cos(4*x+1.5))/.066)*_bell((x+.34)/.59)
            front+=.009*_fold((h-.538+.195*x+.038*sin(4*x))/.061)*_bell((x-.84)/.43)
            front+=.011*_fold((h-.769+.116*x+.027*sin(6*x))/.045)*_bell((x-.52)/.55)
            front+=.011*_fold((h-.724-.187*x-.046*sin(5*x))/.052)*_bell((x+.64)/.43)
            front+=.009*_fold((x+.42-1.18*(1.-h))/.135)*_bell((h-.923)/.164)
            front-=.01*_bell((x-.34+.83*(1.-h))/.116)*_bell((h-.855)/.133)
            z=self.height*h+.020*x*h**1.54-.021*h*h
            z-=.019*_bell((x+.243)/.42)*_bell((h-1.)/.23)
        # Small puckers only along the seams, plus a turned-under foot
        # with a real flat bearing area instead of a rounded point.
        hip+=.0023*sin(13*h+5*y+p)
        front+=.0021*sin(9*x+10*h+p)+.0018*heel*sin(47*h+7*x)
        depth+=.76*foot+front*(.42+.34*y)
        z+=.0033*sin(8*x+6*y+p)*h**4+.0031*sin(8*x+5*y)*seat
        return Vector((x*(width+.75*hip)+shift,y*depth+back,max(0.,z-.006)))

    def panel(self,point,nu,nv,size,mat):
        """A cut piece with a metric weave; u runs across, t down the face."""
        verts=[]
        quads=[]
        uv=[]
        for j in range(nv+1):
            for i in range(nu+1):
                verts.append(point(2*i/nu-1,j/nv))
                if i and j:
                    k=len(verts)-1
                    quads.append((k-nu-2,k-nu-1,k,k-1))
                    uv.append(tuple((a*size[0]/nu,b*size[1]/nv)
                                    for a,b in ((i-1,j-1),(i,j-1),(i,j),(i-1,j))))
        self.add(verts,quads,mat,uv)

    def front_pocket(self):
        """Loose patch pocket sewn around three sides of the book stack."""
        warm=self.warm
        n,m=(32,20) if warm else (46,28)
        def pouch(u,t):
            # The open edge droops between the two end tacks. The large
            # nylon pocket is closed by a curved zipper through its face.
            sag=(.044 if warm else .109)*(1-u*u)
            top=(-.153 if warm else .018)-sag+.042*u+.019*sin(6*u+self.phase)
            hem=(-.677 if warm else -.748)+.058*u*u+.022*sin(4*u)
            x=u*((.733 if warm else .88)-.113*t**7)
            w=top+(hem-top)*t
            pt=self.shape(x,1,w)
            ease=(1.-u**6)**.54*(1.-t**9)**.47
            pleat=.007*_fold((t-.71-.218*u+.048*sin(5*u))/.082)*_bell((u+.48)/.55)
            pleat+=.009*_fold((t-.448+.162*u+.048*sin(6*u))/.094)*_bell((u-.79)/.413)
            pleat+=.006*_fold((t-.79+.21*u)/.074)*_bell((u-.519)/.344)
            pleat-=.008*_bell((u+.11)/.471)*_bell((t-.431)/.222)
            if warm:
                pleat+=.006*_fold((abs(u)-.743+.113*t)/.078)
                loose=.019+.005*sin(pi*t)
            else:
                loose=(.031+.008*sin(5*u+2*t))*(1.-(1.-t)**13)**.52
            pt.y+=.0006+ease*max(.0,loose+pleat)
            return pt
        self.panel(pouch,n,m,(.22,.094) if warm else (.265,.144),'shell')
        # Joined rim follows exactly the sampled vertices of the cloth.
        sides=([pouch(-1,1-j/m) for j in range(m+1)],
               [pouch(1,1-j/m) for j in range(m+1)])
        line=[pouch(2*i/n-1,0.) for i in range(n+1)]
        bottom=[pouch(2*i/n-1,1.) for i in range(n+1)]
        self.sweep(sides[0][::-1]+bottom[1:-1]+sides[1],'edge',.00165,sides=6)
        if warm:
            self.sweep(line,'edge',.0061,.0017,(0.,0.,1.),sides=10)
            self.stitch([p+Vector((0,.0017,-.0034)) for p in line])
            self.stitch([p+Vector((0,.0017,.0034)) for p in line])
            return
        self.sweep(line,'strap',.00182,sides=6)
        def track(u):
            return .28+.132*u+.023*cos(4*u)
        def zipline(v,dy):
            return [pouch(u,track(u)+v)+Vector((0,dy,0)) for u in us]
        us=[(i-19)*2/n for i in range(39)]
        tape=zipline(0.,.00086)
        self.sweep(tape,'coil',.005,.00148,(0.,0.,1.),sides=10)
        self.teeth(tape,(0.,0.,-1.),.0042)
        self.sweep(zipline(-.048,.001),'strap',.00236,sides=7)
        self.stitch(zipline(-.078,.00055))
        self.stitch(zipline(.051,.00053))
        u=us[33]
        self.pull(tape[33],.046,-1,lambda x,z:pouch(u+x/.132,track(u)-z/.119))
        # Sew the tag flush across a fold without burying its corners.
        def tag(x,t):
            return pouch(-.434+.156*x,.533+.136*t)+Vector((0.,.00151,0.))
        self.panel(tag,12,5,(.041,.016),'tab')
        for t in (.148,.852):
            self.stitch([tag(.16*i,t)+Vector((0.,.00028,0.)) for i in range(-5,6)],.0041)

    def opening(self):
        """The two sides and crown of the nylon pack open as one zipper."""
        n=45
        coords=[(-1,-.47+i*1.47/n) for i in range(n)]
        coords.extend([(-1+2*i/n,1) for i in range(n)])
        coords.extend([(1,1-i*1.47/n) for i in range(n+1)])
        def line(v,r):
            return [self.shape(x,v,w)+Vector((r*x,0.,r*w)) for x,w in coords]
        tape=line(.15,.00115)
        self.sweep(tape,'coil',.0054,.0016,(0,1,0),sides=10)
        self.teeth(tape,(0,1,0))
        for s in (-1,1):
            self.sweep(line(.15+.088*s,.001),'edge',.0021,sides=6)
            self.stitch(line(.15+.154*s,.0004),.0051)
        w=coords[-32][1]
        self.pull(tape[-32],.054,-1,lambda x,z:self.shape(1,.15+x/.058,w+z/.169),gusset=True)
        for s in (-1,1):
            seam=[]
            stitches=[]
            for j in range(57):
                h=self.welt+j*(1.-self.welt)/56
                u=s*(.917-.271*((h+.72)/1.72)**2)
                outward=Vector((.001*s,.001,.0002))
                seam.append(self.shape(u,1,h)+outward)
                stitches.append(self.shape(u-s*.038,1,h)+outward*.42)
            for j in range(1,16):
                v=1.-.049*j
                u=s*(.646-.012*j)
                outward=Vector((.0006*s,.0006*v,.001))
                seam.append(self.shape(u,v,1)+outward)
                stitches.append(self.shape(u-s*.038,v,1)+outward*.41)
            self.sweep(seam,'strap',.0019,sides=6)
            self.stitch(stitches,.0051)

    def cover(self):
        """A bound flap wraps the folded mouth, anchored on the back panel."""
        nx,ny=44,48
        def fold(u,t):
            hem=.302+.033*u+.035*sin(4*u+.82)+.125*u**8
            x=u*(.918+.056*sin(pi*t)-.082*t**13)
            v=min(1.,max(-1.,6.*t-2.))
            w=min(1.,.49+3.06*t,1.-(1.-hem)*(2*t-1.))
            p=self.shape(x,v,w)
            # Tension under the two leather straps. The centre and corners
            # droop in between; the free edges kick forward a little.
            slack=1.-_bell((abs(u)-.526)/.132)
            drape=.0033+.0059*slack+.0036*sin(8*u+5*t)*slack
            drape+=.0055*abs(u)**4+.003*sin(13*u+5*t)*t**5
            drape+=.005*_fold((t-.82+.16*u+.013*cos(6*u))/.075)*_bell((u+.71)/.26)
            p.y+=(.0004+drape*min(1.,6.*t))*v+.004*t**7
            p.z+=drape*w**5-.003*slack*sin(pi*t)**3
            p.x+=.012*u**5*min(1.,6.*t)
            return p
        def lid(u,t):
            # Radius of the turned fabric over the two top corners.
            return (fold(u,t)*2.+fold(u,t-.021)+fold(u,t+.021))*.25
        self.panel(lid,nx,ny,(.269,.278),'shell')
        def edging(inset):
            a,b=1.-inset,1.-.60*inset
            rim=[lid(-a,b*j/ny) for j in range(ny)]
            rim.extend(lid(a*(2*i/nx-1),b) for i in range(nx))
            rim.extend(lid(a,b-b*j/ny) for j in range(ny+1))
            return rim
        self.sweep(edging(0.),'edge',.00218,sides=8)
        self.stitch(edging(.038),.00425,.00042)
        self.sweep([lid(2*i/nx-1,0.) for i in range(nx+1)],'strap',.0023,sides=6)
        # A pleat folded into each side meets the stitched bottom corner.
        for side in (-1,1):
            seam=[self.shape(side,-.025+.064*sin(4.5*j/52),self.welt+(.988-self.welt)*j/52)
                  +Vector((.00058*side,0,0)) for j in range(53)]
            self.sweep(seam,'edge',.00171,sides=6)
            self.stitch([p+Vector((.00053*side,-.004,0.)) for p in seam])
            self.clasp(lid,side)

    def clasp(self,lid,side):
        """Saddle-stitched bridle leather, wire roller, tongue and keeper."""
        u=.526*side
        out=Vector((0.,1.,0.))
        up=Vector((0.,0.,1.))
        x=Vector((1.,0.,0.))
        belt=[]
        for j in range(1,49):
            t=j/48
            p=lid(u,t)
            normal=(lid(u+.01,t)-lid(u-.01,t)).cross(lid(u,t+.004)-lid(u,t-.004))
            belt.append(p+normal.normalized()*.0023)
        # Set the buckle on the panel under the projecting flap.
        q=self.shape(.431*side,1,.152)
        p=q+out*.0098
        def xyz(a,b,c):
            return p+x*a+out*b+up*c
        foot=self.shape(.43*side,1,-.097)+out*.0012
        loop=_interpolate([foot,(p+foot)*.5-out*.002,xyz(0.,-.002,-.004),
                xyz(0.,-.003,.001),xyz(0.,-.005,.004),xyz(0.,-.007,.002),q],3)
        self.sweep(loop,'base',.0135,.00172,sides=12)
        tab=xyz(.0025*side,.004,-.038)
        belt+=_interpolate([belt[-1],xyz(0.,.003,.012),xyz(0.,-.0003,.005),
                            xyz(0.,.0005,-.006),xyz(0.,.004,-.014),tab],4)[1:]
        self.sweep(belt,'tab',.0104,.0019,(-1,0,0),sides=12,topstitch=True,fixed=True)
        # Round the corners of the metal frame with closely spaced knots.
        corners=[(-.012,.012),(-.015,.009),(-.015,-.008),(-.012,-.011),
                 (.012,-.011),(.015,-.008),(.015,.009),(.012,.012)]
        frame=[xyz(a,.0036,c) for a,c in corners+[corners[0]]]
        self.sweep(_interpolate(frame,3),'zip',.00168,sides=8)
        self.sweep([xyz(a,.0036,-.011) for a in (-.011,.011)],'zip',.00225,sides=10)
        self.sweep([xyz(0.,.003,.011),xyz(0.,.005,.005),xyz(0.,.005,-.001)],
                   'zip',.00104,sides=7)
        keeper=[xyz(a,b,-.021) for a,b in ((-.012,-.005),(-.013,.004),
                       (-.011,.007),(.011,.007),(.013,.004),(.012,-.005))]
        self.sweep(_interpolate(keeper,3),'base',.0039,.00124,(0.,0.,1.),sides=8)
        for j in (0,1,2):
            pin=tab+Vector((-.001*side,.00112,.006+j*.016))
            self.sweep([pin,pin+.00114*out],'coil',.00144,sides=8)
        rivet=belt[39]
        self.sweep([rivet,rivet+.00269*out,rivet+.0034*out],'zip',.00293,sides=10)

    def base(self):
        """Turn the reinforced floor up into a low welt and double seam."""
        nx,ny,_=self.pattern
        edge=[]
        for sign in (1,-1):
            edge.extend(((1-2*i/nx)*sign,sign) for i in range(nx))
            edge.extend((-sign,(1-2*j/ny)*sign) for j in range(ny))
        edge.append(edge[0])
        def seam(h,d):
            return [self.shape(x,y,self.welt+h)+Vector((d*x,d*y,-.0004)) for x,y in edge]
        self.sweep(seam(0.,.00049),'base',.00183,sides=6)
        self.stitch(seam(.024,.00047),.0049)

    def harness(self):
        """Shoulder padding gives way to loose webbing at the adjusters."""
        warm=self.warm
        for s in (-1,1):
            start=self.shape(.447*s,-1.,.407 if warm else .714)
            end=self.shape(.815*s,-1.,-.659)
            radius=.0197 if warm else .028
            pad=.0046 if warm else .0074
            # A tighter right strap and a looser left one. Terminate the
            # foam against the adjuster and continue the unpadded webbing.
            spread=.122+s*.014 if warm else .133+s*.006
            depth=-.132 if warm else -.141
            bottom=.056+.013*s if warm else .083-.017*s
            arc=[start+Vector((0,.004,.005)),start+Vector((.006*s,-.014,-.022)),
                 (.52*start.x+.049*s,depth+.009,start.z-.067),
                 (.102*s,depth,.148 if warm else .184),
                 (.92*spread*s,depth+.014,bottom+.038),
                 (spread*s,depth+.029,bottom)]
            strap=_interpolate(arc,7)
            self.sweep(strap,'strap',radius,pad,twist=.32*s,sides=12,topstitch=True,fixed=True)
            slide=strap[-1]
            # Fold back around the centre rail of a ladder-lock buckle.
            for z in (-.007,.003,.012):
                center=slide+Vector((0,-.005-.28*z,z))
                self.sweep([center+Vector((u,0,0)) for u in (-.016,.016)],
                           'zip' if warm else 'coil',.00224,sides=7)
            for dx in (-.015,.015):
                self.sweep([slide+Vector((dx,-.005-.28*z,z)) for z in (-.009,.014)],
                           'zip' if warm else 'coil',.00235,sides=7)
            path=[slide+Vector((0,-.0065,.007)),slide+Vector((0,-.006,-.003)),
                  slide+Vector((0,.004,-.017)),end+Vector((s*.021,-.017,-.015)),
                  end+Vector((0,-.003,0.)),end+Vector((0,.003,.023))]
            self.sweep(_interpolate(path,4),'base',.0118,.00179,twist=.19*s,sides=10)
            # Loose tail doubles over the lower rail and falls onto the
            # desk. Keep the last section horizontal and the edge rolled.
            x,y=slide.x,slide.y
            reach=.034 if (warm and s<0) or (not warm and s>0) else .051
            loose=[slide+Vector((0,-.007,-.003)),slide+Vector((0,-.013,-.013)),
                   (x,y-.016,bottom*.30),(x,y-.018,.007),
                   (x,y-.022,.0026),(x,y-.026,.00165),
                   (x,y-reach+.003,.00163),(x,y-reach,.0023)]
            tail=_interpolate(loose,4)
            for point in tail:
                point.z=max(.00166,point.z)
            self.sweep(tail,'strap',.0101,.00166,sides=12)

    def handle(self):
        if self.warm:
            # Narrow leather handle carried behind the fold.
            a,b=(self.shape(s*.399,-.974,1.) for s in (-1,1))
            mat='tab'
            d=.046
            rise=.064
            width=.009
        else:
            # Woven loop folded back against the padded shoulders.
            a,b=(self.shape(s*.403,-.53,1.) for s in (-1,1))
            mat='strap'
            d=.052
            rise=.022
            width=.013
        mid=(a+b)*.5
        path=[a+Vector((0.,0.,-.006)),a+Vector((.002,-.003,.006)),
              a+Vector((.009,-d*.64,rise*.74)),mid+Vector((-.026,-d,rise*.97)),
              mid+Vector((.011,-d,rise)),b+Vector((-.016,-d*.76,rise*.72)),
              b+Vector((-.003,-.006,.009)),b+Vector((0.,0.,-.006))]
        self.sweep(_interpolate(path,6),mat,width,.0029,(0,1,0),.636,12,topstitch=True)


def bag(item,leather=False):
    """Build the canvas rucksack or the partially loaded nylon daypack."""
    pack=_Pack(item,leather)
    pack.shell()
    pack.base()
    if leather:
        pack.cover()
    else:
        pack.sleeves()
        pack.opening()
    pack.front_pocket()
    pack.harness()
    pack.handle()
