"""Screen-space camera exposure for the Blender 5.2 Yibin movie compositor."""

from yibin_camera import END, STRIDE


_NAME = "YB · Vector shutter"


def install(scene, shutter=.32):
    """Insert vector blur after aerial perspective and before lens effects.

    Call after photography.optics. Only movie scenes have a moving exposure.
    The compositor keyframes travel with the blend, including single-frame
    renders and resumed animations. Cycles motion blur must stay disabled.
    """
    if scene.get("Yibin look profile") != "movie":
        return None
    if not 0 <= shutter <= 1:
        raise ValueError("Expected a shutter duration between 0 and 1 frame")

    tree = getattr(scene, 'compositing_node_group', None)
    if tree is None:
        return None
    nodes = tree.nodes
    layers = next(n for n in nodes if n.bl_idname == "CompositorNodeRLayers")
    layer = scene.view_layers.get(layers.layer) or scene.view_layers[0]
    scene.render.use_motion_blur = False
    scene.render.use_compositing = True
    layer.use_pass_z = True
    layer.use_pass_vector = True

    blur = nodes.get(_NAME)
    if blur is None:
        target = next((n for n in nodes if n.bl_idname == "CompositorNodeGlare"), None)
        if target is None:
            target = next(n for n in nodes if n.bl_idname == "NodeGroupOutput" and n.is_active_output)
        source = target.inputs["Image"].links[0].from_socket
        x, y = target.location
        for node in nodes:
            if node.location.x >= x:
                node.location.x += 230
        blur = nodes.new("CompositorNodeVecBlur")
        blur.name = _NAME
        blur.label = "镜头快门 · 切点保护"
        blur.location = (x, y)
        tree.links.new(source, blur.inputs["Image"])
        tree.links.new(layers.outputs["Vector"], blur.inputs["Speed"])
        tree.links.new(layers.outputs["Depth"], blur.inputs["Depth"])
        tree.links.new(blur.outputs["Image"], target.inputs["Image"])

    # The vector pass spans adjacent frames. On either side of a cut it
    # describes a camera jump, so exclude both endpoint frames from blur.
    exposure = blur.inputs["Shutter"]
    for start in range(1, END + 1, STRIDE):
        for offset, duration in ((0, 0.), (1, shutter), (STRIDE - 2, shutter), (STRIDE - 1, 0.)):
            exposure.default_value = duration
            exposure.keyframe_insert(data_path="default_value", frame=start + offset)
    scene.frame_set(scene.frame_current)
    return blur
