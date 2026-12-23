# 第二步之一：口播里常有旁边的人插话、提问（例：一个人讲，拍摄的人在镜头外问「我有一个问题」）。按声纹把每一句分给两个人。
# 做法：每句算一个声纹（resemblyzer，本机跑），分成两堆；说话总时长多的那一堆是主讲。另记每句的音高中位数，只用来写「男声/女声」。
# 12-17 试过只看音高：主讲的男声讲兴奋了会到 200 Hz 以上，十几句被分错；声纹把它们都分对了。左右声道的音量差分不出人。
# 用法：uv run --python 3.12 --with resemblyzer --with "setuptools<70" --with librosa --with scikit-learn --with numpy --with soundfile python -I 分说话人.py <工作文件夹>
# 写进 字词.json 每个字词的「说话人」（主讲 / 旁人 / 混 / ?；「混」是整句像主讲、但逐段看有三成以上像旁人，多半是两个人叠着说），逐句稿.txt 每行加上「主讲 +0.21」这样的标（数越大越像主讲，|数| < 0.08 或太短的句子写 ?，交给 Claude 按上下文判断）。
import sys, os, json, numpy as np, soundfile as sf, librosa
from resemblyzer import VoiceEncoder
from sklearn.cluster import KMeans
W = sys.argv[1]; P = os.path.join(W, '字词.json'); J = json.load(open(P)); ws = J['字词']
y, sr = sf.read(os.path.join(W, '声音16k.wav')); y = y.astype(np.float32)
S = {}
for w in ws: S.setdefault(w['句'], []).append(w)
enc = VoiceEncoder(verbose=False); emb = {}; dur = {}
for k, v in S.items():
    a, b = int(v[0]['s'] * sr), int(v[-1]['e'] * sr); dur[k] = (b - a) / sr
    if b - a > sr * 0.6: emb[k] = enc.embed_utterance(y[a:b])
ks = sorted(emb); X = np.array([emb[k] for k in ks]); lab = KMeans(2, n_init=10, random_state=0).fit_predict(X)
tot = [sum(dur[k] for k, l in zip(ks, lab) if l == c) for c in (0, 1)]; main = int(np.argmax(tot))
cm = X[lab == main].mean(0); co = X[lab != main].mean(0)
f0, vf, _ = librosa.pyin(y, fmin=70, fmax=400, sr=sr, frame_length=1024, hop_length=160); t = np.arange(len(f0)) * 160 / sr
# 逐段再看一遍：每 0.2 秒取 0.6 秒算声纹，记下这一句里有几成像旁人（12-17：两个人叠着说的句子，整句平均会被分给主讲）
hop = sr // 100; db = 20 * np.log10(np.sqrt(np.convolve(y ** 2, np.ones(hop * 2) / (hop * 2), 'same'))[::hop] + 1e-9); TH = np.percentile(db, 10) + 15
win = []
tt = 0.0
while tt + 0.6 <= len(y) / sr:
    if db[int((tt + 0.3) * 100)] >= TH:
        z = enc.embed_utterance(y[int(tt * sr):int((tt + 0.6) * sr)]); win.append((tt + 0.3, float(z @ cm - z @ co)))
    tt += 0.2
win = np.array(win)
info = {}
for k, v in S.items():
    m = (t >= v[0]['s']) & (t <= v[-1]['e']) & vf & ~np.isnan(f0); hz = float(np.median(f0[m])) if m.sum() >= 15 else None
    d = float(emb[k] @ cm - emb[k] @ co) if k in emb else None
    wm = win[(win[:, 0] >= v[0]['s']) & (win[:, 0] <= v[-1]['e'])] if len(win) else win
    other = float((wm[:, 1] < -0.05).mean()) if len(wm) else None
    who = '?' if d is None or abs(d) < 0.08 else ('主讲' if d > 0 else '旁人')
    if who == '主讲' and other is not None and other >= 0.3: who = '混'
    info[k] = dict(d=d, hz=hz, who=who, other=other)
for w in ws: w['说话人'] = info[w['句']]['who']
json.dump(J, open(P, 'w'), ensure_ascii=False, indent=0)
lines = []
for k, v in sorted(S.items(), key=lambda kv: kv[1][0]['s']):
    o = info[k]; tag = '%s %s%s' % (o['who'], '%+.2f' % o['d'] if o['d'] is not None else '短', ' 旁人%d成' % round(o['other'] * 10) if o['other'] else '')
    lines.append('%d｜%s｜%.2f–%.2f｜%s' % (k, tag, v[0]['s'], v[-1]['e'], ''.join(x['t'] for x in v)))
open(os.path.join(W, '逐句稿.txt'), 'w').write('\n'.join(lines) + '\n')
hm = np.median([o['hz'] for k, o in info.items() if o['who'] == '主讲' and o['hz']]); ho = np.median([o['hz'] for k, o in info.items() if o['who'] == '旁人' and o['hz']])
from collections import Counter
c = Counter(o['who'] for o in info.values())
print('主讲 %d 句（音高中位 %.0f Hz，%s声），旁人 %d 句（%.0f Hz，%s声），叠着说的 %d 句，分不清 %d 句' % (c['主讲'], hm, '男' if hm < 165 else '女', c['旁人'], ho, '男' if ho < 165 else '女', c['混'], c['?']))
