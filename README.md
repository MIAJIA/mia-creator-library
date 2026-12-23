# Mia Creator Library

做内容用的 Claude Code skills，公开版。作者在自己的小红书账号上实际用过以后，去掉私人信息整理出来。
*Claude Code skills for making short-form content (Chinese-first). Cleaned public versions of skills the author uses daily.*

版本 v0.1.1（2026-12-23）

| skill | 做什么 | 要什么 |
|---|---|---|
| [talking-head-shorts](talking-head-shorts/SKILL.md) | 把一条手机录的口播剪成 1–3 分钟竖版短视频：去口水词、删旁人提问、字幕黄字重点词、宋体巨字、玻璃卡 B-roll、剪口推近 | Apple 芯片的 Mac；ffmpeg、node、uv、Xcode 命令行工具、Google Chrome；先跑一次 `setup.sh` |
| [xiaohongshu-reverse-engineering](xiaohongshu-reverse-engineering/SKILL.md) | 标题和首图定之前，只读地查小红书：谁在看、挂什么标签、近 30 天点赞最多的写法，给出标题、首图大字、标签、描述的候选 | Claude in Chrome 浏览器扩展、你自己登录着的小红书。**有被平台标记的风险，先读 SKILL.md 开头那段** |

两个可以接着用：口播剪完，交给网感 skill 起标题和首图大字。

## 怎么装

**用 Claude Code（推荐）**：在终端里跑

```bash
claude plugin marketplace add MIAJIA/mia-creator-library
claude plugin install talking-head-shorts@mia-creator-library
claude plugin install xiaohongshu-reverse-engineering@mia-creator-library
```

装好以后，第一次剪口播时 Claude 会照 SKILL.md 先跑一次 `setup.sh`（编三个本机小工具、装 puppeteer-core）。

**用 Codex**：把两个文件夹复制到 `~/.agents/skills/`。**用 Cursor**：放进项目里的 `.cursor/skills/`。也可以直接复制到 `~/.claude/skills/`：

```bash
git clone https://github.com/MIAJIA/mia-creator-library.git
cp -R mia-creator-library/talking-head-shorts mia-creator-library/xiaohongshu-reverse-engineering ~/.claude/skills/
~/.claude/skills/talking-head-shorts/setup.sh
```

然后说「帮我把这条口播剪成短视频」，或者「这条小红书的标题和首图怎么起，帮我调研一下」。

给 coding agent 的说明在 [AGENTS.md](AGENTS.md)（Claude Code 通过 CLAUDE.md 读到它）。

## 没带进来的

- 口播的音效：`出片.py` 会配 whoosh 和 click，但音效渲染器不在这个仓库里。不设 `SFX_RENDER` 就不配音效，其余照常。
- 发布到小红书的那一步：作者用的发布 skill 里全是自己账号的设置，没公开。

## License

MIT
