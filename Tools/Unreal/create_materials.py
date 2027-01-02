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
// The finish of the picture, in the real pixels of the screen: nothing is snapped to a grid. Lengths are in rows of a screen of 1080,
// so that an edge is as wide on every screen.
float2 Here = GetViewportUV(Parameters);
float2 Row = float2(View.ViewSizeAndInvSize.y * View.ViewSizeAndInvSize.z, 1.0) / 1080.0;

#define AT(Offset, Id) SceneTextureLookup(ViewportUVToSceneTextureUV(saturate(Here + (Offset) * Row), Id), Id, false)
float3 Color = AT(float2(0, 0), 14).rgb;

// What matters stands out. URPGFocus marks it in the custom stencil: 1 the player, 2 enemies, 3 loot, 4 whoever is struck right now.
// Marks are drawn at the inner size of the picture. Many samples around each pixel make smooth edges of them.
#define MARK(Offset) (AT(Offset, 13).r < AT(Offset, 1).r + 12.0 ? round(AT(Offset, 25).r) : 0.0)
static const float2 Around[8] = { float2(1, 0), float2(0.707, 0.707), float2(0, 1), float2(-0.707, 0.707), float2(-1, 0), float2(-0.707, -0.707), float2(0, -1), float2(0.707, -0.707) };

float Mark = MARK(float2(0, 0));

// Towards the rim of the screen the picture grows soft, and the eye stays in the middle. Who stands there stays clearer than the rest.
// Asked for by the user. Depth of field did this before for ten times the price.
float2 Out = (Here - 0.5) * float2(1.9, 2.0);
float Soft = smoothstep(0.58, 1.25, length(Out)) * (Mark > 0.5 ? 0.3 : 1.0) * Blur;
[branch] if (Soft > 0.02)
{
	float3 Sum = Color;
	[unroll] for (int R = 0; R < 12; ++R)
	{
		// A spiral fills the disc evenly
		float Turn = R * 2.39996;
		Sum += AT(float2(cos(Turn), sin(Turn)) * sqrt((R + 0.7) / 12.0) * 7.5 * Soft, 14).rgb;
	}
	Color = Sum / 13.0;
}
float Kind = Mark;
// Shares of marked samples close by, a little further, and in the reach of the halo
float Close = Mark > 0.5 ? 2.0 : 0.0;
float Rim = 0.0;
float Wide = 0.0;
float2 Inward = 0.0;
[unroll] for (int I = 0; I < 8; ++I)
{
	float Far = MARK(Around[I] * 7.0);
	Wide += Far > 0.5 && (Far < 2.5 || Far > 3.5) ? 1.0 : 0.0;
	Kind = max(Kind, Far);
}
[branch] if (Kind > 0.5)
{
	float Seen = Mark;
	[unroll] for (int J = 0; J < 8; ++J)
	{
		float Near = MARK(Around[J] * 0.8);
		float Next = MARK(Around[J] * 2.1);
		Close += Near > 0.5 ? 1.0 : 0.0;
		Rim += Next > 0.5 ? 1.0 : 0.0;
		Inward += Next > 0.5 ? Around[J] : 0.0;
		Seen = max(Seen, max(Near, Next));
	}
	Kind = Seen > 0.5 ? Seen : Kind;
}
// 0 outside, 1 inside, and smooth in between
float Body = smoothstep(0.15, 0.85, Close / 10.0);
float Light = max(Color.r, max(Color.g, Color.b));

// Everything else steps back: a little less colour and light, apart from fire. Around whoever fights lies a soft dark halo.
float3 Behind = Color;
float Back = Focus * (1.0 - smoothstep(0.5, 0.85, Light));
Behind = lerp(Behind, lerp(dot(Behind, float3(0.3, 0.55, 0.15)).xxx, Behind, 0.82) * 0.9, Back);
float Halo = saturate(0.34 * Wide / 8.0 + 0.42 * Rim / 8.0);
Behind *= 1.0 - Halo * 1.25 * Focus * (1.0 - 0.6 * smoothstep(0.75, 1.0, Light));

// Figures: what is dark is lifted, and light falls on their upper edge in the colour of their kind.
float3 Figure = Color * (1.0 + (Kind < 1.5 ? 0.34 : 0.5) * Focus * saturate(1.25 - 1.5 * Light));
Figure = max(0.0, lerp(dot(Figure, float3(0.3, 0.55, 0.15)).xxx, Figure, 1.0 + 0.34 * Focus));
bool Struck = Kind > 3.5;
float3 Tone = Struck ? float3(1.0, 0.94, 0.82) : Kind < 1.5 ? float3(0.80, 0.86, 1.0) : Kind < 2.5 ? float3(1.0, 0.45, 0.28) : float3(1.0, 0.80, 0.34);
float Edge = saturate((1.0 - Rim / 8.0) * 2.2);
float Above = length(Inward) > 0.01 ? saturate(0.35 + 0.75 * normalize(Inward).y) : 0.0;
Figure = lerp(Figure, max(Figure, Tone * (Struck ? 1.0 : 0.8)), Focus * Edge * (Struck ? 1.0 : Above * (Kind < 1.5 ? 0.55 : 0.75)));
Color = lerp(Behind, Figure, Body);

// Who stands behind a tree or a wall shows through it as a faint shape. Grass in front of the feet does not count, and nothing does in
// the close view of the bag and the forge.
#define BEHIND(Offset) (AT(Offset, 13).r > AT(Offset, 1).r + 45.0 && AT(Offset, 13).r < AT(Offset, 1).r + 1100.0 && AT(Offset, 1).r > 700.0 ? round(AT(Offset, 25).r) : 0.0)
float Ghost = BEHIND(float2(0, 0));
[branch] if (Ghost > 0.5 && Ghost < 2.5)
{
	float Open = 0.0;
	[unroll] for (int K = 0; K < 8; ++K)
	{
		Open += BEHIND(Around[K] * 1.6) < 0.5 ? 0.125 : 0.0;
	}
	bool Own = Ghost < 1.5;
	float3 Shape = Own ? float3(0.42, 0.52, 0.86) : float3(0.72, 0.16, 0.12);
	Color = lerp(Color, Shape, Focus * lerp(Own ? 0.36 : 0.17, Own ? 0.8 : 0.55, saturate(Open * 2.5)));
}
return Color;
"""


def pixelate():
    """The finish of the picture: figures and loot stand out from the scenery. The name is from the time when it also drew pixels."""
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
        "Blur": g.scalar("Blur", 1.0),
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


def touch():
    """Lies over the material of a prop that burns or is frozen. Cover says how much of it is hidden, and creeps up from Ground to Height.
    Color is soot or ice, Ember lights up the cracks in it."""
    g = Graph("M_RPG_Touch")
    g.material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    g.material.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    height = g.node("ComponentMask", {"": g.node("WorldPosition")}, r=False, g=False, b=True, a=False)
    climbed = g.node("Divide", {"A": g.node("Subtract", {"A": height, "B": g.scalar("Ground", 0.0)}), "B": g.scalar("Height", 300.0)})
    # 1 below the edge that creeps up, 0 above it, and ragged in between
    line = g.plus(g.times(g.scalar("Climb", 1.0), 1.5), g.times(g.noise(0.018, 3), 0.22))
    reached = g.node("Saturate", {"": g.times(g.node("Subtract", {"A": line, "B": climbed}), 3.5)})
    grain = g.node("Saturate", {"": g.plus(g.times(g.noise(0.03, 3), 0.9), 0.85)})
    cover = g.times(g.times(reached, grain), g.scalar("Cover", 0.9))
    # Thin veins where the noise passes zero, brighter in some places than in others, and a seam of fire along the edge that creeps
    veins = g.node("Saturate", {"": g.plus(g.times(g.node("Abs", {"": g.noise(0.045, 2)}), -9.0), 1.0)})
    patches = g.node("Saturate", {"": g.plus(g.times(g.noise(0.012, 2), 1.6), 0.35)})
    seam = g.times(g.node("Multiply", {"A": reached, "B": g.node("OneMinus", {"": reached})}), 1.6)
    cracks = g.plus(g.times(veins, patches), g.times(seam, grain))
    hot = g.node("VectorParameter", parameter_name="Hot", default_value=unreal.LinearColor(1.0, 0.17, 0.02, 1.0))
    g.finish({
        Output.MP_BASE_COLOR: g.color((0.02, 0.018, 0.02)),
        Output.MP_ROUGHNESS: g.scalar("Roughness", 0.9),
        Output.MP_EMISSIVE_COLOR: g.times(g.times(hot, cracks), g.times(reached, g.scalar("Ember", 0.0))),
        Output.MP_OPACITY: cover,
    })


CANOPY = """
// The ground is seen along the light: what stands higher gets the same patch as the ground that its shadow falls on.
float2 At = Place.xy - Along.xy / min(Along.z, -0.05) * Place.z;
float Glade = 0.0;
float4 Glades[3] = { Glade0, Glade1, Glade2 };
[unroll] for (int G = 0; G < 3; ++G)
{
    Glade = max(Glade, Glades[G].w * (1.0 - smoothstep(0.35, 1.25, length(At - Glades[G].xy) / max(Glades[G].z, 1.0))));
}
At += float2(View.GameTime * 14.0, View.GameTime * 9.0);
struct FCells
{
    float Hash(float2 P) { float3 Q = frac(P.xyx * float3(0.1031, 0.1030, 0.0973)); Q += dot(Q, Q.yzx + 33.33); return frac((Q.x + Q.y) * Q.z); }
    float Soft(float2 P)
    {
        float2 I = floor(P), F = frac(P);
        F = F * F * F * (F * (F * 6.0 - 15.0) + 10.0);
        return lerp(lerp(Hash(I), Hash(I + float2(1, 0)), F.x), lerp(Hash(I + float2(0, 1)), Hash(I + float2(1, 1)), F.x), F.y);
    }
} Cells;
// Openings in the crowns: long along the light, so that they lead somewhere. Their edges are made of leaves.
float2 Way = normalize(Along.xy + 0.0001);
float2 P = float2(dot(At, Way) * 0.55, dot(At, float2(-Way.y, Way.x))) / Size;
float Large = 0.62 * Cells.Soft(P) + 0.38 * Cells.Soft(P * 2.3 + 17.0);
float Leaves = 0.6 * Cells.Soft(P * 11.0 + 5.0) + 0.4 * Cells.Soft(P * 23.0 + 9.0);
float Edge = 0.66 - 0.42 * Open - 0.34 * Glade;
float Lit = smoothstep(Edge - 0.04, Edge + 0.06, Large + (Leaves - 0.5) * 0.34);
// Small flecks of light that find a way through in the shade close to an opening
float Fleck = smoothstep(0.66, 0.78, Cells.Soft(P * 15.0 + 31.0)) * smoothstep(Edge - 0.22, Edge - 0.05, Large) * 0.55;
Lit = max(Lit, Fleck);
return lerp(1.0, Lit, Strength);
"""


def canopy():
    """Lets the great light of the land fall in patches, as through leaves. RPGZoneGenerator puts it on the sun and turns Along with it."""
    g = Graph("M_RPG_Canopy")
    g.material.set_editor_property("material_domain", unreal.MaterialDomain.MD_LIGHT_FUNCTION)
    code = g.node("Custom", code=CANOPY, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT1, description="Canopy")
    inputs = {
        "Place": g.node("WorldPosition"),
        "Along": g.node("VectorParameter", parameter_name="Along", default_value=unreal.LinearColor(0.5, 0.5, -0.7, 0.0)),
        **{f"Glade{i}": (g.node("VectorParameter", parameter_name=f"Glade{i}", default_value=unreal.LinearColor(0.0, 0.0, 1.0, 0.0)), "RGBA") for i in range(3)},
        "Size": g.scalar("Size", 1500.0), "Open": g.scalar("Open", 0.4), "Strength": g.scalar("Strength", 1.0),
    }
    pins = []
    for name in inputs:
        pin = unreal.CustomInput()
        pin.set_editor_property("input_name", name)
        pins.append(pin)
    code.set_editor_property("inputs", pins)
    for name, source in inputs.items():
        source, output = source if isinstance(source, tuple) else (source, "")
        if not editing.connect_material_expressions(source, output, code, name):
            raise RuntimeError(f"No pin {name} on the canopy code")
    g.finish({Output.MP_EMISSIVE_COLOR: code}, meshes=False)


MAKERS = {"surface": lambda: surface("M_RPG_Surface", ragged=False), "touch": touch, "patch": lambda: surface("M_RPG_SurfacePatch", ragged=True),
          "blood": blood, "stain": stain, "pixelate": pixelate, "canopy": canopy}
only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else list(MAKERS)
for name in only:
    MAKERS[name]()
