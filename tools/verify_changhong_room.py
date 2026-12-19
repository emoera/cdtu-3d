"""Check the hall in isolation, using the cut and local axes of the actual film.

blender -b --factory-startup -t 1 --python-exit-code 1 -P tools/verify_changhong_room.py

Append -- --plates /tmp/hall --width 704 --samples 10 for isolated previews.
With --details also check the side seats and the stage looking past the arrays.
Checks clearance in the stalls and passages, unlit screens, unobstructed
stage sightlines, the balcony and the absence of rigging above the stalls.
The drawing and dimensions are subject to the evidence limits described in
docs/pidu/film-study.md. This does not certify the capacity of the real hall.
"""
from math import radians
from pathlib import Path
import argparse
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import campus_cinema as cinema
from campuskit import Kit, base_palette
from pidu_interiors import build_changhong_interior


def _shot():
    return next(s for s in cinema.shots("pidu") if s.name == "长虹会堂池座")


def _build(lod):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    base_palette()
    anchor = bpy.data.objects.new("长虹会堂", None)
    scene.collection.objects.link(anchor)
    x,y,z,angle = _shot().basis
    anchor.matrix_world = Matrix.Translation((x,y,z)) @ Matrix.Rotation(radians(angle),4,"Z")
    kit = Kit(anchor.name, lod=lod, parent=anchor, uv=lod < 2)
    build_changhong_interior(kit)
    shell = kit.flush()
    assert not shell.data.validate(verbose=False), "Invalid auditorium mesh"
    if lod < 2:
        rows = [obj for obj in kit.objects if obj != shell]
        assert len(rows) == 54, "Missing stalls / balcony rows"
        assert len({o.data for o in rows}) <= 10, "Seat instances are no longer linked"
    screen = bpy.data.materials["pdi_ch_screen"]
    shader = next(n for n in screen.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    strength = shader.inputs["Emission Strength"]
    colour = shader.inputs["Emission Color"]
    assert not strength.is_linked and not colour.is_linked
    assert strength.default_value == 0 or max(colour.default_value[:3]) == 0
    # Speaker suspension belongs at the sides of the opening. Nothing should
    # cross the high space in front of the 12.72 m central span.
    materials = shell.data.materials
    bar_slots = {i for i,m in enumerate(materials)
                 if m.name in ("pdi_steel_dark","pdi_truss_black","pdi_spot_beam")}
    fittings = [face.center for face in shell.data.polygons if face.material_index in bar_slots]
    assert any(v.y > 9.5 and v.z > 9.0 for v in fittings), "Upstage rig missing"
    assert not any(abs(v.x)<6.25 and v.y<8.29 and v.z>8.5 for v in fittings), "Rig over stalls"
    bpy.context.view_layer.update()
    transform = anchor.matrix_world.copy()
    inverse = transform.inverted()
    for obj in scene.objects:
        if obj.type == "MESH":
            assert obj.parent == anchor, obj.name
            local = inverse @ obj.matrix_world
            edge = max(abs((local @ Vector(v)).x) for v in obj.bound_box)
            assert edge <= 18.30, (obj.name, edge)
    graph = bpy.context.evaluated_depsgraph_get()

    def hit(start, direction, limit):
        origin = transform @ Vector(start)
        ray = transform.to_3x3() @ Vector(direction).normalized()
        valid, point, normal, index, obj, matrix = scene.ray_cast(
            graph, origin, ray, distance=limit)
        if not valid:
            return limit, None
        material = obj.data.materials[obj.data.polygons[index].material_index]
        return (point-origin).length, material.name
    return hit, inverse


def _walk(hit):
    minimum = 40.
    for s in (-1,1):
        # Interior floors must cover the full width of both side passages.
        # The +X stair starts at 13.85 m, test the strip beside it as well.
        for y in (-14.8,-11.,-8.,-4.,2.,8.,14.,17.):
            probes = [13.45] if s == 1 and y == -11. else [13.45,15.5,17.73]
            for x in probes:
                start = (s*x,y,1.40)
                distance, material = hit(start, (0,0,-1), 1.)
                assert material == "pdi_marble_cream" and abs(distance-.46)<.0015, (x,y,material,distance)
                up, obstruction = hit(start,(0,0,1),30.)
                assert up+.46>2.15, (s*x,y,obstruction,up)
        # Clearances along both walls in the narrowest part of the passage,
        # adjacent to the return stair for the gallery.
        for x in (13.17,13.45,13.73):
            for z in (1.20,2.62):
                _, obstruction = hit((s*x,-14.8,z),(0,1,0),7.2)
                assert obstruction is None, (s*x,z,obstruction)
        for i in range(6):
            h = .94+(i+1)*1.15/6
            d, kind = hit((s*7.71,6.20+i*.30,h+.40),(0,0,-1),.46)
            assert kind == "pdi_ch_aisle" and abs(d-.4)<.0015, (s,i,kind,d)
        # Mirror the turn on the stairs in tools/check_indoor_walk.mjs.
        # Moving the stone reveal forwards by 50 mm would obstruct users.
        turn = [(s*7.71,7.595), (s*5.60,7.595), (s*5.60,8.12), (0,8.12), (0,14.70)]
        for (x,y), (end_x,end_y) in zip(turn,turn[1:]):
            line = Vector((end_x-x,end_y-y,0))
            shoulder = line.normalized().cross(Vector((0,0,.27)))
            for z in (2.175,2.327,3.05,3.61,3.90):
                for offset in (-shoulder,Vector(),shoulder):
                    _, block = hit(Vector((x,y,z))+offset,line,line.length)
                    assert block is None, (x,y,z,offset,block)
        gap, kind = hit((s*6.41,7.595,3.14),(0,1,0),1.)
        assert gap>=.305 and kind == "pdi_ch_marble", (s,gap,kind)
        balcony, finish = hit((s*.49,-9.73,8.54),(0,0,-1),1.4)
        assert finish == "pdi_ch_marble" and abs(balcony-1.20)<.0015
        # The front reflector ends above a usable recess. Check from inside
        # the room at two levels, independent of a specific orthographic view.
        above, finish = hit((0.,3.22,7.), (s,0.,0.), 22.)
        below, _ = hit((0.,3.22,3.28), (s,0.,0.), 22.)
        assert finish in ("pdi_ch_absorber","pdi_ch_wall"), finish
        assert 9.23 < above < 9.45 and 12.1 < below < 12.95, (above, below)
        # Probe centre and edges of each aisle tread. The step changes every
        # row, measured from .94 m above the local building datum.
        for i in range(16):
            y = 4.85 - (i+.5)*15.7/16
            h = .958 + .222*i
            for d in (-.605,0.,.605):
                x = s*5.049+d
                floor, kind = hit((x,y,h+.44), (0,0,-1), .52)
                assert abs(floor-.44)<.0015 and kind=="pdi_ch_aisle", (i, d, kind)
                up, obstruction = hit((x,y,h+.045), (0,0,1), 30.)
                minimum = min(minimum,up+.045)
                assert up>2.29, (i, d, up, obstruction)
    return minimum


def _travel(hit, inverse):
    shot = _shot()
    near = 8.
    tested = 0
    for f in range(shot.start, shot.end+1):
        eye, target, lens = cinema.pose("pidu", f)
        eye = inverse @ Vector(eye)
        axis = ((inverse @ Vector(target))-eye).normalized()
        right = axis.cross(Vector((0.,0.,1.))).normalized()
        top = right.cross(axis)
        if f>shot.start:
            path = eye-previous
            for offset in (Vector(),.16*right,-.16*right,.16*top,-.16*top):
                _, block = hit(previous+offset,path,path.length)
                assert block is None, (f, block)
        previous = eye
        for u in (-1.,-.5,0.,.5,1.):
            for v in (-1.,-.5,0.,.5,1.):
                ray = axis+right*(u*18/lens)+top*(v*10.125/lens)
                distance, block = hit(eye,ray,8.)
                near = min(near,distance)
                tested += 1
                assert distance>1., (f,u,v,block,distance)
        # LOD 0 has a 4 mm horizontal and vertical joint at the exact centre.
        centre = Vector((0,16.1175,6.04))-eye
        distance, material = hit(eye,centre,40.)
        assert material in ("pdi_ch_screen","pdi_ch_pitch") and abs(distance-centre.length)<.007
        for pt in ((.168,16.1175,6.22),(-2.9,16.1175,7.5),(2.9,16.1175,7.5)):
            distance, surface = hit(eye,Vector(pt)-eye,40.)
            assert surface == "pdi_ch_screen", (f,pt,surface)
            assert abs(distance-(Vector(pt)-eye).length)<.002
    return near, tested


def _plates(args, transform):
    # The exterior and weather do not enter this check. The site's camera
    # and area lights are evaluated in world space after the room is placed.
    sys.path.insert(0, str(ROOT / "tools"))
    from verify_pidu_interiors import _configure_cycles, _set_world, _add_camera, _add_area_light
    shot = _shot()
    scene = bpy.context.scene
    _configure_cycles(scene, args.width, round(args.width*9/16), args.samples)
    scene.cycles.use_denoising = not args.raw
    scene.cycles.max_bounces = 5
    scene.cycles.glossy_bounces = 2
    scene.cycles.transmission_bounces = 4
    scene.cycles.sample_clamp_indirect = 4.5
    scene.render.use_persistent_data = True
    scene.view_settings.look = 'None'
    _set_world(scene, strength=.16)
    delta, lamps = cinema.lighting("pidu",shot.start)
    scene.view_settings.exposure = .22+delta
    for x,y,z,energy,width in lamps:
        fill = _add_area_light(scene,"Fill",(x,y,z),(x,y,z-1),
                               width,width,energy,(1.,.929,.82))
        fill.data.shape = "DISK"
        fill.data.specular_factor = .24
    args.plates.mkdir(parents=True, exist_ok=True)
    frames = (shot.start, (shot.start+shot.end)//2, shot.end)
    angles = [(f"{f:04d}", *cinema.pose("pidu",f), 9/16) for f in frames]
    angles.append(("reverse",transform @ Vector((.47,9.20,3.76)),
                   transform @ Vector((.01,-9.,5.96)),14.,9/16))
    if args.details:
        # Approximate the two 4:3 installer views, matching the balcony
        # doors and speaker centre-lines in reverse and the proscenium,
        # side recess and wedges from the stalls. These are diagnostic
        # viewpoints, not known camera metadata or measured coordinates.
        for tag, eye, target, lens in (
            ("stage",(-.213,14.153,4.102),(-.129,-5.847,6.107),11.043),
            ("side",(10.96,-7.972,6.081),(-3.038,6.313,5.953),24.394),
        ):
            angles.append((tag,transform @ Vector(eye),transform @ Vector(target),lens,3/4))
    for tag, eye, target, lens, ratio in angles:
        camera = _add_camera(scene,eye,target,lens)
        camera.data.sensor_fit = "HORIZONTAL"
        camera.data.sensor_width = 36.
        scene.render.resolution_y = round(args.width*ratio)
        scene.render.filepath = str(args.plates.resolve() / f"changhong-{tag}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plates", type=Path)
    parser.add_argument("--width", type=int, default=704)
    parser.add_argument("--samples", type=int, default=10)
    parser.add_argument("--details", action="store_true")
    parser.add_argument("--raw", action="store_true", help="Avoid OIDN on unsupported builds")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    for lod in range(3):
        cast, inverse = _build(lod)
        height = _walk(cast)
        nearest,rays = _travel(cast,inverse)
        print(f"Changhong LOD {lod}  96 aisle + 46 passage probes, headroom {height:.3f} m  "
              f"{rays} frustum rays, nearest {nearest:.3f} m  PASS", flush=True)
        if args.plates and lod == 1:
            _plates(args, inverse.inverted())
