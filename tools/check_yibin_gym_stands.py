"""Check the S01 balcony railing in all three meshes.

blender -b --factory-startup -t 1 --python-exit-code 1 -P tools/check_yibin_gym_stands.py
"""

from itertools import pairwise
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from campuskit import Kit
import yibin_gym_stands as stands


def check(lod):
    kit = Kit("S01 balcony", lod=lod)
    kit.define(stands.RAIL, "#20252c")
    stands._front(kit)
    mesh = kit.flush().data
    assert not mesh.validate()

    # Read each upright once, from its face towards the court.
    posts = []
    rail = mesh.materials.find(stands.RAIL)
    for face in mesh.polygons:
        if face.normal.x < 0.99 or face.material_index != rail:
            continue
        points = [mesh.vertices[i].co for i in face.vertices]
        bottom, top = min(p.z for p in points), max(p.z for p in points)
        if top - bottom > 0.9:
            width = max(p.y for p in points) - min(p.y for p in points)
            posts.append((face.center.y, width, bottom, top))
    posts.sort()

    # Each recess owns both edge posts. The short posts belong only
    # between the recesses, above the three banks of white seats.
    divisions = (10, 6, 1)[lod]
    assert len(posts) == 30 * divisions + 1
    assert abs(posts[0][0] + 18) < 1e-5 and abs(posts[-1][0] - 18) < 1e-5
    for i, (y, width, bottom, top) in enumerate(posts):
        recessed = any(abs(y - c) <= w / 2 + 1e-5 for c, w in stands.AISLES)
        sill = 2.68 if recessed else stands.DECK
        assert abs(bottom - sill) < 1e-5, (lod, y, bottom)
        assert abs(top - 4.036) < 1e-5, (lod, y, top)
        assert abs(width - (0.048 if i % divisions == 0 else 0.018)) < 1e-5
    for left, right in pairwise(posts):
        mid = (left[0] + right[0]) / 2
        bay = next((w for c, w in stands.AISLES if abs(mid - c) < w / 2), 1.2)
        assert abs(right[0] - left[0] - bay / divisions) < 1e-5, (lod, left, right)
    print(f"S01 LOD {lod}, {len(posts)} uprights, four recessed panels")


if __name__ == "__main__":
    for level in (0, 1, 2):
        check(level)
