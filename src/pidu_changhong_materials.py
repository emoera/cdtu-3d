"""Metric procedural finishes for Changhong Hall. Only the offline model uses nodes."""

from math import tau

from pidu_look import _Graph


def _textile(g, p, xyz, dye, curtain):
    # Directional brushing is visible across an entire seat, while the fine
    # pile and yarns only perturb the normal at upholstery scale.
    # Seat banks share geometry. A very small per-instance shift allows
    # their fibre directions to differ after cleaning.
    row = g.node("ObjectInfo", -1860, 900, "椅排绒色").outputs["Random"]
    bias = g.remap(row, 0., 1., .896, 1.036, -1270, 855)
    scale = (11., 11., 2.7) if curtain else (15., 26., 19.)
    nap = g.noise(g.vec("MULTIPLY", xyz, scale, -1630, 620), 1., 3., -1430, 620, "顺逆绒")
    shade = g.remap(nap, .23, .76, .73, 1.22, -1190, 620)
    g.set(p.inputs["Sheen Weight"], g.remap(nap, .26, .73, .23, .095, -700, 170))
    g.set(p.inputs["Sheen Tint"], tuple(c**.43 for c in dye))
    g.set(p.inputs["Sheen Roughness"], .72)
    g.set(p.inputs["Specular IOR Level"], .18)
    fibres = g.noise(xyz, 690. if curtain else 570., 1.6, -1420, -150, "绒毛纤维")
    rib = g.vec("DOT_PRODUCT", xyz, (3980., 2940., 3480.), -1650, -585)
    weave = g.op("SINE", rib, 0., -1440, -565)
    relief = g.op("ADD", fibres, g.op("MULTIPLY", weave, .085, -1220, -560), -990, -230)
    g.set(p.inputs["Normal"], g.bump(relief, .33, .00048, -445, -370, "经纬底布"))
    g.set(p.inputs["Roughness"], g.remap(fibres, .18, .8, .65, .90, -690, -160))
    dye = g.mix(dye, bias, 1., -1110, 794, "MULTIPLY")
    dye = g.mix(dye, shade, 1., -910, 600, "MULTIPLY")
    flecks = g.remap(fibres, .24, .78, .79, 1.19, -1170, 245)
    return g.mix(dye, flecks, .72, -624, 620, "MULTIPLY")


def _perforated(g, p, xyz, dye):
    # Millimetre holes are shaded, never individual mesh bores. They sit
    # on the mutually perpendicular faces of the wings at a nominal 16 mm pitch.
    step = tau/.016
    y = g.vec("DOT_PRODUCT", xyz, (step,step,0.), -1580, 556)
    z = g.vec("DOT_PRODUCT", xyz, (0.,0.,step), -1580, 200)
    pattern = g.op("ADD", g.op("COSINE", y, 0., -1370, 556),
                   g.op("COSINE", z, 0., -1370, 200), -1160, 335)
    bore = g.remap(pattern, 1.44, 1.74, 1., .24, -906, 366, "吸声板微孔")
    g.set(p.inputs["Normal"], g.bump(bore, .40, .0016, -600, -76))
    grain = g.noise(xyz, 2.7, 4., -1430, -100, "板面吸声薄毡")
    shade = g.remap(grain, .29, .76, .939, 1.027, -1090, -137)
    shade = g.op("MULTIPLY", shade, bore, -815, 440)
    return g.mix(dye, shade, .91, -601, 657, "MULTIPLY")


def _stone(g, p, xyz, dye):
    # A few fine veins running obliquely through the proscenium stone.
    grain = g.noise(xyz, 26., 3.4, -1410, -70, "石英颗粒")
    vein = g.node("TexNoise", -1410, 580, "石面浅纹")
    g.set(vein.inputs["Vector"], g.vec("MULTIPLY", xyz, (1.2, 1., .63), -1630, 580))
    g.set(vein.inputs["Scale"], 2.7)
    g.set(vein.inputs["Detail"], 4.)
    g.set(vein.inputs["Distortion"], 1.35)
    fac = vein.outputs["Fac"]
    fleck = g.remap(grain, .21, .75, .79, 1.16, -1130, -52)
    cloud = g.remap(fac, .24, .78, .67, 1.17, -1130, 300)
    line = g.remap(fac, .61, .646, 1., 1.42, -1130, 580)
    value = g.op("MULTIPLY", g.op("MULTIPLY", fleck, cloud, -930, 265), line, -718, 600)
    g.set(p.inputs["Normal"], g.bump(grain, .16, .00055, -605, -220))
    g.set(p.inputs["Roughness"], g.remap(grain, .18, .8, .23, .45, -605, 95))
    return g.mix(dye, value, 1., -490, 620, "MULTIPLY")


def _grain(g, p, xyz, dye, deck):
    # The platform reflects warm light at grazing angles. Accents along
    # the floorboards are at material scale, shared across all viewpoints.
    axis = (.63, 16., .61) if deck else (13., 12., .63)
    base = g.vec("MULTIPLY", xyz, axis, -1680, 472)
    stripe = g.noise(base, 3., 3.9, -1450, 455, "木面顺纹")
    swirl = g.noise(xyz, .72, 2.3, -1450, 104, "木材自然色差")
    v = g.mix(stripe, swirl, .36, -1220, 334)
    tone = g.remap(v, .23, .77, .646, 1.13, -921, 368)
    roughness = g.remap(v,.25,.75,.295,.505,-874,84)
    if deck:
        # Alternate end joints across the stage. Subtle board-to-board
        # variation in colour and polish also breaks up the broad reflection.
        y = g.vec("DOT_PRODUCT", xyz, (0., 1/.137, 0.), -1940, -395)
        row = g.op("FLOOR", y, 0., -1700, -525)
        offset = g.op("MULTIPLY",row,.387,-1490,-545)
        x = g.vec("DOT_PRODUCT", xyz, (1/1.836,0.,0.), -1820, -835)
        cross = g.op("ADD",x,offset,-1270,-740)
        seed = g.op("FLOOR",cross,0.,-1065,-735)
        board = g.op("ADD",g.op("MULTIPLY",seed,3.47,-895,-800),row,-673,-696)
        n = g.node("TexWhiteNoise",-440,-733,"板间色差")
        n.noise_dimensions = "1D"
        g.set(n.inputs["W"],board)
        sheen = n.outputs["Value"]
        shade = g.remap(sheen,0.,1.,.78,1.19,-232,-721)
        def seam(at, cutoff, u, v):
            phase = g.op("MULTIPLY",at,tau,u,v)
            edge = g.op("COSINE",phase,0.,u+174,v)
            return g.remap(edge,cutoff,1.,1.,.42,u+360,v,"木板缝")
        joint = g.op("MINIMUM",seam(y,.9985,-1630,-250),
                     seam(cross,.999991,-1190,-1160),-652,-1102)
        tone = g.op("MULTIPLY",tone,g.op("MULTIPLY",shade,joint,-458,-1010),-688,427)
        roughness = g.op("ADD",roughness,g.remap(sheen,0.,1.,-.058,.071,-219,-428),-566,99)
        g.set(p.inputs["Coat Weight"], .151)
        g.set(p.inputs["Coat Roughness"], g.remap(sheen,0.,1.,.206,.394,-230,-184))
    g.set(p.inputs["Normal"], g.bump(stripe,.16,.00042,-568,-240))
    g.set(p.inputs["Roughness"], roughness)
    return g.mix(dye, tone, 1., -534,614,"MULTIPLY")


def _panel(g, p, xyz, dye):
    # Slight panel-to-panel variation survives in grazing reflections only.
    fine = g.noise(xyz, 224., 2., -1500, 185, "消光雾面")
    sheen = g.remap(fine,.24,.76,.323,.415,-750,394)
    g.set(p.inputs["Normal"], g.bump(fine,.15,.000254,-756,-72))
    g.set(p.inputs["Roughness"], sheen)
    g.set(p.inputs["Specular IOR Level"], .29)
    return dye


def finish(material, kind):
    cloth = kind.startswith("seat") or kind in ("velvet", "wing")
    if not cloth and kind not in ("back", "rail", "marble", "aisle", "wall", "absorber",
                              "oak", "veneer", "deck", "screen"):
        return
    p = next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    if p.inputs["Base Color"].is_linked:
        return
    g = _Graph(material.node_tree)
    xyz = g.node("TexCoord", -2150, 590, "局部米制坐标").outputs["Object"]
    dye = tuple(material.diffuse_color)
    curtain = kind in ("velvet", "wing")
    if cloth:
        dye = _textile(g, p, xyz, dye, curtain)
    elif kind == "marble":
        dye = _stone(g, p, xyz, dye)
    elif kind in ("deck", "oak", "veneer"):
        dye = _grain(g, p, xyz, dye, kind == "deck")
    elif kind == "screen":
        dye = _panel(g, p, xyz, dye)
    elif kind == "absorber":
        dye = _perforated(g, p, xyz, dye)
    else:
        fine = g.noise(xyz, 315. if kind != "wall" else 120., 2., -1310, 50, "表面微粒")
        coat = kind in ("rail", "back")
        if coat:
            g.set(p.inputs["Coat Weight"], .15)
            g.set(p.inputs["Coat Roughness"], .33)
        g.set(p.inputs["Normal"], g.bump(fine, .16, .00018 if coat else .00054, -625, -90))
        intensity = g.remap(fine, .18, .8, .92, 1.06, -1120, 565)
        dye = g.mix(dye, intensity, 1., -860, 625, "MULTIPLY")

    # Short rays darken shell reveals and the recesses between gathers.
    # These parts are much smaller than the room lighting's diffuse bounce.
    ao = g.node("AmbientOcclusion", -880, 995, "座边与褶内遮蔽")
    ao.samples = 2
    distance = .098 if (cloth and not curtain) or kind in ("rail", "back") else .29
    g.set(ao.inputs["Distance"], distance)
    contact = g.remap(ao.outputs["AO"], .12, .97, .54, 1., -626, 978)
    g.set(p.inputs["Base Color"], g.mix(dye, contact, 1., -232, 714, "MULTIPLY"))
