#!/usr/bin/env python3
"""Caught Red-Handed: The Guilty Cat.

A deterministic flat-cartoon scene drawn with Pillow only.
Writes one 1024x1024 PNG to /output/entry.png (falling back to
./output/entry.png when /output is not writable).
"""
import math
import os

from PIL import Image, ImageDraw

S = 2            # supersample factor
W = 1024 * S
H = 1024 * S

INK = (58, 36, 24)
WALL = (250, 222, 178)
WALL_D = (242, 205, 152)
TILE = (255, 240, 214)
TABLE = (150, 94, 52)
TABLE_D = (122, 72, 38)
TABLE_L = (176, 118, 70)
ORANGE = (245, 146, 52)
ORANGE_D = (214, 105, 28)
ORANGE_L = (255, 178, 92)
CREAM = (255, 240, 214)
PINK = (244, 120, 140)
COFFEE = (74, 42, 22)
COFFEE_L = (122, 76, 42)
MUG = (38, 140, 160)
MUG_D = (24, 104, 124)
WHITE = (255, 252, 245)
RED = (214, 64, 52)


def sc(v):
    return v * S


class Canvas:
    def __init__(self):
        self.img = Image.new("RGB", (W, H), WALL)
        self.d = ImageDraw.Draw(self.img, "RGBA")

    def ellipse(self, box, fill=None, outline=None, width=1):
        self.d.ellipse([sc(v) for v in box], fill=fill, outline=outline,
                       width=max(1, int(sc(width))))

    def circle(self, cx, cy, r, fill=None, outline=None, width=1):
        self.ellipse([cx - r, cy - r, cx + r, cy + r], fill, outline, width)

    def rect(self, box, fill=None, outline=None, width=1):
        self.d.rectangle([sc(v) for v in box], fill=fill, outline=outline,
                         width=max(1, int(sc(width))))

    def rrect(self, box, radius, fill=None, outline=None, width=1):
        self.d.rounded_rectangle([sc(v) for v in box], radius=sc(radius),
                                 fill=fill, outline=outline,
                                 width=max(1, int(sc(width))))

    def poly(self, pts, fill=None, outline=None, width=1):
        p = [(sc(x), sc(y)) for x, y in pts]
        self.d.polygon(p, fill=fill)
        if outline:
            self.d.line(p + [p[0]], fill=outline, width=max(1, int(sc(width))),
                        joint="curve")

    def line(self, pts, fill=INK, width=4):
        p = [(sc(x), sc(y)) for x, y in pts]
        self.d.line(p, fill=fill, width=max(1, int(sc(width))), joint="curve")
        r = width / 2
        for x, y in (pts[0], pts[-1]):
            self.circle(x, y, r, fill=fill)

    def arc(self, box, start, end, fill=INK, width=4):
        self.d.arc([sc(v) for v in box], start, end, fill=fill,
                   width=max(1, int(sc(width))))

    def pieslice(self, box, start, end, fill=None, outline=None, width=1):
        self.d.pieslice([sc(v) for v in box], start, end, fill=fill,
                        outline=outline, width=max(1, int(sc(width))))


# ---------------------------------------------------------------- caption font
# Hand-built bold geometric glyphs: polylines in a unit box (y down).
GLYPHS = {
    "A": [[(0, 1), (0.5, 0), (1, 1)], [(0.22, 0.62), (0.78, 0.62)]],
    "D": [[(0.1, 0), (0.1, 1)], [(0.1, 0), (0.55, 0), (0.92, 0.28),
                                 (0.92, 0.72), (0.55, 1), (0.1, 1)]],
    "E": [[(0.85, 0), (0.1, 0), (0.1, 1), (0.85, 1)], [(0.1, 0.5), (0.7, 0.5)]],
    "H": [[(0.1, 0), (0.1, 1)], [(0.9, 0), (0.9, 1)], [(0.1, 0.5), (0.9, 0.5)]],
    "I": [[(0.5, 0), (0.5, 1)], [(0.15, 0), (0.85, 0)], [(0.15, 1), (0.85, 1)]],
    "K": [[(0.1, 0), (0.1, 1)], [(0.9, 0), (0.15, 0.52), (0.9, 1)]],
    "L": [[(0.1, 0), (0.1, 1), (0.85, 1)]],
    "R": [[(0.1, 1), (0.1, 0), (0.6, 0), (0.9, 0.18), (0.9, 0.4),
           (0.6, 0.55), (0.1, 0.55)], [(0.5, 0.55), (0.92, 1)]],
    "S": [[(0.88, 0.18), (0.62, 0), (0.3, 0.02), (0.12, 0.2), (0.16, 0.4),
           (0.5, 0.52), (0.84, 0.62), (0.88, 0.82), (0.62, 1), (0.28, 0.98),
           (0.1, 0.84)]],
    "T": [[(0.05, 0), (0.95, 0)], [(0.5, 0), (0.5, 1)]],
    "W": [[(0, 0), (0.22, 1), (0.5, 0.3), (0.78, 1), (1, 0)]],
    "Y": [[(0.05, 0), (0.5, 0.45), (0.95, 0)], [(0.5, 0.45), (0.5, 1)]],
    ".": [],
    " ": [],
}


def draw_caption(c, text, cx, cy, height, color):
    advance = height * 0.78
    total = advance * len(text) - height * 0.18
    x = cx - total / 2
    w = height * 0.17
    for ch in text:
        if ch == ".":
            c.circle(x + height * 0.3, cy + height * 0.42, height * 0.11,
                     fill=color)
        for stroke in GLYPHS.get(ch, []):
            pts = [(x + gx * height * 0.6, cy - height / 2 + gy * height)
                   for gx, gy in stroke]
            c.line(pts, fill=color, width=w)
        x += advance


# ---------------------------------------------------------------- scene pieces
def background(c):
    c.rect([0, 0, 1024, 1024], fill=WALL)
    # kitchen tiles on the wall
    for row in range(5):
        y = 150 + row * 104
        for col in range(8):
            x = col * 140 - (70 if row % 2 else 0)
            c.rrect([x + 6, y, x + 132, y + 92], 14, fill=TILE)
    c.rect([0, 0, 1024, 150], fill=WALL_D)
    # hanging pan, far left, for kitchen context
    c.line([(86, 150), (86, 216)], fill=INK, width=7)
    c.circle(86, 292, 74, fill=(92, 96, 104), outline=INK, width=6)
    c.circle(86, 292, 52, fill=(126, 132, 140))
    c.circle(68, 272, 16, fill=(178, 184, 192))
    # little shelf with jars, far right
    c.rect([826, 300, 1010, 322], fill=TABLE_D, outline=INK, width=5)
    c.rrect([846, 222, 902, 300], 10, fill=(196, 84, 64), outline=INK, width=5)
    c.rrect([918, 240, 972, 300], 10, fill=(84, 150, 96), outline=INK, width=5)
    # tabletop
    c.rect([0, 742, 1024, 1024], fill=TABLE)
    c.rect([0, 742, 1024, 772], fill=TABLE_L)
    c.line([(0, 742), (1024, 742)], fill=INK, width=7)
    for y in (842, 936):
        c.line([(0, y), (1024, y)], fill=TABLE_D, width=5)
    for x, y in [(120, 800), (700, 890), (250, 972), (900, 800)]:
        c.arc([x, y, x + 90, y + 26], 0, 180, fill=TABLE_D, width=4)


def paw_print(c, cx, cy, size, angle_deg, color):
    a = math.radians(angle_deg)
    def rot(dx, dy):
        return (cx + dx * math.cos(a) - dy * math.sin(a),
                cy + dx * math.sin(a) + dy * math.cos(a))
    # main pad
    pts = []
    for t in range(0, 360, 15):
        r = math.radians(t)
        pts.append(rot(math.cos(r) * size * 0.62, math.sin(r) * size * 0.5))
    c.poly(pts, fill=color)
    for dx, dy in [(-0.62, -0.62), (-0.22, -0.85), (0.22, -0.85), (0.62, -0.62)]:
        tx, ty = rot(dx * size, dy * size)
        c.circle(tx, ty, size * 0.24, fill=color)


def spill_and_mug(c):
    # coffee puddle spreading from the mug toward the viewer / the cat
    puddle = [(700, 862), (820, 820), (950, 838), (1006, 892), (972, 952),
              (850, 986), (700, 978), (588, 946), (548, 902), (612, 866)]
    c.poly(puddle, fill=COFFEE, outline=INK, width=6)
    c.ellipse([640, 880, 900, 950], fill=COFFEE_L)
    c.ellipse([700, 892, 830, 922], fill=(150, 100, 60))
    # glossy streaks
    c.line([(660, 936), (760, 924)], fill=(196, 150, 104), width=9)
    c.line([(850, 956), (930, 940)], fill=(196, 150, 104), width=8)
    # paw prints in the coffee, leading straight to the culprit
    paw_print(c, 712, 940, 34, -70, (205, 162, 112))
    paw_print(c, 826, 958, 30, -80, (205, 162, 112))
    paw_print(c, 622, 906, 27, -65, (205, 162, 112))
    # stray droplets
    for x, y, r in [(540, 968, 13), (980, 978, 11), (610, 838, 10),
                    (1010, 850, 9)]:
        c.circle(x, y, r, fill=COFFEE, outline=INK, width=4)

    # tipped-over mug on its side, mouth facing the puddle (down-left)
    # handle first (behind body), sticking up-right
    c.arc([852, 656, 972, 776], -60, 190, fill=MUG_D, width=26)
    c.arc([852, 656, 972, 776], -60, 190, fill=INK, width=4)
    # body: a slanted cylinder
    body = [(712, 806), (846, 700), (946, 792), (816, 902)]
    c.poly(body, fill=MUG, outline=INK, width=7)
    # stripes on the mug
    c.line([(770, 842), (886, 742)], fill=WHITE, width=16)
    c.line([(800, 872), (916, 772)], fill=RED, width=13)
    # base rim (top-right end)
    c.ellipse([846, 700, 946, 792], fill=MUG_D)  # placeholder overwritten below
    base = []
    for t in range(0, 360, 10):
        r = math.radians(t)
        # ellipse rotated -45 degrees
        ex, ey = math.cos(r) * 72, math.sin(r) * 40
        base.append((896 + ex * 0.707 - ey * 0.707,
                     746 + ex * 0.707 + ey * 0.707))
    c.poly(base, fill=MUG_D, outline=INK, width=6)
    # open mouth (bottom-left end) with coffee still inside
    mouth = []
    for t in range(0, 360, 10):
        r = math.radians(t)
        ex, ey = math.cos(r) * 76, math.sin(r) * 44
        mouth.append((764 + ex * 0.707 - ey * 0.707,
                      854 + ex * 0.707 + ey * 0.707))
    c.poly(mouth, fill=WHITE, outline=INK, width=7)
    inner = []
    for t in range(0, 360, 10):
        r = math.radians(t)
        ex, ey = math.cos(r) * 58, math.sin(r) * 31
        inner.append((764 + ex * 0.707 - ey * 0.707,
                      854 + ex * 0.707 + ey * 0.707))
    c.poly(inner, fill=COFFEE)
    c.line([(726, 838), (772, 872)], fill=COFFEE_L, width=8)
    # last drip falling from the rim
    c.poly([(716, 884), (732, 884), (724, 916)], fill=COFFEE)
    c.circle(724, 922, 9, fill=COFFEE)

    # splash droplets still in the air: it JUST happened
    for x, y, r in [(660, 780, 13), (700, 726, 10), (612, 826, 9),
                    (760, 676, 9), (640, 700, 7)]:
        c.circle(x, y, r, fill=COFFEE, outline=INK, width=4)
    # motion arcs where the mug toppled


def cat(c):
    # tail curled around the front, tip suspiciously near the puddle
    c.line([(196, 880), (250, 950), (420, 968), (540, 940)],
           fill=ORANGE, width=58)
    c.line([(196, 880), (250, 950), (420, 968), (540, 940)],
           fill=INK, width=3)
    for x, y in [(300, 952), (390, 964), (478, 954)]:
        c.line([(x, y - 24), (x + 8, y + 24)], fill=ORANGE_D, width=15)
    c.circle(548, 938, 30, fill=CREAM, outline=INK, width=5)
    paw_print(c, 548, 938, 17, 20, COFFEE)

    # body, sitting upright
    c.ellipse([196, 560, 612, 962], fill=ORANGE, outline=INK, width=8)
    c.ellipse([292, 668, 516, 940], fill=CREAM)          # belly
    # haunches
    c.ellipse([170, 790, 330, 956], fill=ORANGE, outline=INK, width=7)
    c.ellipse([478, 790, 638, 956], fill=ORANGE, outline=INK, width=7)
    # front feet planted in a row, far too neatly
    for x in (300, 452):
        c.ellipse([x, 902, x + 128, 968], fill=CREAM, outline=INK, width=6)
        for dx in (42, 84):
            c.line([(x + dx, 924), (x + dx, 952)], fill=INK, width=5)
    # body stripes
    for y in (640, 712):
        c.line([(214, y), (272, y + 16)], fill=ORANGE_D, width=17)
        c.line([(594, y), (536, y + 16)], fill=ORANGE_D, width=17)

    # one paw frozen mid-air, still raised from the push
    c.line([(560, 700), (676, 612)], fill=ORANGE, width=74)
    c.line([(560, 700), (676, 612)], fill=INK, width=3)
    c.circle(692, 600, 52, fill=CREAM, outline=INK, width=7)
    for dx, dy in [(-30, -34), (0, -44), (30, -34)]:
        c.circle(692 + dx, 600 + dy, 15, fill=PINK, outline=INK, width=4)
    c.ellipse([668, 588, 716, 626], fill=PINK, outline=INK, width=4)
    # coffee on the guilty paw
    c.circle(664, 640, 12, fill=COFFEE)
    c.circle(706, 648, 9, fill=COFFEE)

    # flattened guilty ears, splayed sideways
    c.poly([(268, 322), (96, 344), (196, 462)], fill=ORANGE,
           outline=INK, width=8)
    c.poly([(250, 350), (150, 362), (208, 432)], fill=PINK)
    c.poly([(540, 322), (712, 344), (612, 462)], fill=ORANGE,
           outline=INK, width=8)
    c.poly([(558, 350), (658, 362), (600, 432)], fill=PINK)

    # huge head
    c.circle(404, 452, 218, fill=ORANGE, outline=INK, width=9)
    # cheek fluff
    # forehead stripes
    for x in (330, 404, 478):
        c.line([(x, 252), (x, 318)], fill=ORANGE_D, width=20)
    # cream muzzle
    c.ellipse([286, 500, 522, 648], fill=CREAM)

    # enormous eyes, pupils slid hard AWAY from the mug (to the left)
    for cx in (318, 490):
        c.ellipse([cx - 66, 386, cx + 66, 522], fill=WHITE,
                   outline=INK, width=8)
        c.circle(cx - 38, 438, 30, fill=INK)             # pupil, far left
        c.circle(cx - 48, 426, 10, fill=WHITE)           # highlight
    # raised, worried brows
    c.arc([252, 330, 386, 410], 200, 330, fill=INK, width=11)
    c.arc([424, 330, 558, 410], 210, 340, fill=INK, width=11)

    # nose + innocent whistle mouth, off to one side
    c.poly([(378, 528), (430, 528), (404, 556)], fill=PINK, outline=INK, width=5)
    c.circle(300, 592, 27, fill=(120, 60, 48), outline=INK, width=7)
    c.circle(300, 592, 12, fill=(70, 32, 26))
    # little musical notes: definitely just whistling, nothing to see here
    for x, y, s in [(128, 618, 1.0), (92, 532, 0.8)]:
        c.ellipse([x, y, x + 34 * s, y + 26 * s], fill=INK)
        c.line([(x + 32 * s, y + 6 * s), (x + 32 * s, y - 52 * s)],
               fill=INK, width=7 * s)
        c.poly([(x + 32 * s, y - 52 * s), (x + 58 * s, y - 40 * s),
                (x + 32 * s, y - 26 * s)], fill=INK)
    # whiskers
    for dy in (-16, 8, 32):
        c.line([(300, 556 + dy), (168, 540 + dy * 2)], fill=INK, width=5)
        c.line([(508, 556 + dy), (640, 540 + dy * 2)], fill=INK, width=5)
    # blush of shame
    c.ellipse([222, 540, 300, 584], fill=(250, 160, 140, 170))
    c.ellipse([508, 540, 586, 584], fill=(250, 160, 140, 170))
    # sweat drop flying off
    c.poly([(668, 300), (702, 362), (634, 362)], fill=(120, 200, 240),
           outline=INK, width=5)
    c.circle(668, 362, 34, fill=(120, 200, 240), outline=INK, width=5)
    c.circle(656, 352, 10, fill=WHITE)


def caption_banner(c):
    c.rrect([36, 26, 988, 128], 34, fill=INK)
    c.rrect([48, 38, 976, 116], 26, fill=WHITE)
    draw_caption(c, "IT WAS ALREADY LIKE THAT.", 512, 78, 44, INK)


def render():
    c = Canvas()
    background(c)
    spill_and_mug(c)   # puddle under the cat's tail tip / feet line
    cat(c)
    # redraw the near edge of the puddle so it laps in front of the feet
    c.arc([548, 838, 1010, 992], 18, 168, fill=INK, width=6)
    caption_banner(c)
    return c.img.resize((1024, 1024), Image.LANCZOS)


def main():
    img = render()
    out = os.environ.get("OUTPUT_PATH", "/output/entry.png")
    try:
        os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
        img.save(out, "PNG", optimize=True)
    except OSError:
        out = os.path.join("output", "entry.png")
        os.makedirs("output", exist_ok=True)
        img.save(out, "PNG", optimize=True)
    print(out)


if __name__ == "__main__":
    main()
