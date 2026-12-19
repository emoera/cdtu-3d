"""Eight continuous cinematic camera moves for CDTU Pidu Campus (1,440 frames @ 24 fps).

Local coordinates use the Library-centred campus frame (ORIGIN, YAW):
  +Y points from Zhongxin Ave Main Gate into the Library; +Z is up in metres.
Matches tools/build.py and tools/verify_blend.py contract (SHOTS, pose, END, install).
"""

from math import atan2, cos, hypot, pi, radians, sin, tau
from typing import NamedTuple

ORIGIN = (131.07, -84.55, 0.0)
YAW = radians(148.737)
FPS = 24
STRIDE = 180
MARKER = "PD · "
CAMERA = "PD · 郫都校园漫游"
Vec = tuple[float, float, float]


class Move(NamedTuple):
    name: str
    lens: float
    start: Vec
    end: Vec
    aim0: Vec
    aim1: Vec
    arc: Vec = (0.0, 0.0, 0.0)


SHOTS = (
    # 1. Aerial panoramic overview of Pidu Campus & surrounding Pidu district
    Move("郫都校区全景", 28.0, (240.0, -560.0, 260.0), (145.0, -485.0, 195.0),
         (-10.0, 15.0, 8.0), (-5.0, 5.0, 10.0), (8.0, -5.0, 4.0)),
    # 2. Main Gate on Zhongxin Avenue (中信大道二段1号)
    Move("中信大道主校门", 35.0, (-16.0, -284.0, 8.2), (8.0, -258.0, 5.4),
         (0.0, -230.0, 3.6), (0.0, -225.0, 4.5), (1.5, 0.8, 0.3)),
    # 3. Main Entry Axis: Fountain, Reflecting Canal, Flagpoles & granite terrace
    Move("主轴喷泉与校训墙", 32.0, (-5.5, -196.0, 5.4), (5.5, -112.0, 5.0),
         (0.0, -56.0, 8.5), (0.0, -24.0, 14.5), (0.6, 0.4, 0.25)),
    # 4. Library Clock Tower & Central Academic Core (图书馆 / 德五楼 / 允明楼)
    Move("图书馆与核心教学区", 26.0, (-38.0, -90.0, 14.5), (40.0, -84.0, 20.0),
         (0.0, -4.0, 23.0), (2.0, -4.0, 24.5), (1.2, -3.5, 1.0)),
    # 5. Chen Yi Memorial Park & Jiuzhou Lake (陈毅纪念园与九洲湖水系)
    Move("陈毅纪念园与九洲湖", 26.0, (-114.0, 78.0, 20.5), (-18.0, 92.0, 17.5),
         (-82.0, -10.0, 4.8), (-66.0, 2.0, 5.2), (-2.0, 5.0, 0.6)),
    # 6. Teaching & Engineering Training Complex (甲工楼 / 产教融合实训区 / 天工楼)
    Move("甲工楼与产教实训区", 28.0, (-220.0, -250.0, 38.0), (-255.0, -140.0, 29.0),
         (-335.0, -155.0, 10.0), (-332.0, -110.0, 10.5), (4.0, 2.0, 1.0)),
    # 7. Student Living District (致远居一至六舍 / 东肆学生食堂)
    Move("致远居与东肆生活区", 28.0, (195.0, 195.0, 38.0), (255.0, 290.0, 30.0),
         (280.0, 330.0, 10.0), (288.0, 355.0, 9.0), (-3.0, 4.0, 1.2)),
    # 8. Athletics Stadium, Sports Courts & Soaring Return Aerial View
    Move("主田径场与返航俯瞰", 25.0, (-130.0, 192.0, 42.0), (-260.0, 345.0, 142.0),
         (-175.0, 90.0, 6.0), (-60.0, 15.0, 14.0), (-6.0, 8.0, 4.0)),
)
END = len(SHOTS) * STRIDE


def shots(*, cuts=SHOTS):
    """Return (shot_name, representative_mid_frame) pairs."""
    return [(s.name, 1 + i * STRIDE + STRIDE // 2) for i, s in enumerate(cuts)]


def world(p):
    x, y, z = p
    c, s = cos(YAW), sin(YAW)
    return (ORIGIN[0] + c * x - s * y, ORIGIN[1] + s * x + c * y, ORIGIN[2] + z)


def pose(frame, *, cuts=SHOTS):
    """Return world camera location, XYZ Euler rotation (radians), and focal length (mm)."""
    if not (1 <= frame <= END):
        raise ValueError(f"Camera frame must lie in [1, {END}]")
    index = int((frame - 1) // STRIDE)
    shot = cuts[index]
    u = ((frame - 1) % STRIDE) / (STRIDE - 1)
    seconds = u * (STRIDE - 1) / FPS
    envelope = sin(pi * u) ** 2
    phase = index * 2.618
    throttle = 0.010 * sin(tau * 0.22 * seconds + phase) + 0.0025 * sin(3.8 * seconds + 0.17 * index)
    t = 0.72 * u + 0.28 * u * u * (3.0 - 2.0 * u) + throttle * envelope
    p = tuple(a + (b - a) * t + d * (4.0 * t * (1.0 - t)) for a, b, d in zip(shot.start, shot.end, shot.arc))
    target = tuple(a + (b - a) * t for a, b in zip(shot.aim0, shot.aim1))

    low = index in (1, 2)
    a = tau * (0.65 if low else 0.21) * seconds + phase
    radius = 0.04 if low else (0.32 if index in (0, 7) else 0.12)
    sway = radius * envelope
    p = (
        p[0] + sway * (sin(a) + 0.28 * sin(1.4 * a)),
        p[1] + sway * 0.35 * cos(a),
        p[2] + sway * (0.48 * sin(2 * a + 0.7) + 0.24 * cos(1.25 * a)),
    )
    dx, dy, dz = (ta - pa for ta, pa in zip(target, p))
    gain = radians(0.045 if low else 0.038) * envelope
    pitch = gain * (sin(3.4 * seconds + phase) + 0.35 * cos(8.5 * seconds))
    yaw = gain * (1.05 * sin(2.5 * seconds - phase) + 0.25 * cos(6.8 * seconds))
    roll = gain * (0.50 * sin(2.9 * seconds + phase) + 0.22 * sin(2 * a))
    rot = (pi / 2 + atan2(dz, hypot(dx, dy)) + pitch, roll, YAW + atan2(-dx, dy) + yaw)
    return world(p), rot, shot.lens


def install(scene, *, cuts=SHOTS):
    """Create or rebake the managed Pidu tour camera and return it."""
    import bpy

    obj = next((o for o in scene.objects if o.get("cdtu_pidu_camera") and o.type == "CAMERA"), None)
    if obj is None:
        obj = bpy.data.objects.new(CAMERA, bpy.data.cameras.new(CAMERA))
        scene.collection.objects.link(obj)
        obj["cdtu_pidu_camera"] = True
    obj.animation_data_clear()
    obj.data.animation_data_clear()
    obj.rotation_mode = "XYZ"
    obj.data.type = "PERSP"
    obj.data.sensor_fit = "HORIZONTAL"
    obj.data.sensor_width = 36.0
    obj.data.clip_start = 0.15
    obj.data.clip_end = 7000.0
    obj.data.dof.use_dof = False
    obj.data.passepartout_alpha = 0.93
    scene.camera = obj
    scene.frame_start, scene.frame_end = 1, END
    scene.frame_step = 1
    scene.render.fps, scene.render.fps_base = FPS, 1.0
    for marker in list(scene.timeline_markers):
        if marker.name.startswith(MARKER):
            scene.timeline_markers.remove(marker)

    for index, shot in enumerate(cuts):
        first = 1 + index * STRIDE
        last = first + STRIDE - 1
        scene.timeline_markers.new(f"{MARKER}{index + 1:02d}  {shot.name}", frame=first)
        for frame in range(first, last + 1):
            obj.location, obj.rotation_euler, obj.data.lens = pose(frame, cuts=cuts)
            obj.keyframe_insert(data_path="location", frame=frame)
            obj.keyframe_insert(data_path="rotation_euler", frame=frame)
            if frame in (first, last):
                obj.data.keyframe_insert(data_path="lens", frame=frame)
    scene.frame_set(1)
    return obj
