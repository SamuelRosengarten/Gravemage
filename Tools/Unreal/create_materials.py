"""Creates the procedural surface and blood materials. No textures. Safe to run again.

    UnrealEditor-Cmd.exe <full path>/RPG.uproject -run=pythonscript -AllowCommandletRendering -script="<full path>/Tools/Unreal/create_materials.py"
"""

import sys

import unreal

sys.path.insert(0, unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Unreal")
sys.dont_write_bytecode = True

from graph import Graph, Output, editing


def edge_distance(g):
    """0 in the middle of a disc of radius 50, 1 at its rim, whatever the instance's scale."""
    local = g.node("LocalPosition", local_origin=unreal.LocalPositionOrigin.INSTANCE)
    flat = g.node("ComponentMask", {"": local}, r=True, g=True, b=False, a=False)
    return g.times(g.node("Length", {"": flat}), 0.02)


def surface(name, ragged):
    """Ground and stand-in props: broad patches of light and dark plus fine grain. Same parameters as BasicShapeMaterial.

    The ragged version is for flat discs, such as paths, and hides that they are round.
    """
    g = Graph(name)
    patches = g.times(g.noise(0.0035, 3), g.scalar("PatchStrength", 0.22))
    grain = g.times(g.noise(0.09), g.scalar("GrainStrength", 0.1))
    shade = g.plus(g.plus(patches, grain), 1.0)
    roughness = g.node("Saturate", {"": g.plus(g.scalar("Roughness", 0.85), g.times(g.noise(0.05), 0.08))})
    outputs = {
        Output.MP_BASE_COLOR: g.times(g.color((0.5, 0.5, 0.5)), shade),
        Output.MP_ROUGHNESS: roughness,
        Output.MP_NORMAL: g.bumps((0.041, 0.057), g.scalar("NormalStrength", 0.18)),
    }
    if ragged:
        g.material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
        wobble = g.plus(g.times(g.noise(0.011, 3), 0.13), g.times(g.noise(0.07), 0.06))
        inside = g.node("Subtract", {"A": g.plus(wobble, 0.86), "B": edge_distance(g)})
        # Fine noise breaks the rim into tufts and pebbles instead of a line.
        outputs[Output.MP_OPACITY_MASK] = g.plus(g.plus(g.times(inside, 4.0), g.times(g.noise(0.21), 0.3)), 0.3333)
    g.finish(outputs)


def blood():
    """Droplets and flesh: wet and glossy."""
    g = Graph("M_RPG_Blood")
    shade = g.plus(g.times(g.noise(0.12), 0.35), 0.9)
    g.finish({
        Output.MP_BASE_COLOR: g.times(g.color((0.25, 0.0, 0.0)), shade),
        Output.MP_ROUGHNESS: g.scalar("Roughness", 0.14),
        Output.MP_SPECULAR: g.scalar("Specular", 0.6),
    })


def stain():
    """Splatter on the ground. Cuts a ragged outline out of a round disc of radius 50 and pools darker in the middle."""
    g = Graph("M_RPG_BloodStain")
    g.material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    distance = edge_distance(g)
    ragged = g.plus(g.times(g.noise(0.075, 3), 0.42), g.times(g.noise(0.31), 0.14))
    depth = g.node("Subtract", {"A": g.plus(ragged, 0.78), "B": distance})
    pooled = g.node("Saturate", {"": g.times(depth, 2.2)})
    dark = g.node("LinearInterpolate", {"Alpha": pooled}, const_a=1.25, const_b=0.5)
    g.finish({
        Output.MP_BASE_COLOR: g.times(g.color((0.16, 0.0, 0.0)), dark),
        Output.MP_ROUGHNESS: g.node("LinearInterpolate", {"Alpha": pooled}, const_a=0.6, const_b=0.24),
        Output.MP_SPECULAR: g.scalar("Specular", 0.35),
        Output.MP_NORMAL: g.bumps((0.03, 0.041), g.scalar("NormalStrength", 0.05)),
        Output.MP_OPACITY_MASK: g.plus(depth, 0.3333),
    })


PIXELATE = """
// Rows is the vertical resolution of the pixel grid. Works after upscaling, so it does not depend on the render resolution.
float2 View01 = GetViewportUV(Parameters);
float Aspect = View.ViewSizeAndInvSize.x * View.ViewSizeAndInvSize.w;
float2 Grid = float2(round(Rows * Aspect), Rows);
float2 Cell = floor(View01 * Grid);
float2 Step = 1.0 / Grid;
float2 Center = (Cell + 0.5) * Step;

#define AT(Offset, Id) SceneTextureLookup(ViewportUVToSceneTextureUV(saturate(Center + (Offset) * Step), Id), Id, false)
float3 Color = 0;
Color += AT(float2(-0.25, -0.25), 14).rgb;
Color += AT(float2( 0.25, -0.25), 14).rgb;
Color += AT(float2(-0.25,  0.25), 14).rgb;
Color += AT(float2( 0.25,  0.25), 14).rgb;
Color *= 0.25;

// Outline: this cell is nearer than what a flat surface through its neighbours would be.
float Here = AT(float2(0, 0), 1).r;
float Across = AT(float2(-1, 0), 1).r + AT(float2(1, 0), 1).r - 2.0 * Here;
float Along = AT(float2(0, -1), 1).r + AT(float2(0, 1), 1).r - 2.0 * Here;
float Edge = saturate((max(Across, Along) - EdgeDepth) / EdgeDepth);
Color *= lerp(1.0, float3(0.16, 0.12, 0.2), Edge * Outline);

// What matters stands out. URPGFocus marks it in the custom stencil: 1 the player, 2 enemies, 3 loot. Everything else steps back: less
// colour and a little darker, apart from light and fire, which are bright enough to keep theirs.
#define MARK(Offset) (AT(Offset, 13).r < AT(Offset, 1).r + 12.0 ? round(AT(Offset, 25).r) : 0.0)
float Mark = MARK(float2(0, 0));
float Up = MARK(float2(0, -1)), Down = MARK(float2(0, 1)), Left = MARK(float2(-1, 0)), Right = MARK(float2(1, 0));
float Light = max(Color.r, max(Color.g, Color.b));
if (Mark < 0.5)
{
	float Back = Focus * (1.0 - smoothstep(0.5, 0.85, Light));
	float Gray = dot(Color, float3(0.3, 0.55, 0.15));
	Color = lerp(Color, lerp(Gray.xxx, Color, 0.74) * 0.95, Back);
	// A dark line around the whole figure, whatever is behind it
	float Beside = max(max(Up, Down), max(Left, Right));
	Color *= lerp(1.0, 0.18, Focus * step(0.5, Beside));
}
else
{
	Color *= 1.0 + (Mark < 1.5 ? 0.14 : 0.3) * Focus;
	float3 Rim = Mark < 1.5 ? float3(0.80, 0.86, 1.0) : Mark < 2.5 ? float3(1.0, 0.26, 0.16) : float3(1.0, 0.80, 0.34);
	// Lit from above: the upper edge most, the sides less, the feet not at all
	float Edged = max(step(Up, 0.5), 0.6 * max(step(Left, 0.5), step(Right, 0.5)));
	Color = lerp(Color, max(Color, Rim * 0.85), Focus * Edged * (Mark < 1.5 ? 0.75 : 0.9));
}

// Ordered dither between a limited number of brightness steps, keeping the hue.
static const float Bayer[16] = { 0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5 };
uint2 P = uint2(Cell) & 3;
float Threshold = (Bayer[P.y * 4 + P.x] + 0.5) / 16.0 - 0.5;
float Peak = max(max(Color.r, Color.g), max(Color.b, 0.001));
float Stepped = max(floor(Peak * Levels + 0.5 + Threshold * Dither), 0.35) / Levels;
return Color * (Stepped / Peak);
"""


def pixelate():
    """Post process that turns the frame into 16-bit style pixel art: grid, outlines and dithered shading."""
    g = Graph("M_RPG_Pixelate")
    g.material.set_editor_property("material_domain", unreal.MaterialDomain.MD_POST_PROCESS)
    g.material.set_editor_property("blendable_location", unreal.BlendableLocation.BL_SCENE_COLOR_AFTER_TONEMAPPING)
    code = g.node("Custom", code=PIXELATE, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3, description="Pixelate")
    # Scene is not read by name. Connecting it tells the compiler which scene textures the code uses.
    inputs = {
        "Scene": g.node("SceneTexture", scene_texture_id=unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0),
        "Depth": g.node("SceneTexture", scene_texture_id=unreal.SceneTextureId.PPI_SCENE_DEPTH),
        "Marked": g.node("SceneTexture", scene_texture_id=unreal.SceneTextureId.PPI_CUSTOM_DEPTH),
        "Marks": g.node("SceneTexture", scene_texture_id=unreal.SceneTextureId.PPI_CUSTOM_STENCIL),
        "Focus": g.scalar("Focus", 1.0),
        "Rows": g.scalar("Rows", 1080.0),
        "Levels": g.scalar("Levels", 30.0),
        "Dither": g.scalar("Dither", 0.45),
        "Outline": g.scalar("Outline", 0.7),
        "EdgeDepth": g.scalar("EdgeDepth", 26.0),
    }
    pins = []
    for name in inputs:
        pin = unreal.CustomInput()
        pin.set_editor_property("input_name", name)
        pins.append(pin)
    code.set_editor_property("inputs", pins)
    for name, source in inputs.items():
        if not editing.connect_material_expressions(source, "", code, name):
            raise RuntimeError(f"No pin {name} on the pixelate code")
    g.finish({Output.MP_EMISSIVE_COLOR: code}, meshes=False)


surface("M_RPG_Surface", ragged=False)
surface("M_RPG_SurfacePatch", ragged=True)
blood()
stain()
pixelate()
