"""Run from repository root with Python, NumPy and SciPy. No source images needed."""
import contextlib
import io
from math import atan2, hypot
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

root = Path.cwd()
sys.path[:0] = [str(root / "tools"), str(root / "src")]
with contextlib.redirect_stdout(io.StringIO()):
    import measure_yibin_gym_court as court
    import measure_yibin_gym_wall as wall
import yibin_gym as gym

# Same first and last folds as yibin_gym_roof.build, distances from the court.
pitch = (gym.WALL - gym.REAR) / 32
low = gym.LOW - gym.FLOOR
back = gym.REAR + pitch / 2
front = gym.WALL - pitch / 2
obs32 = [(38, 198), (118, 221), (280, 274), (447, 324), (584, 361),
         (724, 403), (809, 429), (884, 451), (1040, 498)]
obs50 = [(1466, 1346), (1620, 1338), (2150, 1315), (2480, 1299), (3100, 1270)]

def samples(name, pairs, inverse, origin_x, origin_z, direction, plane_x):
    print(name, 'u v X assumed, z inferred, y projected now, X needed at fixed z')
    zs = []
    for u,v in pairs:
        dx = direction * (plane_x - origin_x)
        _,d,h = inverse @ (u,v,1)
        z = origin_z + h * dx / d
        current_y = ((low - origin_z) * (inverse[1,0]*u + inverse[1,2]) - dx * (inverse[2,0]*u + inverse[2,2])) / (dx * inverse[2,1] - (low-origin_z)*inverse[1,1])
        expected_x = origin_x + direction * d * (low-origin_z) / h
        print(f'{u:4d} {v:4d} {plane_x:8.3f} {z:6.3f} {current_y:6.1f} {expected_x:7.2f}')
        zs.append(z)
    print('median',round(float(np.median(zs)),3))

eye = gym.Y32_EYE
dx, dy, dz = np.subtract(gym.Y32_AIM, eye)
a32 = np.diag([3,3,1]) @ court.matrix((gym.Y32_LENS*640/36, atan2(dy,-dx), atan2(dz,hypot(dx,dy)),0))
samples('Y32', obs32, np.linalg.inv(a32), eye[0], eye[2], -1, back)
for f in (None,2050,2180):
    if f is None:
        p = least_squares(wall.errors,wall.initial).x
    else:
        p = np.r_[f,least_squares(lambda v: wall.errors(np.r_[f,v]),wall.initial[1:]).x]
    a50,c50 = wall.camera(p)
    inverse = np.linalg.inv(a50)
    survey = [(120,1073),(457,1057),(693,1046),(967,1035),(1240,1024),(1571,1008)]
    rays = np.array([inverse @ [u/.45,v/.45,1] for u,v in survey])
    dist = float(np.mean(-c50[2]*rays[:,1]/rays[:,2]))
    samples(f'Y50 f={p[0]:.2f}',obs50,inverse,gym.WALL-dist,c50[2],1,front)
