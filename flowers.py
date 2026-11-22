"""Project sampled flower surfaces onto a shaded ASCII grid."""

from functools import lru_cache
from json import dumps
from math import cos, pi, sin, tau
from pathlib import Path


COLUMNS = 148
ROWS = 78
FRAME_COUNT = 96
GROWTH_COUNT = 72
GLYPHS = ".:-=+*#%@"
RAMPS = {
    "blue": GLYPHS,
    "pink": "abcdefghi",
    "lavender": "jklmnopqr",
    "peach": "ABCDEFGHI",
    "green": "stuvwxyz0",
}
STEM_BASE = -1.44
BASE_ROW = ROWS - 2


def daisy(x, y, z):
    for petal in range(12):
        angle = tau * petal / 12
        for length in range(26):
            t = length / 25
            width = 0.105 * sin(pi * t) ** 0.64
            for across in range(-7, 8):
                u = across / 7
                radius = 0.17 + 0.69 * t
                side = width * u
                dx = radius * cos(angle) - side * sin(angle)
                dy = radius * sin(angle) + side * cos(angle)
                fold = 0.14 * sin(pi * t) * (1 - u * u) - 0.1 * t * t
                light = 0.48 + 0.34 * sin(pi * t) + 0.12 * u
                yield x + dx, y + 0.92 * dy, z + fold - 0.38 * dy, light
    for ring in range(16):
        radius = 0.24 * ring / 15
        for step in range(72):
            angle = tau * step / 72
            dy = radius * sin(angle)
            dome = 0.19 * (1 - (radius / 0.25) ** 2)
            light = 0.63 + 0.24 * sin(ring * 1.9 + step * 2.4) ** 2
            yield x + radius * cos(angle), y + 0.92 * dy, z + dome - 0.38 * dy, light


def tulip(x, y, z):
    for petal in range(6):
        angle = tau * petal / 6
        for height in range(43):
            t = height / 42
            radius = 0.07 + 0.51 * sin(t * pi * 0.72)
            for across in range(-15, 16):
                u = across / 15
                phi = angle + u * (0.58 - 0.18 * t * t)
                rim = 0.21 * (1 - u * u) * t ** 5
                r = radius + 0.045 * cos(u * pi) * sin(pi * t)
                light = 0.32 + 0.49 * t + 0.14 * cos(u * pi)
                yield x + r * cos(phi), y + 1.01 * t + rim, z + r * sin(phi), light


def stem_curve(t):
    return t * t * (3 - 2 * t) + 0.17 * sin(pi * t) ** 2


def foliage(x, y, z, scale):
    for step in range(95):
        t = step / 94
        curve = stem_curve(t)
        for side in range(14):
            angle = tau * side / 14
            light = 0.24 + 0.26 * max(0, cos(angle + 0.85))
            yield curve * x + 0.027 * scale * cos(angle), STEM_BASE + t * y, curve * z + 0.027 * scale * sin(angle), light
    for direction, start, length in [(-1, 0.23, 0.53), (1, 0.39, 0.63), (-1, 0.55, 0.48), (1, 0.69, 0.39)]:
        curve = stem_curve(start)
        for step in range(44):
            t = step / 43
            reach = length * scale * sin(t * pi / 2)
            for across in range(-9, 10):
                u = across / 9
                width = length * 0.22 * sin(pi * t) * scale
                ridge = width * (1 - abs(u))
                vein = 0.14 * max(0, 1 - 5 * abs(u))
                light = 0.18 + 0.19 * (1 - abs(u)) + 0.13 * u * direction + vein + 0.08 * t
                yield (
                    x * curve + direction * reach,
                    STEM_BASE + y * start + length * (1.15 * t - 0.38 * t * t) * scale + u * width,
                    z * curve + direction * 0.54 * reach + 0.7 * u * width + ridge,
                    light,
                )


BLOOMS = [
    # Bloom, outward bearing, radius, height, size, opening time, color.
    (daisy, -pi / 4, 1.42, 2.16, 0.83, 0.39, "blue"),
    (tulip, 0, 1.61, 0.88, 0.72, 0.53, "lavender"),
    (daisy, pi / 4, 1.22, 1.68, 0.78, 0.59, "pink"),
    (tulip, pi / 2, 1.54, 1.67, 0.79, 0.62, "blue"),
    (daisy, 3 * pi / 4, 1.12, 2.22, 0.82, 0.65, "blue"),
    (tulip, pi, 1.59, 1.04, 0.77, 0.54, "pink"),
    (daisy, 5 * pi / 4, 1.53, 1.38, 0.78, 0.64, "lavender"),
    (tulip, 3 * pi / 2, 1.23, 1.84, 0.74, 0.69, "blue"),
    (daisy, -pi / 8, 0.26, 2.43, 0.59, 0.60, "blue"),
    (daisy, pi / 8, 0.93, 0.48, 0.43, 0.67, "peach"),
    (tulip, 5 * pi / 8, 0.88, 0.22, 0.42, 0.70, "pink"),
    (daisy, 9 * pi / 8, 0.98, 0.55, 0.45, 0.72, "blue"),
    (tulip, 13 * pi / 8, 0.93, 0.34, 0.43, 0.74, "lavender"),
    (daisy, 3 * pi / 8, 1.72, 1.02, 0.54, 0.68, "peach"),
    (tulip, 7 * pi / 8, 1.76, 0.45, 0.53, 0.71, "blue"),
    (daisy, 15 * pi / 8, 1.77, 1.48, 0.55, 0.73, "pink"),
    (daisy, -pi / 8, 1.26, -0.48, 0.33, 0.75, "lavender"),
    (tulip, 3 * pi / 8, 1.12, -0.76, 0.32, 0.74, "peach"),
    (daisy, 7 * pi / 8, 1.30, -0.58, 0.34, 0.72, "pink"),
    (tulip, 11 * pi / 8, 1.18, -0.69, 0.33, 0.73, "blue"),
]

FILLERS = [
    (-1.27, 1.59, 0.18), (-1.06, 1.90, -0.76), (-0.48, 2.45, 0.45),
    (0.43, 2.32, 0.57), (1.19, 1.82, -0.09), (1.22, 1.10, 0.34),
    (-0.51, 1.23, 0.68),
    (-1.54, 1.20, 0.48), (-0.21, 2.74, 0.12), (0.91, 2.51, -0.45),
    (1.46, 1.42, -0.35),
]


def ease(value, start, end):
    t = min(1, max(0, (value - start) / (end - start)))
    return t * t * (3 - 2 * t)


def seed(light):
    for ring in range(15):
        radius = ring / 14
        for step in range(40):
            angle = tau * step / 40
            yield (
                0.10 * radius * cos(angle),
                STEM_BASE + 0.14 * radius * sin(angle),
                0.10 * (1 - radius * radius),
                light,
            )


@lru_cache
def bloom_points(bloom, pitch=0):
    c, s = cos(pitch), sin(pitch)
    return tuple(
        (x, y * c - z * s, y * s + z * c, light)
        for x, y, z, light in bloom(0, 0, 0)
    )


def filler_points(progress, turn):
    for index, (x, y, z) in enumerate(FILLERS):
        start = 0.40 + (index % 4) * 0.05
        stem = ease(progress, start, start + 0.24)
        if not stem:
            continue
        height = (y - STEM_BASE) * stem
        for step in range(80):
            t = step / 79
            curve = stem_curve(t)
            yield stem * x * curve, STEM_BASE + height * t, stem * z * curve, 0.23, "green"
        opening = ease(progress, start + 0.17, start + 0.34)
        if opening:
            c, s = cos(turn + index), sin(turn + index)
            size = 0.16 * opening
            color = ("peach", "blue", "lavender", "pink")[index % 4]
            for dx, dy, dz, light in bloom_points(daisy):
                yield x * stem + (dx * c - dz * s) * size, STEM_BASE + height + dy * size, z * stem + (dx * s + dz * c) * size, light * 0.82, color


def bouquet(progress=1, bloom_turn=0):
    seed_light = ease(progress, 0.07, 0.17) * (1 - ease(progress, 0.25, 0.39))
    if seed_light:
        for point in seed(0.72 * seed_light):
            yield (*point, "blue")
    for bloom, bearing, radius, y, size, opens_at, color in BLOOMS:
        x, z = radius * sin(bearing), radius * cos(bearing)
        stem = ease(progress, 0.18 + (opens_at - 0.39), opens_at + 0.04)
        if not stem:
            continue
        height = (y - STEM_BASE) * stem
        for point in foliage(x * stem, height, z * stem, stem):
            yield (*point, "green")
        opening = ease(progress, opens_at, opens_at + 0.25)
        if opening:
            facing = -bearing + 0.12 * sin(bloom_turn)
            c, s = cos(facing), sin(facing)
            spread = size * opening
            pitch = pi * (0.37 if bloom is tulip else 0.12)
            for dx, dy, dz, light in bloom_points(bloom, pitch):
                yield (
                    x * stem + (dx * c - dz * s) * spread,
                    STEM_BASE + height + dy * spread,
                    z * stem + (dx * s + dz * c) * spread,
                    light,
                    color,
                )
    yield from filler_points(progress, bloom_turn)


def project(points, angle):
    cells = [" "] * (COLUMNS * ROWS)
    depth = [float("-inf")] * len(cells)
    c, s = cos(angle), sin(angle)
    for x, y, z, light, color in points:
        horizontal = x * c - z * s
        forward = x * s + z * c
        scale = 1 / (1 - 0.09 * forward)
        col = round(COLUMNS / 2 + horizontal * 24 * scale)
        row = round(BASE_ROW - (y - STEM_BASE + 0.10 * forward) * 14.5 * scale)
        if 0 <= col < COLUMNS and 0 <= row < ROWS:
            index = row * COLUMNS + col
            if forward > depth[index]:
                depth[index] = forward
                shade = min(len(GLYPHS) - 1, max(0, round((light + forward * 0.08) * (len(GLYPHS) - 1))))
                cells[index] = RAMPS[color][shade]

    green = RAMPS["green"]
    for row in range(2, ROWS):
        for col in range(2, COLUMNS):
            index = row * COLUMNS + col
            shade = green.find(cells[index])
            if shade <= 0:
                continue
            # A nearby surface above and to the left casts a small contact shadow.
            blocker = max(depth[index - COLUMNS - 1], depth[index - 2 * COLUMNS - 2])
            if blocker > depth[index] + 0.14:
                cells[index] = green[max(0, shade - 1)]
    return "\n".join("".join(cells[i:i + COLUMNS]) for i in range(0, len(cells), COLUMNS))


@lru_cache(maxsize=1)
def render_frames():
    frames = []
    for frame in range(FRAME_COUNT):
        turn = tau * frame / FRAME_COUNT
        frames.append(project(bouquet(bloom_turn=turn), turn + 0.24))
    return frames


def growth_frame(frame):
    progress = frame / (GROWTH_COUNT - 1)
    turn = tau * (progress - 1)
    image = project(bouquet(progress, bloom_turn=turn), turn + 0.24)
    if progress >= 0.34:
        return image

    rows = [list(row) for row in image.splitlines()]
    head = round(BASE_ROW * ease(progress, 0, 0.17))
    tail = round(BASE_ROW * ease(progress, 0.15, 0.34))
    for row in range(tail, head + 1):
        center = COLUMNS // 2 + round(2 * sin(row * 0.33 - frame * 0.25))
        for offset in range(-3, 4):
            shimmer = (row * 47 + offset * 31 + frame * 13) % 17
            col = center + offset
            if shimmer < 9 - abs(offset) * 2 and rows[row][col] == " ":
                brightness = 1 + (3 - abs(offset)) * (shimmer % 3) // 2
                rows[row][col] = GLYPHS[brightness]
    return "\n".join("".join(row) for row in rows)


def render_growth():
    return [growth_frame(frame) for frame in range(GROWTH_COUNT)]


if __name__ == "__main__":
    animations = {
        name: [[row.rstrip() for row in frame.splitlines()] for frame in frames]
        for name, frames in [("growth", render_growth()), ("rotation", render_frames())]
    }
    animations["ramps"] = RAMPS
    output = Path(__file__).resolve().parent / "dist" / "frames.js"
    output.write_text("const bouquetAnimation = " + dumps(animations, separators=(",", ":")) + ";\n", encoding="ascii")
