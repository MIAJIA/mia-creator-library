# 第三步：照 清理.json 把录像剪好，出 剪好.mp4（竖版原画面、声音接缝淡入淡出）和 时间表.json（每句留下的字在成片里的时间）。
# 用法：uv run --python 3.12 --with numpy --with soundfile --with mlx-whisper --with pypinyin python -I 切.py <工作文件夹> [--只算]
# 切点不照 Whisper 的字时间直接切（量过一期播客：字头平均早 0.1 秒，前一个字的尾巴会漏进来）：
#   每一段的头尾在附近找声音最小的地方下刀，不越过前后被删的字的中点；
#   一句里只划掉几个字的地方（例：「⟦然后⟧我就给你一个」），只看音量会把「然后」留下（试出来的），
#   所以：在附近找几个声音最小的点当候选，每个候选切出来用 Whisper 转成文字，挑和该留的字拼音最像的；
#   段里超过 0.35 秒的停顿压到 0.24 秒（头尾各留 0.12 秒），段的头尾静音只留 0.08 秒。
import sys, os, json, re, subprocess, numpy as np, soundfile as sf
W = sys.argv[1]; J = json.load(open(os.path.join(W, '字词.json'))); src = J['录像']; words = J['字词']
C = json.load(open(os.path.join(W, '清理.json'))); items = {x['句']: x for x in C['句']}
# ---- 每个字的时间：一个字词里有几个字就平分 ----
chars = []
for w in words:
    t = w['t']; n = len(t)
    for j, ch in enumerate(t):
        chars.append(dict(ch=ch, s=w['s'] + (w['e'] - w['s']) * j / n, e=w['s'] + (w['e'] - w['s']) * (j + 1) / n, 句=w['句']))
by = {}
for i, c in enumerate(chars): by.setdefault(c['句'], []).append(i)
keep = [True] * len(chars); err = []
for k, idx in by.items():
    it = items.get(k); orig = ''.join(chars[i]['ch'] for i in idx)
    if not it: continue
    if '删' in it:
        for i in idx: keep[i] = False
        continue
    m = it['marked']
    if m.replace('⟦', '').replace('⟧', '') != orig: err.append('第 %d 句 marked 去掉⟦⟧以后和原话不一样：\n  原话 %s\n  标的 %s' % (k, orig, m)); continue
    inside = False; p = 0
    for ch in m:
        if ch == '⟦': inside = True
        elif ch == '⟧': inside = False
        else: keep[idx[p]] = not inside; p += 1
if err: print('\n'.join(err)); sys.exit(1)
# ---- 句子的先后（讲给谁、有什么好处的结论句挪到开头当承诺）----
# 清理.json 里写 "顺序": ["0前", [101, 117], "0后", [1, 91]]：一项是一句（拆开的句子写「前」「后」），或 [从哪句, 到哪句]（按录音里的先后，含两头）。
# 要拆开的句子写 "拆": "我最近发现一个特别邪修的"（原话里这几个字以前算「前」，以后算「后」）。没写 顺序 就照录音的先后。
key = []
for k, idx in by.items():
    cut = None
    if items.get(k, {}).get('拆'):
        orig = ''.join(chars[i]['ch'] for i in idx); q = orig.find(items[k]['拆'])
        if q < 0: print('第 %d 句的「拆」在原话里找不到' % k); sys.exit(1)
        cut = q + len(items[k]['拆'])
    for p, i in enumerate(idx): chars[i]['键'] = str(k) if cut is None else '%d%s' % (k, '前' if p < cut else '后')
keys = []
for c in chars:
    if c['键'] not in keys: keys.append(c['键'])
order = C.get('顺序') or [[keys[0], keys[-1]]]
pos = {kk: n for n, kk in enumerate(keys)}
def kpos(v):
    v = str(v)
    if v in pos: return pos[v]
    if v + '前' in pos: return pos[v + '前']
    print('顺序里的「%s」不是一句' % v); sys.exit(1)
def kpos_end(v):
    v = str(v); return pos[v] if v in pos else pos[v + '后']
blkof = {}
for n, e in enumerate(order):
    span = range(kpos(e[0]), kpos_end(e[1]) + 1) if isinstance(e, list) else [kpos(e)]
    for q in span:
        if keys[q] in blkof: print('「%s」在顺序里出现了两次' % keys[q]); sys.exit(1)
        blkof[keys[q]] = n
miss = sorted({c['键'] for i, c in enumerate(chars) if keep[i] and not re.match(r'[，。？！、,.?!；：:…\s]', c['ch']) and c['键'] not in blkof})
if miss: print('这几句留着字、却没写进顺序：', miss); sys.exit(1)
blk = [blkof.get(c['键'], -1) for c in chars]
isp = lambda ch: bool(re.match(r'[，。？！、,.?!；：:…\s]', ch))
# ---- 声音的音量，每 10 毫秒一格 ----
x, sr = sf.read(os.path.join(W, '声音48k.wav')); hop = sr // 100
db = 20 * np.log10(np.sqrt(np.convolve(x ** 2, np.ones(hop * 2) / (hop * 2), 'same'))[::hop] + 1e-9)
TH = np.percentile(db, 10) + 12
# 主讲离手机远、声音小时（试过的一条：说话时四分之一的时间低于 -43 dB，原来的线在 -37 dB），
# 上面那条线会把句尾轻的字当成停顿剪掉。改成不高于「字和字之间空档的中位音量 + 4 dB」。
_gap = np.ones(len(db), bool)
for _c in chars: _gap[int(_c['s'] * 100):int(_c['e'] * 100) + 1] = False
if _gap.sum() > 100: TH = min(TH, float(np.percentile(db[_gap], 50)) + 4)
print('停顿线 %.1f dB' % TH)
def quiet(a, b):
    a, b = max(0, int(a * 100)), min(len(db) - 1, int(b * 100)); return (a + int(np.argmin(db[a:b + 1]))) / 100 if b > a else a / 100
# ---- 一句里划掉几个字的地方：候选切点逐个转文字来挑 ----
import glob, mlx_whisper
from pypinyin import lazy_pinyin
MODEL = os.environ.get('WHISPER_MODEL', 'mlx-community/whisper-large-v3-turbo')   # 本地模型文件夹或 Hugging Face 名字；第一次会下载约 1.6 GB
import soundfile as _sf; y16, _ = _sf.read(os.path.join(W, '声音16k.wav')); y16 = y16.astype(np.float32)
def py(t): return [q for q in lazy_pinyin(re.sub(r'[^\w]', '', t.lower())) if q]
def lev(a, b):
    p = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        q = [i]
        for j, cb in enumerate(b, 1): q.append(min(p[j] + 1, q[-1] + 1, p[j - 1] + (ca != cb)))
        p = q
    return p[-1]
def asr(a, b):
    z = y16[max(0, int(a * 16000)):int(b * 16000)].copy()
    if len(z) < 800: return ''
    f = 160; z[:f] *= np.linspace(0, 1, f); z[-f:] *= np.linspace(1, 0, f)
    z = np.concatenate([np.zeros(5000, np.float32), z, np.zeros(5000, np.float32)])
    return mlx_whisper.transcribe(z, path_or_hf_repo=MODEL, language='zh', condition_on_previous_text=False, temperature=0.0, verbose=None)['text']
def minima(a, b):
    i0, i1 = max(1, int(a * 100)), min(len(db) - 2, int(b * 100)); out = []
    for i in range(i0, i1 + 1):
        if db[i] <= db[i - 1] and db[i] <= db[i + 1] and (not out or i - out[-1] >= 4): out.append(i)
    return [i / 100 for i in out]
def refine_start(a, b, lo):
    s = chars[a]['s']; want = ''.join(c['ch'] for c in chars[a:b + 1] if c['s'] < s + 1.8)
    cands = sorted(set([round(s - 0.05, 2)] + [c for c in minima(max(lo, s - 0.4), s + 0.35)]))
    sc = [(lev(py(asr(c, s + 1.8)), py(want)), abs(c - (s + 0.1)), c) for c in cands]
    return min(sc)[2]
def refine_end(a, b, hi):
    e = chars[b]['e']; want = ''.join(c['ch'] for c in chars[a:b + 1] if c['e'] > e - 1.8)
    cands = sorted(set([round(e + 0.08, 2)] + [c for c in minima(e - 0.35, min(hi, e + 0.4))]))
    sc = [(lev(py(asr(e - 1.8, c)), py(want)), abs(c - (e + 0.06)), c) for c in cands]
    return min(sc)[2]
same = lambda i, j: 0 <= i < len(chars) and 0 <= j < len(chars) and chars[i]['句'] == chars[j]['句']
# ---- 连着留下的字并成一段 ----
runs = []; i = 0
while i < len(chars):
    if not keep[i] or isp(chars[i]['ch']): i += 1; continue
    j = i
    while j + 1 < len(chars) and keep[j + 1] and blk[j + 1] == blk[i]: j += 1
    while isp(chars[j]['ch']): j -= 1
    runs.append((i, j)); i = j + 1
pieces = []
for a, b in runs:
    s, e = chars[a]['s'], chars[b]['e']
    cp = a > 0 and (not keep[a - 1] or blk[a - 1] != blk[a]); cn = b + 1 < len(chars) and (not keep[b + 1] or blk[b + 1] != blk[b])
    lo = (chars[a - 1]['s'] + chars[a - 1]['e']) / 2 if cp else s - 0.4
    hi = (chars[b + 1]['s'] + chars[b + 1]['e']) / 2 if cn else e + 0.4
    s1 = refine_start(a, b, lo) if same(a - 1, a) and cp else quiet(max(lo, s - 0.15), s + 0.12)
    e1 = refine_end(a, b, hi) if same(b, b + 1) and cn else quiet(e - 0.05, min(hi, e + 0.25))
    # 清理.json 里某一句写了「起」「止」（秒）：这一段从这一句开头起、或在这一句结尾止时，照手动定的切
    ia, ib = items.get(chars[a]['句'], {}), items.get(chars[b]['句'], {})
    if '起' in ia and all(not keep[i] or isp(chars[i]['ch']) for i in by[chars[a]['句']] if i < a): s1 = ia['起']
    if '止' in ib and all(not keep[i] or isp(chars[i]['ch']) for i in by[chars[b]['句']] if i > b): e1 = ib['止']
    f = np.arange(int(s1 * 100), int(e1 * 100)); ok = np.ones(len(f), bool); run = []
    for j, fr in enumerate(list(f) + [None]):
        if fr is not None and db[fr] < TH: run.append(j); continue
        if len(run) > 35: ok[run[12:len(run) - 12]] = False
        run = []
    loud = np.where(db[f] >= TH)[0]
    if len(loud):
        if '起' not in ia: ok[:max(0, loud[0] - 8)] = False
        if '止' not in ib: ok[loud[-1] + 9:] = False
    j = 0
    while j < len(f):
        if ok[j]:
            k = j
            while k < len(f) and ok[k]: k += 1
            pieces.append([f[j] / 100, (f[k - 1] + 1) / 100, a, b]); j = k
        else: j += 1
pieces = [p for p in pieces if p[1] - p[0] >= 0.05]
pieces.sort(key=lambda p: (blk[p[2]], p[0]))
# ---- 成片里的时间 ----
t = 0; for_pc = []
for p in pieces: for_pc.append(t); t += p[1] - p[0]
def newt(sec):
    for p, t0 in zip(pieces, for_pc):
        if p[0] <= sec <= p[1]: return t0 + sec - p[0]
    best = min(zip(pieces, for_pc), key=lambda q: min(abs(q[0][0] - sec), abs(q[0][1] - sec)))
    return best[1] + (0 if abs(best[0][0] - sec) < abs(best[0][1] - sec) else best[0][1] - best[0][0])
sent = []
for k, idx in sorted(by.items(), key=lambda kv: min([newt(chars[i]['s'] + 0.08) for i in kv[1] if keep[i] and not isp(chars[i]['ch'])] or [1e9])):
    kept = [i for i in idx if keep[i] and not isp(chars[i]['ch'])]
    if not kept: continue
    it = items.get(k, {}); text = it.get('字幕') if '字幕' in it else ''.join(chars[i]['ch'] for i in idx)
    if not text: continue
    sent.append(dict(句=k, 字幕=text, 字=[[chars[i]['ch'], round(newt(chars[i]['s'] + 0.08), 3), round(newt(chars[i]['e']), 3)] for i in kept]))
json.dump(dict(总长=round(t, 3), 段=[[round(p[0], 3), round(p[1], 3)] for p in pieces], 句=sent), open(os.path.join(W, '时间表.json'), 'w'), ensure_ascii=False, indent=0)
print('留下 %d 段声音，成片 %.1f 秒（原来 %.1f 秒）' % (len(pieces), t, len(x) / sr))
if '--只算' in sys.argv: sys.exit()
# ---- 剪：画面和声音一起切，声音每段头尾淡入淡出 8 毫秒 ----
fc = []; lab = []
for n, (a, b, *_) in enumerate(pieces):
    fc.append('[0:v]trim=%.3f:%.3f,setpts=PTS-STARTPTS[v%d];[0:a]atrim=%.3f:%.3f,asetpts=PTS-STARTPTS,afade=t=in:d=0.008,afade=t=out:st=%.3f:d=0.008[a%d]' % (a, b, n, a, b, max(0, b - a - 0.008), n))
    lab.append('[v%d][a%d]' % (n, n))
fc.append(''.join(lab) + 'concat=n=%d:v=1:a=1[v][a]' % len(pieces))
open(os.path.join(W, '切.filter'), 'w').write(';'.join(fc))
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-/filter_complex', os.path.join(W, '切.filter'), '-map', '[v]', '-map', '[a]',
                '-r', '30', '-c:v', 'h264_videotoolbox', '-b:v', '14M', '-c:a', 'aac', '-b:a', '192k', os.path.join(W, '剪好.mp4')], check=True)
print('写好', os.path.join(W, '剪好.mp4'))
