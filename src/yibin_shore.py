"""Metric bank profiles shared by the lake planting and stone meshes."""
from math import cos, floor, hypot, pi, radians, sin, tanh, tau
from random import Random

# The inferred submerged planting ledge is 11 cm below the waterline.
# Its outside face returns to the lake bed at -3.15 m.
LEDGE = -1.69
ROOT = LEDGE - .045


def activity_bank(x, y):
    """The stepped quay and adjoining curved bank in survey metres."""
    return -96. < x < -58. and 74. < y < 161.


def stair_returns(b, plan):
    """Continue the quay down both sides of the activity-centre excavation.

    The two ends of the coping meet the stair at different setbacks. Read
    each intersection from the actual sandstone edge. Keep the returns clear
    of the stair treads and embed the ends into the existing retaining wall.
    """
    x,y,yaw = next(q['pose'] for q in plan['buildings'] if q['kind']=='activity')
    angle = radians(yaw)
    c,s = cos(angle),sin(angle)
    bank = next(q for q in plan['surfaces'] if q['mat']=='sandstone')
    for sign in (-1,1):
        # The stair cut runs from 33 to 44 m out, 25.6 m wide at u = -18.
        side = -18+sign*12.8
        end = min((a-x)*s-(d-y)*c for a,d in bank['v']
                  if abs((a-x)*c+(d-y)*s-side)<.01 and 33<(a-x)*s-(d-y)*c<44)
        start,end = 32.96,end+.07
        u,v = side+sign*.222,(start+end)*.5
        low,high = bank['bottom']+.02,bank['z']-.008
        b.box((x+u*c+v*s,y+u*s-v*c,(low+high)*.5),
              (.46,end-start,high-low),'sandstone',angle)


class Bank:
    """Local tangent and water-facing normal from the survey polygon."""
    def __init__(self, plan):
        self.cells = {}
        self.rings = []
        for ring in plan['shore']:
            pairs = list(zip(ring, ring[1:]))
            sign = 1 if sum(x*v-y*u for (x,y),(u,v) in pairs) < 0 else -1
            edges = []
            for (x,y),(u,v) in pairs:
                length = hypot(u-x, v-y)
                if length < .00001:
                    continue
                a, b = (u-x)/length, (v-y)/length
                edge = x, y, a, b, length, sign*b, -sign*a
                edges.append(edge)
                for i in range(floor((min(x,u)-4)/8), floor((max(x,u)+4)/8)+1):
                    for j in range(floor((min(y,v)-4)/8), floor((max(y,v)+4)/8)+1):
                        self.cells.setdefault((i,j), []).append(edge)
            self.rings.append(edges)

    def nearest(self, x, y):
        best = float('inf')
        hit = None
        for u,v,a,b,length,nx,ny in self.cells.get((floor(x/8),floor(y/8)), ()):
            s = max(0, min(length, (x-u)*a+(y-v)*b))
            px, py = u+s*a, v+s*b
            d = hypot(px-x, py-y)
            if d < best:
                best = d
                hit = px, py, nx, ny, (x-px)*nx+(y-py)*ny
        return hit

    def seat(self, x, y, setback):
        """Keep the entire root disk on its side of the coping, even at bends."""
        for _ in range(6):
            hit = self.nearest(x,y)
            if hit is None:
                break
            px,py,nx,ny,d = hit
            if (d-setback)*setback >= -1e-6:
                break
            x,y = px+nx*setback, py+ny*setback
        return x,y

    def shelf(self, b):
        for ring in self.rings:
            rows = []
            for i,(x,y,_,_,_,nx,ny) in enumerate(ring):
                ax,ay = ring[i-1][-2:]
                scale = 1/max(.95, 1+ax*nx+ay*ny)
                rows.append([(x+(nx+ax)*r*scale, y+(ny+ay)*r*scale, h)
                             for r,h in ((0.,LEDGE),(2.92,LEDGE),(3.58,-3.16))])
            for prev,row in zip(rows[-1:]+rows,rows):
                for j in (0,1):
                    b.face([prev[j],prev[j+1],row[j+1],row[j]], 'soil')


def boulder(b, x, y, radius, height, material):
    """Closed, water-worn stone. Correlated relief retains bedding and chips."""
    rng = Random(round(x*31091+y*9888))
    angle = rng.random()*tau
    ux,uy = cos(angle),sin(angle)
    width = rng.uniform(.57,.94)
    skew = rng.uniform(-.27,.27)
    slope = rng.uniform(-.28,.28)
    p,q,t = (rng.random()*tau for _ in range(3))
    # The base penetrates the ledge. A low shoulder undercuts the crown.
    base = LEDGE - .09
    vertices = [(x,y,base)]
    faces = []
    n = (18,14,8)[b.lod] if radius > .43 else (12,10,7)[b.lod]
    layers = (8,6,4)[b.lod] if radius > .43 else (6,5,4)[b.lod]
    close = b.lod < 2 and activity_bank(x,y)
    if close:
        if material in ('life_lichen','life_wet','life_river'):
            # Secondary gravel fills the interstices of the primary riprap.
            # Boulder-sized rubble would cover entire nearby root disks.
            size = .24*tanh(radius/.24)
            height = .17+(height-.17)*size/radius
            radius = size
        n += 9
        layers += 4
    for j in range(1,layers):
        v = pi*j/layers
        w = .5-.5*cos(v)
        ring = len(vertices)
        for i in range(n):
            a = tau*i/n
            r = sin(v)**.62 * (1+.105*cos(3*a+p+w)+.067*sin(4*a+q)+.039*sin(7*a+t-2*w))
            dx = r*cos(a) + skew*w
            dy = r*sin(a)*width
            h = w + w*(1-w)*(slope*dx+.15*cos(a+q)+.09*sin(3*a+p+v)+.05*sin(6*a+t))
            if close:
                # Local fracture planes cut the otherwise rounded shoulders.
                # Shallow recesses follow sloping bedding into the wet zone.
                bed = h+.13*dx-.09*dy
                seam = max(0., 1.-abs(bed-.45-.11*sin(q))/.11)
                chip = max(0., cos(a+t)-.71)*.62
                scale = 1.-sin(v)*(.082*seam+chip+.029*sin(11*a+4*v+p))
                dx *= scale
                dy *= scale
                h += w*(1.-w)*(.092*sin(7*a+3*v+t)-chip)
            vertices.append((x+radius*(ux*dx-uy*dy),y+radius*(uy*dx+ux*dy),base+height*h))
            k,m = ring+i,ring+(i+1)%n
            faces.append((0,m,k) if j==1 else (k-n,m-n,m,k))
            if j==layers-1:
                faces.append((k,m,ring+n))
    vertices.append((x+radius*ux*skew,y+radius*uy*skew,base+height))
    b.mesh(vertices,faces,material)
