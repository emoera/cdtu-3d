"""Export one assembled static Yibin scene as portable, self-contained glTF 2.0.

Call after the Web LOD build, before assigning procedural Cycles shaders. Blender
4.3's glTF writer converts text to a temporary triangle mesh while gathering
the node. Linked mesh data and empty parents are deliberately left intact.
"""
from contextlib import contextmanager
import json
from pathlib import Path
import struct
import tempfile
import time

import bpy


@contextmanager
def _portable_bark():
    """Prevent Blender from mistaking an RGB bark photo for an XYZ normal map."""
    bark = bpy.data.materials.get("Botany.bark")
    reconnect = []
    if bark and bark.use_nodes:
        links = bark.node_tree.links
        for link in list(links):
            if (link.from_node.type == 'BUMP' and link.to_node.type == 'BSDF_PRINCIPLED'
                    and link.to_socket.name == 'Normal'):
                reconnect.append((link.from_socket, link.to_socket))
                links.remove(link)
    try:
        yield
    finally:
        for src, dst in reconnect:
            links.new(src, dst)


def _read_manifest(path):
    with path.open("rb") as stream:
        magic, version, size, length, kind = struct.unpack("<4sIII4s", stream.read(20))
        if (magic, version, kind) != (b"glTF", 2, b"JSON") or path.stat().st_size != size:
            raise ValueError("Invalid GLB envelope")
        return json.loads(stream.read(length))


def _check_references(manifest, scene):
    """Catch missing labels, missing atlases and broken mesh reuse before publishing."""
    if not manifest.get("meshes"):
        raise ValueError("Empty scene, no meshes to export")
    if manifest.get("cameras") or "KHR_lights_punctual" in manifest.get("extensionsUsed", []):
        raise ValueError("Unexpected light or camera in static GLB")
    found = {n["name"]: n["mesh"] for n in manifest["nodes"] if "mesh" in n and "name" in n}
    linked = {}
    labels = 0
    for obj in scene.objects:
        if obj.hide_render:
            continue
        if obj.type == 'FONT' and obj.data.body.strip():
            if obj.name not in found:
                raise ValueError(f"Text conversion failed for {obj.name}")
            labels += 1
        elif obj.type == 'MESH' and obj.name in found and obj.data.users > 1:
            key = (obj.data.as_pointer(), tuple(slot.material for slot in obj.material_slots))
            if linked.setdefault(key, found[obj.name]) != found[obj.name]:
                raise ValueError(f"Lost linked mesh reuse at {obj.name}")
    for m in manifest.get("materials", []):
        name = m.get("name")
        if name in ("Botany.sprigs", "Botany.bark"):
            pbr = m.get("pbrMetallicRoughness", {})
            if "baseColorTexture" not in pbr:
                raise ValueError(f"Missing base colour map for {name}")
            if name == "Botany.sprigs" and (
                m.get("alphaMode") != "MASK" or not m.get("doubleSided")
            ):
                raise ValueError("Leaf atlas must be alpha-tested and double-sided")
            if name == "Botany.bark" and "normalTexture" in m:
                raise ValueError("Unexpected normal map for the bark material")
    return labels


def export(path):
    """Write to a temporary sibling first. Return compact statistics for build logs."""
    dest = Path(bpy.path.abspath(str(path))).expanduser().resolve()
    if dest.suffix.lower() != ".glb":
        raise ValueError("Expected a .glb output path")
    dest.parent.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    start = time.monotonic()
    with tempfile.TemporaryDirectory(dir=dest.parent, prefix=".cdtu-web-") as td:
        tmp = Path(td) / "campus.glb"
        with _portable_bark():
            result = bpy.ops.export_scene.gltf(
                filepath=str(tmp), check_existing=False, export_format='GLB',
                use_active_scene=True, use_renderable=True,
                export_copyright="Map-derived geometry © OpenStreetMap contributors, ODbL 1.0",
                export_yup=True, export_apply=False, export_gpu_instances=False,
                export_hierarchy_flatten_objs=False, export_shared_accessors=False,
                export_cameras=False, export_lights=False, export_extras=False,
                export_animations=False, export_skins=False, export_morph=False,
                export_tangents=False, export_normals=True, export_texcoords=True,
                export_draco_mesh_compression_enable=False, export_use_gltfpack=False,
                export_materials='EXPORT', export_image_format='AUTO',
                export_keep_originals=False, export_unused_images=False,
                export_unused_textures=False,
            )
        if 'FINISHED' not in result:
            raise RuntimeError(f"Blender glTF exporter stopped with {result}")
        contents = _read_manifest(tmp)
        labels = _check_references(contents, scene)
        tmp.replace(dest)
    stats = {
        "bytes": dest.stat().st_size, "labels": labels,
        "mesh_nodes": sum("mesh" in n for n in contents["nodes"]),
        "meshes": len(contents["meshes"]), "images": len(contents.get("images", [])),
        "seconds": round(time.monotonic() - start, 2),
    }
    print("GLB", dest, json.dumps(stats), flush=True)
    return stats
