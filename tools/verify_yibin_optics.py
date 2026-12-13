"""Measure solar alignment and matched air paths in a fresh Cycles scene.

Run with Blender 5.2 or later, for example
blender -b --factory-startup --python-exit-code 1 -P tools/verify_yibin_optics.py
"""
import math
import sys
import tempfile
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import photography
import yibin_weather_light
from lookdev import SUN, _daylight, _sun
from yibin_hours import HOURS


def fixture():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    r = sc.render
    r.engine = 'CYCLES'
    r.threads_mode = 'FIXED'
    r.threads = 1
    r.resolution_percentage = 100
    r.filter_size = .01
    r.image_settings.file_format = 'OPEN_EXR'
    r.image_settings.color_depth = '32'
    sc.cycles.samples = 1
    sc.cycles.use_denoising = False
    cam = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.clip_end = 8000
    nt = bpy.data.materials.new('mountain').node_tree
    nt.nodes.clear()
    black = nt.nodes.new('ShaderNodeEmission')
    black.inputs[0].default_value = (0, 0, 0, 1)
    nt.links.new(black.outputs[0], nt.nodes.new('ShaderNodeOutputMaterial').inputs[0])
    _daylight(sc, 10.1, 'movie')
    photography.apply(sc, 'movie', 10.1)
    yibin_weather_light.install(sc)
    cam.data.dof.use_dof = False
    return sc


def render(sc, out):
    sc.render.filepath = str(out)
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(out), check_existing=False)
    pixels = np.empty(len(image.pixels), dtype=np.float32)
    image.pixels.foreach_get(pixels)
    rgb = pixels.reshape(image.size[1], image.size[0], 4)[:, :, :3]
    bpy.data.images.remove(image)
    return rgb


def sky(sc, out):
    # Scan through the solar meridian. The centre of the bottom row is at
    # zero elevation and the 90-degree vertical field spans the entire sky.
    sc.render.use_compositing = False
    clamp = sc.cycles.sample_clamp_direct
    sc.cycles.sample_clamp_direct = 0.
    camera = sc.camera
    camera.data.sensor_fit = 'VERTICAL'
    camera.data.sensor_height = 36
    camera.data.lens = 18
    h = sc.render.resolution_y = 1025
    sc.render.resolution_x = 31
    slope = (h-1)/h
    nt = sc.world.node_tree
    bg = next(n for n in nt.nodes if n.type == 'BACKGROUND')
    clear = next(n for n in nt.nodes if n.type == 'TEX_ENVIRONMENT' and 'Kloofendal' in n.label)
    heading = nt.nodes['YB solar azimuth'].outputs[0]
    output = bg.inputs[0].links[0].from_socket
    corrected = clear.inputs[0].links[0].from_socket
    # Remove the disc cap only while locating the HDRI maximum.
    nt.links.new(clear.outputs[0], bg.inputs[0])
    for i, hour in enumerate(HOURS):
        sc.frame_set(91+i*180)
        cloudy = i in (3, 4, 6)
        assert output.node.inputs[0].default_value == float(cloudy)
        if cloudy:
            assert output.node.inputs[2].links[0].from_node.inputs[0].links[0].from_socket == heading
            continue
        sun = sc.objects[SUN].matrix_world.to_quaternion() @ Vector((0, 0, 1))
        assert (sun - _sun(hour)).length < 1e-5
        az = math.atan2(sun.y, sun.x)
        target = math.degrees(math.asin(sun.z))
        aim = Vector((math.cos(az), math.sin(az), slope))
        camera.rotation_euler = aim.to_track_quat('-Z', 'Y').to_euler()
        horizon, peaks = [], []
        for vector in (heading, corrected):
            nt.links.new(vector, clear.inputs[0])
            rgb = render(sc, out)
            horizon.append(rgb[0])
            luma = rgb @ np.array([.2126, .7152, .0722], dtype=np.float32)
            assert luma.max() > 1000
            y = np.unravel_index(luma.argmax(), luma.shape)[0]
            peaks.append(math.degrees(math.atan(slope)+math.atan((2*y+1-h)/h)))
        delta = np.abs(horizon[0]-horizon[1]).max()
        print(f'Shot {i+1} target {target:.3f} before {peaks[0]:.3f} after {peaks[1]:.3f} '
              f'horizon RGB delta {delta:.6g}', flush=True)
        assert abs(peaks[0]-47.8564) < .15 and abs(peaks[1]-target) < .15
        assert delta < 1e-4
    nt.links.new(output, bg.inputs[0])
    sc.cycles.sample_clamp_direct = clamp
    sc.render.use_compositing = True


def plane(location, rotation, material):
    bpy.ops.mesh.primitive_plane_add(size=250, location=location, rotation=(rotation, 0, 0))
    obj = bpy.context.object
    obj.data.materials.append(material)
    return obj


def air(sc, out):
    # A mirror exactly at the haze start turns the central +Y ray upward.
    # Both the unobstructed ray and the reflected segment see a black target.
    sc.render.resolution_x = sc.render.resolution_y = 19
    sc.camera.rotation_euler = (math.pi/2, 0, 0)
    sc.camera.data.lens = 300
    target = bpy.data.materials['mountain']
    front = plane((0, 1000, 0), math.pi/2, target)
    upper = plane((0, 5, 1000), math.pi, target)
    silver = bpy.data.materials.new('mirror')
    nt = silver.node_tree
    nt.nodes.clear()
    gloss = nt.nodes.new('ShaderNodeBsdfAnisotropic')
    gloss.inputs['Color'].default_value = (1, 1, 1, 1)
    gloss.inputs['Roughness'].default_value = 0.
    nt.links.new(gloss.outputs[0], nt.nodes.new('ShaderNodeOutputMaterial').inputs[0])
    mirror = plane((0, 5, 0), math.pi/4, silver)
    for shot, dist, strength in ((2, 1000, .123), (6, 1000, .194), (7, 1000, .26), (8, 3200, .159)):
        sc.frame_set(91+180*(shot-1))
        front.location.y = upper.location.z = dist
        mirror.hide_render = True
        direct = render(sc, out)[9, 9]
        mirror.hide_render = False
        reflected = render(sc, out)[9, 9]
        delta = np.abs(direct-reflected).max()
        expected_blue = .87 * strength * (1-math.exp(-1.23*min((dist-5)/2350, 1)))
        print(f'Shot {shot} distance {dist} m direct {direct} reflected {reflected} '
              f'RGB delta {delta:.6g}', flush=True)
        assert delta < 1e-4 and abs(direct[2]-expected_blue) < 1e-4

    # A slightly rough refraction is also a glossy event. Suppress the
    # compositor to isolate the extra air path intended for reflections.
    # The same black target must stay black through the pane.
    mirror.hide_render = upper.hide_render = True
    sc.render.use_compositing = False
    sc.frame_set(91)
    front.location.y = 2270.
    front.scale = (10., 10., 1.)
    glass = bpy.data.materials.new('test glazing')
    nt = glass.node_tree
    nt.nodes.clear()
    refract = nt.nodes.new('ShaderNodeBsdfRefraction')
    refract.inputs['Color'].default_value = (1, 1, 1, 1)
    refract.inputs['IOR'].default_value = 1.51
    refract.inputs['Roughness'].default_value = .013
    nt.links.new(refract.outputs[0], nt.nodes.new('ShaderNodeOutputMaterial').inputs[0])
    plane((0, 25, 0), math.pi/2, glass)
    # At normal incidence the very centre can be singular even on rough
    # glass. Include the surrounding off-axis rays in this measurement.
    transmitted = np.median(render(sc, out), axis=(0, 1))
    print('Rough glass, 2270 m, added air RGB', transmitted, flush=True)
    assert np.abs(transmitted).max() < 1e-5


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as work:
        scene = fixture()
        probe = Path(work) / 'probe.exr'
        sky(scene, probe)
        air(scene, probe)
