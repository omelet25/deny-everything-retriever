#!/usr/bin/env python3
"""A proud golden retriever sitting in the stuffing of an exploded sofa
cushion, pretending nothing happened. Pure standard library, deterministic.
Drawn at 2x and box-downscaled for smooth edges, written as a PNG."""
import math
import struct
import zlib

S = 2                      # supersampling factor
W = H = 1024 * S
buf = bytearray(W * H * 3)

# palette
INK    = (38, 44, 52)      # near-black blue for outlines
WALL   = (244, 231, 205)   # warm cream wall
WALL_D = (232, 214, 178)
FLOOR  = (196, 132, 84)    # warm wood
FLOOR_D= (172, 110, 66)
SOFA   = (23, 124, 122)    # deep teal
SOFA_D = (16, 96, 96)
SOFA_L = (38, 150, 146)
GOLD   = (232, 168, 62)    # retriever gold
GOLD_D = (196, 122, 36)    # ears / shading
GOLD_L = (247, 199, 106)
CREAM  = (252, 236, 196)   # muzzle / chest
COTTON = (255, 253, 248)
COTTON_S = (203, 216, 226) # cotton shadow
NOSE   = (34, 30, 34)
PINK   = (244, 160, 140)


def px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i:i + 3] = bytes(c)


def fill_rect(x0, y0, x1, y1, c):
    x0, y0, x1, y1 = int(x0 * S), int(y0 * S), int(x1 * S), int(y1 * S)
    row = bytes(c) * max(0, min(x1, W) - max(x0, 0))
    for y in range(max(y0, 0), min(y1, H)):
        i = (y * W + max(x0, 0)) * 3
        buf[i:i + len(row)] = row


def poly(pts, c):
    """Scanline polygon fill. pts in 1024-space."""
    p = [(x * S, y * S) for x, y in pts]
    ys = [q[1] for q in p]
    y0, y1 = max(0, int(min(ys))), min(H - 1, int(max(ys)) + 1)
    n = len(p)
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            ax, ay = p[i]
            bx, by = p[(i + 1) % n]
            if (ay <= yc < by) or (by <= yc < ay):
                xs.append(ax + (yc - ay) * (bx - ax) / (by - ay))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            xa, xb = max(0, int(xs[i])), min(W - 1, int(xs[i + 1]))
            if xb >= xa:
                j = (y * W + xa) * 3
                buf[j:j + (xb - xa + 1) * 3] = bytes(c) * (xb - xa + 1)


def ellipse(cx, cy, rx, ry, c, rot=0.0):
    steps = 72
    pts = []
    ca, sa = math.cos(rot), math.sin(rot)
    for i in range(steps):
        t = 2 * math.pi * i / steps
        ex, ey = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
    poly(pts, c)
    return pts


def blob(cx, cy, rx, ry, c, wob=0.16, phase=0.0, rot=0.0):
    """Wobbly closed blob: fur tufts, cotton puffs, floppy ears."""
    steps = 56
    pts = []
    ca, sa = math.cos(rot), math.sin(rot)
    for i in range(steps):
        t = 2 * math.pi * i / steps
        k = 1.0 + wob * math.sin(5 * t + phase) + 0.6 * wob * math.sin(9 * t + phase * 2.1)
        ex, ey = rx * k * math.cos(t), ry * k * math.sin(t)
        pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
    poly(pts, c)
    return pts


def disc(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def line(pts, width, c, closed=False):
    """Thick polyline: stamp discs along each segment."""
    seq = list(pts) + ([pts[0]] if closed else [])
    r = width / 2.0
    for (ax, ay), (bx, by) in zip(seq, seq[1:]):
        dist = math.hypot(bx - ax, by - ay)
        steps = max(1, int(dist / max(1.0, r * 0.55)))
        for i in range(steps + 1):
            t = i / steps
            disc(ax + (bx - ax) * t, ay + (by - ay) * t, r, c)


def bez(p0, p1, p2, p3, n=36):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        out.append((u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]))
    return out


def shape(pts, fill, ow=7):
    poly(pts, fill)
    line(pts, ow, INK, closed=True)


def ell_o(cx, cy, rx, ry, fill, ow=7, rot=0.0):
    ellipse(cx, cy, rx + ow / 2, ry + ow / 2, INK, rot)
    ellipse(cx, cy, rx, ry, fill, rot)


def blob_o(cx, cy, rx, ry, fill, ow=6, wob=0.16, phase=0.0, rot=0.0, oc=INK):
    blob(cx, cy, rx + ow / 2, ry + ow / 2, oc, wob, phase, rot)
    blob(cx, cy, rx, ry, fill, wob, phase, rot)


def rrect(x0, y0, x1, y1, r):
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0),
                       (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for i in range(13):
            a = math.radians(a0 + 90 * i / 12)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def puff(cx, cy, r, phase=0.0):
    """One cotton puff: a cluster of round lobes, like teased stuffing."""
    lobes = [(0.0, 0.10, 0.72), (-0.52, 0.22, 0.52), (0.52, 0.22, 0.52),
             (-0.28, -0.28, 0.50), (0.30, -0.26, 0.48), (0.0, 0.38, 0.58)]
    for dx, dy, k in lobes:                               # outline pass
        disc(cx + dx * r, cy + dy * r * 0.85, r * k + 3, (120, 138, 152))
    for dx, dy, k in lobes:                               # white fill
        disc(cx + dx * r, cy + dy * r * 0.85, r * k, COTTON)
    # soft shadow crescents along the bottom lobes
    ellipse(cx - r * 0.30, cy + r * 0.52, r * 0.34, r * 0.16, COTTON_S)
    ellipse(cx + r * 0.34, cy + r * 0.50, r * 0.30, r * 0.15, COTTON_S)
    ellipse(cx - r * 0.28, cy + r * 0.40, r * 0.36, r * 0.18, COTTON)
    ellipse(cx + r * 0.32, cy + r * 0.38, r * 0.32, r * 0.17, COTTON)
    # short fibre strokes so it reads as stuffing, not snow
    if r >= 34:
        line(bez((cx - r * 0.38, cy + r * 0.05), (cx - r * 0.15, cy - r * 0.12),
                 (cx + r * 0.10, cy - r * 0.10), (cx + r * 0.30, cy + r * 0.08)), 4, COTTON_S)
        line(bez((cx - r * 0.10, cy + r * 0.34), (cx + r * 0.08, cy + r * 0.22),
                 (cx + r * 0.28, cy + r * 0.24), (cx + r * 0.42, cy + r * 0.36)), 4, COTTON_S)


def cotton_pile(cx, cy, spread, rows):
    """A mound of overlapping puffs, back rows first."""
    for row in range(rows):
        t = row / max(1, rows - 1)
        y = cy + t * spread * 0.52
        half = spread * (0.55 + 0.55 * t)
        count = 3 + row * 2
        for i in range(count):
            f = 0.5 if count == 1 else i / (count - 1)
            x = cx - half + 2 * half * f + 14 * math.sin(row * 3.1 + i * 1.7)
            r = spread * (0.20 + 0.10 * t) * (1.0 - 0.25 * abs(f - 0.5) * 2)
            puff(x, y, r, phase=row * 1.9 + i * 2.4)


def draw():
    # ---- room ------------------------------------------------------------
    fill_rect(0, 0, 1024, 768, WALL)
    fill_rect(0, 768, 1024, 1024, FLOOR)
    for i, y in enumerate(range(812, 1024, 52)):          # floor boards
        line([(0, y), (1024, y)], 4, FLOOR_D)
        line([(140 + (i * 260) % 700, y), (140 + (i * 260) % 700, y + 52)], 4, FLOOR_D)
    line([(0, 768), (1024, 768)], 7, INK)
    # crooked picture frame, knocked askew by the blast
    frame = [(96, 96), (300, 70), (322, 252), (118, 278)]
    shape(frame, (250, 246, 236), 9)
    inner = [(122, 118), (282, 97), (298, 232), (140, 254)]
    shape(inner, (168, 205, 214), 5)
    disc(238, 150, 26, (246, 196, 92))                    # sun in the picture
    poly([(128, 248), (196, 168), (252, 248)], (110, 160, 110))
    poly([(196, 248), (258, 184), (294, 248)], (88, 140, 96))
    # a second, smaller frame on the right, also tilted the other way
    frame2 = [(742, 84), (916, 112), (898, 262), (724, 234)]
    shape(frame2, (250, 246, 236), 9)
    inner2 = [(764, 108), (892, 130), (878, 238), (750, 216)]
    shape(inner2, (240, 214, 196), 5)
    disc(820, 168, 34, GOLD)                              # portrait of a dog
    blob(782, 178, 16, 34, GOLD_D, wob=0.1)
    blob(858, 178, 16, 34, GOLD_D, wob=0.1)
    disc(806, 162, 5, INK); disc(834, 162, 5, INK)
    ellipse(820, 186, 14, 10, NOSE)

    # ---- sofa ------------------------------------------------------------
    for x in (150, 838):                                  # legs
        shape([(x, 812), (x + 36, 812), (x + 30, 884), (x + 6, 884)], (96, 62, 40), 6)
    shape(rrect(118, 288, 906, 700, 64), SOFA, 9)         # backrest
    shape(rrect(152, 322, 872, 668, 48), SOFA_L, 5)
    for x in (300, 512, 724):                             # backrest buttons
        disc(x, 430, 10, SOFA_D)
    shape(rrect(66, 448, 238, 828, 58), SOFA, 9)          # left arm
    shape(rrect(786, 448, 958, 828, 58), SOFA, 9)         # right arm
    ell_o(152, 470, 80, 34, SOFA_L, 6)
    ell_o(872, 470, 80, 34, SOFA_L, 6)
    shape(rrect(118, 656, 906, 836, 40), SOFA_D, 9)       # seat base
    # side seat cushions (intact), centre one is the casualty
    shape(rrect(196, 612, 392, 742, 34), SOFA_L, 7)
    shape(rrect(632, 612, 828, 742, 34), SOFA_L, 7)

    # torn centre cushion: dark jagged crater the dog sits in
    crater = [(372, 700), (404, 640), (448, 676), (486, 622), (528, 668),
              (566, 620), (606, 674), (644, 646), (660, 712), (612, 752),
              (548, 726), (492, 758), (432, 730), (386, 756)]
    shape(crater, (10, 62, 64), 7)

    # ---- tail (behind body, feathered, curling out to the right) --------
    tail = (bez((648, 684), (764, 664), (838, 584), (816, 486)) +
            bez((816, 486), (774, 560), (712, 596), (656, 590))[1:])
    shape(tail, GOLD, 7)
    line(bez((676, 640), (748, 612), (788, 556), (792, 516)), 6, GOLD_D)
    line(bez((668, 612), (730, 590), (764, 544), (770, 512)), 5, GOLD_D)

    # ---- dog body: sitting upright, chest out ---------------------------
    body = (bez((512, 470), (392, 486), (348, 610), (356, 742)) +
            [(356, 780), (668, 780), (668, 742)] +
            bez((668, 742), (676, 610), (632, 486), (512, 470))[1:])
    shape(body, GOLD, 9)
    # haunches
    ell_o(388, 716, 74, 86, GOLD, 8, rot=0.25)
    ell_o(636, 716, 74, 86, GOLD, 8, rot=-0.25)
    # fluffy cream chest bib: smooth top, zigzag feathered bottom edge
    chest = bez((424, 500), (430, 620), (452, 700), (470, 742), 14)
    for i in range(7):                                    # feather points
        x = 470 + i * 14
        chest.append((x + 7, 718 if i % 2 else 752))
    chest += bez((554, 742), (572, 700), (594, 620), (600, 500), 14)
    chest += bez((600, 500), (560, 462), (464, 462), (424, 500), 14)
    poly(chest, CREAM)
    line(bez((478, 540), (490, 620), (484, 686), (496, 724)), 5, (232, 205, 160))
    line(bez((546, 540), (534, 620), (540, 686), (528, 724)), 5, (232, 205, 160))
    # (front legs are drawn later, emerging from the cotton)

    # ---- head ------------------------------------------------------------
    # long floppy ears first (behind the skull)
    blob_o(346, 408, 66, 148, GOLD_D, ow=8, wob=0.10, phase=0.7, rot=0.16)
    blob_o(678, 408, 66, 148, GOLD_D, ow=8, wob=0.10, phase=2.2, rot=-0.16)
    line(bez((336, 330), (316, 420), (330, 500), (352, 540)), 6, (164, 96, 28))
    line(bez((688, 330), (708, 420), (694, 500), (672, 540)), 6, (164, 96, 28))
    # skull with a slightly tufted crown
    blob_o(512, 344, 186, 168, GOLD, ow=9, wob=0.045, phase=1.1)
    # muzzle
    ell_o(512, 452, 104, 78, CREAM, 7)
    ell_o(512, 408, 46, 34, NOSE, 5)                      # big black nose
    ellipse(496, 396, 16, 10, (110, 104, 116))            # nose shine
    line([(512, 440), (512, 472)], 6, INK)
    # smug little smirk, shifted to one side: total denial
    line(bez((512, 472), (486, 494), (452, 494), (436, 476)), 7, INK)
    line(bez((512, 472), (540, 496), (578, 492), (592, 468)), 7, INK)
    disc(436, 476, 5, INK); disc(592, 468, 5, INK)
    # eyes glancing sideways (to viewer's left): "wasn't me"
    for cx in (428, 596):
        ell_o(cx, 340, 34, 38, (255, 255, 255), 7)
        disc(cx - 13, 344, 17, INK)                       # pupil hard to the side
        disc(cx - 18, 336, 6, (255, 255, 255))
        # heavy upper lid = unbothered
        lid = bez((cx - 36, 326), (cx - 10, 306), (cx + 22, 306), (cx + 36, 324))
        line(lid, 9, INK)
    # raised brows, innocence turned up to eleven
    line(bez((388, 282), (420, 262), (458, 262), (476, 278)), 10, GOLD_D)
    line(bez((548, 278), (566, 262), (604, 262), (636, 282)), 10, GOLD_D)
    # faint blush of the caught-but-denying
    ellipse(402, 444, 26, 15, PINK, rot=0.2)
    ellipse(622, 444, 26, 15, PINK, rot=-0.2)

    # ripped seams on the side cushions, stuffing poking out
    for sx, flip in ((250, 1), (774, -1)):
        tear = [(sx, 648), (sx + 34 * flip, 632), (sx + 52 * flip, 652),
                (sx + 88 * flip, 640), (sx + 96 * flip, 666), (sx + 58 * flip, 676),
                (sx + 40 * flip, 662), (sx + 8 * flip, 674)]
        shape(tear, (10, 62, 64), 5)

    # ---- the evidence: cotton everywhere ---------------------------------
    # stuffing bursting from the crater around the dog's seat
    cotton_pile(288, 676, 168, 3)
    cotton_pile(736, 676, 168, 3)
    cotton_pile(512, 792, 300, 2)
    # front legs planted in the stuffing, paws together, very proper
    for cx in (452, 572):
        shape(rrect(cx - 40, 612, cx + 40, 800, 36), GOLD_L, 8)
        ell_o(cx, 798, 54, 30, GOLD_L, 8)
        line([(cx - 18, 784), (cx - 18, 810)], 5, GOLD_D)
        line([(cx + 18, 784), (cx + 18, 810)], 5, GOLD_D)
    ell_o(340, 792, 56, 28, GOLD_L, 8, rot=0.15)          # hind paws
    ell_o(684, 792, 56, 28, GOLD_L, 8, rot=-0.15)
    # torn cushion fabric: jagged flaps lying open, seam stitching showing
    flap_l = [(238, 796), (288, 758), (318, 792), (356, 748), (386, 788),
               (414, 762), (420, 828), (372, 856), (286, 856), (248, 832)]
    shape(flap_l, SOFA, 7)
    flap_r = [(786, 796), (736, 758), (706, 792), (668, 748), (638, 788),
               (610, 762), (604, 828), (652, 856), (738, 856), (776, 832)]
    shape(flap_r, SOFA, 7)
    for x0, y0, x1, y1 in ((272, 820, 404, 820), (752, 820, 620, 820)):
        for t in (0.0, 0.35, 0.7):                        # dashed stitching
            line([(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t),
                  (x0 + (x1 - x0) * (t + 0.2), y0 + (y1 - y0) * (t + 0.2))],
                 5, (240, 230, 200))
    puff(408, 824, 42, 0.8); puff(616, 824, 42, 2.9)      # stuffing at the paws
    # cotton on the arms and spilling to the floor
    puff(150, 452, 52, 0.5); puff(214, 486, 40, 2.1); puff(104, 500, 36, 4.0)
    puff(874, 452, 52, 1.4); puff(810, 486, 40, 3.3); puff(920, 500, 36, 5.2)
    cotton_pile(180, 884, 190, 2)
    cotton_pile(844, 884, 190, 2)
    cotton_pile(512, 922, 280, 2)
    # flying puffs still in the air
    for cx, cy, r, ph in ((238, 330, 34, 0.9), (786, 318, 38, 2.7),
                          (168, 590, 30, 4.4), (858, 596, 32, 1.8),
                          (318, 196, 26, 3.6), (706, 186, 28, 5.5),
                          (120, 720, 34, 2.2), (904, 726, 34, 0.3)):
        puff(cx, cy, r, ph)
    # incriminating cotton stuck to the dog
    puff(512, 176, 40, 1.2)                               # on top of the head
    puff(346, 300, 30, 3.9)                               # on the left ear
    puff(414, 776, 28, 5.0)                               # against a front paw
    puff(648, 486, 24, 2.8)                               # on the cheek
    puff(560, 392, 20, 4.7)                               # beside the nose


def downscale():
    """Box-average the 2x buffer down to 1024x1024."""
    out = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        o = y * 1024 * 3
        for x in range(1024):
            a = r0 + 6 * x
            b = r1 + 6 * x
            out[o] = (buf[a] + buf[a + 3] + buf[b] + buf[b + 3]) >> 2
            out[o + 1] = (buf[a + 1] + buf[a + 4] + buf[b + 1] + buf[b + 4]) >> 2
            out[o + 2] = (buf[a + 2] + buf[a + 5] + buf[b + 2] + buf[b + 5]) >> 2
            o += 3
    return out


def write_png(path, rgb):
    raw = bytearray()
    stride = 1024 * 3
    for y in range(1024):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))
    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    draw()
    write_png("/output/entry.png", downscale())


if __name__ == "__main__":
    main()
