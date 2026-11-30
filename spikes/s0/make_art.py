"""S0: draw placeholder paper-cutout art with code, following docs/paper/ART_SPEC.md.

Outputs (under <out>/inbox/):
  colonist/   one PNG per layer on a 2000x2000 canvas + pivots.png (red #FF0000 dots) + layers.json (z order)
  boston_harbor/  sky/far/mid/near/fg layers on a wide 4400x2160 canvas + ground_line.png
  tea_chest/  prop, 600x500, with a grip pivot
The art is deliberately simple: flat colours, 2-3 tones per region. Paper texture, white cut
edges and shadows are added by the renderer, not drawn here (ART_SPEC §5).
"""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw

RED = (255, 0, 0, 255)

# Colonial Boston 1773, working man (plain, no uniform)
SKIN = (233, 190, 150, 255)
SKIN_DARK = (206, 160, 122, 255)
HAIR = (92, 62, 40, 255)
HAT = (38, 34, 36, 255)
HAT_TRIM = (70, 62, 60, 255)
COAT = (64, 86, 118, 255)
COAT_DARK = (48, 66, 92, 255)
WAISTCOAT = (170, 120, 64, 255)
SHIRT = (240, 234, 220, 255)
BREECHES = (196, 170, 120, 255)
BREECHES_DARK = (168, 142, 98, 255)
STOCKING = (236, 230, 214, 255)
STOCKING_DARK = (210, 204, 188, 255)
SHOE = (40, 32, 30, 255)
BUCKLE = (214, 186, 92, 255)
INK = (40, 30, 28, 255)
LIP = (150, 70, 62, 255)


def canvas(w: int = 2000, h: int = 2000) -> Image.Image:
    return Image.new("RGBA", (w, h), (0, 0, 0, 0))


def capsule(d: ImageDraw.ImageDraw, a, b, width, fill):
    d.line([a, b], fill=fill, width=width)
    r = width // 2
    for x, y in (a, b):
        d.ellipse([x - r, y - r, x + r, y + r], fill=fill)


def draw_character(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    layers: dict[str, Image.Image] = {}

    def layer(name: str) -> ImageDraw.ImageDraw:
        layers[name] = canvas()
        return ImageDraw.Draw(layers[name])

    # Far-side limbs are a shade darker (depth cue in a 3/4 view).
    def leg(side: str, x: int, dark: bool):
        d = layer(f"thigh_{side}")
        capsule(d, (x, 1130), (x, 1470), 100, BREECHES_DARK if dark else BREECHES)
        d = layer(f"shin_{side}")
        capsule(d, (x, 1470), (x, 1800), 78, STOCKING_DARK if dark else STOCKING)
        d = layer(f"foot_{side}")
        d.ellipse([x - 40, 1765, x + 40, 1835], fill=SHOE)
        d.polygon([(x - 38, 1800), (x + 95, 1850), (x + 100, 1900), (x - 40, 1900)], fill=SHOE)
        d.rectangle([x + 18, 1838, x + 46, 1858], fill=BUCKLE)

    def arm(side: str, x: int, dark: bool):
        d = layer(f"upper_arm_{side}")
        capsule(d, (x, 640), (x, 910), 92, COAT_DARK if dark else COAT)
        d = layer(f"forearm_{side}")
        capsule(d, (x, 910), (x, 1140), 80, COAT_DARK if dark else COAT)
        d.rectangle([x - 42, 1105, x + 42, 1150], fill=SHIRT)  # shirt cuff
        skin = SKIN_DARK if dark else SKIN
        d = layer(f"hand_{side}")
        d.ellipse([x - 36, 1140, x + 40, 1230], fill=skin)
        d.ellipse([x + 16, 1150, x + 52, 1190], fill=skin)  # thumb
        if side == "r":
            d = layer("hand_r_fist")
            d.ellipse([x - 40, 1135, x + 42, 1215], fill=skin)
            for k in range(3):
                d.arc([x - 30 + k * 22, 1150, x - 6 + k * 22, 1180], 200, 340, fill=INK, width=4)
            d = layer("hand_r_point")
            d.ellipse([x - 36, 1140, x + 36, 1215], fill=skin)
            capsule(d, (x + 10, 1195), (x + 10, 1290), 26, skin)  # index finger along the arm axis

    leg("l", 965, True)
    arm("l", 960, True)

    d = layer("torso")
    # coat body with tails
    d.polygon([(905, 575), (1105, 575), (1135, 1000), (1150, 1200), (1010, 1185),
               (990, 1110), (965, 1200), (860, 1210), (875, 1000)], fill=COAT)
    d.polygon([(985, 590), (1075, 590), (1090, 1080), (1000, 1100)], fill=WAISTCOAT)
    d.polygon([(995, 580), (1060, 580), (1030, 680)], fill=SHIRT)  # neckerchief
    for k in range(5):
        y = 700 + k * 75
        d.ellipse([1050, y, 1066, y + 16], fill=BUCKLE)
    d.line([(1000, 600), (990, 1100)], fill=COAT_DARK, width=8)

    leg("r", 1035, False)

    d = layer("hair_back")
    d.ellipse([890, 330, 1060, 560], fill=HAIR)
    capsule(d, (905, 520), (895, 640), 36, HAIR)  # queue
    d.rectangle([880, 540, 915, 565], fill=INK)  # ribbon

    d = layer("head")
    d.rectangle([968, 520, 1045, 620], fill=SKIN)  # neck, overlaps torso
    d.ellipse([905, 305, 1115, 555], fill=SKIN)
    d.polygon([(1105, 410), (1150, 470), (1104, 482)], fill=SKIN)  # nose
    d.ellipse([948, 410, 990, 470], fill=SKIN_DARK)  # ear
    d.pieslice([900, 300, 1110, 520], 180, 300, fill=HAIR)  # hairline under hat

    d = layer("hat")  # tricorn, 3/4 view
    d.ellipse([945, 262, 1090, 350], fill=HAT)  # low crown
    d.polygon([(862, 372), (930, 300), (1010, 318), (1090, 296), (1182, 356), (1070, 398), (960, 396)],
              fill=HAT)  # cocked brim: back point, front point toward the face
    d.line([(866, 372), (960, 394), (1070, 396), (1178, 357)], fill=HAT_TRIM, width=10)
    d.ellipse([1066, 312, 1096, 342], fill=(150, 30, 34, 255))  # cockade

    d = layer("eyes_open")
    d.ellipse([1058, 400, 1078, 428], fill=INK)
    d.line([(1048, 386), (1092, 380)], fill=HAIR, width=9)
    d = layer("eyes_closed")
    d.arc([1052, 400, 1084, 426], 10, 170, fill=INK, width=6)
    d.line([(1048, 386), (1092, 380)], fill=HAIR, width=9)

    d = layer("mouth_closed")
    d.line([(1062, 500), (1098, 496)], fill=LIP, width=7)
    d = layer("mouth_half")
    d.ellipse([1064, 490, 1100, 510], fill=LIP)
    d = layer("mouth_open")
    d.ellipse([1062, 482, 1102, 520], fill=LIP)
    d.ellipse([1072, 500, 1094, 516], fill=(110, 40, 40, 255))

    arm("r", 1040, False)

    # z order: first = furthest back (ART_SPEC §2: layer order = z)
    order = ["upper_arm_l", "forearm_l", "hand_l", "thigh_l", "shin_l", "foot_l",
             "hair_back", "torso", "thigh_r", "shin_r", "foot_r", "head",
             "eyes_open", "eyes_closed", "mouth_closed", "mouth_half", "mouth_open", "hat",
             "upper_arm_r", "forearm_r", "hand_r", "hand_r_fist", "hand_r_point"]
    assert set(order) == set(layers), set(layers) ^ set(order)

    piv = canvas()
    pd = ImageDraw.Draw(piv)
    for x, y in [(1005, 590),  # neck
                 (960, 645), (1040, 645),  # shoulders
                 (960, 910), (1040, 910),  # elbows
                 (960, 1145), (1040, 1145),  # wrists
                 (965, 1135), (1035, 1135),  # hips
                 (965, 1470), (1035, 1470),  # knees
                 (965, 1800), (1035, 1800)]:  # ankles
        pd.ellipse([x - 6, y - 6, x + 6, y + 6], fill=RED)

    for name, im in layers.items():
        im.save(out / f"{name}.png")
    piv.save(out / "pivots.png")
    (out / "layers.json").write_text(json.dumps({"order": order}, indent=1))
    (out / "notes.txt").write_text(
        "Placeholder colonist, Boston 1773: tricorn hat, wool coat, waistcoat, breeches, "
        "stockings, buckled shoes. Drawn by code for spike S0 (not historically researched).\n")


def draw_background(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    W, H = 4400, 2160
    rnd = random.Random(1773)

    sky = Image.new("RGBA", (W, H))
    sd = ImageDraw.Draw(sky)
    top, bottom = (36, 44, 86), (236, 150, 92)
    for y in range(H):
        t = min(1, y / 1350)
        c = tuple(int(top[i] + (bottom[i] - top[i]) * t ** 1.4) for i in range(3)) + (255,)
        sd.line([(0, y), (W, y)], fill=c)
    sd.ellipse([3300, 260, 3480, 440], fill=(246, 238, 210, 255))  # moon
    for k in range(6):  # paper clouds
        cx, cy = rnd.randint(200, W - 200), rnd.randint(220, 760)
        for j in range(4):
            r = rnd.randint(60, 120)
            sd.ellipse([cx + j * 90 - r, cy - r // 2, cx + j * 90 + r, cy + r // 2], fill=(214, 170, 160, 255))
    sky.save(out / "sky.png")

    far = canvas(W, H)
    fd = ImageDraw.Draw(far)
    x = 0
    while x < W:  # Boston skyline: gabled houses, chimneys
        w = rnd.randint(150, 260)
        h = rnd.randint(160, 300)
        col = (58, 52, 74, 255) if rnd.random() < 0.5 else (70, 60, 84, 255)
        fd.rectangle([x, 1200 - h, x + w, 1260], fill=col)
        fd.polygon([(x - 10, 1200 - h), (x + w // 2, 1200 - h - 110), (x + w + 10, 1200 - h)], fill=col)
        if rnd.random() < 0.6:
            fd.rectangle([x + w - 50, 1200 - h - 90, x + w - 26, 1200 - h - 20], fill=col)
        for wy in range(1200 - h + 40, 1220, 70):  # lit windows
            if rnd.random() < 0.5:
                fd.rectangle([x + 30, wy, x + 52, wy + 30], fill=(240, 196, 110, 255))
        x += w + rnd.randint(-20, 30)
    # meeting house steeple
    fd.rectangle([1700, 760, 1790, 1260], fill=(52, 46, 66, 255))
    fd.polygon([(1690, 760), (1745, 520), (1800, 760)], fill=(52, 46, 66, 255))
    far.save(out / "far.png")

    mid = canvas(W, H)
    md = ImageDraw.Draw(mid)
    md.rectangle([0, 1250, W, H], fill=(40, 70, 104, 255))  # water
    for row, y in enumerate(range(1280, 2160, 70)):  # wave scallops, lighter near the horizon
        c = (70 + row * 2, 104 + row * 2, 140, 255)
        for x in range(-(row % 2) * 60, W, 120):
            md.arc([x, y - 25, x + 120, y + 25], 200, 340, fill=c, width=10)
    # ship (brig): hull, two masts, furled sails, flag
    hx = 2700
    md.polygon([(hx, 1180), (hx + 900, 1180), (hx + 820, 1330), (hx + 70, 1330)], fill=(78, 50, 36, 255))
    md.rectangle([hx + 40, 1160, hx + 860, 1185], fill=(120, 84, 56, 255))
    for mx in (hx + 300, hx + 620):
        md.rectangle([mx, 640, mx + 18, 1180], fill=(70, 48, 34, 255))
        for sy, sw in ((700, 260), (880, 320), (1040, 360)):
            md.rounded_rectangle([mx - sw // 2, sy, mx + sw // 2, sy + 60], 24, fill=(226, 214, 186, 255))
    md.polygon([(hx + 638, 640), (hx + 760, 670), (hx + 638, 700)], fill=(178, 40, 44, 255))
    mid.save(out / "mid.png")

    near = canvas(W, H)
    nd = ImageDraw.Draw(near)
    dock_end = 2500
    nd.rectangle([0, 1700, dock_end, 2160], fill=(120, 86, 58, 255))  # Griffin's Wharf deck
    for k, y in enumerate(range(1700, 2160, 60)):
        nd.line([(0, y), (dock_end, y)], fill=(96, 68, 46, 255), width=6)
    for px in range(120, dock_end, 360):
        nd.rectangle([px, 1660, px + 46, 2160], fill=(86, 60, 40, 255))
    nd.rectangle([dock_end - 30, 1640, dock_end + 30, 2160], fill=(86, 60, 40, 255))
    for cx, cy in ((420, 1610), (570, 1610), (495, 1460)):  # crates of tea waiting on the wharf
        nd.rectangle([cx, cy, cx + 150, cy + 150], fill=(150, 110, 70, 255))
        nd.line([(cx, cy), (cx + 150, cy + 150)], fill=(110, 78, 50, 255), width=10)
    near.save(out / "near.png")

    gl = canvas(W, H)
    ImageDraw.Draw(gl).line([(0, 1760), (dock_end, 1760)], fill=RED, width=4)
    gl.save(out / "ground_line.png")

    fg = canvas(W, H)
    gd = ImageDraw.Draw(fg)
    # lantern post in front of the action (moves faster than the wharf: parallax)
    gd.rectangle([1160, 1100, 1200, 2160], fill=(46, 36, 30, 255))
    gd.rectangle([1130, 1040, 1230, 1110], fill=(46, 36, 30, 255))
    gd.rectangle([1145, 1050, 1215, 1100], fill=(250, 210, 120, 255))
    fg.save(out / "fg.png")
    (out / "layers.json").write_text(json.dumps({
        "order": ["sky", "far", "mid", "near", "fg"],
        "depth": {"sky": 0.12, "far": 0.35, "mid": 0.7, "near": 1.0, "fg": 1.3},
    }, indent=1))


def draw_tea_chest(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    im = canvas(600, 500)
    d = ImageDraw.Draw(im)
    d.rectangle([60, 100, 540, 440], fill=(140, 96, 58, 255))
    d.rectangle([60, 100, 540, 140], fill=(112, 74, 44, 255))
    for x in (60, 520):
        d.rectangle([x, 100, x + 20, 440], fill=(90, 60, 36, 255))
    d.text((210, 230), "TEA", fill=(60, 36, 24, 255), font_size=90)
    im.save(out / "tea_chest.png")
    piv = canvas(600, 500)
    ImageDraw.Draw(piv).ellipse([294, 94, 306, 106], fill=RED)  # grip point
    piv.save(out / "pivots.png")


if __name__ == "__main__":
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "work") / "inbox"
    draw_character(root / "colonist")
    draw_background(root / "boston_harbor")
    draw_tea_chest(root / "tea_chest")
    print("art written to", root)
