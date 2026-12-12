"""Linear teaching-room lamps suspended from the Y23/24 ceiling channels."""


def pendant(f,u,v,top,drop,length):
    # Measured photometry is unavailable. In the scene's radiometric
    # units the six physical diffusers illuminate the pale inner walls.
    b=f.b
    m=b.define('room_lecture_light','#e9ebed',.37)
    if getattr(m,'node_tree',None) and not m.get('diffuser'):
        p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        p.inputs['Emission Color'].default_value=(.839,.927,1.,1.)
        p.inputs['Emission Strength'].default_value=8.45
        m['diffuser']=True
    h=top-drop
    f.box(u,v,h,length,.201,.042,'room_ceiling')
    f.box(u,v,h-.023,length-.024,.192,.009,'room_base')
    f.box(u,v,h-.029,length-.038,.18,.012,'room_lecture_light')
    for side in (-1,1):
        x=u+side*length*.38
        f.line((x,v,h+.011),(x,v,top-.012),.0039,'room_steel',12)
        for z in (h+.024,top-.214):
            b.cylinder(f.pt(x,v,z),.012,.026,'room_latch',n=16)
        f.box(u,v+side*.098,h-.012,length,.006,.044,'room_ceiling')
        end=u+side*(length*.5-.007)
        f.box(end,v,h-.008,.017,.207,.061,'room_ceiling')
        for sign in (-1,1):
            b.cylinder(f.pt(end,v+sign*.075,h-.04),.0039,.003,'room_latch',n=9)
