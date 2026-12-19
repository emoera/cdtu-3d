"""Pidu interior circulation. Both stair positions are reconstructions.

The 2025 P03 directory identifies 2F–7F as the library. The 2018 and
2024 auditorium photographs show the upper rear wall and exit positions.
There is no measured stair plan for either building. Keep the new runs
in an unoccupied bay of the existing envelope. See docs/indoor-walk.md.
"""
from math import ceil, hypot


# Two 1.70 m flights with a 200 mm gap. Both models have an empty bay at
# this local X. Y is measured from their respective approach landings.
LEFT, MID, RIGHT = 14.0, 15.8, 17.6
FRONT = 13.40
GOING = .31
TURN = 1.72
BACK = FRONT + 11 * GOING + TURN
STONE = 'pdi_link_stone'
STRIP = 'pdi_link_nosing'
WALL = 'pdi_plaster_warm'
RAIL = 'pdi_stainless'
PANE = 'pdi_glass_clear'


def _block(b, x0, x1, y0, y1, z0, z1, material):
    b.box(((x0+x1)/2, (y0+y1)/2, (z0+z1)/2),
          (x1-x0, y1-y0, z1-z0), material)


def _palette(b, note):
    b.define(STONE, '#b9b6ac', .46, .01)
    b.define(STRIP, '#54575a', .53, .11)
    if getattr(b, 'parent', None) is not None:
        b.parent['室内交通推定'] = note


def _guard(b, p, q, z, top=1.12):
    """Straight glass guard, brush-finished channel, handrail and mullions."""
    x, y = p
    u, v = q
    length = hypot(u-x, v-y)
    dx, dy = (u-x)/length, (v-y)/length
    mid = ((u+x)/2, (v+y)/2)
    for h, w, thick, m in ((.063, .088, .126, 'pdi_steel_dark'),
                           ((top+.07)/2, .017, top-.18, PANE),
                           (top-.025, .065, .05, RAIL)):
        b.box((*mid, z+h), (length if dx else w, length if dy else w, thick), m)
    count = ceil(length / 1.48)
    for i in range(count+1):
        d = .018 + i*(length-.036)/count
        b.box((x+d*dx, y+d*dy, z+(top+.07)/2), (.036,.036,top-.16), RAIL)


def _flight(b, x, start, end, low, high, n, side):
    """Solid risers, a continuous inclined soffit and a pair of handrails.

    side points toward the central well. Glass covers the open side, with
    spaced brackets anchoring the opposite handrail to the plaster wall.
    """
    rise = (high-low) / n
    step = (end-start) / n
    # Set the inclined waist 14 mm in from the tread ends. A flush side
    # would leave the plaster and stone triangles coplanar in the well.
    verts = [(x+u, y, z-dz) for dz in (.19, 0)
             for u, y, z in ((-.836,start,low), (.836,start,low), (.836,end,high), (-.836,end,high))]
    faces = [(0,3,2,1), (4,5,6,7), (0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7)]
    # The plastered underside is a collision surface, never a footpath.
    b.mesh(verts, faces if step > 0 else [f[::-1] for f in faces], WALL)
    for i in range(n):
        y = start + i*step
        z = low + (i+1)*rise
        b.box((x, y+step*.5, z-rise/2), (1.70,abs(step),rise), STONE)
        # One recessed anti-slip band, two in the close view.
        for offset in ((.042,.080) if not b.lod else (.042,)):
            edge = y + (offset if step > 0 else -offset)
            b.face([(x+u,edge+v,z+.001) for u,v in
                    ((-.78,-.012),(.78,-.012),(.78,.012),(-.78,.012))], STRIP)

    segments = (14, 9, 6)[b.lod]
    for s in (-1,1):
        axis = x + s*.765
        b.rod((axis,start,low+1.06), (axis,end,high+1.06), .032, RAIL, n=segments)
        if s == side:
            # A laminated panel and a sloped dark base channel follow the
            # stair pitch. Use one pane per post bay in the two close LODs.
            count = 3 if b.lod < 2 else 1
            for i in range(count):
                vs = []
                for t, h in ((i/count,.15), ((i+1)/count,.15),
                             ((i+1)/count,1.02), (i/count,1.02)):
                    vs.append((axis,start+t*(end-start),low+t*(high-low)+h))
                b.face(vs, PANE)
            b.rod((axis,start,low+.155), (axis,end,high+.155), .032, 'pdi_steel_dark', n=5)
        for t in (0,1/3,2/3,1):
            y, z = start+t*(end-start), low+t*(high-low)
            if s == side:
                b.box((axis,y,z+.527), (.036,.036,1.07), RAIL)
            else:
                b.rod((axis,y,z+1.04), (x+s*.855,y,z+.97), .016, RAIL, n=5)
            if not b.lod and t in (0,1):
                b.sphere((axis,y,z+1.06), .032, RAIL, n=10, rings=6)


def _marker(b, x, y, z, number, turn=False):
    """Small in-model floor locator. The colour follows the directory in P03."""
    b.box((x,y,z), (.76 if turn else .54,.046,.48), 'pdi_cnc_blue')
    if turn:
        # At a half landing, direct visitors to the *next* level.
        for sign in (-1, 1):
            verts = [(x+dx,y-.024,z+sign*dz) for dx,dz in
                     ((.241,0),(.295,0),(.192,.104),(.138,.104))]
            b.face(verts if sign > 0 else verts[::-1], 'pdi_plaster_white')
        x -= .106
    bars = ((0,.126,.123,.026),(.064,.063,.026,.126),(.064,-.063,.026,.126),
            (0,-.126,.123,.026),(-.064,-.063,.026,.126),(-.064,.063,.026,.126),
            (0,0,.123,.026))
    for offset, strokes in ((-.10, ('01643','01623','5612','05623','056423','012')[number-2]),
                            (.10, '0564')):
        for i in strokes:
            u,h,w,d = bars[int(i)]
            b.face([(x+offset+u+dx,y-.024,z+h+dz) for dx,dz in
                    ((-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2))], 'pdi_plaster_white')


def _core(b, front, levels, n, ceiling, library):
    """Stack pairs of flights only where there are real landings."""
    turn = front+n*GOING
    back = turn+TURN
    low, high = levels[0], levels[-1]
    # Walls sit outside the cut-out. Keep the passage around the back and
    # the adjacent window bays clear, including the library's reading alcove.
    for x in (LEFT-.075, RIGHT+.075):
        b.box((x,(front+back)/2,(low+ceiling)/2), (.15, back-front, ceiling-low), WALL)
    _block(b, LEFT-.15,RIGHT+.15,back,back+.15,low,ceiling,WALL)
    # Close the inaccessible underside on the starting floor. The uppermost
    # landing has a real guard across the unused flight, not an invisible stop.
    plinth = (low+levels[1])*.5-.19
    _block(b, MID-.10,RIGHT,front,turn,low,plinth,WALL)
    _block(b, LEFT,RIGHT,turn,back,low,plinth,WALL)
    _block(b, MID-.10,RIGHT,front,front+.11,plinth,levels[1]-.19,WALL)
    _guard(b, (LEFT,front-.035), (MID+.10,front-.035), high)
    for i, (a,c) in enumerate(zip(levels,levels[1:])):
        mid = (a+c)*.5
        _flight(b, LEFT+.85, front, turn, a, mid, n, 1)
        _flight(b, RIGHT-.85, turn, front, mid, c, n, -1)
        _block(b, LEFT,RIGHT,turn,back,mid-.19,mid,STONE)
        for y,z in ((turn,mid), (front,c)):
            b.rod((MID-.185,y,z+1.06),(MID+.185,y,z+1.06),.032,RAIL,n=6)
            b.box((MID,y,z+.565),(.334,.017,.922),PANE)
            b.box((MID,y,z+.078),(.36,.05,.113),'pdi_steel_dark')
        # Diffuse linear wall light above each half landing.
        b.box((MID,back-.059,mid+2.33), (1.18,.118,.104), 'pdi_steel_dark')
        b.box((MID,back-.092,mid+2.29), (1.12,.092,.048), 'pdi_led_white')
        if library:
            _marker(b, MID, back-.025, mid+1.5, i+3, turn=True)
        if b.lod < 2:
            for x in (LEFT+.014,RIGHT-.014):
                b.box((x,(turn+back)/2,mid+.069),(.028,TURN,.138),'pdi_stone_plinth')
            b.box((MID,back-.016,mid+.069),(RIGHT-LEFT-.06,.032,.138),'pdi_stone_plinth')
    if library:
        _marker(b, RIGHT-.85, front-.024, low+1.52, 2)


def library_slab(b, width, depth, shaft_w, shaft_d, z0, z1, material):
    """Preserve the atrium and cut a separate opening for the 3.60 × 5.13 m stair."""
    x,y = width*.5, depth*.5
    u,v = shaft_w*.5, shaft_d*.5
    # End each cut halfway into the 150 mm side walls so the marble edge
    # cannot flicker through plaster in the stairwell.
    cut_l, cut_r, rear = LEFT-.075, RIGHT+.075, BACK+.075
    assert x > cut_r and y > rear and v < FRONT
    for left,right,front,back in ((-x,x,-y,-v), (-x,-u,-v,v), (u,x,-v,v),
                                  (-x,x,v,FRONT), (-x,cut_l,FRONT,rear),
                                  (cut_r,x,FRONT,rear), (-x,x,rear,y)):
        _block(b,left,right,front,back,z0,z1,material)


def library_links(b, levels, ceiling, shaft_w, shaft_d):
    """2F to 7F only. P03 identifies research offices and archives above."""
    _palette(b, '图书馆二至七层连通，后侧折返梯的位置、形式和尺寸均为推定')
    _core(b, FRONT, levels, 11, ceiling, True)
    # The existing 4F+ light well had an unguarded edge. Protect each public
    # level without projecting the glass or posts over the skylight.
    u,v = shaft_w/2+.10, shaft_d/2+.10
    for z in levels[2:]:
        for s in (-1,1):
            _guard(b, (-u,s*v), (u,s*v), z)
            _guard(b, (s*u,-v+.045), (s*u,v-.045), z)


def _gallery_doors(b, rear, level, ceiling, half):
    """Upper portals correspond to the paired signs in the two reverse views."""
    wall = rear-1.12
    axis, radius = 5.77, .91
    head = level+2.34
    for x0, x1 in ((-half,-axis-radius), (-axis+radius,axis-radius), (axis+radius,half)):
        _block(b,x0,x1,wall-.14,wall+.14,level,head,'pdi_ch_wall')
    _block(b,-half,half,wall-.14,wall+.14,head,ceiling,'pdi_ch_wall')
    for s in (-1,1):
        x = s*axis
        for k in (-1,1):
            # Mahogany paired leaves folded open against the jambs. Their
            # hinges clear the rear cross-aisle and the carpeted seat row.
            b.box((x+k*(radius-.034),wall,level+1.15),(.068,.30,2.30),'pdi_mahogany')
            b.box((x+k*(radius-.099),wall-.56,level+1.14),(.061,.82,2.28),'pdi_mahogany')
            b.box((x+k*(radius-.141),wall-.565,level+1.02),(.038,.705,.057),RAIL)
            if b.lod < 2:
                for h in (.25,1.1,2.02):
                    b.cylinder((x+k*(radius-.066),wall-.158,level+h),.017,.119,RAIL,n=7)
        b.box((x,wall,head-.021),(radius*2,.30,.042),'pdi_mahogany')
        b.box((x,wall+.17,head+.21),(.94,.06,.29),'pdi_ch_grille')
        b.box((x,wall+.204,head+.21),(.812,.015,.186),'pdi_exit_green')
        # Return the old side acoustic walls to the new rear opening.
        b.box((s*(half+.14),rear-.56,(ceiling+level)/2),
              (.28,1.12,ceiling-level),'pdi_ch_joint')


def changhong_link(b, rear, floor, balcony, ceiling, width):
    """Inferred foyer stair to the photographed balcony, clear of both stalls doors."""
    _palette(b, '楼座及左右后门有照片依据，前厅侧梯位置、梯段和门后通路均为推定')
    half = width/2-.15
    upper = balcony+.44
    mid = (floor+upper)/2
    front = rear-1.26
    edge = front-2.10
    _core(b,front,(floor,mid,upper),10,upper+3.32,False)
    # The intermediate return is a landing, not an extra occupied storey.
    _block(b,LEFT,RIGHT,front-1.82,front,mid-.21,mid,STONE)
    _guard(b,(LEFT,front-1.775),(RIGHT,front-1.775),mid)
    for x in (LEFT+.046, RIGHT-.046):
        _guard(b,(x,front-1.73),(x,front),mid)
    # A separate rear corridor overlooks the glazed foyer. Its edge and
    # the new upper doors stay behind the original stalls sightline.
    _block(b,-half,RIGHT,edge,front,upper-.29,upper,'pdi_ch_aisle')
    _block(b,-half,half,front,rear,upper-.29,upper,'pdi_ch_aisle')
    _block(b,-half,half,rear,rear+.36,balcony,upper,'pdi_ch_aisle')
    _guard(b,(-half,edge+.046),(RIGHT,edge+.046),upper)
    for x in (-half+.046,RIGHT-.046):
        _guard(b,(x,edge+.09),(x,front),upper)
    _guard(b,(half,front-.035),(LEFT,front-.035),upper)
    _gallery_doors(b,rear,upper,ceiling,half)

    # Existing wall and foyer-side columns support the gallery. Keep all
    # structural members out of the two through doors and the lower aisles.
    for x in (-half+.28,-8.6,-2.65,2.65,8.6,half-.28):
        _block(b,x-.15,x+.15,edge+.19,edge+.49,floor,upper-.29,'pdi_ch_wall')
        if b.lod < 2:
            _block(b,x-.169,x+.169,edge+.171,edge+.509,floor,floor+.175,'pdi_ch_joint')
    _block(b,-half,half,front,rear,ceiling-.20,ceiling,'pdi_acoustic_cloud')
    _block(b,-half,RIGHT,edge,front,upper+3.32,upper+3.50,'pdi_acoustic_cloud')
    _block(b,LEFT-.15,RIGHT+.15,front,front+10*GOING+TURN+.15,
           upper+3.32,upper+3.50,'pdi_acoustic_cloud')
    for x in (-10,-5,0,5,10):
        b.box((x,front+.61,ceiling-.214),(1.72,.13,.025),'pdi_cove_warm')
        b.box((x,edge+1.12,upper-.308),(1.72,.13,.035),'pdi_cove_warm')
    for x in (-10,-5,0,5,10,15):
        b.box((x,edge+.82,upper+3.302),(1.72,.13,.035),'pdi_cove_warm')
