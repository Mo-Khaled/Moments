"""Two folders of timed screencast frames (scripts/record-accordion.mjs) -> one side-by-side GIF, slowed to half speed.
usage: python scripts/make-gif.py"""
import glob
import os

from PIL import Image, ImageDraw

ROOT = 'Claude outputs/step1/gif'
STEP = 40  # ms of page time per GIF frame


def load(name):
    out = []
    for path in sorted(glob.glob(f'{ROOT}/{name}/*.png')):
        stamp = int(os.path.basename(path).split('_')[1].split('.')[0])
        out.append((stamp, Image.open(path).convert('RGB')))
    first = out[0][0]
    return [(s - first, im) for s, im in out]


def at(frames, t):
    current = frames[0][1]
    for stamp, im in frames:
        if stamp > t:
            break
        current = im
    return current


a, b = load('before'), load('after')
end = min(max(a[-1][0], b[-1][0]), 3000)
w, h = a[0][1].size
frames = []
for t in range(0, end + STEP, STEP):
    sheet = Image.new('RGB', (w * 2 + 12, h + 28), (90, 90, 90))
    draw = ImageDraw.Draw(sheet)
    draw.text((8, 8), 'BEFORE (live today)', fill='white')
    draw.text((w + 20, 8), 'AFTER (staging)', fill='white')
    sheet.paste(at(a, t), (0, 28))
    sheet.paste(at(b, t), (w + 12, 28))
    frames.append(sheet.quantize(colors=128, method=Image.Quantize.MEDIANCUT))
frames[0].save('Claude outputs/step1/accordion-before-after.gif', save_all=True, append_images=frames[1:], duration=STEP * 2, loop=0, optimize=True)
print(len(frames), 'frames', frames[0].size, os.path.getsize('Claude outputs/step1/accordion-before-after.gif') // 1024, 'KB')
