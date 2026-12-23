# 把一张抠好背景的图（透明 PNG）做成三种 B-roll 的样子之一，叠在画面左上角人不在的那块墙上。
# 三种样子：贴纸＝白描边加投影、略歪；浮在墙上＝不描边，只有柔和投影；手机里＝都放进同一部手机的屏幕。
# 用法：python3 B-roll样子.py 样子 图.png 输出.png [底帧.png]（不给底帧就只出透明的那一层，1080×1920）
import sys
from PIL import Image, ImageFilter, ImageDraw
style, src, out = sys.argv[1:4]; bg = sys.argv[4] if len(sys.argv) > 4 else None
BOX = (60, 250, 470, 560)          # 放的位置：左上角 x, y 和最大宽、高（按你的画面量：人不在的那块空墙）
im = Image.open(src).convert('RGBA'); im = im.crop(im.getchannel('A').getbbox())
def fit(img, w, h):
    r = min(w / img.width, h / img.height); return img.resize((round(img.width * r), round(img.height * r)), Image.LANCZOS)
def shadow(img, off=(10, 16), blur=18, a=110):
    pad = blur * 3; base = Image.new('RGBA', (img.width + pad * 2, img.height + pad * 2), (0, 0, 0, 0))
    sh = Image.new('RGBA', img.size, (0, 0, 0, a)); sh.putalpha(img.getchannel('A').point(lambda v: v * a // 255))
    base.alpha_composite(sh, (pad + off[0], pad + off[1])); base = base.filter(ImageFilter.GaussianBlur(blur))
    base.alpha_composite(img, (pad, pad)); return base, pad
if style == '手机里' and not src.endswith('界面.png'):
    W, H = 290, 600; ph = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ph)
    d.rounded_rectangle((0, 0, W - 1, H - 1), 46, fill=(17, 17, 17, 255)); d.rounded_rectangle((9, 9, W - 10, H - 10), 38, fill=(242, 240, 236, 255))
    d.rounded_rectangle((W // 2 - 40, 20, W // 2 + 40, 44), 12, fill=(0, 0, 0, 255))
    pic = fit(im, W - 50, H - 120); ph.alpha_composite(pic, ((W - pic.width) // 2, (H - pic.height) // 2 + 10)); im = ph
item = fit(im, BOX[2], BOX[3])
if style == '贴纸':
    a = item.getchannel('A').point(lambda v: 255 if v > 40 else 0)
    pad = 14; big = Image.new('L', (item.width + pad * 2, item.height + pad * 2), 0); big.paste(a, (pad, pad))
    big = big.filter(ImageFilter.MaxFilter(2 * 10 + 1)).filter(ImageFilter.GaussianBlur(1.2))
    st = Image.new('RGBA', big.size, (255, 255, 255, 0)); st.putalpha(big); st.alpha_composite(item, (pad, pad))
    item = st.rotate(4, resample=Image.BICUBIC, expand=True)
    layer, pad2 = shadow(item, (8, 12), 10, 120)
else:
    layer, pad2 = shadow(item, (12, 20), 22, 120 if style == '浮在墙上' else 140)
canvas = Image.new('RGBA', (1080, 1920), (0, 0, 0, 0))
x = BOX[0] + (BOX[2] - item.width) // 2 - pad2; y = BOX[1] + (BOX[3] - item.height) // 2 - pad2
canvas.alpha_composite(layer, (x, y))
if bg: b = Image.open(bg).convert('RGBA').resize((1080, 1920)); b.alpha_composite(canvas); canvas = b.convert('RGB')
canvas.save(out)
