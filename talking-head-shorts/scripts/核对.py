# 第三步之二：把 剪好.mp4 的声音再转一遍文字，和 时间表.json 里应该留下的字比（按拼音比，不怕同音错字），列出对不上的地方。
# 用法：uv run --python 3.12 --with mlx-whisper --with pypinyin --with zhconv python -I 核对.py <工作文件夹>
# 对不上的地方多半是：切进了前后被删的字的半个音，或者切掉了留下的字的头尾。交出成片之前要过这一步。
import sys, os, json, glob, re, subprocess, difflib
import mlx_whisper, zhconv
from pypinyin import lazy_pinyin
W = sys.argv[1]; T = json.load(open(os.path.join(W, '时间表.json')))
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(W, '剪好.mp4'), '-ac', '1', '-ar', '16000', os.path.join(W, '剪好16k.wav')], check=True)
MODEL = os.environ.get('WHISPER_MODEL', 'mlx-community/whisper-large-v3-turbo')   # 本地模型文件夹或 Hugging Face 名字；第一次会下载约 1.6 GB
r = mlx_whisper.transcribe(os.path.join(W, '剪好16k.wav'), path_or_hf_repo=MODEL, language='zh', word_timestamps=True, condition_on_previous_text=False,
                           initial_prompt='以下是普通话口语，中间夹着英文词，用简体中文和标点。')
heard = [(zhconv.convert(w['word'], 'zh-cn').strip(), w['start']) for s in r['segments'] for w in s.get('words', [])]
def py(t): return [p for p in lazy_pinyin(re.sub(r'[^\w]', '', t.lower())) if p]
H = []; Ht = []
for t, s in heard:
    for p in py(t): H.append(p); Ht.append(s)
E = []; Et = []; Ec = []
for s in T['句']:
    for ch, a, b in s['字']:
        for p in py(ch): E.append(p); Et.append(a); Ec.append(ch)
sm = difflib.SequenceMatcher(None, E, H, autojunk=False); bad = []
for op, a1, a2, b1, b2 in sm.get_opcodes():
    if op == 'equal': continue
    t = Et[a1] if a1 < len(Et) else Ht[b1]
    bad.append('%6.2f 秒  应该是「%s」  听到的是「%s」' % (t, ''.join(Ec[a1:a2]) or '（没有）', ' '.join(H[b1:b2]) or '（没有）'))
print('应该留 %d 个音，转出来 %d 个，一样的占 %.0f%%' % (len(E), len(H), 100 * sm.ratio()))
print('\n'.join(bad) if bad else '全部对上')
