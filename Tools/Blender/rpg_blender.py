"""Everything that touches bpy: turns Models into Blender objects and exports them for Unreal. Blender 4.x and 5.x."""

import math

import bpy
from mathutils import Euler, Matrix, Vector

import animations


def reset_scene():
    """Empty scene in centimetres, so that no object or root bone needs a scale of 100."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 0.01
    scene.render.fps = animations.FPS
    if not hasattr(bpy.types, "EXPORT_SCENE_OT_fbx"):
        import addon_utils
        addon_utils.enable("io_scene_fbx")


def _material(name, glow):
    """Principled material reading the face colours. In Unreal the slot name selects the material instance."""
    material = bpy.data.materials.get(name)
    if material:
        return material
    material = bpy.data.materials.new(name)
    # The outline shell is wound inside out and only works when back faces are hidden.
    material.use_backface_culling = name == "Outline"
    if not material.node_tree:
        material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)
    if shader is None:
        shader = nodes.new("ShaderNodeBsdfPrincipled")
        output = next((n for n in nodes if n.type == "OUTPUT_MATERIAL"), None) or nodes.new("ShaderNodeOutputMaterial")
        links.new(shader.outputs[0], output.inputs["Surface"])
    colors = nodes.new("ShaderNodeVertexColor")
    colors.layer_name = "Color"
    links.new(colors.outputs["Color"], shader.inputs["Base Color"])
    shader.inputs["Roughness"].default_value = 0.4 if glow else 0.8
    if glow:
        links.new(colors.outputs["Color"], shader.inputs["Emission Color"])
        shader.inputs["Emission Strength"].default_value = 4.0
    return material


def make_mesh(model, name):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(model.verts, [], model.faces)
    if len(mesh.polygons) != len(model.faces):
        raise RuntimeError(f"{name}: Blender kept {len(mesh.polygons)} of {len(model.faces)} faces")

    first_outline = len(model.faces) if model.outline_start is None else model.outline_start
    has_glow, has_base = any(model.glow), not all(model.glow)
    slots = ([_material("Base", False)] if has_base else []) + ([_material("Glow", True)] if has_glow else [])
    for material in slots:
        mesh.materials.append(material)
    glow_slot = len(slots) - 1
    if first_outline < len(model.faces):
        mesh.materials.append(_material("Outline", False))

    mesh.color_attributes.new(name="Color", type="BYTE_COLOR", domain="CORNER")
    mesh.uv_layers.new(name="UVMap")
    # Adding a layer can move the others in memory, so both are looked up afterwards.
    colors, uvs = mesh.color_attributes["Color"], mesh.uv_layers["UVMap"]
    for polygon in mesh.polygons:
        index = polygon.index
        polygon.use_smooth = model.smooth[index]
        polygon.material_index = len(slots) if index >= first_outline else glow_slot if model.glow[index] else 0
        # Figures have a colour per corner, everything else one per face.
        shades = model.corners[index] if getattr(model, "corners", None) else [model.face_color(index)] * polygon.loop_total
        # Box mapping, one tile per metre. Only used for the tangents of the surface detail.
        normal = polygon.normal
        axis = max(range(3), key=lambda k: abs(normal[k]))
        u, v = ((1, 2), (0, 2), (0, 1))[axis]
        for loop, shade in zip(polygon.loop_indices, shades):
            point = mesh.vertices[mesh.loops[loop].vertex_index].co
            colors.data[loop].color = (*shade, 1.0)
            uvs.data[loop].uv = (point[u] / 100.0, point[v] / 100.0)
    mesh.color_attributes.active_color = colors
    if mesh.validate(clean_customdata=False):
        print(f"WARNING {name}: Blender repaired invalid geometry")
    mesh.update()

    item = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(item)
    return item


def make_colliders(model, name):
    """Boxes named UCX_<mesh>_NN, which Unreal imports as simple collision."""
    faces = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    items = []
    for index, (at, size) in enumerate(model.colliders):
        verts = [(at[0] + x * size[0] / 2, at[1] + y * size[1] / 2, at[2] + z * size[2] / 2) for z in (-1, 1) for y in (-1, 1) for x in (-1, 1)]
        mesh = bpy.data.meshes.new(f"UCX_{name}_{index:02d}")
        mesh.from_pydata(verts, [], faces)
        mesh.update()
        item = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.collection.objects.link(item)
        items.append(item)
    return items


def make_armature(model):
    # Unreal drops an armature object with exactly this name instead of adding it as an extra root bone.
    data = bpy.data.armatures.new("Armature")
    item = bpy.data.objects.new("Armature", data)
    bpy.context.collection.objects.link(item)
    bpy.context.view_layer.objects.active = item
    bpy.ops.object.mode_set(mode="EDIT")
    try:
        length = max(4.0, model.bounds()[1][2] * 0.12)
        for name, head, parent in model.bones:
            bone = data.edit_bones.new(name)
            bone.head = head
            bone.tail = (head[0], head[1], head[2] + length)
            bone.roll = 0.0
            if parent:
                bone.parent = data.edit_bones[parent]
                bone.use_connect = False
    finally:
        bpy.ops.object.mode_set(mode="OBJECT")
    for bone in item.pose.bones:
        bone.rotation_mode = "QUATERNION"
    return item


def bind(item, armature, model):
    """Every vertex follows one bone, or a few with a share each. Cannot fail the way automatic weights can."""
    members = {}
    for index, weight in enumerate(model.weights):
        for bone, share in ((weight, 1.0),) if isinstance(weight, str) else weight:
            members.setdefault(bone, {}).setdefault(round(share, 3), []).append(index)
    # Every bone gets a group, so that the exporter keeps all of them in the skin.
    for bone, _, _ in model.bones:
        group = item.vertex_groups.new(name=bone)
        for share, indices in members.get(bone, {}).items():
            group.add(indices, share, "REPLACE")
    item.parent = armature
    item.modifiers.new("Armature", "ARMATURE").object = armature


def key_action(armature, model, rig, action):
    """Keys every frame of one action and makes it the only one that plays."""
    frames, _ = animations.actions(rig)[action]
    height = model.bounds()[1][2]
    armature.animation_data_clear()
    for old in list(bpy.data.actions):
        bpy.data.actions.remove(old)
    data = armature.animation_data_create()
    data.action = bpy.data.actions.new(f"A_{model.name}_{action}")

    rest = {bone.name: bone.bone.matrix_local.to_3x3() for bone in armature.pose.bones}
    for frame in range(frames + 1):
        pose = animations.sample(model, rig, action, frame / frames)
        for bone in armature.pose.bones:
            rotation, offset, scale = pose.get(bone.name, (animations.NO_ROTATION, animations.NO_OFFSET, animations.NO_SCALE))
            # Poses use the model axes, Blender wants the axes of the bone.
            to_bone = rest[bone.name].inverted()
            turn = Euler([math.radians(a) for a in rotation], "XYZ").to_matrix()
            stretch = to_bone @ Matrix.Diagonal(Vector(scale)) @ rest[bone.name]
            bone.rotation_quaternion = (to_bone @ turn @ rest[bone.name]).to_quaternion()
            bone.location = to_bone @ (Vector(offset) * height)
            bone.scale = (stretch[0][0], stretch[1][1], stretch[2][2])
            for path in ("location", "rotation_quaternion", "scale"):
                bone.keyframe_insert(path, frame=frame)
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 0, frames
    scene.frame_set(0)


def rest_pose(armature):
    armature.animation_data_clear()
    for bone in armature.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()


def export(path, items, animated=False, triangles=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for item in items:
        item.select_set(True)
    bpy.context.view_layer.objects.active = items[0]
    result = bpy.ops.export_scene.fbx(
        filepath=str(path),
        check_existing=False,
        use_selection=True,
        object_types={"ARMATURE", "MESH"},
        global_scale=1.0,
        apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_NONE",
        # The defaults arrive in Unreal with +X still forward and Z up.
        axis_forward="-Z",
        axis_up="Y",
        use_space_transform=True,
        bake_space_transform=False,
        use_mesh_modifiers=False,
        use_triangles=triangles,
        mesh_smooth_type="FACE",
        colors_type="SRGB",
        use_tspace=False,
        add_leaf_bones=False,
        primary_bone_axis="Y",
        secondary_bone_axis="X",
        armature_nodetype="NULL",
        bake_anim=animated,
        bake_anim_use_all_bones=True,
        bake_anim_use_nla_strips=False,
        bake_anim_use_all_actions=False,
        bake_anim_force_startend_keying=True,
        bake_anim_step=1.0,
        bake_anim_simplify_factor=0.0,
        path_mode="AUTO",
        embed_textures=False,
    )
    if result != {"FINISHED"} or not path.is_file():
        raise RuntimeError(f"FBX export failed: {path}")
