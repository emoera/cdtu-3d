"""Eight continuous moves in CDTU Yibin, baked to an ordinary Blender camera.

All camera, aim and optional arc coordinates below use the same local metre
frame as the main library. A cut is between two adjacent *integer* frames.
No scene handlers, external dependencies, driver scripts or F-Curve internals.
"""
from math import atan2, cos, hypot, pi, radians, sin, tau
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
FRONTAL_SHOTS = (
    Move("山谷全景", 29., (333, -839, 452), (282, -736, 334),
         (-165, -2, 0), (-138, -11, 0), (2, -3, 1.3)),
    Move("大学路正轴", 37, (2, -540, 84), (2, -450, 54),
         (0, -35, 44), (0, -35, 32)),
    Move("校门题字", 37, (-4.0, -303, 2.4), (3.2, -295, 2.08),
         (2, -270, 3.68), (2, -270, 3.24), (0, .34, 0)),
    Move("校徽广场步行", 44, (.2, -256, 1.79), (-2.1, -246, 1.73),
         (.74, -186, 4.82), (-.8, -186, 4.72), (.26, .17, .05)),
    Move("图书馆正立面", 25, (8, -85, 1.83), (-9.5, -79, 2.51),
         (.5, -28, 18.25), (-1.1, -28, 18.93), (.45, .38, .3)),
    Move("博翠湖与仲弘楼", 27, (83, 222, 1.4), (76, 211, .72),
         (-39, 106, 3.8), (-31, 101, 3.12), (.55, .45, -.01)),
    Move("学生活动中心", 31, (47, 159, 3.32), (26, 177, 1.38),
         (26, 246, 7.09), (25, 246, 7.24), (.28, .88, -.33)),
    Move("湖区回望", 24, (-127, 222, 41.6), (-154, 257, 60),
         (-31., 140., 1.8), (-36.6, 143.2, -4.4), (-.6, -.7, -.1)),
)
# Keep the frontal shot for measurement of older films. The lateral move
# crosses the paved strip to the left of the mast, looking into the recess
# of the lower glazing. Neither the cloth nor its reflections are animated
# separately for this view.
SHOTS = FRONTAL_SHOTS[:4] + (
    Move("图书馆前庭横移", 20.3, (-30.6, -73.35, 4.1), (-16.2, -73.1, 3.15),
         (-4.6, -23, 20.9), (-3.7, -24.4, 20.4), (.04, -.09, .18)),
) + FRONTAL_SHOTS[5:]
END = len(SHOTS) * STRIDE


def shots(*, cuts=SHOTS):
    """Return (human-readable shot name, representative frame) pairs."""
    return [(s.name, 1 + i * STRIDE + STRIDE // 2) for i, s in enumerate(cuts)]


def world(p):
    x, y, z = p
    c, s = cos(YAW), sin(YAW)
    return (ORIGIN[0] + c*x - s*y, ORIGIN[1] + s*x + c*y, ORIGIN[2] + z)


def pose(frame, *, cuts=SHOTS):
    """Return world camera location, XYZ Euler rotation and focal length in mm."""
    if not (1 <= frame <= END):
        raise ValueError(f"Camera frame must lie in [1, {END}]")
    shot = cuts[int((frame-1)//STRIDE)]
    u = ((frame-1) % STRIDE) / (STRIDE-1)
    # Nonzero speed at both ends keeps the cuts in motion. The mild arc
    # is quadratic, so camera acceleration and turn rate remain bounded.
    index = (frame-1)//STRIDE
    seconds = u*(STRIDE-1)/FPS
    envelope = sin(pi*u)**2
    phase = index*2.781
    # Stabilized gimbal. Simulate smooth changes in flight speed and tracking
    # lag before evaluating the camera in world space. No screen-space warp.
    throttle = .012*sin(tau*.237*seconds+phase)+.003*sin(4.01*seconds+.13*index)
    t = .72*u + .28*u*u*(3.-2.*u) + throttle*envelope
    p = tuple(a+(b-a)*t + d*(4.*t*(1.-t))
              for a, b, d in zip(shot.start, shot.end, shot.arc))
    target = tuple(a+(b-a)*t for a, b in zip(shot.aim0, shot.aim1))
    walk = index in (2,3,4)
    a = tau*(.83 if walk else .207)*seconds+phase
    radius = .026 if walk else .37 if index in (0,1,7) else .124
    sway = radius*envelope
    p = (p[0]+sway*(sin(a)+.31*sin(1.44*a)), p[1]+sway*.37*cos(a),
         p[2]+sway*(.54*sin(2*a+.82) + .27*cos(1.271*a)))
    dx, dy, dz = (a-b for a, b in zip(target, p))
    # Pitch and yaw corrections lag slightly behind the gimbal base.
    # Amplitudes are photographic assumptions, not camera telemetry.
    gain = radians(.058 if walk else .046)*envelope
    pitch = gain*(sin(3.64*seconds+phase)+.37*cos(9.1*seconds+.43*phase))
    yaw = gain*(1.13*sin(2.7*seconds-phase)+.28*cos(7.03*seconds+phase))
    roll = gain*(.58*sin(3.04*seconds+phase)+.26*sin(2*a))
    rot = (pi/2 + atan2(dz, hypot(dx, dy))+pitch, roll, YAW + atan2(-dx, dy)+yaw)
    return world(p), rot, shot.lens


def library_cuts(scene):
    """Identify a baked camera by its actual lens and location, not a file name.

    Read only frame 799 and restore the caller's frame and subframe. Reject
    unknown views rather than tracing rays measured on the wrong window.
    """
    camera = scene.camera
    current, subframe = scene.frame_current, scene.frame_subframe
    try:
        scene.frame_set(799)
        for cuts in (SHOTS, FRONTAL_SHOTS):
            point, _, lens = pose(799, cuts=cuts)
            if (abs(camera.data.lens-lens) < .0001 and
                    max(abs(a-b) for a, b in zip(point, camera.location)) < .002):
                return cuts
    finally:
        scene.frame_set(current, subframe=subframe)
    raise ValueError("Unrecognised library camera at frame 799")


def install(scene, *, cuts=SHOTS):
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
    for index, shot in enumerate(cuts):
        first = 1 + index*STRIDE
        last = first + STRIDE - 1
        scene.timeline_markers.new(
            f"{MARKER}{index+1:02d}  {shot.name}", frame=first)
        for frame in range(first, last+1):
            obj.location, obj.rotation_euler, obj.data.lens = pose(frame, cuts=cuts)
            obj.keyframe_insert(data_path="location", frame=frame)
            obj.keyframe_insert(data_path="rotation_euler", frame=frame)
            if frame in (first, last):
                obj.data.keyframe_insert(data_path="lens", frame=frame)
    scene.frame_set(1)
    return obj
