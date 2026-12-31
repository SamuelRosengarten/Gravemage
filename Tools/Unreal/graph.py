"""Builds materials node by node. Shared by the scripts in this folder."""

import unreal

FOLDER = "/Game/Materials"

assets = unreal.EditorAssetLibrary
editing = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
Output = unreal.MaterialProperty


class Graph:
    """One material being rebuilt from nothing."""

    def __init__(self, name, folder=FOLDER):
        self.path = f"{folder}/{name}"
        if assets.does_asset_exist(self.path):
            self.material = assets.load_asset(self.path)
            editing.delete_all_material_expressions(self.material)
        else:
            self.material = tools.create_asset(name, folder, unreal.Material, unreal.MaterialFactoryNew())
        self.count = 0

    def node(self, kind, inputs=None, **properties):
        """An input is a node, or a node and the name of one of its outputs."""
        self.count += 1
        item = editing.create_material_expression(self.material, getattr(unreal, "MaterialExpression" + kind), -200 * self.count, 0)
        for name, value in properties.items():
            item.set_editor_property(name, value)
        for pin, source in (inputs or {}).items():
            source, output = source if isinstance(source, tuple) else (source, "")
            if not editing.connect_material_expressions(source, output, item, pin):
                raise RuntimeError(f"{self.path}: no pin '{pin}' on {kind}")
        return item

    def noise(self, scale, levels=2):
        """World-space noise from -1 to 1."""
        return self.node("Noise", scale=scale, levels=levels, output_min=-1.0, output_max=1.0)

    def times(self, a, b):
        return self.node("Multiply", {"A": a, "B": b}) if not isinstance(b, float) else self.node("Multiply", {"A": a}, const_b=b)

    def plus(self, a, b):
        return self.node("Add", {"A": a, "B": b}) if not isinstance(b, float) else self.node("Add", {"A": a}, const_b=b)

    def scalar(self, name, value):
        return self.node("ScalarParameter", parameter_name=name, default_value=value)

    def color(self, value):
        return self.node("VectorParameter", parameter_name="Color", default_value=unreal.LinearColor(*value, 1.0))

    def bumps(self, scales, strength):
        """A normal tilted by two noises. Only for materials with world-space noise and flat faces."""
        slopes = [self.times(self.noise(scale), strength) for scale in scales]
        flat = self.node("AppendVector", {"A": slopes[0], "B": slopes[1]})
        up = self.node("Constant", r=1.0)
        return self.node("Normalize", {"VectorInput": self.node("AppendVector", {"A": flat, "B": up})})

    def finish(self, outputs, meshes=True):
        for output, source in outputs.items():
            source, pin = source if isinstance(source, tuple) else (source, "")
            if not editing.connect_material_property(source, pin, output):
                raise RuntimeError(f"{self.path}: cannot connect {output}")
        for usage in (unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, unreal.MaterialUsage.MATUSAGE_STATIC_MESH) if meshes else ():
            editing.set_base_material_usage(self.material, usage, True)
        errors = editing.recompile_material(self.material)
        if errors:
            raise RuntimeError(f"{self.path} does not compile: {errors}")
        assets.save_loaded_asset(self.material, False)
        unreal.log(f"Created {self.path}")
