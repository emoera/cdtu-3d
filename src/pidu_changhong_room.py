"""Acoustic lining, ceiling and stage equipment inside Changhong Hall.

The rear view from the acoustic contractor (2022), the installer photos
(2024) and the university film are linked from docs/pidu/film-study.md.
Pitch, soffit heights, fixture counts, door leaves and cabinet dimensions
are staging estimates. All surfaces have depth in the original auditorium
coordinate system, in metres. No photograph is part of the materials.
"""
from math import cos, pi, sin


def finishes(b):
    def surface(m, key):
        if b.lod < 2 and getattr(m, "node_tree", None):
            from pidu_changhong_materials import finish
            finish(m, key)

    for key, rgb, rough in (
        ("screen", "#28262a", .40), ("pitch", "#19171a", .58),
        ("trim", "#a58d75", .43), ("liner", "#dbd2c5", .68),
        ("oak", "#c49058", .48), ("veneer", "#593329", .56),
        ("door", "#d5cec0", .44), ("inset", "#9b8973", .64),
    ):
        surface(b.define("pdi_ch_" + key, rgb, rough), key)
    if b.lod < 2 and hasattr(b, "mat"):
        surface(b.mat("pdi_stage_wood"), "deck")
    for key, rgb, watts in (
        ("diffuser", "#ffeacb", 3.89),
        ("cove", "#ffdea8", 12.35),
        ("down", "#ffedcd", 11.2),
        ("frost", "#dde2dc", .235),
    ):
        m = b.define("pdi_ch_" + key, rgb, .26)
        if getattr(m, "node_tree", None):
            p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            p.inputs["Emission Color"].default_value = m.diffuse_color
            p.inputs["Emission Strength"].default_value = min(watts,1.32) if b.lod == 2 else watts


def passages(b, half, limit, rear, front, back, floor, roof):
    """Inferred ground-level returns beside the raked seating.

    Decks meet the foyer at the same elevation. Leave the tall volume around
    the existing gallery stair open up to its last landing. The dark wing
    walls prevent a view from the corridors straight onto the lit stage.
    Side glazing belongs to the exterior. Only a low skirting spans that wall.
    """
    edge = half + .14
    width = limit-edge
    if width <= 0:
        return
    end = back+.58
    head = floor+3.56
    for side in (-1, 1):
        x = side*(edge+limit)/2
        b.box((x,(rear+end)/2,floor-.06), (width,end-rear,.12), "pdi_marble_cream")
        b.box((side*half,(front+end)/2,(floor+roof)/2),
              (.28,end-front,roof-floor), "pdi_acoustic_back")
        start = rear+3.90 if side == 1 else rear
        b.box((x,(start+end)/2,head+.068), (width,end-start,.136), "pdi_acoustic_cloud")
        b.box((side*(edge+.022),(start+end)/2,(floor+head)/2),
              (.044,end-start,head-floor), "pdi_plaster_warm")
        b.box((side*(edge+.052),(start+end)/2,floor+.068),
              (.016,end-start,.136), "pdi_ch_joint")
        b.box((side*(limit-.016),(rear+end)/2,floor+.068),
              (.032,end-rear,.136), "pdi_ch_joint")
        b.box((x,end-.057,(floor+head)/2),(width,.114,head-floor), "pdi_plaster_warm")
        b.box((x,end-.124,floor+.068),(width,.02,.136),"pdi_ch_joint")
        # Use the same door hardware on the return and service side, keeping
        # the corridor clear and the front threshold at the original level.
        _door(b,-side,-edge-.046,front-3.94,floor)
        _door(b,-side,-edge-.046,front+2.42,floor)
        count = round((end-start)/3.8)
        for i in range(count):
            y = start+(i+.5)*(end-start)/count
            b.box((x,y,head-.018), (.22,1.25,.036), "pdi_ch_diffuser")
            if b.lod < 2:
                for s in (-1, 1):
                    b.box((x+s*.122,y,head-.015), (.024,1.28,.03), "pdi_ch_joint")
                if i:
                    cut = start+i*(end-start)/count
                    b.box((x,cut,head+.003), (width,.021,.018), "pdi_ch_joint")
                if i in (1,4):
                    _vent(b,x+side*1.12,y,head)
        if b.lod < 2:
            for y in (start+1.33, front-.58, end-1.71):
                b.box((side*(edge+.047),y,floor+1.294),(.023,.102,.143),"pdi_ch_door")
                b.box((side*(edge+.060),y,floor+1.299),(.009,.066,.086),"pdi_ch_liner")
            for p in (edge+.548,limit-.548):
                b.box((side*p,(start+end)/2,floor+.00065),
                      (.054,end-start,.0013),"pdi_ch_inset")


def screens(b, w, h, y, z, roof):
    """Three unlit cabinets. Reflections on the front reveal a dark screen."""
    for side in (0, -1, 1):
        tilt = side * -.23
        width, height = (1.25, h-.65) if side else (w, h)
        centre = side*(w*.5+.86)
        reach = y - (.50 if side else 0)
        def point(u, v, k):
            return (centre + u*cos(tilt)-v*sin(tilt),
                    reach + u*sin(tilt)+v*cos(tilt), z+k-abs(side)*.15)
        b.box(point(0,.14,0), (width+.095,.22,height+.12), "pdi_ch_pitch", tilt)
        b.box(point(0,0,0), (width,.065,height), "pdi_ch_screen", tilt)
        if b.lod == 0:
            # Thin joints read only up close. The truss and cables connect to
            # the rear frame, with no rigging in the space above the audience.
            count = 2 if side else 10
            for i in range(1,count):
                b.box(point(width*(i/count-.5),-.034,0), (.004,.003,height-.004),
                      "pdi_ch_pitch", tilt)
            for i in range(1,8):
                b.box(point(0,-.034,height*(i/8-.5)), (width-.004,.003,.0035),
                      "pdi_ch_pitch", tilt)
        for u in (-width*.375, width*.375):
            b.box(point(u,.246,0), (.068,.104,height+.245), "pdi_steel_dark", tilt)
            b.rod(point(u,.246,height*.5+.11), point(u,.246,roof+.01-z+abs(side)*.15), .020,
                  "pdi_steel_dark", n=5)


def array_point(side, front, span):
    # A short stand-off from the jambs keeps the rear of both arrays
    # visible in the reverse installation photo as well as the stalls view.
    return side*(span/2+.61), front-1.39


def rigging(b, front, stage, span, high, roof):
    """Keep the operating deck upstage of the main border and the array clear."""
    half = span*.476
    top = stage + high - .16
    for i, dy in enumerate((1.95,4.31) if b.lod < 2 else (1.95,)):
        y = front+dy
        height = top - .19*i
        for off in (-.18,.18):
            b.rod((-half,y,height+off),(half,y,height+off),.029,"pdi_truss_black",n=6)
        for u in (-.915,-.29,.29,.915):
            x = u*half
            b.rod((x,y,height-.18),(x,y,roof+.016),.024,"pdi_steel_dark",n=5)
        count = (12,8,6)[b.lod]
        for k in range(count):
            x = ((k+.5)/count*2-1)*half*.94
            if not b.lod:
                for sign in (-1,1):
                    edge = half*(2*(k+.5+sign*.5)/count-1)
                    b.rod((edge,y,height-.18),(x,y,height+.18),.014,"pdi_truss_black",n=4)
            # Each yoke tilts its luminaire toward the platform. The house
            # lights stay on in the empty hall, stage lights are switched off.
            tip = .027*cos(x*.57) - .099 - .024*i
            b.rod((x,y,height-.17),(x,y,height-.29),.023,"pdi_steel_dark",n=5)
            b.rod((x,y,height-.281),(x,y+tip,height-.54),.099,"pdi_truss_black",n=8)
            if b.lod < 2:
                b.rod((x,y+tip,height-.54),(x,y+tip*1.04,height-.553),.078,
                      "pdi_ch_handle",n=9)
    for s in (-1,1):
        x,y = array_point(s,front,span)
        # Array hangers meet the braces fitted by stage_audio().
        for dx in (-.32,.32):
            b.rod((x+dx,y+.16,stage+high+1.12), (x+dx,y+.16,roof+.025),
                  .024, "pdi_steel_dark", n=5)


def apron(b, front, floor, stage, width):
    """Shallow bow of the stone lip. The projected ends still meet the stairs."""
    n = (36,20,10)[b.lod]
    vertices = []
    for k in range(n+1):
        t = k/n*2-1
        x = width*.5*t
        y = front-1.16-.178*(1-t*t)
        vertices.extend(((x,y,floor), (x,front,floor), (x,front,stage), (x,y,stage)))
    faces = [(3,2,1,0), tuple(range(4*n,4*n+4))]
    for i in range(n):
        for j in range(4):
            a = i*4+j
            c = i*4+(j+1)%4
            faces.append((a,c,c+4,a+4))
    b.mesh(vertices,faces,"pdi_ch_marble")
    if b.lod < 2:
        for low, high, finish in ((.013,.057,'trim'),(.947,.954,'inset'),(.963,.972,'trim')):
            pts = [(x,y-.004,floor+(stage-floor)*v)
                   for x,y,_ in vertices[::4] for v in (low,high)]
            b.mesh(pts, [(i,i+2,i+3,i+1) for i in range(0,2*n,2)], 'pdi_ch_'+finish)


def _door(b, side, x, y, base):
    """Closed leaf and shallow timber jamb inside the acoustic wall reveal."""
    def box(offset, u, z, w, h, d, key):
        b.box((side*(x-offset),y+u,base+z),(d,w,h),key)
    box(.027,0,1.088,1.104,2.176,.064,"pdi_ch_inset")
    box(.062,0,1.045,.964,2.085,.027,"pdi_ch_pitch")
    box(.085,0,1.045,.934,2.058,.027,"pdi_ch_door")
    if b.lod < 2:
        for u in (-.505,.505):
            box(.086,u,1.071,.063,2.142,.053,"pdi_ch_door")
        box(.086,0,2.11,.941,.063,.053,"pdi_ch_door")
        box(.102,0,.103,.901,.153,.018,"pdi_ch_trim")
        box(.101,.015,1.637,.412,.089,.009,"pdi_ch_handle")
        box(.111,side*.359,1.018,.051,.164,.028,"pdi_stainless")
        box(.149,side*.302,1.032,.174,.027,.031,"pdi_ch_trim")
        for u in (.27,.39):
            box(.13,side*u,2.017,.038,.066,.063,"pdi_steel_dark")
        box(.149,side*.33,2.017,.208,.051,.046,"pdi_ch_trim")


def _return(b, side, x, y, end, z, top):
    """Timber-framed, translucent panels behind the side steps (2018 view)."""
    width = 2.05
    centre = side*(x-width*.5)
    b.box((centre,y+.087,(z+top)*.5),(width,.174,top-z),"pdi_ch_wall")
    b.box((side*(x-width+.068),(end+y)/2,(z+top)*.5),
          (.136,end-y,top-z),"pdi_ch_wall")
    b.box((centre,y-.041,z+1.38),(1.704,.092,2.76),"pdi_ch_veneer")
    for s in (-1,1):
        leaf = centre+s*.393
        b.box((leaf,y-.091,z+1.157),(.765,.044,2.314),"pdi_mahogany")
        for i in range(4):
            b.box((leaf,y-.116,z+.418+.496*i),(.62,.013,.416),"pdi_ch_frost")
        if b.lod < 2:
            b.box((leaf-s*.326,y-.167,z+1.112),(.022,.043,.360),"pdi_ch_trim")
            for h in (.957,1.264):
                b.box((leaf-s*.326,y-.139,z+h),(.024,.053,.025),"pdi_ch_trim")
    b.box((centre,y-.099,z+2.506),(.423,.032,.101),"pdi_ch_handle")
    _downlight(b,centre,y-.94,top)


def _plane_tiles(b, box, cols, rows, a,bottom,span,high):
    """Divide an absorber face without applying the grid across its reveals."""
    w,h = span/cols, high/rows
    if b.lod == 2:
        # One continuous substrate. The flush, perforated front faces below
        # retain the pitch while avoiding hundreds of hidden boxes on web.
        box(a+span/2,bottom+high/2,span-.006,high-.006,.0,.085,"pdi_ch_wall")
    for i in range(cols):
        for j in range(rows):
            u,z = a+w*(i+.5), bottom+h*(j+.5)
            if b.lod<2:
                box(u,z,w-.011,h-.009,.0,.085,"pdi_ch_wall")
            box(u,z,w-.105,h-.102,.0435,.002,"pdi_ch_absorber")


def walls(b, half, rear, front, floor, ceiling):
    """Light-coloured wing reflectors project above the front side doors."""
    horizon = floor+3.976
    for s in (-1,1):
        b.box((s*half, (rear+front)/2, (floor+ceiling)/2),
              (.28, front-rear, ceiling-floor), "pdi_ch_joint")
        # Lower wall: warm timber linings and small doors. Rows rise toward
        # the rear landing, so the dado follows the change of level in steps.
        inner = half-.188
        def panel(x, y, z, w, h, th, mat, flank=False):
            if b.lod == 2 and mat == "pdi_ch_absorber":
                uv = ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5))
                if flank:
                    b.face([(x+u*w,y-.001,z+v*h) for u,v in uv],mat)
                else:
                    b.face([(x-s*.001,y+u*w,z+v*h) for u,v in uv[::-s]],mat)
            else:
                b.box((x,y,z),(w,th,h) if flank else (th,w,h),mat)
        def side_panel(u,z,w,h,offset,thickness,mat):
            panel(s*(inner-offset),u,z,w,h,thickness,mat)
        lower_stop = front-8.36
        for a,limit,rail,colour in (
            (rear, rear+4.2, floor+5.95, "pdi_ch_veneer"),
            (rear+4.2, rear+7.9, floor+5.46, "pdi_ch_veneer"),
            (rear+7.9, lower_stop, floor+4.60, "pdi_ch_wall"),
            (lower_stop, front, horizon, "pdi_ch_wall"),
        ):
            length=limit-a
            if length <= .05:
                continue
            side_panel(a+length/2,(floor+rail)/2,length-.008,rail-floor,.001,.074,colour)
            if colour.endswith("veneer") and b.lod<2:
                for k in range(1,6):
                    side_panel(a+length/2, floor+k*(rail-floor)/6,
                               length-.016,.011,.041,.008,"pdi_ch_pitch")
            if a>=lower_stop:
                side_panel(a+length/2, (ceiling+rail)/2,length,ceiling-rail,.0,.086,"pdi_ch_liner")
            elif a<rear+4.2:
                side_panel(a+length/2, (ceiling+rail)/2,length-.012,ceiling-rail,-.039,.088,"pdi_ch_oak")
                _plane_tiles(b,side_panel,4,3,a+.015,rail,length-.03,3.4)
            else:
                _plane_tiles(b,side_panel,4,6,a,rail,length,ceiling-rail-.08)
        # Amber frame to the tall rear panels, seen from both directions.
        for y in (rear+.52, rear+4.20, rear+7.91):
            bottom = floor+2.48
            side_panel(y,(bottom+ceiling)/2,.214,ceiling-bottom,.077,.197,"pdi_ch_oak")
        # Leaves and plaques line up with the transverse and side aisle levels.
        for y,step in ((rear+3.00,14), (rear+9.79,7), (front-3.94,0)):
            _door(b,s,inner-.038,y,floor+.222*step+.018)
        # The inner face projects over the side recess. The frontmost panel
        # ends short of the proscenium, leaving a full-height shadow pocket.
        wing0,wing1 = lower_stop, front-1.95
        lip = half-3.52
        body_top = ceiling-.38
        body_h = body_top-horizon
        b.box((s*(inner+lip)*.5,(wing0+wing1)*.5,(body_top+horizon)*.5),
              (inner-lip,wing1-wing0,body_h),"pdi_ch_joint")
        def deep(u,z,w,h,off,th,mat):
            panel(s*(lip-.043-off),u,z,w,h,th,mat)
        def flank(u,z,w,h,off,th,mat):
            panel(s*u,wing0-.043-off,z,w,h,th,mat,True)
        _plane_tiles(b,deep,7,8,wing0,horizon,wing1-wing0,body_h)
        _plane_tiles(b,flank,4,8,lip-.086,horizon,inner-lip+.086,body_h)
        # Two stacked grilles are visible on the stage side in the reverse
        # photographs. Keep them out of the audience-facing pale lining.
        for j in range(2):
            x,z = s*(lip+1.29), horizon+1.83+j*2.81
            b.box((x,wing1+.019,z),(1.312,.057,2.31),"pdi_ch_inset")
            b.box((x,wing1+.052,z),(1.222,.027,2.215),"pdi_ch_grille")
            if not b.lod:
                for k in range(4):
                    b.box((x,wing1+.068,z+(k-1.5)*.492),(1.21,.006,.016),"pdi_ch_pitch")
        # An opaque skirting and a shadowed jamb under the overhang.
        _return(b,s,inner-.043,wing1-.10,front-.03,floor,horizon)
        b.box((s*(inner-.109),wing1-.84,floor+1.968),(.16,.46,3.936),"pdi_ch_oak")
        b.box((s*(inner-.058),wing0+1.204,horizon-.366),(.08,.554,.696),"pdi_ch_grille")
        b.box((s*(inner-.068),wing1-3.47,floor+.059),(.07,1.72,.118),"pdi_ch_trim")


def gallery(b, rear, landing, balcony):
    """Installed fixtures only. The red event banners change with each use."""
    y = rear-1.12+.14
    for sign in (-1,1):
        for i in range(5):
            _downlight(b,sign*(1.32+2.545*i),rear+2.35,balcony-.42)
        x,z = sign*.704,balcony+2.84
        b.box((x,y+.055,z),(.511,.11,.535),"pdi_ch_pitch")
        b.box((x,y+.115,z),(.452,.012,.467),"pdi_ch_grille")
        b.box((sign*12.49,rear+1.21,balcony+2.53),(.354,.383,.68),"pdi_ch_pitch")
        if b.lod < 2:
            for dx in (1.314,3.75,7.794,10.215):
                b.box((sign*dx,y+.008,balcony+2.54),(.047,.016,3.96),"pdi_ch_joint")
            for dx in (2.48,7.57,10.414):
                b.box((sign*dx,rear+.155,landing+1.495),(.017,.03,1.38),"pdi_ch_pitch")
                b.box((sign*dx,rear+.182,landing+1.84),(.205,.066,.161),"pdi_ch_door")
            # Thin reveals around the two open ground-level doors.
            for k in (-1,1):
                b.box((sign*5.049+k*.953,rear+.156,landing+1.105),
                      (.101,.064,2.209),"pdi_ch_veneer")
            b.box((sign*5.049,rear+.153,landing+2.222),
                  (2.01,.059,.076),"pdi_ch_veneer")
    b.box((0,rear+.186,(landing+balcony-.42)*.5),(.612,.134,balcony-.42-landing),
          "pdi_ch_oak")


def _strip(b, a, c, ys, z, material):
    """Underside of a curved ceiling channel from left and right cut lines."""
    vertices = [(x, y, z(x,y)) for y in ys for x in (a,c)]
    faces = [(i,i+2,i+3,i+1) for i in range(0,len(vertices)-2,2)]
    b.mesh(vertices,faces,material)


def _downlight(b, x, y, z):
    # Small white lens, black baffle and flush collar. True scale is estimated.
    if b.lod == 2:
        b.face([(x+.067*cos(i*pi/3), y-.067*sin(i*pi/3), z-.029)
                for i in range(6)], "pdi_ch_down")
        return
    sides = 12 if not b.lod else 8
    b.cylinder((x,y,z-.008),.102,.056,"pdi_ch_inset",n=sides)
    b.cylinder((x,y,z-.032),.084,.011,"pdi_ch_grille",n=sides)
    b.cylinder((x,y,z-.039),.067,.007,"pdi_ch_down",n=sides)


def _vent(b, x, y, z):
    b.box((x,y,z-.014), (.795,.461,.052), "pdi_ch_joint")
    b.box((x,y,z-.047), (.743,.415,.015), "pdi_ch_handle")
    if b.lod < 2:
        for i in range(-4,5):
            b.box((x,y+.042*i,z-.052),(.727,.019,.015),"pdi_ch_inset")


def _reveal(b, width, y, crown):
    """Stage-facing, recessed dark fascia visible in both reverse photographs.

    The house side ends in the last illuminated lip. The recess rises above
    that lip, containing the lighting apertures entirely within the ceiling.
    """
    n = (28,18,10)[b.lod]
    contour = []
    for k in range(n+1):
        x = width*(2*k/n-1)
        z = crown(x,y)
        contour.extend(((x,y+.018,z-.491), (x,y+.827,crown(x,y+.827))))
    b.mesh(contour,[(k,k+1,k+3,k+2) for k in range(0,2*n,2)],"pdi_acoustic_back")
    if b.lod < 2:
        for i in range(-4,5):
            x = i*1.948
            z = crown(x,y)-.232
            b.rod((x,y+.382,z+.048),(x,y+.442,z-.032),.145,"pdi_ch_pitch",n=10)
            b.rod((x,y+.442,z-.032),(x,y+.452,z-.044),.081,"pdi_ch_handle",n=10)


def ceiling_panels(b, width, rear, front, ceiling):
    """Curved plaster clouds with eight runways and recessed transverse coves.

    The sections follow the side view as well as the crown visible from the
    back. The side wings interrupt the last bay, as in the stage-side views.
    """
    ext = width*.5-.30
    cuts = rear, rear+4.73, rear+10.97, front-3.16, front
    for j in range(4):
        y0,y1 = cuts[j:j+2]
        span = y1-y0
        edge = ext if j < 3 else ext-3.31
        count = 8 if j < 3 else 6
        pitch = (2*edge-2.1)/count
        n = (13,9,5)[b.lod] if j != 3 else (5,3,2)[b.lod]
        def crown(x,y):
            rise = (.159,.343,.314,.052)[j]
            drop = .405*max(0.,1+(y-y1)/2.385)**2 if j == 2 else 0.
            return ceiling-1.52+.746*(1-(x/ext)**2)+rise*sin(pi*(y-y0)/span)-drop
        # The acoustic surface is cut away over each lamp. Narrow returns
        # join the lenses to the ceiling, including their short ends.
        start = y0+.827 if j == 3 else y0
        run0,run1 = start+.375, y1-.61
        steps = [run0+(run1-run0)*k/n for k in range(n+1)]
        prev = -edge
        for i in range(count+1):
            x = (i-(count-1)*.5)*pitch
            lip = (.152,.161,.146,.128)[j]
            hi = x-lip if i<count else edge
            mid = (prev+hi)*.5
            for a,c in ((prev,mid),(mid,hi)):
                _strip(b,a,c,[start,*steps,y1],crown,"pdi_acoustic_cloud")
            if i == count:
                break
            _strip(b,x-lip,x+lip,[start,run0],crown,"pdi_acoustic_cloud")
            _strip(b,x-lip,x+lip,[run1,y1],crown,"pdi_acoustic_cloud")
            def above(a,y):
                return crown(a,y)+.061
            _strip(b,x-lip,x+lip,steps,above,"pdi_ch_diffuser")
            for s in (-1,1):
                side = x+s*lip
                pts = [(side,y,z(side,y)) for y in steps for z in (crown,above)]
                quads = [(k,k+2,k+3,k+1) for k in range(0,2*n,2)]
                b.mesh(pts,[v[::(-s)] for v in quads],"pdi_ch_joint")
                y = run0 if s<0 else run1
                b.face([(u,y,f(u,y)) for u,f in ((x-lip,crown),(x+lip,crown),
                        (x+lip,above),(x-lip,above))][::s],"pdi_ch_joint")
            if not b.lod:
                for k in range(1,3):
                    y = steps[round(k*n/3)]
                    b.box((x,y,above(x,y)-.008),(2*lip,.011,.028),"pdi_ch_inset")
            prev = x+lip
        if j == 3:
            _reveal(b,edge,y0,crown)
            for s in (-1,1):
                # Continue the side ceiling above the two shallow alcoves.
                a,c = sorted((edge*s,ext*s))
                _strip(b,a,c,[y0+(y1-y0)*i/n for i in range(n+1)],
                       crown,"pdi_acoustic_cloud")
        if j < 3:
            # Transverse glowing reveal at the leading edge of the panel.
            u = (32,24,14)[b.lod]
            # A shallow lamp hood with a second, upward-facing opening. Light
            # grazes the next plaster field rather than floating in mid-air.
            profile = ((-.189,.034),(-.189,-.035),(-.184,-.122),(-.156,-.128),
                       (.033,-.108),(.080,-.065),(.03,-.032),(.03,.034))
            for k in range(len(profile)-1):
                beam = []
                for i in range(u+1):
                    x = edge*(2*i/u-1)
                    beam.extend((x,y1+v,crown(x,y1)+h) for v,h in profile[k:k+2])
                b.mesh(beam,[(q,q+1,q+3,q+2) for q in range(0,2*u,2)],
                       "pdi_ch_cove" if k in (1,2,3,5) else "pdi_ch_liner")
        # An evenly spaced row of downlights and the dark rectangular grilles
        # can be seen in the acoustic study where the strip ends leave a gap.
        spots = 7 if j == 3 else count*2
        for i in range(spots):
            x = (i-(spots-1)*.5)*(2.03 if j == 3 else pitch*.5)
            y = y1-.385
            if abs(x) < edge-.46:
                _downlight(b,x,y,crown(x,y))
        if j in (0,2):
            for s in (-1,1):
                for pos in ((1,3) if j == 2 else (3,)):
                    x,y = s*pos*pitch,y0+span*.505
                    _vent(b,x,y,crown(x,y))
