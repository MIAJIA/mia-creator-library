# 第五步：在 剪好.mp4 上叠字幕（重点词黄字）、巨字、B-roll，配音效，出 成片.mp4（1080×1920）。
# 用法：uv run --python 3.12 --with pillow --with numpy python -I 出片.py <工作文件夹>
# 读：时间表.json（切.py 出的）、画面.json（Claude 写的：重点词、巨字、B-roll）。
# 样子：字幕一行，苹方中粗白字黑描边，句尾不加标点，重点词 #FFE27A；
#   巨字是宋体最粗，白 #FAFAF7、淡黄 #F8F090，四层黑色柔投影；白字那一行先出，说到那个词时淡黄大字弹出来，配一声 whoosh 和一声 click。
# 画面：每隔一阵在剪口处轻推近（1.0 倍和 1.12 倍来回换，以脸为中心），盖住跳剪。
# B-roll：半透明玻璃卡，悬浮在人头顶和身旁的空墙上，说到哪个词那一张卡飞进来；位置按模板排，全片一致（玻璃卡.js 画）。
#   画面.json 里写成 {"到": [句, 词], "卡": [{"位": "标题|左|右", "字": "…", "英": "…", "图标": "car", "出": [句, 词]}, {"图": "B-roll/x.png", "出": [...]}]}。
#   旧的整屏图（{"图", "从", "到"}）还认，但不建议像 PPT 那样整屏盖住人。
import sys, os, re, json, subprocess, difflib, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W = sys.argv[1]; T = json.load(open(os.path.join(W, '时间表.json'))); V = json.load(open(os.path.join(W, '画面.json')))
O = os.path.join(W, '出片'); os.makedirs(O, exist_ok=True); FPS = 30; DUR = T['总长']
# 剪好.mp4 每段切出来会多一点零头，实际比时间表的总长长（试过的一条长 0.27 秒），照时间表截会把最后一个词截掉（「错了」没了）。照实际长度。
DUR = max(DUR, float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', os.path.join(W, '剪好.mp4')], capture_output=True, text=True).stdout.strip() or 0))
import glob, shutil
_pf = glob.glob('/System/Library/AssetsV2/com_apple_MobileAsset_Font*/*.asset/AssetData/PingFang.ttc')
if os.environ.get('SUB_FONT'): SUBF = ImageFont.truetype(os.environ['SUB_FONT'], 66)
elif _pf: SUBF = ImageFont.truetype(_pf[0], 66, index=11)   # 苹方中粗
else: SUBF = ImageFont.truetype('/System/Library/Fonts/Hiragino Sans GB.ttc', 66, index=1); print('没找到苹方，字幕用冬青黑体')
SONG = '/System/Library/Fonts/Supplemental/Songti.ttc'
SENT = {s['句']: s for s in T['句']}
# ---- 字幕里每个字的时间：字幕的字和留下的字逐字对上，对不上的按前后插值 ----
def timed(s):
    sub = s['字幕']; src = [c[0] for c in s['字']]; tm = [None] * len(sub)
    for a, b, n in difflib.SequenceMatcher(None, sub, ''.join(src), autojunk=False).get_matching_blocks():
        for i in range(n): tm[a + i] = s['字'][b + i][1]
    known = [(i, t) for i, t in enumerate(tm) if t is not None] or [(0, s['字'][0][1])]
    for i in range(len(tm)):
        if tm[i] is None:
            prev = [k for k in known if k[0] < i]; nxt = [k for k in known if k[0] > i]
            tm[i] = prev[-1][1] if prev else nxt[0][1]
    return tm
def at(spec):
    k, w = spec; s = SENT[k]
    if w == '首': return s['字'][0][1]
    if w == '末': return s['字'][-1][2]
    i = s['字幕'].find(w); assert i >= 0, (k, w, s['字幕']); return timed(s)[i]
# ---- 字幕切成行：标点处断，一行最多约 13 个字 ----
def vis(t): return sum(0.55 if ord(ch) < 128 else 1 for ch in t)
lines = []
for s in T['句']:
    tm = timed(s); txt = s['字幕']; parts = []; cur = ''; st = None
    for i, ch in enumerate(txt):
        if re.match(r'[，。？！、,.?!；：…]', ch):
            if cur.strip(): parts.append((cur.strip(), st))
            cur = ''; st = None; continue
        if st is None: st = tm[i]
        cur += ch
        if vis(cur) >= 13 and i + 1 < len(txt) and not re.match(r'[，。？！、,.?!]', txt[i + 1]) and not (ch.isascii() and txt[i + 1].isascii() and ch != ' '):
            parts.append((cur.strip(), st)); cur = ''; st = None
    if cur.strip(): parts.append((cur.strip(), st))
    for t, st in parts: lines.append(dict(text=t, a=st, 句=s['句'], end=s['字'][-1][2]))
lines.sort(key=lambda l: l['a'])   # 句子调过先后、或一句拆成两半时，按成片里的时间排（12-18）
for i, l in enumerate(lines):
    nxt = lines[i + 1]['a'] if i + 1 < len(lines) else DUR
    l['b'] = nxt if nxt - l['end'] < 0.6 or l['句'] == lines[min(i + 1, len(lines) - 1)]['句'] else l['end'] + 0.25
    l['b'] = min(l['b'], DUR)
# ---- 巨字的时间 ----
G = []
for g in V.get('巨字', []):
    g['tw'] = max(0, at(g['白出']) - 0.15); g['ty'] = at(g['黄出']); g['te'] = min(DUR, at(g['到']) + g.get('多停', 0.2)); G.append(g)
B = []
for b in V.get('B-roll', []):
    if '卡' in b:
        for c in b['卡']: c['t'] = at(c['出']) - 0.05
        b['a'] = min(c['t'] for c in b['卡']); b['b'] = at(b['到']) + 0.1
    else: b['a'] = at(b['从']) - 0.05; b['b'] = at(b['到']) + 0.1
    B.append(b)
for b in B:   # B-roll 在下一处巨字出来之前收掉（12-18：玻璃卡和巨字都在画面上半，叠着很乱）
    for g in G:
        if b['a'] < g['tw'] < b['b']: b['b'] = g['tw']
for g in G:   # 巨字在 B-roll 出来之前收掉（12-17 试出来的：巨字盖到图上很乱）
    for b in B:
        if g['tw'] < b['a'] < g['te']: g['te'] = b['a']
for g in G: assert g['te'] - g['ty'] >= 0.6, '巨字「%s」的黄字只露 %.2f 秒（多半撞上了 B-roll），改 画面.json 里的「黄出」' % (g['黄'], g['te'] - g['ty'])
def in_giant(a, b): return any(a < g['te'] and b > g['tw'] for g in G)
def in_broll(a, b): return any(a < x['b'] and b > x['a'] for x in B)
# ---- 画字幕 ----
def sub_png(text, key, path):
    runs = [(text, 'white')] if not key or key not in text else [(p, '#FFE27A' if p == key else 'white') for p in re.split('(' + re.escape(key) + ')', text, maxsplit=1) if p]
    w = int(sum(SUBF.getlength(t) for t, _ in runs)); img = Image.new('RGBA', (1080, 130), (0, 0, 0, 0)); d = ImageDraw.Draw(img); x = (1080 - w) / 2
    for t, col in runs: d.text((x, 65), t, font=SUBF, fill=col, anchor='lm', stroke_width=6, stroke_fill=(20, 20, 20, 240)); x += SUBF.getlength(t)
    img.save(path)
subs = []
for n, l in enumerate(lines):
    if in_giant(l['a'], l['b']):   # 和巨字撞上：巨字收掉以后这一行还要露 0.5 秒以上，就从巨字收掉时再出；否则这一行不出
        g = max((g for g in G if l['a'] < g['te'] and l['b'] > g['tw']), key=lambda g: g['te'])
        if l['b'] - g['te'] > 0.5 and not in_giant(g['te'] + 0.01, l['b']): l['a'] = g['te']
        else: continue
    p = os.path.join(O, '字幕%03d.png' % n); sub_png(l['text'], V.get('重点', {}).get(str(l['句'])), p); subs.append((l['a'], l['b'], p))
# ---- 画巨字：白字一张、黄字一张，宋体最粗，柔投影 ----
def giant_png(text, size, col, top, path):
    f = ImageFont.truetype(SONG, size, index=0)
    while f.getlength(text) > 960: size -= 4; f = ImageFont.truetype(SONG, size, index=0)
    img = Image.new('RGBA', (1080, 1920), (0, 0, 0, 0)); x = (1080 - f.getlength(text)) / 2
    for blur, alpha, dy in ((2, 190, 0), (8, 180, 4), (30, 150, 0), (60, 90, 0)):
        sh = Image.new('RGBA', img.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).text((x, top + dy), text, font=f, fill=(0, 0, 0, alpha)); img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(blur)))
    ImageDraw.Draw(img).text((x, top), text, font=f, fill=col); img.save(path); return size
for n, g in enumerate(G):
    g['pw'] = os.path.join(O, '巨字%d白.png' % n); g['py'] = os.path.join(O, '巨字%d黄.png' % n)
    giant_png(g['白'], 104, '#FAFAF7', 210, g['pw']); giant_png(g['黄'], 180, '#F8F090', 345, g['py'])   # 推近 1.12 倍时头顶在约 576 像素，大字底边要在它上面
# ---- B-roll：图慢慢推近 ----
def layout(b):   # 玻璃卡的位置模板：标题在左上，左一列、右一列往下排；有照片时照片在左，卡在右。全片一样
    media = any(c.get('图') for c in b['卡']); L = R = 0
    for c in b['卡']:
        if c.get('图'):
            im = Image.open(os.path.join(W, c['图'])); r = min(380 / im.width, 640 / im.height)
            c.update(x=60, y=170, w=int(im.width * r) + 32, h=int(im.height * r) + 32, 媒体=True, 倾=12, 图=os.path.join(W, c['图']))
        elif c.get('位') == '标题': c.update(x=60, y=170, w=600, h=150, 倾=10, 字号=54)
        elif media: c.update(x=490, y=200 + R * 155, w=530, h=130, 倾=-8); R += 1
        elif c.get('位') == '右': c.update(x=580, y=360 + R * 160, w=440, h=135, 倾=-8); R += 1
        else: c.update(x=60, y=360 + L * 160, w=460, h=135, 倾=10); L += 1
    assert R <= 4 and L <= 3, '一组卡太多，会压到人'
for n, b in enumerate(B):
    if '卡' in b:
        layout(b); d = os.path.join(O, '卡%d' % n); os.makedirs(d, exist_ok=True); bg = os.path.join(d, '底.png')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', '%.2f' % ((b['a'] + b['b']) / 2), '-i', os.path.join(W, '剪好.mp4'), '-frames:v', '1', bg], check=True)
        keys = ('x', 'y', 'w', 'h', '字', '英', '图标', '图', '媒体', '倾', '字号')
        json.dump({'底': bg, '卡': [{k: c[k] for k in keys if k in c} for c in b['卡']]}, open(os.path.join(d, '卡.json'), 'w'), ensure_ascii=False)
        subprocess.run([shutil.which('node') or 'node', os.path.join(os.path.dirname(os.path.abspath(__file__)), '玻璃卡.js'), os.path.join(d, '卡.json'), d], check=True)
        full = Image.open(os.path.join(d, '全.png')).convert('RGBA')
        for i, c in enumerate(b['卡']):   # 颜色取「底帧加卡」那张（玻璃后面的模糊是照着真画面算的），透明度取只有这张卡的那张
            a = Image.open(os.path.join(d, '卡%d.png' % i)).getchannel('A'); bb = a.getbbox(); im = full.crop(bb); im.putalpha(a.crop(bb))
            c['png'] = os.path.join(d, '卡%d层.png' % i); im.save(c['png']); c['px'], c['py'] = bb[0], bb[1]
        continue
    d = b['b'] - b['a']; b['clip'] = os.path.join(O, 'B-roll%d.mp4' % n); nf = int(d * FPS) + 2
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-loop', '1', '-i', os.path.join(W, b['图']), '-vf',
                    "scale=1296:2304:force_original_aspect_ratio=increase,crop=1296:2304,zoompan=z='1+0.06*on/%d':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=%d:s=1080x1920:fps=30,format=yuv420p" % (nf, nf),
                    '-frames:v', str(nf), '-c:v', 'h264_videotoolbox', '-b:v', '10M', b['clip']], check=True)
# ---- 轻推近：剪口处 1.0 倍和 1.12 倍来回换，两次之间至少 3 秒；巨字、B-roll 那几秒不换 ----
cuts = []; t = 0
for a, b in T['段']: t += b - a; cuts.append(t)
FX, FY = V.get('脸', [674, 974]); Z = 1.12; sw = [0.0]
for c in cuts[:-1]:
    if c - sw[-1] >= 3.0 and not in_giant(c - 0.3, c + 0.3) and not any(b['a'] - 0.3 < c < b['b'] + 0.3 for b in B): sw.append(c)
sw.append(DUR)
cw, ch = int(1080 / Z) // 2 * 2, int(1920 / Z) // 2 * 2; cx = int(min(max(FX - cw / 2, 0), 1080 - cw)); cy = int(min(max(FY - ch * 0.42, 0), 1920 - ch))
fc = []; lab = []
for n, (a, b) in enumerate(zip(sw, sw[1:])):
    zoomed = n % 2 and not in_giant(a, b) and not in_broll(a, b)   # 玻璃卡后面的模糊是照不推近的画面算的   # 出巨字的那几秒不推近（12-17：推近以后人头往上，巨字压到头发）
    zoom = ',crop=%d:%d:%d:%d,scale=1080:1920' % (cw, ch, cx, cy) if zoomed else ''
    fc.append('[0:v]trim=%.4f:%.4f,setpts=PTS-STARTPTS%s,setsar=1[z%d]' % (a, b, zoom, n)); lab.append('[z%d]' % n)
fc.append(''.join(lab) + 'concat=n=%d:v=1:a=0[base]' % len(lab))
inputs = ['-i', os.path.join(W, '剪好.mp4')]; cur = 'base'; k = 1
for b in B:
    if '卡' in b:   # 一张卡一层：说到那个词时淡入、从下往上滑 40 像素，整组一起淡出
        for c in b['卡']:
            inputs += ['-loop', '1', '-framerate', '30', '-t', '%.3f' % DUR, '-i', c['png']]
            fc.append("[%d:v]format=rgba,fade=t=in:st=%.3f:d=0.3:alpha=1,fade=t=out:st=%.3f:d=0.25:alpha=1[cd%d]" % (k, c['t'], b['b'] - 0.25, k))
            fc.append("[%s][cd%d]overlay=x=%d:y='%d+40*max(0,1-(t-%.3f)/0.3)':enable='between(t,%.3f,%.3f)'[v%d]" % (cur, k, c['px'], c['py'], c['t'], c['t'], b['b'], k)); cur = 'v%d' % k; k += 1
        continue
    inputs += ['-i', b['clip']]; fc.append('[%d:v]setpts=PTS-STARTPTS+%.4f/TB[br%d]' % (k, b['a'], k)); fc.append('[%s][br%d]overlay=0:0:eof_action=pass:enable=\'between(t,%.3f,%.3f)\'[v%d]' % (cur, k, b['a'], b['b'], k)); cur = 'v%d' % k; k += 1
for a, b, p in subs:
    inputs += ['-i', p]; fc.append('[%s][%d:v]overlay=0:1370:enable=\'between(t,%.3f,%.3f)\'[v%d]' % (cur, k, a, b, k)); cur = 'v%d' % k; k += 1
for g in G:
    for p, a in ((g['pw'], g['tw']), (g['py'], g['ty'])):
        inputs += ['-i', p]; fc.append('[%s][%d:v]overlay=0:0:enable=\'between(t,%.3f,%.3f)\'[v%d]' % (cur, k, a, g['te'], k)); cur = 'v%d' % k; k += 1
# ---- 音效 ----
acts = []
for g in G:
    acts.append(dict(action='whoosh', at_sec=round(max(0, g['tw'] - 0.05), 3), duration_sec=0.28, peak_at_sec=round(g['tw'] + 0.2, 3), easing='expo-out', direction='ltr', gain_db=-10, label='巨字白字 ' + g['白']))
    acts.append(dict(action='soft_click', at_sec=round(g['ty'], 3), gain_db=-7, label='巨字黄字 ' + g['黄']))
for b in B:
    for c in b.get('卡', []): acts.append(dict(action='whoosh', at_sec=round(max(0, c['t'] - 0.1), 3), duration_sec=0.25, peak_at_sec=round(c['t'] + 0.12, 3), easing='expo-out', direction='ltr', gain_db=-15, label='玻璃卡 ' + c.get('字', '照片')))
for b in B:
    if '卡' in b: continue
    acts.append(dict(action='whoosh', at_sec=round(max(0, b['a'] - 0.15), 3), duration_sec=0.3, peak_at_sec=round(b['a'] + 0.1, 3), easing='expo-out', direction='rtl', gain_db=-12, label='B-roll ' + b['图']))
json.dump(dict(duration_sec=round(DUR, 3), seed=42, actions=acts), open(os.path.join(O, '音效.json'), 'w'), ensure_ascii=False, indent=1)
SFX = os.environ.get('SFX_RENDER') or os.path.expanduser('~/.claude/skills/shouzhuo-sfx/scripts/render_sfx.py')   # 音效渲染器，可选
if os.path.exists(SFX):
    subprocess.run([sys.executable, SFX, os.path.join(O, '音效.json'), '--out', os.path.join(O, '音效.wav')], check=True, capture_output=True)
    inputs += ['-i', os.path.join(O, '音效.wav')]
    fc.append('[0:a][%d:a]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11[a]' % k)
else:
    print('没装音效渲染器（SFX_RENDER），这一版不配音效')
    fc.append('[0:a]loudnorm=I=-16:TP=-1.5:LRA=11[a]')
open(os.path.join(O, '出片.filter'), 'w').write(';\n'.join(fc))
out = os.path.join(W, '成片.mp4')
subprocess.run(['ffmpeg', '-v', 'error', '-y'] + inputs + ['-/filter_complex', os.path.join(O, '出片.filter'), '-map', '[%s]' % cur, '-map', '[a]', '-r', '30',
                '-c:v', 'h264_videotoolbox', '-b:v', '12M', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], check=True)
# ---- 自己检查：每处巨字那一刻找脸，头顶（脸框上沿再往上 0.4 个脸高）要在黄字底边下面 ----
FB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'bin', 'facebox')   # setup.sh 编出来的
for g in G:
    fr = os.path.join(O, '查脸.png'); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', '%.2f' % ((g['ty'] + g['te']) / 2), '-i', os.path.join(W, '剪好.mp4'), '-frames:v', '1', fr], check=True)
    faces = json.loads(subprocess.run([FB, fr], capture_output=True, text=True).stdout or '[{}]')[0].get('faces', [])
    if not faces: print('  !! 巨字「%s」那一刻没找到脸，要人看一眼' % g['黄']); continue
    x, y, w, h = faces[0][:4]; head = y - 0.4 * h; g['头顶'] = head
    if head < 345 + 200: print('  !! 巨字「%s」压到头了：头顶约在 %d 像素，黄字底边约 545 像素' % (g['黄'], head))
print('字幕 %d 行，巨字 %d 处，B-roll %d 处，推近换了 %d 次；写好 %s' % (len(subs), len(G), len(B), len(sw) - 2, out))
for g in G: print('  巨字 %.2f–%.2f 秒（黄字 %.2f）%s / %s' % (g['tw'], g['te'], g['ty'], g['白'], g['黄']))
for b in B: print('  B-roll %.2f–%.2f 秒 %s' % (b['a'], b['b'], '、'.join(c.get('字', '照片') for c in b['卡']) if '卡' in b else b['图']))
