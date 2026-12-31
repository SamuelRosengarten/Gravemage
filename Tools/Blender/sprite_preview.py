"""Shows characters the way the game does, in plain Python: no Blender, no Unreal, a few seconds on one core.

    python Tools/Blender/sprite_preview.py --only CursedKnight,Mage --out Saved/Preview/knights.png
    python Tools/Blender/sprite_preview.py --only CursedKnight --poses Idle:0,Attack:0.48,Attack:0.6 --yaws 215 --zoom 6
    python Tools/Blender/sprite_preview.py --only CursedKnight --film Walk --out Saved/Preview/walk.gif

Same camera, pixel grid, outline and dither as M_RPG_Pixelate. The light is a guess at the courtyard at night: a cool moon,
a magenta brazier on the right and little else. Needs numpy and Pillow, which Blender does not use here.
"""

import argparse
import math
import sys
from pathlib import Path

# --code shows the figures of another copy of these scripts, such as an earlier commit.
CODE = Path(sys.argv[sys.argv.index("--code") + 1]).resolve() if "--code" in sys.argv else Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
sys.dont_write_bytecode = True

import numpy as np
from PIL import Image, ImageDraw

import animations
import characters

PITCH = 42.0
# Width of one cell of the pixel grid in cm: 960 cells across a view of 35 degrees from 30 metres.
CELL = 2 * 3000 * math.tan(math.radians(17.5)) / 960
FLOOR = (0.040, 0.044, 0.085)
# A piece of floor cut from a screenshot, one pixel per cell of the grid. Better than the drawn one, if there is any.
FLOOR_PICTURE = None
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])


def turn(yaw):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def camera():
    """Rows: right, up and towards the viewer. Models are right-handed, so +Y is on the left of someone who looks along +X."""
    c, s = math.cos(math.radians(PITCH)), math.sin(math.radians(PITCH))
    return np.array([[0, -1, 0], [s, 0, c], [-c, 0, s]])


def posed(model, rig, action, t):
    """Vertices after skinning."""
    points = np.array(model.verts)
    if action == "Rest":
        return points
    height = model.bounds()[1][2]
    pose = animations.sample(model, rig, action, t)
    rest = {name: np.array(head) for name, head, _ in model.bones}
    world = {}
    for name, head, parent in model.bones:
        rotation, offset, scale = pose.get(name, (animations.NO_ROTATION, animations.NO_OFFSET, animations.NO_SCALE))
        local = np.array([animations.rotate(axis, rotation) for axis in np.eye(3)]).T @ np.diag(scale)
        at = rest[name] + np.array(offset) * height
        if parent:
            matrix, origin = world[parent]
            world[name] = (matrix @ local, matrix @ (at - rest[parent]) + origin)
        else:
            world[name] = (local, at)
    result = np.zeros_like(points)
    groups = {}
    for index, weight in enumerate(model.weights):
        for bone, share in ((weight, 1.0),) if isinstance(weight, str) else weight:
            groups.setdefault(bone, ([], []))
            groups[bone][0].append(index)
            groups[bone][1].append(share)
    for bone, (indices, shares) in groups.items():
        matrix, origin = world[bone]
        result[indices] += ((points[indices] - rest[bone]) @ matrix.T + origin) * np.array(shares)[:, None]
    return result


def triangles(model):
    """Corner indices, linear corner colours, glow and smooth flags. Leaves out the outline shell."""
    count = len(model.faces) if model.outline_start is None else model.outline_start
    corners = getattr(model, "corners", None)
    index, color, glow, smooth = [], [], [], []
    for f in range(count):
        face = model.faces[f]
        colors = corners[f] if corners else [model.painted[f]] * len(face)
        for i in range(1, len(face) - 1):
            index.append((face[0], face[i], face[i + 1]))
            color.append((colors[0], colors[i], colors[i + 1]))
            glow.append(model.glow[f])
            smooth.append(model.smooth[f])
    return np.array(index), np.array(color, float), np.array(glow), np.array(smooth)


def raster(model, points, yaw, size, scale, origin):
    """Colour (linear), depth and coverage of size = (width, height) pixels of scale cm."""
    index, color, glow, smooth = triangles(model)
    points = points @ turn(yaw).T
    a, b, c = (points[index[:, k]] for k in range(3))
    face_normal = np.cross(b - a, c - a)
    vertex_normal = np.zeros_like(points)
    for k in range(3):
        np.add.at(vertex_normal, index[:, k], face_normal)
    unit = lambda n: n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)
    face_normal, vertex_normal = unit(face_normal), unit(vertex_normal)
    normals = np.where(smooth[:, None, None], vertex_normal[index], face_normal[:, None, :])

    # Cool moon from the upper left behind the camera, magenta brazier from the right, cool fill from the sky.
    moon = unit(np.array([-0.35, 0.42, 0.84]))
    brazier = unit(np.array([0.35, -0.9, 0.3]))
    light = (np.array([0.72, 0.82, 1.02]) * np.clip(normals @ moon, 0, None)[..., None]
             + np.array([0.34, 0.14, 0.36]) * np.clip(normals @ brazier, 0, None)[..., None]
             + np.array([0.085, 0.095, 0.16]) * (0.62 + 0.38 * normals[..., 2:3]))
    shaded = np.where(glow[:, None, None], color * 5.0, color * light)

    seen = points @ camera().T
    x = seen[:, 0] / scale + origin[0]
    y = origin[1] - seen[:, 1] / scale
    width, height = size
    image = np.zeros((height, width, 3))
    depth = np.full((height, width), -1e9)
    tx, ty, tz = x[index], y[index], seen[:, 2][index]
    area = (tx[:, 1] - tx[:, 0]) * (ty[:, 2] - ty[:, 0]) - (tx[:, 2] - tx[:, 0]) * (ty[:, 1] - ty[:, 0])
    # Back faces are hidden like in the game. In image space, with y down, front faces wind the other way.
    for f in np.nonzero(area < -1e-9)[0]:
        px, py, pz = tx[f], ty[f], tz[f]
        x0, x1 = max(0, int(math.ceil(px.min() - 0.5))), min(width - 1, int(math.floor(px.max() - 0.5)))
        y0, y1 = max(0, int(math.ceil(py.min() - 0.5))), min(height - 1, int(math.floor(py.max() - 0.5)))
        if x1 < x0 or y1 < y0:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        w1 = ((gx - px[0]) * (py[2] - py[0]) - (px[2] - px[0]) * (gy - py[0])) / area[f]
        w2 = ((px[1] - px[0]) * (gy - py[0]) - (gx - px[0]) * (py[1] - py[0])) / area[f]
        w0 = 1 - w1 - w2
        z = w0 * pz[0] + w1 * pz[1] + w2 * pz[2]
        view = depth[y0:y1 + 1, x0:x1 + 1]
        hit = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6) & (z > view)
        if hit.any():
            view[hit] = z[hit]
            image[y0:y1 + 1, x0:x1 + 1][hit] = (w0[..., None] * shaded[f, 0] + w1[..., None] * shaded[f, 1] + w2[..., None] * shaded[f, 2])[hit]
    return image, depth


def tonemap(color):
    """Close to the filmic curve of Unreal, then sRGB."""
    color = np.maximum(color, 0) * 0.62
    color = color * (2.51 * color + 0.03) / (color * (2.43 * color + 0.59) + 0.14)
    color = np.clip(color, 0, 1)
    return np.where(color <= 0.0031308, color * 12.92, 1.055 * np.power(np.maximum(color, 1e-9), 1 / 2.4) - 0.055)


def floor(width, height, scale, origin, seed=3):
    """Dark blue flagstones, so that figures are judged against the values of the courtyard."""
    c, s = math.cos(math.radians(PITCH)), math.sin(math.radians(PITCH))
    gx, gy = np.meshgrid(np.arange(width), np.arange(height))
    ground_y = (gx - origin[0]) * scale
    ground_x = (origin[1] - gy) * scale / s
    rng = np.random.default_rng(seed)
    row = np.floor(ground_x / 62).astype(int)
    column = np.floor((ground_y + (row % 3) * 31) / 78).astype(int)
    tone = rng.uniform(0.75, 1.35, (97, 89))[row % 97, column % 89]
    joint = (np.abs(ground_x / 62 - np.floor(ground_x / 62) - 0.5) > 0.46) | (np.abs((ground_y + (row % 3) * 31) / 78 - column - 0.5) > 0.465)
    tone = np.where(joint, 0.25, tone)
    return np.array(FLOOR)[None, None] * tone[..., None] * 1.9, ground_x * c, joint


def cell_size(models):
    """Room for the largest figure with its weapon swung out, in cells."""
    high = max(m.bounds()[1][2] for m in models)
    return int(high * 1.45 / CELL), int(high * 1.4 / CELL)


def picture(model, rig, action, t, yaw, cells, smooth=False):
    """One figure as the game draws it. smooth leaves out the pixel grid, to judge the model itself."""
    columns, rows = cells
    fine = 4 if smooth else 2
    scale = CELL / fine
    size = (columns * fine, rows * fine)
    origin = (size[0] / 2, size[1] * 0.76)
    image, depth = raster(model, posed(model, rig, action, t), yaw, size, scale, origin)
    ground, ground_depth, _ = floor(*size, scale, origin)
    hit = depth > -1e8
    if FLOOR_PICTURE is not None:
        tile = np.kron(FLOOR_PICTURE, np.ones((fine, fine, 1)))
        ys, xs = (np.arange(size[1]) % tile.shape[0])[:, None], (np.arange(size[0]) % tile.shape[1])[None]
        ground = tile[ys, xs]
    # A soft blob under the figure instead of real shadows.
    gx, gy = np.meshgrid(np.arange(size[0]), np.arange(size[1]))
    radius = model.bounds()[1][2] * 0.3 / scale
    blob = np.clip(1.3 - np.hypot(gx - origin[0], (gy - origin[1]) * 1.5) / radius, 0, 1)
    ground = ground * (1 - 0.65 * blob[..., None])
    image = np.where(hit[..., None], tonemap(image), ground if FLOOR_PICTURE is not None else tonemap(ground))
    depth = np.where(hit, depth, -ground_depth)
    if smooth:
        return Image.fromarray((image * 255).astype(np.uint8))
    # The grid averages four samples, then draws the outline and dithers the brightness, as in PIXELATE.
    image = image.reshape(rows, 2, columns, 2, 3).mean(axis=(1, 3))
    away = -depth.reshape(rows, 2, columns, 2)[:, 0, :, 0]
    padded = np.pad(away, 1, mode="edge")
    here = padded[1:-1, 1:-1]
    across = padded[1:-1, :-2] + padded[1:-1, 2:] - 2 * here
    along = padded[:-2, 1:-1] + padded[2:, 1:-1] - 2 * here
    edge = np.clip((np.maximum(across, along) - 26) / 26, 0, 1)
    # The black shell around a figure is about half a cell wide in the game.
    solid = hit.reshape(rows, 2, columns, 2).mean(axis=(1, 3))
    near = np.pad(solid, 1)
    ring = (solid < 0.5) & (np.maximum.reduce([near[:-2, 1:-1], near[2:, 1:-1], near[1:-1, :-2], near[1:-1, 2:]]) >= 0.5)
    image *= 1 - np.maximum(edge * 0.7, ring * 0.8)[..., None] * (1 - np.array([0.16, 0.12, 0.2]))
    peak = np.maximum(image.max(axis=2), 0.001)
    threshold = (BAYER[np.arange(rows)[:, None] % 4, np.arange(columns)[None] % 4] + 0.5) / 16 - 0.5
    stepped = np.maximum(np.floor(peak * 30 + 0.5 + threshold * 0.45), 0.35) / 30
    image = np.clip(image * (stepped / peak)[..., None], 0, 1)
    return Image.fromarray((image * 255).astype(np.uint8))


def sheet(names, poses, yaws, zoom, close, source=characters):
    built = [source.build(name) for name in names]
    rows = []
    for name, (model, rig) in zip(names, built):
        cells = cell_size([model])
        row = []
        if close:
            action, t = poses[0]
            row += [picture(model, rig, action, t, yaw, cells, True).resize((cells[0] * 4, cells[1] * 4)) for yaw in yaws[:2]]
        for action, t in poses:
            for yaw in yaws:
                image = picture(model, rig, action, t, yaw, cells)
                image = image.resize((image.width * zoom, image.height * zoom), Image.NEAREST)
                ImageDraw.Draw(image).text((4, 3), f"{name} {action} {t:g} yaw {yaw:g}", fill=(150, 150, 170))
                row.append(image)
        rows.append(row)
        low, high = model.bounds()
        print(f"{name}: {model.triangles()} triangles, {high[2]:.0f} cm high, {high[1] - low[1]:.0f} wide, {high[0] - low[0]:.0f} deep")
    return rows


def paste(rows, width):
    """Wraps the pictures of every row to a sheet of at most width pixels."""
    lines = []
    for row in rows:
        line, used = [], 0
        for image in row:
            if line and used + image.width > width:
                lines.append(line)
                line, used = [], 0
            line.append(image)
            used += image.width
        lines.append(line)
    result = Image.new("RGB", (max(sum(i.width for i in line) for line in lines), sum(max(i.height for i in line) for line in lines)), (10, 10, 16))
    y = 0
    for line in lines:
        x = 0
        for image in line:
            result.paste(image, (x, y))
            x += image.width
        y += max(i.height for i in line)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", required=True)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--poses", default="Idle:0", help="action:time pairs, or Rest:0")
    parser.add_argument("--yaws", default="180,235,0", help="180 looks at the camera, 0 away from it")
    parser.add_argument("--zoom", type=int, default=4)
    parser.add_argument("--close", action="store_true", help="also without the pixel grid")
    parser.add_argument("--film", help="plays one action as a GIF")
    parser.add_argument("--width", type=int, default=1900)
    parser.add_argument("--floor", type=Path, default=Path("Saved/Preview/floor.png"), help="piece of a screenshot, 540 rows per screen")
    parser.add_argument("--code", help="folder with other versions of characters.py, animations.py and rpg_mesh.py")
    args = parser.parse_args()
    if args.floor.is_file():
        global FLOOR_PICTURE
        FLOOR_PICTURE = np.asarray(Image.open(args.floor).convert("RGB")) / 255
    names = args.only.split(",")
    yaws = [float(y) for y in args.yaws.split(",")]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    if args.film:
        frames, _ = animations.ACTIONS[args.film]
        built = [characters.build(name) for name in names]
        pictures = []
        for frame in range(0, frames + (args.film in ("Attack", "Cast", "Hit", "Death"))):
            row = [picture(m, r, args.film, frame / frames, yaw, cell_size([m])) for m, r in built for yaw in yaws]
            pictures.append(paste([[i.resize((i.width * args.zoom, i.height * args.zoom), Image.NEAREST) for i in row]], 99999))
        pictures[0].save(args.out, save_all=True, append_images=pictures[1:], duration=1000 // animations.FPS, loop=0)
        return
    poses = [(p.split(":")[0], float(p.split(":")[1])) for p in args.poses.split(",")]
    paste(sheet(names, poses, yaws, args.zoom, args.close), args.width).save(args.out)


if __name__ == "__main__":
    main()
