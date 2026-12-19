"""Verify the travelling jet wave and re-derive landing coordinates from shape keys.

Run with Blender in background mode. This covers both render meshes and
the static Web version.
See verify_yibin_flight.py for the submerged reset, splash and wave checks.
"""

from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import yibin_fountain as jets
import yibin_impact as impact
from campuskit import base_palette


def upstream_checks(scene, level):
    n = (5, 4)[level]
    counts = []
    for obj in scene.objects:
        if "曝气水花" not in obj.name:
            continue
        mesh = obj.data
        assert not mesh.validate()
        keys = mesh.shape_keys.key_blocks
        # Extract independent chains via the cap polygon on each end.
        chains = []
        for p in mesh.polygons:
            if mesh.materials[p.material_index].name != "yb_stream":
                continue
            if p.vertices[0] == p.vertices[1] + 1 and len(p.vertices) == n:
                start = min(p.vertices)
            elif len(p.vertices) == n and p.vertices[2] - p.vertices[0] == 2:
                end = max(p.vertices) + 1
                assert (end - start) % n == 0
                chains.append((start, end))
        assert len(chains) == (132, 112)[level], len(chains)
        a = np.empty((3, len(mesh.vertices), 3), "f")
        for i, k in enumerate(keys):
            k.data.foreach_get("co", a[i].ravel())
        layers = a.astype(float)
        b = layers[0]
        d = layers[1:] - b
        root = b + 0.5 * (d[0] + d[1])
        # The driver rotates with increasing phase.
        phase = []
        for frame in range(979, 1003):
            scene.frame_set(frame)
            phase.append(np.arctan2(keys[1].value - 0.5, keys[2].value - 0.5))
        step = np.diff(np.unwrap(phase))
        assert (step > 0).all() and np.ptp(step) < 0.00001, step
        # Circumference changes with sin(time-a) {sin-t,cos-t}.
        # Derive phase and amplitudes directly from edge lengths.
        for start, end in chains:
            chain = root[start:end].reshape(-1, n, 3)
            centre = chain.mean(axis=1)
            edges = chain - centre[:, None, :]
            radius = np.linalg.norm(edges, axis=-1).mean(axis=1)
            vec = d[:, start:end].reshape(2, -1, n, 3)
            axis = vec.mean(axis=2)
            proj = np.einsum("mijk,ijk->mi", vec, edges) / (radius * n)
            spacing = np.diff(np.unwrap(np.arctan2(proj[0], proj[1])))
            assert (spacing > 0).all(), spacing
            # Centre progression along the unperturbed axis over all phases.
            tangent = np.diff(centre, axis=0)
            length = np.linalg.norm(tangent, axis=1)
            gain = np.einsum("mij,ij->mi", np.diff(axis, axis=1), tangent) / length
            clear = length - 0.368 * np.linalg.norm(gain, axis=0)
            width = radius - 0.368 * np.linalg.norm(proj, axis=0)
            counts.append((len(tangent), clear.min(), width.min(), spacing.min(), spacing.max()))
    agg = np.array(counts)
    print(
        "level",
        level,
        "nozzles",
        len(agg),
        "intervals",
        int(agg[:, 0].sum()),
        "min centre spacing, radius",
        agg[:, 1:3].min(axis=0),
        "phase step bounds",
        agg[:, 3].min(),
        agg[:, 4].max(),
    )
    assert agg.min() > 0


def landing_check(scene, level):
    main = sorted((ob for ob in scene.objects if "飞行水滴" in ob.name), key=lambda ob: ob.name)
    heads = sorted((ob for ob in scene.objects if "landing_xy_radius" in ob), key=lambda ob: ob.name)
    assert [tuple(h["nozzle_xy"]) for h in heads] == list(jets.AERATORS)
    expected = np.array([h["landing_xy_radius"][:] for h in heads]).reshape(
        len(main), (132, 112)[level], 3
    )
    all_errors, fans = [], []
    fine_count = 0
    for packet, (ob, landings) in enumerate(zip(main, expected)):
        a = np.empty((3, len(ob.data.vertices), 3), "f")
        for i, k in enumerate(ob.data.shape_keys.key_blocks):
            k.data.foreach_get("co", a[i].ravel())
        coast = a.reshape(3, -1, 6, 3)[:, :, :4].mean(axis=2, dtype=float)
        b, linear, arc = coast
        start = b + 0.125 * (linear + arc - 2 * b)
        bend = 3 * (arc - b)
        velocity = 0.75 * (linear - b) + bend
        v, g = velocity[:, 2], bend[:, 2]
        root = np.sqrt(v * v + 4 * g * (start[:, 2] - jets.WATER))
        t = (v + root) / (2 * g)
        point = start + t[:, None] * (velocity - t[:, None] * bend)
        point[:, 2] = np.linalg.norm(a[0, 0::6] - a[0, 2::6], axis=1) / 2
        dist = np.linalg.norm(landings[:, None] - point[None, :], axis=-1)
        main_index = np.argmin(dist, axis=1)
        assert len(np.unique(main_index)) == len(landings)
        all_errors.append(dist.min(axis=1))
        # The offshoots start on the same nozzle ring, fly under gravity
        # and lose horizontal speed relative to the wind-driven core.
        centre = jets.AERATORS[packet // (len(main) // len(heads))]
        t0 = ((v - root) / (2 * g))[:, None]
        launch = start + t0 * (velocity - t0 * bend)
        r0 = np.linalg.norm(launch[:, :2] - centre, axis=1)
        assert np.max(abs(r0 - jets.NOZZLE)) < .0001
        duration = ob["cycle_s"]
        assert np.max(abs(2*g / duration**2 - jets.GRAVITY)) < .0001
        drag = jets.WIND + bend[:, :2] / duration**2
        fine = np.linalg.norm(drag, axis=1) > .0001
        assert not fine[main_index].any()
        assert len(landings) <= fine.sum() <= 3*len(landings)
        assert point[fine, 2].max() < .0111
        initial = (velocity - 2*t0*bend)[:, :2] / duration
        assert (np.sum(initial[fine] * drag[fine], axis=1) > 0).all()
        fine_count += fine.sum()
        radius = np.linalg.norm(landings[:, :2] - centre, axis=1)
        height = (root**2 / (4*g))[main_index]
        fans.append((np.median(radius), np.median(height)))
    radius, height = np.array(fans).reshape(len(heads), -1, 2).mean(axis=1).T
    print("fine spray", fine_count, "diameter / height by head", 2*radius/height)
    assert np.all((2*radius/height > 2.7) & (2*radius/height < 3.9))
    print(
        "landing triples",
        np.size(all_errors),
        "max footprint+radius deviation m",
        np.max(all_errors),
        flush=True,
    )
    assert np.max(all_errors) < 0.0001


def check_foam():
    """Equal-speed parcels with 2:1 radii should supply 8:1 bubble volume.

    Mirror the sources about the centre and undo the nonlinear coverage
    mapping on their wider wakes. No energy should wrap around.
    """
    xy = np.array(((-2., 0.), (2., 0.)))
    field = impact._fields(xy, np.array((.006, .012)), 37, (.27, .39, .53))
    assert np.isfinite(field).all()
    assert 0 <= field.min() <= field.max() <= 1
    m = field.shape[1] // 2
    i = round(2. / impact._CELL)
    wake = field[0, m, [m-i-1, m+i], 2]
    volume = -np.log1p(-wake)
    assert abs(volume[1]/volume[0]-8.) < .01
    assert field[0, :, (0, -1), :3].max() < 1e-6
    assert np.max(abs(field[1:, :, (0, -1), :3]-.5)) < 1e-6


def check_mist(scene):
    clouds = [o for o in scene.objects if "极细雾滴" in o.name]
    assert len(clouds) == len(jets.AERATORS)
    clocks = []
    for obj in clouds:
        assert not obj.data.validate()
        tree = obj.data.materials[0].node_tree
        output = next(n for n in tree.nodes if n.type == "OUTPUT_MATERIAL")
        assert output.inputs["Volume"].is_linked and not output.inputs["Surface"].is_linked
        assert all(d.driver.is_valid for d in tree.animation_data.drivers)
        clocks.append(next(n for n in tree.nodes if n.label == "雾滴时间").outputs[0])
    scene.frame_set(660)
    t = np.array([c.default_value for c in clocks])
    assert len(np.unique(t)) == len(jets.AERATORS)
    scene.frame_set(660, subframe=.5)
    assert np.max(abs([c.default_value for c in clocks] - t - 1/48)) < 1e-5


def check(level):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    base_palette()
    jets.build({"origin": [111.0, 1.7], "yaw": 69.4}, sc.collection, level)
    if level == 2:
        assert len(sc.objects) == 2*len(jets.AERATORS)
        triangles = 0
        for ob in sc.objects:
            mesh = ob.data
            assert not mesh.validate() and not mesh.shape_keys
            assert min(t.area for t in mesh.loop_triangles) > 0
            triangles += len(mesh.loop_triangles)
            if "喷淋扰动" in ob.name:
                assert set(mesh.materials.keys()) == {"yb_spray", "yb_foam", "yb_water_ring"}
        print("Web triangles", triangles)
        assert triangles < 8000
        return
    upstream_checks(sc, level)
    landing_check(sc, level)
    check_mist(sc)


if __name__ == "__main__":
    check_foam()
    for level in (2, 1, 0):
        check(level)
