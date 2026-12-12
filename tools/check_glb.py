#!/usr/bin/env python3
"""Check the CDTU static, interop-first GLB profile using only Python stdlib.

Usage: python tools/check_glb.py path/to/campus.glb --expect-botany
Reads each accessor only once even for thousands of linked mesh nodes.
"""
from argparse import ArgumentParser
from array import array
from collections import Counter
from itertools import product
import json
from math import isclose, isfinite
from mmap import mmap, ACCESS_READ
from pathlib import Path
from struct import unpack_from, error as StructError
import sys
from zlib import crc32


def require(ok, why):
    if not ok:
        raise ValueError(why)


def item(items, i, label):
    require(type(i) is int and 0 <= i < len(items), f"Invalid {label} index {i}")
    return items[i]


def parse(data):
    magic, version, size, n, kind = unpack_from("<4sIII4s", data)
    require(magic == b"glTF" and version == 2 and size == len(data), "Bad GLB header or length")
    require(kind == b"JSON" and n % 4 == 0 and n+28 <= size, "Invalid JSON chunk")
    doc = json.loads(data[20:20+n].decode("utf-8"))
    require(doc["asset"]["version"] == "2.0", "Not glTF 2.0")
    length, kind = unpack_from("<I4s", data, n+20)
    require(kind == b"BIN\0" and length % 4 == 0 and n+28+length == size, "Bad BIN chunk")
    buffers = doc["buffers"]
    require(len(buffers) == 1 and "uri" not in buffers[0], "Expected one internal buffer")
    limit = buffers[0]["byteLength"]
    require(0 <= length-limit <= 3 and limit > 0, "Inconsistent binary buffer length")
    require(not doc.get("extensionsRequired"), "Decoder or extension required by this GLB")
    require(not doc.get("animations") and not doc.get("cameras")
            and "KHR_lights_punctual" not in doc.get("extensionsUsed", []),
            "Expected a static model without cameras or lights")
    views = []
    for i, view in enumerate(doc["bufferViews"]):
        start, size = view.get("byteOffset", 0), view["byteLength"]
        require(view["buffer"] == 0 and 0 <= start < start+size <= limit,
                f"Buffer view {i} outside BIN data")
        require(start % 4 == 0 and "byteStride" not in view,
                f"Expected tightly packed Blender buffer view {i}")
        views.append((n+28+start, size))
    return doc, views


def accessors(data, doc, views):
    """Validate tightly packed, dense accessors emitted by this exporter."""
    components = {5120:"b", 5121:"B", 5122:"h", 5123:"H", 5125:"I", 5126:"f"}
    widths = {"SCALAR":1, "VEC2":2, "VEC3":3, "VEC4":4}
    maxima = {}
    for i, a in enumerate(doc["accessors"]):
        require("sparse" not in a, f"Unexpected sparse accessor {i}")
        start, available = item(views, a["bufferView"], "bufferView")
        values = array(components[a["componentType"]])
        count, width = a["count"], widths[a["type"]]
        n, offset = count*width*values.itemsize, a.get("byteOffset", 0)
        require(count > 0 and 0 <= offset and offset+n <= available and offset % values.itemsize == 0,
                f"Accessor {i} exceeds view or is misaligned")
        values.frombytes(data[start+offset:start+offset+n])
        if sys.byteorder != "little":
            values.byteswap()
        if values.typecode == "f":
            require(all(map(isfinite, values)), f"Non-finite value in accessor {i}")
        if width == 1 and values.typecode in "BHI":
            maxima[i] = max(values)
            require(maxima[i] < (1 << (values.itemsize*8))-1, f"Reserved index in accessor {i}")
        for field, fn in (("min", min), ("max", max)):
            if field in a:
                require(len(a[field]) == width and all(
                    isclose(fn(values[j::width]), value, rel_tol=2e-6, abs_tol=1e-6)
                    for j, value in enumerate(a[field])), f"Accessor {i} has bad {field}")
    return maxima


def png_info(raw):
    require(raw.startswith(b"\x89PNG\r\n\x1a\n"), "Invalid PNG signature")
    pos, chunks, width, height, alpha = 8, [], 0, 0, False
    while pos+12 <= len(raw):
        length, tag = unpack_from(">I4s", raw, pos)
        end = pos+8+length
        require(end+4 <= len(raw) and crc32(raw[pos+4:end]) == unpack_from(">I", raw, end)[0],
                "Embedded PNG chunk damaged")
        chunks.append(tag)
        if tag == b"IHDR":
            width, height, _, mode = unpack_from(">IIBB", raw, pos+8)
            alpha = mode in (4, 6)
        pos = end+4
    require(width and height and pos == len(raw) and chunks[0] == b"IHDR"
            and chunks[-1] == b"IEND" and b"IDAT" in chunks, "Incomplete PNG")
    return {"pixels":[width,height], "alpha":alpha or b"tRNS" in chunks}


def image_info(data, doc, views, expect_botany):
    images = []
    for i, image in enumerate(doc.get("images", [])):
        require("uri" not in image, f"External image {i}")
        start, n = item(views, image["bufferView"], "image bufferView")
        raw = data[start:start+n]
        info = {"name":image.get("name", ""), "bytes":n}
        if image["mimeType"] == "image/png":
            info.update(png_info(raw))
        else:
            require(image["mimeType"] == "image/jpeg" and raw[:2] == b"\xff\xd8"
                    and raw[-2:] == b"\xff\xd9", f"Unexpected image format for {i}")
        images.append(info)
    textures = []
    for tex in doc.get("textures", []):
        textures.append(item(images, tex["source"], "texture source"))
        if "sampler" in tex:
            item(doc["samplers"], tex["sampler"], "sampler")
    required_uvs = []
    botany = set()
    for mat in doc.get("materials", []):
        name = mat.get("name", "")
        pbr = mat.get("pbrMetallicRoughness", {})
        required_uvs.append(set())
        for group in (mat, pbr):
            for k, v in group.items():
                if k.endswith("Texture"):
                    item(textures, v["index"], "texture")
                    required_uvs[-1].add("TEXCOORD_" + str(v.get("texCoord", 0)))
        if name in ("Botany.bark", "Botany.sprigs"):
            botany.add(name)
            atlas = item(textures, pbr["baseColorTexture"]["index"], "plant atlas")
            if name == "Botany.sprigs":
                require(atlas.get("alpha") and mat.get("alphaMode") == "MASK"
                        and 0 < mat.get("alphaCutoff", .5) < 1 and mat.get("doubleSided"),
                        "Leaf alpha mask or two-sided geometry missing")
            else:
                require("normalTexture" not in mat, "Bark RGB texture used as a normal map")
    if expect_botany:
        require(len(botany) == 2, "Both bark and sprigs textures expected")
    return images, required_uvs


def mesh_info(doc, maxima, required_uvs):
    access = doc["accessors"]
    meshes = []
    used_positions = set()
    for i, mesh in enumerate(doc["meshes"]):
        tris, low, high = 0, [float("inf")]*3, [float("-inf")]*3
        for p in mesh["primitives"]:
            require(p.get("mode", 4) == 4, f"Non-triangle primitive in mesh {i}")
            attrs = p["attributes"]
            pos = item(access, attrs["POSITION"], "position")
            used_positions.add(attrs["POSITION"])
            require(pos["componentType"] == 5126 and pos["type"] == "VEC3"
                    and "NORMAL" in attrs, f"Bad positions or missing normals in mesh {i}")
            for name, index in attrs.items():
                a = item(access, index, name)
                require(a["count"] == pos["count"], f"Wrong {name} count on mesh {i}")
                if name == "NORMAL":
                    require(a["type"] == "VEC3", f"Bad normals in mesh {i}")
                if name.startswith("TEXCOORD_"):
                    require(a["type"] == "VEC2", f"Bad texture coordinates in mesh {i}")
            if "material" in p:
                uvs = item(required_uvs, p["material"], "material")
                require(uvs.issubset(attrs), f"Missing UVs in mesh {i}")
            idx = p["indices"]
            count = item(access, idx, "indices")["count"]
            require(count % 3 == 0 and idx in maxima and maxima[idx] < pos["count"],
                    f"Bad triangle indices in mesh {i}")
            tris += count // 3
            low = list(map(min, low, pos["min"]))
            high = list(map(max, high, pos["max"]))
        require(tris, f"Empty mesh {i}")
        meshes.append((tris, low, high, len(mesh["primitives"])))
    require(meshes, "No meshes")
    return meshes, sum(access[i]["count"] for i in used_positions)


def transform(node):
    if "matrix" in node:
        require(not any(k in node for k in ("translation","rotation","scale")),
                "Transform uses both matrix and TRS")
        m = node["matrix"]
        require(len(m) == 16 and all(map(isfinite,m)), "Invalid node matrix")
        return [m[i::4] for i in range(4)]
    t, r, s = node.get("translation",[0]*3), node.get("rotation",[0,0,0,1]), node.get("scale",[1]*3)
    require(len(t) == 3 and len(s) == 3 and len(r) == 4 and all(map(isfinite,t+r+s))
            and abs(sum(x*x for x in r)-1)<.001, "Invalid TRS transform")
    x,y,z,w = r
    rot = [[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
           [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
           [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]
    return [[row[j]*s[j] for j in range(3)]+[offset] for row,offset in zip(rot,t)]+[[0,0,0,1]]


def scene_info(doc, meshes):
    nodes = doc["nodes"]
    roots = item(doc["scenes"],doc.get("scene",0),"scene")["nodes"]
    stack = [(i, transform({})) for i in roots]
    seen, uses = set(), Counter()
    low, high = [float("inf")]*3, [float("-inf")]*3
    while stack:
        i, parent = stack.pop()
        node = item(nodes, i, "node")
        require(i not in seen, f"Cycle or repeated node {i}")
        seen.add(i)
        cols = list(zip(*transform(node)))
        world = [[sum(a*b for a,b in zip(row,col)) for col in cols] for row in parent]
        stack.extend((child,world) for child in node.get("children", []))
        if "mesh" not in node:
            continue
        index = node["mesh"]
        _, minimum, maximum, _ = item(meshes,index,"mesh")
        uses[index] += 1
        for corner in product(*zip(minimum,maximum)):
            point = [sum(a*b for a,b in zip(row,corner))+row[3] for row in world[:3]]
            require(all(map(isfinite,point)), f"Bad bounds at node {i}")
            low = list(map(min, low, point))
            high = list(map(max, high, point))
    require(len(seen) == len(nodes) and len(uses) == len(meshes), "Unreachable mesh or node")
    return {
        "nodes":len(nodes), "mesh_nodes":sum(uses.values()), "meshes":len(meshes),
        "reused_meshes":sum(n>1 for n in uses.values()), "max_mesh_references":max(uses.values()),
        "unique_triangles":sum(m[0] for m in meshes),
        "scene_triangles":sum(meshes[i][0]*n for i,n in uses.items()),
        "scene_primitives":sum(meshes[i][3]*n for i,n in uses.items()),
        "world_aabb_y_up_m":[[round(x,3) for x in bounds] for bounds in (low,high)],
    }


def check(path, expect_botany=False):
    with Path(path).open("rb") as stream, mmap(stream.fileno(), 0, access=ACCESS_READ) as data:
        doc, views = parse(data)
        maxima = accessors(data, doc, views)
        images, uvs = image_info(data, doc, views, expect_botany)
        meshes, vertices = mesh_info(doc, maxima, uvs)
        return {"bytes":len(data), **scene_info(doc,meshes), "position_vertices":vertices,
                "materials":len(uvs), "images":images, "extensions_used":doc.get("extensionsUsed",[])}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--expect-botany", action="store_true", help="Require both plant atlases")
    parser.add_argument("--json", type=Path, help="Also write a UTF-8 JSON report")
    args = parser.parse_args()
    try:
        out = json.dumps(check(args.path,args.expect_botany),ensure_ascii=False,indent=2,allow_nan=False)
        if args.json:
            require(args.json.resolve() != args.path.resolve(), "Refusing to overwrite the input GLB")
            args.json.write_text(out+"\n",encoding="utf-8")
        print(out)
    except (OSError, StructError, KeyError, ValueError, IndexError, TypeError, OverflowError) as exc:
        parser.exit(1, f"GLB check failed: {exc}\n")
