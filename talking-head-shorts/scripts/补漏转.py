# 第一步之二：Whisper 整条转的时候会漏掉一些话（试过的一条：「它把它变成一首歌以后」整句没转出来，声音里有、字幕里没有）。
# 找字和字之间超过 0.7 秒、里面却有 0.4 秒以上人声的空档，单独再转一遍，转出来的每一段算新的一句，句号接着往后编，按时间插进去。
# 用法：uv run --python 3.12 --with mlx-whisper --with zhconv --with numpy --with soundfile python -I 补漏转.py <工作文件夹>
import sys, os, json, glob, numpy as np, soundfile as sf, mlx_whisper, zhconv
PROMPT = '嗯，就是，那个，然后呢，呃，我觉得就是，那个，就是说，嗯，对对对，然后，就是，这个。'  # 见 转文字.py
W = sys.argv[1]; P = os.path.join(W, '字词.json'); J = json.load(open(P)); ws = J['字词']
y, sr = sf.read(os.path.join(W, '声音16k.wav')); hop = sr // 100
db = 20 * np.log10(np.sqrt(np.convolve(y ** 2, np.ones(hop * 2) / (hop * 2), 'same'))[::hop] + 1e-9); TH = np.percentile(db, 10) + 15
M = os.environ.get('WHISPER_MODEL', 'mlx-community/whisper-large-v3-turbo')   # 本地模型文件夹或 Hugging Face 名字；第一次会下载约 1.6 GB
nxt = max(w['句'] for w in ws) + 1; add = []
edges = [0.0] + [x for w in ws for x in (w['s'], w['e'])] + [len(y) / sr]
gaps = [(edges[i], edges[i + 1]) for i in range(0, len(edges) - 1, 2) if edges[i + 1] - edges[i] >= 0.7]
for a, b in gaps:
    if (db[int(a * 100):int(b * 100)] >= TH).sum() < 40: continue
    x = y[int(max(0, a - 0.05) * sr):int((b + 0.05) * sr)].astype(np.float32)
    r = mlx_whisper.transcribe(x, path_or_hf_repo=M, language='zh', word_timestamps=True, condition_on_previous_text=False, temperature=0.0,
                               initial_prompt=PROMPT)
    for seg in r['segments']:
        new = [dict(t=zhconv.convert(w['word'], 'zh-cn').strip(), s=round(w['start'] + a - 0.05, 3), e=round(w['end'] + a - 0.05, 3), 句=nxt) for w in seg.get('words', [])]
        new = [w for w in new if w['t'] and a - 0.1 <= w['s'] and w['e'] <= b + 0.1]
        if new: add += new; print('补上第 %d 句 %.2f–%.2f：%s' % (nxt, new[0]['s'], new[-1]['e'], ''.join(w['t'] for w in new))); nxt += 1
ws = sorted(ws + add, key=lambda w: w['s'])
for i, w in enumerate(ws): w['i'] = i
J['字词'] = ws; json.dump(J, open(P, 'w'), ensure_ascii=False, indent=0)
S = {}
for w in ws: S.setdefault(w['句'], []).append(w)
open(os.path.join(W, '逐句稿.txt'), 'w').write(''.join('%d｜%.2f–%.2f｜%s\n' % (k, v[0]['s'], v[-1]['e'], ''.join(x['t'] for x in v)) for k, v in sorted(S.items(), key=lambda kv: kv[1][0]['s'])))
print('补了', len(set(w['句'] for w in add)), '句')
