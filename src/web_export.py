"""Export one assembled static Yibin scene as portable, self-contained glTF 2.0.

Call after the Web LOD build, before assigning procedural Cycles shaders. Blender
4.3's glTF writer converts text to a temporary triangle mesh while gathering
the node. Linked mesh data and empty parents are deliberately left intact.
"""
from contextlib import contextmanager, nullcontext
import json
import os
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


def _compact(path, data, scene):
    """Remove generated UVs on flat-colour primitives and keep atlas UVs intact.

    Only rewrite the static, non-interleaved profile built above. Avoid changing
    unexpected exports whose animation or extension data can index accessors.
    Copy one view at a time to avoid holding a second full BIN chunk in RAM.
    """
    allowed = {"KHR_materials_clearcoat", "KHR_materials_specular", "KHR_materials_ior",
               "KHR_materials_emissive_strength", "KHR_materials_transmission",
               "KHR_materials_volume", "KHR_materials_sheen", "KHR_materials_unlit", "KHR_texture_transform"}
    if set(data.get("extensionsUsed", [])) - allowed or data.get("skins") or data.get("animations"):
        return 0
    if any("sparse" in a or "bufferView" not in a for a in data["accessors"]):
        return 0
    if scene.get("campus")=="yibin":
        import yibin_web
        for mat in data.get("materials", []):
            yibin_web.glazing(mat)
    for mat in data.get('materials',[]):
        if mat.get('name','').startswith('yb_autoglass_'):
            mat.update(alphaMode='BLEND', doubleSided=True)
            pbr=mat.setdefault('pbrMetallicRoughness',{})
            pbr.update(baseColorFactor=[.058,.091,.117,.62], metallicFactor=.42, roughnessFactor=.113)
        if mat.get('name','').startswith('glass_room'):
            idx=int(mat['name'][len('glass_room')])
            mat.update(alphaMode='BLEND',doubleSided=True)
            pbr=mat.setdefault('pbrMetallicRoughness',{})
            pbr['baseColorFactor']=[.145,.251,.306,.22+idx*.113]
            pbr['metallicFactor']=.39
            pbr['roughnessFactor']=.123
    used = set()
    for mesh in data["meshes"]:
        for prim in mesh["primitives"]:
            if "targets" in prim:
                raise ValueError("Unexpected morph targets in static GLB")
            material = data["materials"][prim["material"]] if "material" in prim else {}
            attrs = prim["attributes"]
            # Conservatively retain all UV sets if any material texture occurs.
            if "Texture" not in json.dumps(material):
                for name in list(attrs):
                    if name.startswith("TEXCOORD_"):
                        del attrs[name]
            used.update(attrs.values())
            if "indices" in prim:
                used.add(prim["indices"])
    access_map = {old:new for new,old in enumerate(sorted(used))}
    data["accessors"] = [data["accessors"][old] for old in access_map]
    for mesh in data["meshes"]:
        for prim in mesh["primitives"]:
            attrs = prim["attributes"]
            for name,index in attrs.items():
                attrs[name] = access_map[index]
            if "indices" in prim:
                prim["indices"] = access_map[prim["indices"]]
    refs = data["accessors"] + data.get("images", [])
    view_map = {old:new for new,old in enumerate(sorted({ref["bufferView"] for ref in refs}))}
    data["bufferViews"] = [data["bufferViews"][old] for old in view_map]
    for ref in refs:
        ref["bufferView"] = view_map[ref["bufferView"]]
    source_views = []
    total = 0
    for view in data["bufferViews"]:
        n = view["byteLength"]
        source_views.append((view.get("byteOffset",0), n))
        view["byteOffset"] = total
        total += n + (-n % 4)
    data["buffers"][0]["byteLength"] = total
    if scene.get("CRS"):
        data["asset"].setdefault("extras", {}).update({
            "projected_crs": scene["CRS"], "axes": ["east", "up", "south"], "units": "m",
        })
    payload = json.dumps(data, ensure_ascii=False, separators=(",",":"), allow_nan=False).encode("utf-8")
    payload += b" " * (-len(payload) % 4)
    output = path.with_name("compact.glb")
    with path.open("rb") as source, output.open("wb") as dest:
        source.seek(12)
        begin = struct.unpack("<I", source.read(4))[0] + 28
        dest.write(struct.pack("<4sIII4s", b"glTF", 2, 28+len(payload)+total, len(payload), b"JSON"))
        dest.write(payload)
        dest.write(struct.pack("<I4s", total, b"BIN\0"))
        for offset, length in source_views:
            source.seek(begin+offset)
            chunk = source.read(length)
            if len(chunk) != length:
                raise ValueError("Incomplete binary data during UV compaction")
            dest.write(chunk)
            dest.write(b"\0" * (-length % 4))
    saved = path.stat().st_size - output.stat().st_size
    os.replace(output, path)
    return saved


def export(path, *, traffic=None):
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
        details=nullcontext()
        if scene.get("campus")=="yibin":
            import yibin_web
            details=yibin_web.details(scene)
        with details, _portable_bark():
            result = bpy.ops.export_scene.gltf(
                filepath=str(tmp), check_existing=False, export_format='GLB',
                use_active_scene=True, use_renderable=True,
                export_copyright=" ".join(filter(None, [
                    scene.get("attribution", "Map-derived geometry © OpenStreetMap contributors, ODbL 1.0"),
                    scene.get("dem", ""),scene.get("cover", ""),
                ])),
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
        if traffic:
            world = contents["scenes"][contents.get("scene", 0)]
            names = {node.get("name") for node in contents["nodes"]}
            for lane in traffic["lanes"]:
                for vehicle in lane["actors"]:
                    key = vehicle["name"]
                    if key not in names or key+"_body" not in names:
                        raise ValueError("Missing vehicle assembly " + key)
            world.setdefault("extras", {})["cdtuTraffic"] = traffic
        saved = _compact(tmp, contents, scene)
        if traffic and "cdtuTraffic" not in _read_manifest(tmp)["scenes"][0].get("extras", {}):
            raise ValueError("The GLB did not preserve the simulation clock")
        tmp.replace(dest)
    stats = {
        "bytes": dest.stat().st_size, "labels": labels, "uv_bytes_saved": saved,
        "mesh_nodes": sum("mesh" in n for n in contents["nodes"]),
        "meshes": len(contents["meshes"]), "images": len(contents.get("images", [])),
        "seconds": round(time.monotonic() - start, 2),
    }
    print("GLB", dest, json.dumps(stats), flush=True)
    return stats
