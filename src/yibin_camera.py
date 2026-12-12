"""Eight continuous moves in CDTU Yibin, baked to an ordinary Blender camera.

All camera, aim and optional arc coordinates below use the same local metre
frame as the main library. A cut is between two adjacent *integer* frames.
No scene handlers, external dependencies, driver scripts or F-Curve internals.
"""
from math import atan2, cos, hypot, pi, radians, sin
from typing import NamedTuple


ORIGIN = (111.0, 1.7, 0.0)
YAW = radians(69.4)
FPS = 24
STRIDE = 180
MARKER = "YB · "
CAMERA = "YB · 宜宾校园漫游"
Vec = tuple[float, float, float]


class Move(NamedTuple):
    name: str
    lens: float
    start: Vec
    end: Vec
    aim0: Vec
    aim1: Vec
    arc: Vec = (0., 0., 0.)  # offset from the chord at half duration


# The positions are physical places in one scene. Changing the lens alters
# framing alone. No object visibility or scale is animated between shots.
SHOTS = (
    Move("山谷全景", 36, (421, -680, 372), (336, -618, 324),
         (-26, 36, 0), (-16, 40, 0), (3, 4, 2)),
    Move("大学路正轴", 37, (2, -540, 84), (2, -450, 54),
         (0, -35, 44), (0, -35, 32)),
    Move("校门题字", 37, (-4.0, -303, 2.4), (3.2, -295, 2.08),
         (2, -270, 3.68), (2, -270, 3.24), (0, .34, 0)),
    Move("校徽广场步行", 31, (-.8, -245, 1.76), (-5.4, -235.4, 1.76),
         (1, -221, 2.34), (-1.2, -221, 2.27), (.43, .19, 0)),
    Move("图书馆正立面", 25, (33, -107, 9), (-9, -101, 18),
         (-1, -26, 18.1), (-8, -26, 19), (0, -2.2, .7)),
    Move("博翠湖与仲弘楼", 24, (58, 207, 7.8), (43, 186, 5.3),
         (-29, 100, 12), (-23, 88, 11.5), (-1.1, .7, -.32)),
    Move("学生活动中心", 30, (60, 142, 8.2), (38, 174, 11),
         (27, 252, 7.5), (26, 252, 7.6), (1.4, 1.0, -.7)),
    Move("湖区回望", 34, (-185, 256, 63), (-253, 327, 123),
         (-42, 83, 17), (-45, 92, 7), (-4, -2, -1.8)),
)
END = len(SHOTS) * STRIDE


def shots():
    """Return (human-readable shot name, representative frame) pairs."""
    return [(s.name, 1 + i * STRIDE + STRIDE // 2) for i, s in enumerate(SHOTS)]


def world(p):
    x, y, z = p
    c, s = cos(YAW), sin(YAW)
    return (ORIGIN[0] + c*x - s*y, ORIGIN[1] + s*x + c*y, ORIGIN[2] + z)


def pose(frame):
    """Return world camera location, XYZ Euler rotation and focal length in mm."""
    if not (1 <= frame <= END):
        raise ValueError(f"Camera frame must lie in [1, {END}]")
    shot = SHOTS[int((frame-1)//STRIDE)]
    u = ((frame-1) % STRIDE) / (STRIDE-1)
    # Nonzero speed at both ends keeps the cuts in motion. The mild arc
    # is quadratic, so camera acceleration and turn rate remain bounded.
    t = .72*u + .28*u*u*(3.-2.*u)
    p = tuple(a+(b-a)*t + d*(4.*t*(1.-t))
              for a, b, d in zip(shot.start, shot.end, shot.arc))
    target = tuple(a+(b-a)*t for a, b in zip(shot.aim0, shot.aim1))
    dx, dy, dz = (a-b for a, b in zip(target, p))
    # In Blender +Y is camera up, -Z forward. An explicitly level horizon
    # avoids roll drift and quaternion sign changes on the lake's reverse.
    rot = (pi/2 + atan2(dz, hypot(dx, dy)), 0., YAW + atan2(-dx, dy))
    return world(p), rot, shot.lens


def install(scene):
    """Create or rebake the managed camera and return the active object."""
    import bpy

    obj = next((o for o in scene.objects if o.get("cdtu_yibin_camera")
                and o.type == 'CAMERA'), None)
    if obj is None:
        obj = bpy.data.objects.new(CAMERA, bpy.data.cameras.new(CAMERA))
        scene.collection.objects.link(obj)
        obj["cdtu_yibin_camera"] = True
    obj.animation_data_clear()
    obj.data.animation_data_clear()
    obj.rotation_mode = 'XYZ'
    obj.data.type = 'PERSP'
    obj.data.sensor_fit = 'HORIZONTAL'
    obj.data.sensor_width = 36.0
    obj.data.clip_start = .12
    obj.data.clip_end = 6500.
    obj.data.dof.use_dof = False
    obj.data.passepartout_alpha = .93
    scene.camera = obj
    scene.frame_start, scene.frame_end = 1, END
    scene.frame_step = 1
    scene.render.fps, scene.render.fps_base = FPS, 1.0
    for marker in list(scene.timeline_markers):
        if marker.name.startswith(MARKER):
            scene.timeline_markers.remove(marker)

    # Bake every integer frame. Background Blender builds do not consistently
    # follow interactive interpolation preferences when inserting keyframes.
    # Full sampling keeps the cuts exact without touching global preferences.
    for index, shot in enumerate(SHOTS):
        first = 1 + index*STRIDE
        last = first + STRIDE - 1
        scene.timeline_markers.new(
            f"{MARKER}{index+1:02d}  {shot.name}", frame=first)
        for frame in range(first, last+1):
            obj.location, obj.rotation_euler, obj.data.lens = pose(frame)
            obj.keyframe_insert(data_path="location", frame=frame)
            obj.keyframe_insert(data_path="rotation_euler", frame=frame)
            if frame in (first, last):
                obj.data.keyframe_insert(data_path="lens", frame=frame)
    scene.frame_set(1)
    return obj
