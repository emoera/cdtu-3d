"""Free-standing daypacks for the detailed Yibin classroom and gallery.

Local +y points towards the external front pocket. All dimensions in metres.
Deformation is a rest shape for two different loads. These are illustrative
personal belongings, not a measured inventory or a time-dependent simulation.
"""
from math import cos, sin, exp, pi, tau
from mathutils import Vector


def _materials(b, warm):
    from lookdev import Graph
    palette = {
        'shell': ('#ad7250', '#40556e'),
        'base': ('#703e2d', '#243346'),
        'edge': ('#794735', '#182335'),
        'strap': ('#925838', '#35445a'),
        'stitch': ('#d8af7a', '#8997ae'),
        'coil': ('#443129', '#18191e'),
        'zip': ('#a4815e', '#93999f'),
        'mesh': ('#714939', '#2d3a4b'),
        'tab': ('#5f3829', '#85624b'),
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
        wear=g.remap(texture,.24,.78,.61,1.39,-1190,640)
        dye=g.mix(mat.diffuse_color,wear,.76,-845,625,'MULTIPLY')
        rough=g.remap(lint,.22,.78,.68,.94,-850,200)
        scale=tau/(.0028 if key=='mesh' else .00155)
        warp=g.vec('DOT_PRODUCT',uv,(scale,0.,0.),-1450,-160)
        weft=g.vec('DOT_PRODUCT',uv,(0.,scale*1.13,0.),-1450,-404)
        a=g.op('SINE',warp,0,-1150,-160)
        c=g.op('SINE',weft,0,-1150,-404)
        weave=g.op('MULTIPLY',a,c,-915,-319)
        relief=g.mix(lint,weave,.37,-676,-135)
        fleck=g.remap(lint,.26,.77,.53,1.47,-705,400)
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
        g.set(p.inputs['Normal'],g.bump(relief,.63,.00067,-91,-170))
        g.set(p.inputs['Sheen Weight'],.16 if key!='tab' else .05)
        g.set(p.inputs['Sheen Roughness'],.78)
        g.set(p.inputs['Sheen Tint'],tuple(c**.45 for c in mat.diffuse_color))
        g.set(p.inputs['Specular IOR Level'],.17)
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
        self.height=.394 if warm else .414
        self.width=.144 if warm else .155
        self.lean=-.025 if warm else .019
        self.phase=1.71 if warm else .25

    def add(self, points, faces, mat, uv=None):
        # The enclosing wall basis is left-handed, so reverse the winding.
        if uv is not None and hasattr(self.b,'print_uv'):
            start=len(self.b.f)
            for i,coords in enumerate(uv):
                self.b.print_uv[start+i]=coords[::-1]
        self.b.mesh([self.item.p(*q) for q in points],
                    [tuple(reversed(face)) for face in faces],self.mat[mat])

    def sweep(self, points, mat, r, flat=None, axis=(1.,0.,0.), twist=0., sides=7,
              topstitch=False):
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
            if mat=='coil':w=Vector(axis)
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

    def shape(self,u,v,w,part='main'):
        """Map a welded cube to a fabric panel with a compressed footprint.

        u, v, w in [-1,1]. Upper seams pucker at the sides. Diagonal folds
        develop between the overfilled compartment and the indented bottom.
        """
        small=part=='pouch'
        stiff=self.warm
        phase=self.phase
        exponent=(5.4 if small else 5.75)-max(w,0)*(1 if stiff else 2.04)
        norm=max(1e-8,abs(u)**exponent+abs(v)**exponent+abs(w)**exponent)**(-1./exponent)
        x,y,h=u*norm,v*norm,.5+.5*w*norm
        if small:
            # Pouch is stitched into the front webbing and sags under load.
            wrinkle=.004*_fold((h-.26-.14*x)/.075)*_bell((x+.62)/.43)
            wrinkle+=.005*_fold((h-.53+.3*x)/.066)*_bell((x-.74)/.37)
            neck=.0024*sin(17*x+3*h)*_bell((h-.95)/.14)
            return Vector((x*(.114 if stiff else .129)+.003*sin(3*h+phase),
                  .084+(.036 if stiff else .045)*y+wrinkle+neck+.0035*sin(5*x+2*h),
                  (.048 if stiff else .034)+h*(.146 if stiff else .164)
                  +.0065*x*sin(phase+2*h)+.011*x*x-.0031*cos(7*x+phase)*h))
        a=abs(x)
        # Diagonal compression creases are strongest near side seams and
        # at the shoulder straps. Different held loads move the fold centres.
        y0=-.35+phase*.3
        lower=_bell((h-.14)/.16)
        shoulder=_bell((h-.822)/.155)
        corners=_bell((a-.893)/.29)
        crease=.0092*_fold((h-.145-.113*x-.028*cos(5*x+phase))/.039)*_bell((x+.58)/.575)
        crease+=.0084*_fold((h-.251+.164*x+.026*sin(6*x))/.044)*_bell((x-.65)/.46)
        crease+=.0072*_fold((h-.787-.102*x)/.039)*_bell((x+.68)/.4)
        crease+=.009*_fold((h-.65+.133*x+.026*sin(7*x+phase))/.044)*_bell((x-.86)/.39)
        crease+=.0048*_fold((h-.57+.096*x-.014*sin(3*x+phase))/.035)*_bell((x-y0)/.48)
        # Radiating tucks start under each handle attachment. The centre
        # of the front pocket has tension along the sewn edge, not a pleat.
        crease+=shoulder*(.0052*_fold((x+.36-.92*(1-h))/.104)*_bell((h-.905)/.132)
                         +.0041*_fold((x-.41+.4*(1-h)+.057*sin(21*h+phase))/.127))
        crease-=.007*_bell((x-.27*sin(phase*3))/.43)*_bell((h-.88)/.124)
        crease+=.0014*sin(14*x+.71*cos(8*y)+3*h+phase)*shoulder
        pinch=.007*_fold((h-.289-.11*y)/.05)+.006*_fold((h-.38+.159*y)/.032)
        pinch+=.01*_fold((h-.66+.1*y+.068*sin(3*y+phase))/.058)
        pinch+=.0045*sin(38*y+phase+4*h)*lower
        crease+=.002*sin(12*x+21*y+46*h)*corners*(lower+shoulder)
        sway=self.lean*h**1.54+.0046*sin(10*h+phase)*h
        radius=self.width*(1.-(.077 if stiff else .133)*h+.052*lower)
        radius+=.61*pinch+.0026*sin(12*h+phase+5*y)
        depth=(.083 if stiff else .092)*(1-.138*h)+.008*_bell((h-.53)/.23)
        depth+=crease+.0034*sin(7*x+phase+6*h)
        sag=-.018*h*h-.005*h+.009*sin(4*h+phase)*h
        z=self.height*h-.0052+.008*x*h+.005*sin(8*x+phase)*h**4
        # At the contact patch, transfer changes of load into the sides.
        z+=.0034*x*y*h*lower+.0031*sin(8*y+phase+5*x)*h**5
        return Vector((x*radius+sway,y*depth+sag,max(0.,z)))

    def size(self,part):
        if part=='main':
            return 2*self.width,.166 if self.warm else .184,self.height
        return (.228,.072,.146) if self.warm else (.258,.09,.164)

    def shell(self, part, nx, ny, nz):
        """A single closed, shared-vertex surface with a reinforced base."""
        ids={}
        points=[]
        faces={k:[] for k in ('shell','base')}
        uv={k:[] for k in faces}
        size=self.size(part)
        n=(nx,ny,nz)
        def vertex(q):
            q=tuple(q)
            if q not in ids:
                ids[q]=len(points)
                points.append(self.shape(*(2*t/s-1 for t,s in zip(q,n)),part))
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
                        key='base' if base/(4*nz)<(.164 if part=='main' else .091) else 'shell'
                        faces[key].append(order if side else order[::-1])
                        uv[key].append(coords if side else coords[::-1])
        # Reindex to avoid leaving any unused vertices in either material.
        for key,patch in faces.items():
            used=dict.fromkeys(i for face in patch for i in face)
            idx={i:j for j,i in enumerate(used)}
            self.add([points[i] for i in idx],[tuple(idx[i] for i in f) for f in patch],key,uv[key])

    def pull(self, part, u, v, w, length, side=1, gusset=0):
        """Metal slider with folded cord pull resting on the fabric."""
        p=self.shape(u,v,w,part)
        size=self.size(part)
        up=Vector((0.,0.,1.))
        out=Vector((gusset,0.,0.)) if gusset else Vector((0.,1.,0.))
        across=out.cross(up)
        def fit(x,y,z):
            pos=p+x*across+z*up
            if z>=-.01:return pos+y*out
            # Trace the bulge under the cord back to its pattern coordinates.
            # Only the tip lies flush. Leave room for the bend at the eyelet.
            coords=[u,v,w]
            q=p
            for _ in range(3):
                delta=across*(pos-q).dot(across)+up*(pos.z-q.z)
                for i in range(3):
                    coords[i]+=2*delta[i]/size[i]
                q=self.shape(*coords,part)
            surface=(q-p).dot(out)
            t=min(1.,(-z-.01)/(length-.014))
            return pos+out*max(surface+.0022,y+t*(surface-.0059))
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

    def seams(self):
        # The opening is a continuous double welt up both gussets and
        # over the crown. Both pockets keep their real side/end panels.
        for part,depth in (('main',.16),('pouch',.27)):
            lo=-.51 if part=='main' else -.73
            n=39 if part=='main' else 23
            uv=[(-1,lo+i*(1-lo)/n) for i in range(n)]
            uv.extend([(-1+2*i/n,1) for i in range(n)])
            uv.extend([(1,1-i*(1-lo)/n) for i in range(n+1)])
            def line(v,r):
                return [self.shape(u,v,w,part)+Vector((r*u,0,r*w)) for u,w in uv]
            scale=1 if part=='main' else .84
            tape=line(depth,.001)
            self.sweep(tape,'coil',.0054*scale,.0016,(0,1,0),sides=8)
            for s in (-1,1):
                shift=.058 if part=='main' else .121
                self.sweep(line(depth+s*shift,.001),'edge',.0021*scale,sides=5)
                self.stitch(line(depth+s*shift*1.62,.00014),.0051,.00035)
            self.teeth(tape,(0,1,0))
            side=1 if self.warm else -1
            if part=='pouch':side=-side
            u,w=uv[-1-n*2//3 if side>0 else n*2//3]
            self.pull(part,u,depth,w,.048 if part=='main' else .032,-1,side)
        # Bind the front gusset to the body just inside its seam allowance.
        for side in (-1,1):
            seam=[]
            stitches=[]
            for j in range(50):
                h=-.645+j*.032
                u=side*(.853-.188*((h+.773)/1.72)**2)
                outward=Vector((.0012*side,.00088,.0003))
                seam.append(self.shape(u,1,h)+outward)
                stitches.append(self.shape(u-side*.038,1,h)+outward*.19)
            # Roll the seam over the shoulder, terminating beneath the
            # outer lip of the main zipper instead of on the front face.
            for j in range(18):
                h=min(1.,.956+.023*j)
                depth=1.-.052*max(0,j-2)
                u=side*(.661-.009*j)
                outward=Vector((.00055*side,.0008*depth,.00114))
                seam.append(self.shape(u,depth,h)+outward)
                stitches.append(self.shape(u-side*.038,depth,h)+outward*.19)
            self.sweep(seam,'strap',.00178,sides=6)
            self.stitch(stitches,.0051,.00043)
        # Front zipper cut into the pouch follows its displacement.
        pattern=[]
        for i in range(47):
            t=i/46
            u=1.704*t-.852
            w=(.293 if self.warm else .366)+.054*sin(3*t+self.phase)+.061*u
            pattern.append((u,w))
        def pocket_line(dz,dy):
            step=dz/(.073 if self.warm else .082)
            return [self.shape(u,1,w+step,'pouch')+Vector((0.,dy,0.)) for u,w in pattern]
        edge=pocket_line(0.,.00026)
        self.sweep(edge,'coil',.0042,.0015,(0,0,1),sides=10)
        self.teeth(edge,(0,0,-1),.0043)
        self.sweep(pocket_line(.0053,.0008),'edge',.00165)
        self.stitch(pocket_line(.0092,.00019),.0057,.00046)
        self.stitch(pocket_line(-.0068,.00019),.0052,.00041)
        u,w=pattern[38 if self.warm else 5]
        self.pull('pouch',u,1,w,.043,-1 if self.warm else 1)
        if not self.warm:
            # A short binding tape stitched across the lower pocket.
            tag=[]
            for i in range(14):
                p=self.shape(-.456+i*.032,1,-.374,'pouch')
                tag.append(p+Vector((0,.0016,0)))
            self.sweep(tag,'tab',.0085,.0015,(0,0,1),sides=10)
            for z in (-.0058,.0058):
                self.stitch([p+Vector((0,.00137,z)) for p in tag],.0044)
            # A second diagonal accessory zipper on the dark pack.
            opening=[(-.73+i*.037,.281+.091*sin(i*.045)) for i in range(41)]
            seam=[self.shape(u,1,w) for u,w in opening]
            self.sweep(seam,'coil',.0043,.00154,(0,0,1),sides=8)
            self.teeth(seam,(0,0,-1),.0043)
            self.stitch([self.shape(u,1,w+.033)+Vector((0,.00016,0)) for u,w in opening])
            u,w=opening[29]
            self.pull('main',u,1,w,.052)
        else:
            # A short loop of leather below a reinforced D-ring.
            anchor=self.shape(-.09,1,.38)
            path=[anchor+Vector(d) for d in ((-.012,.001,.004),(-.013,.006,-.012),
                         (-.01,.009,-.023),(.01,.009,-.023),(.013,.006,-.012),(.012,.001,.004))]
            self.sweep(_interpolate(path,4),'zip',.0023)
            tongue=[anchor+Vector(d) for d in ((0,-.004,.037),(0,.003,.02),
                    (0,.007,-.005),(0,.009,-.018),(0,.002,-.012))]
            self.sweep(_interpolate(tongue,4),'tab',.009,.0018,sides=10)

    def straps(self):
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
                    u=-.823+t*(.837 if self.warm else .767)+.023*t*cos(6*f+self.phase)
                    p=self.shape(side,v,u)
                    elastic=.0018*sin(38*f+.45*sin(7*t))*(.36+t*.64)
                    # Ease the sleeve into three sewn edges. The elastic
                    # rim stays free to gather above the closed bottom.
                    fullness=sin(pi*f)**.61*min(1.,4*t)**.64
                    p.x+=side*(.00043+fullness*(.014+.008*t+elastic))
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
            # Padded shoulder straps droop away from the back panel.
            h=self.height
            lean=self.lean
            shoulder=[(lean+.059*side,-.067,h-.038),(.091*side,-.122,h-.09),
                      (.114*side,-.141,h-.156),(.123*side,-.149,.167),
                      (.127*side,-.137,.106),(.144*side,-.112,.084)]
            path=_interpolate(shoulder,8)
            self.sweep(path,'strap',.027,.0073,twist=.44*side,sides=10)
            self.sweep(_interpolate([shoulder[-2],shoulder[-1],(.153*side,-.082,.046),
                  (.14*side,-.051,.025),(.104*side,-.023,.022)],5),
                  'base',.013,.0019,twist=-.63*side,sides=10)
            self.sweep([(.126*side,-.139,.111),(.128*side,-.141,.089)],
                       'coil',.022,.009,sides=10)
        # Reinforced ends sit directly on the puckered crown. Carry each
        # end of the loop through its crosswise row of fastening stitches.
        feet=[]
        for side in (-1,1):
            patch=[self.shape(side*u,-.36,1)+Vector((0.,0.,.0012))
                   for u in (.242,.285,.337,.398,.458,.515)]
            self.sweep(patch,'base',.015,.002,(0,1,0),sides=8)
            feet.append(patch[3])
            for index in (1,4):
                pt=patch[index]+Vector((0.,0.,.0021))
                self.stitch([pt+Vector((0.,d,0.)) for d in (-.012,.012)],.00345,.00046)
        a,b=feet
        mid=(a+b)*.5
        path=_interpolate([a-Vector((0.,0.,.003)),a+Vector((.002,-.002,.01)),
                 a+Vector((.009,-.008,.024)),mid+Vector((-.019,-.011,.035)),
                 mid+Vector((.012,-.008,.038)),b+Vector((-.018,.001,.03)),
                 b+Vector((-.003,.003,.013)),b-Vector((0.,0.,.003))],5)
        self.sweep(path,'strap',.012,.003,(0,1,0),.52,10,topstitch=True)


def bag(item,leather=False):
    """Drop-in implementation of _PersonalItems.backpack(self, leather)."""
    pack=_Pack(item,leather)
    pack.shell('main',40,26,54)
    pack.shell('pouch',32,14,24)
    pack.seams()
    pack.straps()
