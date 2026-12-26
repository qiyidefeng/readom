#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""The sleep pictures and the pieces of the line written on them (README.md).

  make-sleep-picture.py pictures ART.png TITLE_FONT.ttf OUTDIR
      sleep-en.pgm: the art as it is (its own title, "Reading knows no forbidden zones");
      sleep-zh.pgm: the same with that title replaced by 读书无禁区.
  make-sleep-picture.py glyphs FONT.ttf OUT.pgm OUT.txt
      the pieces of the line "休眠于 21:47 · 10月15日 · 电量 63%" (epdc/SleepText.h).

Needs Pillow and numpy. Output: 8-bit binary PGM, the screen's size (PW3 1072 x 1448; PW2 758 x 1024
with PW3_KERNEL_MODEL=pw2).
"""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# The PW3 picture is the reference framing (1072x1448, the 300 ppi panel). The
# PW2 uses the same art and mapping scaled to its 758x1024, 212 ppi panel; both
# keep the line's glyph strip at the PW3 pixel size, which fits the narrower
# screen because the line is centred and only its selected pieces are used.
BASE_WIDTH, BASE_HEIGHT = 1072, 1448
MODEL = os.environ.get('PW3_KERNEL_MODEL', 'pw3')
MODELS = {'pw3': (BASE_WIDTH, BASE_HEIGHT), 'pw2': (758, 1024)}
if MODEL not in MODELS:
    raise SystemExit('unknown sleep picture model: %s' % MODEL)
WIDTH, HEIGHT = MODELS[MODEL]
# The art's own title, in the art's pixels (1086 x 1448), with a margin: the
# box whose background is filled in for the Chinese picture.
ART_TITLE = (285, 187, 810, 318)


def pgm(picture, path):
    with open(path, 'wb') as f:
        f.write(b'P5\n%d %d\n255\n' % picture.size)
        f.write(picture.tobytes())


def scaled(picture):
    if (WIDTH, HEIGHT) == (BASE_WIDTH, BASE_HEIGHT):
        return picture
    return picture.resize((WIDTH, HEIGHT), Image.LANCZOS)


def pictures(art_path, font, out):
    art = Image.open(art_path).convert('L')
    if art.size[1] != BASE_HEIGHT or art.size[0] < BASE_WIDTH:
        raise SystemExit('the art must be %d high and at least %d wide' % (BASE_HEIGHT, BASE_WIDTH))
    left = (art.size[0] - BASE_WIDTH) // 2
    en = art.crop((left, 0, left + BASE_WIDTH, BASE_HEIGHT))
    pgm(scaled(en), out + '/sleep-en.pgm')
    v = np.asarray(en).astype(np.float64).copy()
    x0, y0, x1, y1 = ART_TITLE[0] - left, ART_TITLE[1], ART_TITLE[2] - left, ART_TITLE[3]
    # The paper around the title is one flat tone: fill the box with it.
    ring = np.concatenate([v[y0 - 6:y0 - 2, x0:x1].ravel(), v[y1 + 2:y1 + 6, x0:x1].ravel()])
    v[y0:y1, x0:x1] = np.median(ring)
    zh = Image.fromarray(np.round(v).astype(np.uint8))
    face = ImageFont.truetype(font, 78)
    ImageDraw.Draw(zh).text(((x0 + x1) / 2, (y0 + y1) / 2), '读书无禁区', font=face, fill=45, anchor='mm')
    pgm(scaled(zh), out + '/sleep-zh.pgm')


# Every piece of the line, drawn once, side by side on one strip.
TOKENS = (list('0123456789') + [':', '%', ' ', ' · ', '休眠于', '月', '日', '电量', 'Asleep at', 'Battery'] +
          ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'])


def glyphs(font, path, index):
    small = ImageFont.truetype(font, 32)
    ascent, descent = small.getmetrics()
    widths = [max(1, math.ceil(small.getlength(t))) for t in TOKENS]
    strip = Image.new('L', (sum(widths), ascent + descent), 0)
    draw = ImageDraw.Draw(strip)
    x, rows = 0, []
    for token, w in zip(TOKENS, widths):
        draw.text((x, ascent), token, font=small, fill=255, anchor='ls')   # coverage: 255 is ink
        rows.append('%d %d %s' % (x, w, token))
        x += w
    pgm(strip, path)
    with open(index, 'w', encoding='utf-8') as f:
        f.write('pw3-sleep-glyphs 1\n' + '\n'.join(rows) + '\n')


def main():
    args = sys.argv[1:]
    if len(args) == 4 and args[0] == 'pictures':
        pictures(*args[1:])
    elif len(args) == 4 and args[0] == 'glyphs':
        glyphs(*args[1:])
    else:
        raise SystemExit(__doc__)


if __name__ == '__main__':
    main()
