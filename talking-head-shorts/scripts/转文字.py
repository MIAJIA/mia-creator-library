# 第一步：抽声音，用本机 Whisper 转成文字，并给每个字词记起止时间。
# 用法：uv run --python 3.12 --with mlx-whisper --with zhconv --with numpy python -I 转文字.py <录像> <工作文件夹>
# 写出：工作文件夹/声音48k.wav、声音16k.wav、字词.json（每个字词 i、t、s、e、句）、逐句稿.txt（给 Claude 读的，一行一句，行首是句号和起止秒）。
# Whisper 记的字头平均早约 0.1 秒（量过一期播客），这里不改，切的时候再对。
import sys, os, json, subprocess, glob, re
import mlx_whisper, zhconv
# 提示里放满口水词，Whisper 才会照原样转出「就是」「然后」「呃」（12-17 试的：用普通的提示，它会自己省掉这些词，稿子里没有就没法划掉）
PROMPT = '嗯，就是，那个，然后呢，呃，我觉得就是，那个，就是说，嗯，对对对，然后，就是，这个。'
src, W = sys.argv[1], sys.argv[2]; os.makedirs(W, exist_ok=True)
for sr, name in ((48000, '声音48k.wav'), (16000, '声音16k.wav')):
    p = os.path.join(W, name)
    if not os.path.exists(p):
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-map', '0:a:0', '-ac', '1', '-ar', str(sr), p], check=True)
MODEL = os.environ.get('WHISPER_MODEL', 'mlx-community/whisper-large-v3-turbo')   # 本地模型文件夹或 Hugging Face 名字；第一次会下载约 1.6 GB
r = mlx_whisper.transcribe(os.path.join(W, '声音16k.wav'), path_or_hf_repo=MODEL, language='zh', word_timestamps=True,
                           condition_on_previous_text=False, hallucination_silence_threshold=2,
                           initial_prompt=PROMPT)
words = []; lines = []
for k, seg in enumerate(r['segments']):
    a = len(words)
    for w in seg.get('words', []):
        t = zhconv.convert(w['word'], 'zh-cn').strip()
        if t: words.append(dict(i=len(words), t=t, s=round(w['start'], 3), e=round(w['end'], 3), 句=len(lines)))
    if len(words) > a:
        lines.append('%d｜%.2f–%.2f｜%s' % (len(lines), words[a]['s'], words[-1]['e'], ''.join(x['t'] if not re.match(r'^[A-Za-z0-9]', x['t']) or not words[j-1:j] else x['t'] for j, x in enumerate(words[a:], a))))
json.dump(dict(录像=os.path.abspath(src), 字词=words), open(os.path.join(W, '字词.json'), 'w'), ensure_ascii=False, indent=0)
open(os.path.join(W, '逐句稿.txt'), 'w').write('\n'.join(lines) + '\n')
print(len(lines), '句，', len(words), '个字词；最后一个字在', words[-1]['e'], '秒')
