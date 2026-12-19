"""Changhong Hall. Cross-check the two camera directions in field-notes-1219.md."""

from math import cos, pi, sin, tau


def palette(b):
    for name, rgb, rough in (
        ("pdi_ch_seat", "#95231f", .83),
        ("pdi_ch_seat_warm", "#9b2920", .83),
        ("pdi_ch_seat_deep", "#8c1e1b", .85),
        ("pdi_ch_seam", "#791d1b", .88),
        ("pdi_ch_velvet", "#5f0b14", .89),
        ("pdi_ch_wing", "#310d17", .92),
        ("pdi_ch_binding", "#78212a", .80),
        ("pdi_ch_mask", "#353238", .78),
        ("pdi_ch_handle", "#505257", .53),
        ("pdi_ch_back", "#1d1818", .478),
        ("pdi_ch_rail", "#382723", .41),
        ("pdi_ch_card", "#e1d8c8", .74),
        ("pdi_ch_marble", "#bf9f84", .31),
        ("pdi_ch_aisle", "#b8af9a", .47),
        ("pdi_ch_wall", "#e6e3da", .72),
        ("pdi_ch_absorber", "#dad5cc", .84),
        ("pdi_ch_joint", "#c7bdae", .74),
        ("pdi_ch_grille", "#202129", .74),
    ):
        m = b.define(name, rgb, rough, 0)
        if getattr(m, "node_tree", None):
            kind = name.removeprefix("pdi_ch_")
            if kind.startswith("seat") or kind in ("velvet", "wing", "binding", "seam"):
                m["soft_fabric"] = True
            elif b.lod < 2 and kind in ("back", "rail"):
                m["soft_fabric"] = True
            if b.lod < 2:
                from pidu_changhong_materials import finish
                finish(m, kind)


def _drape(b, x0, x1, y, bottom, top, folds, depth, phase, mat, *, border=False):
    """A continuous gathered cloth. The free hem opens out below the pinches."""
    lod = b.lod
    strips = folds * (10, 7, 4)[lod]
    steps = ((10, 5, 1) if border else (16, 9, 2))[lod]
    verts, faces = [], []
    for j in range(steps+1):
        t = j/steps
        for i in range(strips+1):
            u = i/strips
            # The phase changes slowly with height and from gather to gather.
            group = u*folds
            a = tau*group + phase + .38*sin(2.32*group + phase)
            p = a + (1-t)*(.53*sin(1.41*group + phase) + .29*sin(4*t + group))
            wave = sin(p) + .15*sin(2*p + .52) + .064*sin(3*p-.8)
            amplitude = depth * (1.02 + .13*sin(3.71*group + phase) - .14*t)
            x = x0 + (x1-x0)*u
            v = y + amplitude*wave
            if border:
                # Short scallops along the bottom of the pelmet. The top of
                # each swag is fixed behind the rigid masking fascia.
                sag = .039*(1-cos(tau*group/5)) + .008*cos(p)
                v -= (1-t)*.032*sin(group*1.22 + 1.51*t)
            else:
                sag = -.034 + .012*sin(group*1.82+phase) + .008*sin(p)
                x += .039*sin(pi*u)*sin(pi*t+phase)
                v += .026*sin(4.4*t + phase + group*.62)
            verts.append((x, v, bottom+(top-bottom)*t-sag*(1-t)))
            if j and i:
                k = len(verts)-1
                faces.append((k-strips-2, k-strips-1, k, k-1))
    b.mesh(verts, faces, mat)
    if lod < 2:
        # The weighted hem folds back on itself. A narrow binding follows
        # every pleat rather than stretching straight across the valleys.
        edge = verts[:strips+1]
        ribbon = []
        for i, (x,v,z) in enumerate(edge):
            u,w,h = verts[i+strips+1]
            for lift in ((.002, .017) if border else (.022, .032)):
                f = lift/(h-z)
                ribbon.append((x+f*(u-x), v+f*(w-v)-.003, z+lift))
        b.mesh(ribbon, [(k, k+2, k+3, k+1) for k in range(0, 2*strips, 2)],
               "pdi_ch_binding")
        underside = [(x,v+.021,z+.005) for x,v,z in edge]
        b.mesh(edge+underside, [(k+1,k,k+strips+1,k+strips+2) for k in range(strips)], mat)


def stage_curtains(b, front, stage, width, height):
    """The dark header, narrow pelmet and open wings visible in the 2024 views."""
    half = width/2
    top = stage+height
    # The rigid header sits in front of the short gathered border.
    b.box((0, front+.34, top-.402), (width+.04, .18, .838), "pdi_ch_mask")
    b.box((0, front+.34, top-.816), (width+.04, .20, .044), "pdi_acoustic_back")
    _drape(b, -half-.02, half+.02, front+.543, top-1.29, top-.705,
           (51, 51, 36)[b.lod], .075, 1.2, "pdi_ch_velvet", border=True)
    for sign in (-1, 1):
        left, right = sorted((sign*(half-.518), sign*(half+.056)))
        _drape(b, left, right, front+.876, stage, top, 5, .103, 1.71*sign, "pdi_ch_wing")
        if b.lod < 2:
            for j, offset in enumerate((3.2, 5.6)):
                x = sign*width*.46
                _drape(b, x-.675, x+.675, front+offset, stage, top-.14,
                       6, .105, .996*j+sign*.72, "pdi_ch_wing")

    # Stepped reveals in the installer close-up. Return each course to the
    # stone behind it. Keep the soffit clear and all three ribs proud of the
    # side jambs, which extend .34 m towards the house.
    for j in range(3 if b.lod < 2 else 1):
        off = .052+j*.105
        # First edge at y=7.909, leaving 314 mm at the nearest point of
        # the walkable turn from the side stair (y=7.595, radius 270 mm).
        depth = .343-j*.020
        y = front-.048-depth/2
        b.box((0, y, top+off), (width+2*off+.094, depth, .094), "pdi_ch_marble")
        for sign in (-1, 1):
            b.box((sign*(half+off), y, stage+(height+off-.047)/2),
                  (.094, depth, height+off-.047), "pdi_ch_marble")
    if b.lod < 2:
        for i in range(-5,6):
            b.box((i*1.186,front-.061,top+1.375),(.006,.003,2.05),"pdi_ch_inset")
        for s in (-1,1):
            for i in range(1,7):
                b.box((s*(half+.435),front-.341,stage+height*i/7),
                      (.24,.003,.006),"pdi_ch_inset")


def _array(b, x, y, top):
    """Hinge the short lower cabinets forward, including the grille and trim."""
    rear = y + .32
    for i, angle in enumerate((0, 0, .027, .081, .153, .236)):
        c,s = cos(angle), sin(angle)
        h = .71 if i < 2 else .47

        def cabinet(u, v, z, width, depth, height, mat):
            # Pivot is on the upper rear seam. As the coverage angle grows,
            # cabinets separate at their fronts without intersecting at back.
            a,d,t = width*.5,depth*.5,height*.5
            pts = [(x+u+dx,rear+c*dy-s*dz,top+s*dy+c*dz)
                   for dz in (z-t,z+t)
                   for dx,dy in ((-a,v-d),(a,v-d),(a,v+d),(-a,v+d))]
            b.mesh(pts,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)

        cabinet(0,-.32,-h*.5,.89,.64,h-.014,"pdi_truss_black")
        cabinet(0,-.65,-h*.5,.80,.03,h-.068,"pdi_ch_grille")
        if b.lod < 2:
            cabinet(0,-.67,-.082,.059,.017,.028,"pdi_stainless")
            for dx in (-.413,.413):
                cabinet(dx,-.644,-h*.5,.024,.042,h-.037,"pdi_ch_pitch")
            if not b.lod:
                for k in range(2):
                    cabinet(0,-.668,-h*(.31+.39*k),.783,.004,.013,"pdi_ch_pitch")
                for dx in (-.448,.448):
                    cabinet(dx,-.352,-h*.49,.011,.244,.066,"pdi_ch_handle")
                    cabinet(dx,-.03,-h,.011,.053,.109,"pdi_ch_handle")
        rear += h*s
        top -= h*c


def _floor_monitor(b, sign, front, floor):
    """Two wedges in front of the stone lip. Leads stay out of the aisles."""
    x = sign*2.68
    y = front-1.67
    profile = ((-.265,0.),(.264,0.),(.067,.471),(-.197,.471))
    pts = [(x+u,y+v,floor+h) for u in (-.368,.368) for v,h in profile]
    b.mesh(pts,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],
           "pdi_truss_black")
    if b.lod < 2:
        b.face([(x+u,y+.271-.197*t,floor+.471*t)
                for u,t in ((-.334,.072),(-.334,.94),(.334,.94),(.334,.072))],
               "pdi_ch_grille")
        b.box((x,y-.223,floor+.34),(.106,.017,.021),"pdi_ch_handle")
        b.box((x+sign*.369,y-.014,floor+.236),(.007,.197,.083),"pdi_ch_handle")
        # A short loop behind the wedge disappears into the kick plate.
        path = ((.344,.068,.097),(.38,.067,.087),(.45,.097,.019),
                (.506,.12,.009),(.545,.177,.009),(.537,.246,.009),
                (.478,.309,.025),(.445,.385,.054))
        points = [(x+sign*u,y+v,floor+h) for u,v,h in path]
        for a,c in zip(points,points[1:]):
            b.rod(a,c,.009,"pdi_ch_pitch", n=6)


def stage_audio(b, front, stage, floor, width, height):
    """Two 2+4 arrays, four lip wedges and two low boxes below the stage."""
    # Speaker-side face of the existing wooden lectern. Keep the microphone
    # anchors on its desktop and the base inside the original metre-wide bay.
    px, py = -3.8, front + .54
    b.box((px, py, stage+.046), (.95, .688, .092), "pdi_timber_dark")
    b.box((px, py+.317, stage+.59), (.751, .022, .925), "pdi_timber_dark")
    b.box((px, py+.333, stage+.59), (.685, .021, .862), "pdi_mahogany")
    b.box((px, py+.36, stage+.92), (.32, .048, .024), "pdi_ch_handle")
    b.box((px, py-.321, stage+1.23), (.90, .032, .066), "pdi_mahogany")
    if b.lod < 2:
        for side in (-1, 1):
            x = px+side*.15
            b.cylinder((x, py-.12, stage+1.21), .049, .024, "pdi_ch_grille", n=10)
            b.rod((px+side*.08, py+.06, stage+1.48),
                  (px+side*.079, py+.152, stage+1.51), .023, "pdi_ch_grille", n=10)
        for i in range(2):
            b.box((px+.017*i, py+.068, stage+1.202+i*.003),
                  (.30, .215, .003), "pdi_parchment", rot=.045*i)
    from pidu_changhong_room import array_point
    for sign in (-1, 1):
        x,y = array_point(sign,front,width)
        _array(b, x, y, stage+height+.36)
        for dx in (-.32, .32):
            b.rod((x + dx, y, stage + height + .35),
                  (x + dx, y+.16, stage + height + 1.12), .024, "pdi_steel_dark", n=5)
        _floor_monitor(b, sign, front, floor)
        for offset in (1.4, 4.55):
            x = sign * offset
            vs = [(x + u, front + v, stage + h) for u in (-.24, .24)
                  for v, h in ((-.98, 0), (-.55, 0), (-.72, .32), (-.96, .32))]
            b.mesh(vs, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5),
                        (2, 3, 7, 6), (3, 0, 4, 7)], "pdi_truss_black")

            # Monitor faces tilt toward performers. A perforated metal grille sits
            # inside the black enclosure, with a recessed grip on either end.
            def grille(u, h, bias=0):
                return (x+u, front-.545-.17*h/.32+bias, stage+h)
            b.face([grille(u,h) for u,h in ((-.215,.025), (-.215,.295),
                                             (.215,.295), (.215,.025))], "pdi_ch_handle")
            if b.lod < 2:
                for j in range(13):
                    h = .036+j*.019
                    b.face([grille(u,v,.002) for u,v in ((-.21,h), (-.21,h+.011),
                                                         (.21,h+.011), (.21,h))], "pdi_ch_grille")
                for end in (-1, 1):
                    b.box((x+end*.241, front-.807, stage+.171),
                          (.007, .12, .05), "pdi_ch_handle")
                b.box((x, front-.773, stage+.323), (.09, .031, .008), "pdi_ch_grille")


def _loft(b, sections, mat, seams=()):
    """Closed surface swept left to right through counterclockwise YZ sections."""
    n = len(sections[0])
    end = (len(sections)-1)*n
    faces = [tuple(reversed(range(n))), tuple(range(end, end+n))]
    for start in range(0, end, n):
        for i in range(n):
            j = start+(i+1)%n
            faces.append((start+i, j, j+n, start+i+n))
    start = len(b.indices) if seams and hasattr(b, "indices") else None
    b.mesh([point for ring in sections for point in ring], faces, mat)
    if start is not None:
        # Change face slots without breaking smooth normals at the stitching.
        thread = b.slots.setdefault("pdi_ch_seam", len(b.slots))
        for edge in seams:
            for i in range(start+2+edge, len(b.indices), n):
                b.indices[i] = thread


def _shoulders(width, radius, count):
    """Cross sections through the crown and circular corners of the upholstery."""
    edge = width-radius
    arc = [(edge+radius*sin(pi*i/(2*count)), radius*(1-cos(pi*i/(2*count))))
           for i in range(1, count+1)]
    return ([(-x, drop) for x, drop in reversed(arc)]
            + [(edge*i/3, 0.) for i in range(-3, 4)] + arc)


def _shell_y(u, h):
    # The rear shell cups across the shoulders and tips back six degrees.
    return -.220 - .105*(h-.41) + .022*(u/.275)**2


def _chair(b, x, y, z, cloth, wear, tagged):
    # The dark rear panel ends inside the rolled red edge in the 2024
    # side view. A separate bevel around the shell catches a thin highlight.
    n = 6 if not b.lod else 4
    shell = ((-.004,.329), (.012,.330), (.014,.364), (.014,.971),
             (.010,.985), (.003,.991), (-.003,.990), (-.007,.986),
             (-.008,.979), (-.008,.915), (-.008,.411), (-.007,.344))
    rings = []
    for u, edge in _shoulders(.257, .058, n):
        section = []
        for d,h in shell:
            h -= max(0., (h-.80)/.191)*(.005*(u/.257)**2+edge)
            h += max(0., (.45-h)/.121)*.55*edge
            section.append((x+u, y+_shell_y(u,h)+d, z+h))
        rings.append(section)
    _loft(b, rings, "pdi_ch_back")

    # Arc over the lumbar support, eased shoulders, and a shallow welt
    # pressed into the upper roll, all specified in millimetre-scale steps.
    padding = ((.011,.388), (.074,.386), (.114,.412), (.127,.467),
               (.132,.554), (.127,.642), (.117,.741), (.115,.863),
               (.117,.944), (.112,.977), (.102,.996), (.085,1.009),
               (.065,1.015), (.044,1.014), (.037,1.012), (.033,1.008),
               (.030,1.011), (.023,1.008), (.014,1.002), (.009,.991),
               (.009,.955), (.009,.527))
    rings = []
    for u,edge in _shoulders(.280,.075,n):
        t = u/.280
        crown = .003*wear + .0016*sin(4*t + 1.3*wear) - .007*t*t
        ring = []
        for d,h in padding:
            h += max(0., (h-.835)/.18)*(crown-edge)
            h += max(0., (.51-h)/.124)*.45*edge
            # A slight lumbar hollow between the two side rolls.
            d += .012*t*t*max(0., 1.-abs(h-.694)/.29)*min(1., (d-.009)/.06)
            d = .009+(d-.009)*(1.-.79*t**14)
            ring.append((x+u, y+_shell_y(u,h)+d, z+h))
        rings.append(ring)
    _loft(b, rings, cloth, seams=(15,))

    # A shallow dish supports the thighs. The downturned leading edge
    # returns to the support tray instead of ending in a vertical box face.
    cushion = ((-.138,.402), (-.109,.384), (.155,.379), (.221,.381),
               (.250,.395), (.263,.422), (.263,.430), (.259,.433),
               (.262,.436), (.261,.454), (.245,.477),
               (.215,.488), (.166,.491), (.094,.484), (.014,.480),
               (-.091,.480), (-.126,.464))
    rings = []
    for u,edge in _shoulders(.253,.053,n-1):
        t = u/.253
        ring = []
        for v,h in cushion:
            v -= edge*max(0., (v-.14)/.123)
            h += (.013*t*t+.003*wear)*max(0., (h-.417)/.074)
            h = .429+(h-.429)*(1-.70*t**12)
            ring.append((x+u,y+v,z+h))
        rings.append(ring)
    _loft(b, rings, cloth, seams=(6,))
    tray = ((-.156,.384), (-.136,.356), (.167,.351), (.213,.366),
            (.224,.391), (.192,.398), (-.148,.404))
    _loft(b, [[(x+u,y+v,z+h) for v,h in tray]
              for u in (-.250,-.241,-.214,.214,.241,.250)], "pdi_ch_back")
    for u in (-.205,.205):
        b.box((x+u,y-.172,z+.374), (.035,.089,.046), "pdi_truss_black")

    if tagged:
        # Only parts of the side banks carry cards in the reference.
        # Leave the inserts blank since assigned names cannot be established.
        for w, lo, hi, bias, mat in ((.106,.794,.895,.009,"pdi_ch_rail"),
                                     (.098,.802,.887,.0104,"pdi_ch_card")):
            # Blank, slightly skewed paper slips in the holders.
            skew = .026*wear if mat == "pdi_ch_card" else 0.
            xyz = [(x+u, y+_shell_y(u,h)-bias, z+h)
                   for u in (-w,0.,w) for h in (lo+u*skew,hi+u*skew)]
            b.mesh(xyz, [(0,2,3,1),(2,4,5,3)], mat)


def _arm(b, x, y, z, end):
    """Shared stanchion, pivot guard and rounded cap between two seat pans."""
    b.box((x,y-.037,z+.013), (.056,.311,.026), "pdi_truss_black")
    b.box((x,y-.052,z+.275), (.040,.086,.52), "pdi_steel_dark")
    b.box((x,y-.014,z+.465), (.044,.16,.206), "pdi_truss_black")
    # At a bank end the shaft terminates flush with the outside cover.
    reach = .036 if end else .066
    left = .028 if end < 0 else reach
    right = .028 if end > 0 else reach
    b.rod((x-left,y-.067,z+.378), (x+right,y-.067,z+.378), .031,
          "pdi_ch_handle", n=10 if b.lod == 0 else 6)
    if b.lod == 0:
        for v in (-.154,.081):
            b.cylinder((x,y+v,z+.029), .012,.008,"pdi_ch_handle",n=6)
    cap = ((-.092,.555), (.172,.551), (.200,.558), (.210,.579),
           (.205,.596), (.185,.603), (-.082,.603), (-.097,.594))
    rings = []
    for u in (-.029,-.025,-.019,.019,.025,.029):
        t = (u/.029)**8
        rings.append([(x+u,y+v*(1.-.054*t),z+.578+(h-.578)*(1.-.28*t)) for v,h in cap])
    _loft(b, rings, "pdi_ch_rail")


def _web_back(b, x, y, z, cloth, wear):
    # A single smooth red skin, with its rear opening closed by a dark
    # inset. Keep the pieces in the building mesh for indoor-walk.js.
    h = 1.014+.004*wear
    profile = ((-.268,.408),(.268,.408),(.279,h-.086),(.260,h-.032),
               (.204,h-.006),(0,h),(-.204,h-.006),(-.260,h-.032),(-.279,h-.086))
    front = [(x+u,y+_shell_y(u,v)+.108,z+v) for u,v in profile]
    back = [(x+.92*u,y+_shell_y(u,v)-.006,z+v-.022) for u,v in profile]
    n = len(profile)
    faces = [tuple(reversed(range(n)))]
    for i in range(n):
        j = (i+1)%n
        faces.append((i,j,j+n,i+n))
    b.mesh(front+back, faces, cloth)
    b.face(back, "pdi_ch_back")


def _bank(b, banks, center, y, level, count, pitch, tagged=False):
    # A bank is a single linked asset in the offline campus assembly. Each
    # building retains its own seat meshes and its own survey transform.
    if b.lod < 2 and getattr(b, "parent", None) is not None:
        from campuskit import Kit
        key = count, pitch, tagged
        if key in banks:
            obj = b.link(banks[key].copy())
        else:
            kit = Kit(f"长虹会堂 · {count}席", b.collection, b.lod, b.parent, uv=b.uv)
            _row(kit, 0., 0., 0., count, pitch, tagged)
            obj = banks[key] = kit.flush()
            b.objects.append(obj)
        obj.location = center, y, level
    else:
        _row(b, center, y, level, count, pitch, tagged)


def _row(b, center, y, level, count, pitch, tagged):
    span = count*pitch
    if b.lod == 2:
        b.box((center,y,level+.19), (span-.04,.18,.38), "pdi_ch_back")
        b.box((center,y+.045,level+.43), (span-.04,.445,.118), "pdi_ch_seat")
    else:
        # The two end supports are inset so no part enters either aisle.
        for i in range(count+1):
            end = -1 if i == 0 else 1 if i == count else 0
            u = (i-count/2)*pitch - .030*end
            _arm(b, center+u, y, level, end)
    for i in range(count):
        x = center+(i-(count-1)/2)*pitch
        wear = sin(13.87*i + count*2.54 + .54*i*i)
        cloth = ("pdi_ch_seat_warm" if wear>.77 else
                 "pdi_ch_seat_deep" if wear<-.66 else "pdi_ch_seat")
        if b.lod == 2:
            _web_back(b, x, y, level, cloth, wear)
        else:
            _chair(b, x, y, level, cloth, wear, tagged)


def auditorium(b, width, rear, front, floor, ceiling):
    """Three stalls blocks flanked by stairs, split balcony and segmented ceiling."""
    half = width / 2
    pitch = .617
    banks = {}
    aisle = 1.46
    axis = 7*pitch + aisle/2
    first, last = front - 3.45, rear + 1.45
    rows = 16
    depth = (first - last) / rows
    rise = .222
    landing = floor + (rows - 1) * rise
    b.box((0, (front + first)/2, floor - .03), (width-.3, front-first, .06), "pdi_ch_aisle")
    # Segmented writing boards follow the front row in both the 2018 event
    # and the reverse 2024 equipment photograph. Preserve both aisle openings.
    for x, n in ((0, 14), (-axis-aisle/2-2.5*pitch, 5), (axis+aisle/2+2.5*pitch, 5)):
        span = n*pitch-.08
        b.box((x, first-.058, floor+.41), (span, .052, .702), "pdi_mahogany")
        b.box((x, first-.061, floor+.775), (span+.028, .24, .035), "pdi_stage_wood")
        if b.lod < 2:
            for i in range(n):
                bx = x + (i-(n-1)/2)*pitch
                b.box((bx, first+.033, floor+.81), (.178,.023,.052), "pdi_parchment")
                if not b.lod:
                    b.box((bx, first+.046, floor+.81), (.084,.004,.012), "pdi_ch_back")
    for i in range(rows):
        y = first - depth*(i+.5)
        z = floor + i*rise
        b.box((0, y, (floor + z - .04)/2), (width-.3, depth, z-floor+.04), "pdi_carpet_dark")
        _bank(b, banks, 0, y, z, 14, pitch)
        for s in (-1, 1):
            # The first few rows lose outside seats at the front cross-aisle.
            n = min(9, 5+i)
            _bank(b, banks, s*(axis + aisle/2 + n*pitch/2), y, z, n, pitch,
                  tagged=i in (4, 6, 8, 9))
            for ax, span in ((axis, aisle), (half - .82, 1.08)):
                b.box((s*ax, y, z + .009), (span, depth, .018), "pdi_ch_aisle")
                if b.lod < 2:
                    b.box((s*ax, y + depth*.46, z + .021), (span-.10, .04, .01), "pdi_stone_plinth")

    # A landing closes the gap between the top row and the two rear doors.
    b.box((0, rear+.725, (landing+floor)/2), (width-.30, 1.45, landing-floor), "pdi_ch_aisle")
    b.box((0, rear, (landing + floor)/2), (width, .30, landing - floor), "pdi_ch_wall")
    for s in (-1, 1):
        for i in range(19):
            h = (19-i) * (landing - floor) / 19
            b.box((s*axis, rear - .125 - i*.25, floor + h/2), (1.80, .25, h), "pdi_ch_aisle")
        b.box((s*axis, rear+.14, landing+2.37), (.62, .08, .17), "pdi_exit_green")
        # Leave the centre of each doorway open.
        outer = axis + .90
        b.box((s*(half+outer)/2, rear, landing+1.12),
              (half-outer, .28, 2.24), "pdi_mahogany")
    b.box((0, rear, landing+1.12), (2*axis-1.8, .28, 2.24), "pdi_mahogany")
    cap = landing + 2.24
    balcony = cap + .83
    # Retain the panel over the lower doors. The seating-level wall moves
    # back behind the upper row, with two portals as in the reverse views.
    b.box((0, rear, (cap+balcony-.42)/2), (width,.28,balcony-.42-cap), "pdi_ch_wall")
    from interior_links import changhong_link
    changhong_link(b,rear,floor,balcony,ceiling,width)
    b.box((0, rear+1.60, balcony-.21), (width-.3, 3.20, .42), "pdi_ch_marble")
    for j in range(3):
        y = rear+2.46-j*.84
        if j:
            b.box((0, y, balcony+j*.11), (width-.3, .84, j*.22), "pdi_ch_aisle")
        for s in (-1, 1):
            _bank(b, banks, s*5.77, y, balcony+j*.22, 16, pitch)
    b.box((0, rear+3.13, balcony+.21), (width-.32, .12, .42), "pdi_ch_marble")
    for i in range(-9, 10):
        b.box((i*1.34, rear+3.13, balcony+.68), (.04, .05, .56), "pdi_stainless")
    b.box((0, rear+3.13, balcony+.96), (width-.32, .06, .06), "pdi_stainless")

    from pidu_changhong_room import walls, ceiling_panels, gallery
    walls(b, half, rear, front, floor, ceiling)
    gallery(b, rear, landing, balcony)
    ceiling_panels(b, width, rear, front, ceiling)
