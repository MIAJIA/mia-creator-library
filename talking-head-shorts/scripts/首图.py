# 首图：真人口播的一帧 + 两行描边宋体大字，3:4 竖版 1242×1660（小红书首图的尺寸）。
# 用法：python3 首图.py 底图.png 输出.jpg "第一行" "第二行" [裁剪起点y]
#   方括号里的字出黄色，其余白色。例："及时的通信 ＞" "[你觉得的]完美"
#   底图用 ffmpeg 从没加字幕的剪好.mp4里取一帧人表情好的：ffmpeg -ss 52 -i 剪好.mp4 -frames:v 1 底图.png
#   裁剪起点 y：从 1080×1920 的帧里往下多少像素开始裁 1080×1444，默认 330，让头不被大字压住。
import sys, re
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
SONG = '/System/Library/Fonts/Supplemental/Songti.ttc'
W, H = 1242, 1660
WH, YE = (250, 250, 245), (248, 240, 144)
def base(p, y0):
    im = Image.open(p).convert('RGB')
    im = im.resize((1080, round(im.height * 1080 / im.width)))
    im = im.crop((0, y0, 1080, y0 + 1444)).resize((W, H), Image.LANCZOS)
    im = ImageEnhance.Brightness(im).enhance(0.92)
    g = Image.new('L', (W, H), 0); d = ImageDraw.Draw(g)
    for y in range(700): d.line([(0, y), (W, y)], fill=int(150 * (1 - y / 700) ** 1.5))   # 顶上压暗，字才清楚
    return Image.composite(Image.new('RGB', (W, H)), im, g)
def segs(text):
    return [(t[1:-1], YE) if t.startswith('[') else (t, WH) for t in re.findall(r'\[[^\]]+\]|[^\[]+', text)]
def line(im, sg, y, size):
    f = ImageFont.truetype(SONG, size, index=1)   # 宋体粗
    while sum(f.getlength(t) for t, c in sg) > W - 80: size -= 6; f = ImageFont.truetype(SONG, size, index=1)
    x = (W - sum(f.getlength(t) for t, c in sg)) / 2
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); ds = ImageDraw.Draw(sh); xx = x
    for t, c in sg: ds.text((xx, y + 6), t, font=f, fill=(0, 0, 0, 230), stroke_width=10, stroke_fill=(0, 0, 0, 230)); xx += f.getlength(t)
    im = Image.alpha_composite(im.convert('RGBA'), sh.filter(ImageFilter.GaussianBlur(10)))
    d = ImageDraw.Draw(im); xx = x
    for t, c in sg: d.text((xx, y), t, font=f, fill=c, stroke_width=6, stroke_fill=(20, 20, 20)); xx += f.getlength(t)
    return im
if __name__ == '__main__':
    src, out, l1, l2 = sys.argv[1:5]; y0 = int(sys.argv[5]) if len(sys.argv) > 5 else 330
    im = base(src, y0); im = line(im, segs(l1), 90, 128); im = line(im, segs(l2), 265, 150)
    im.convert('RGB').save(out, quality=93); print('写好', out)
