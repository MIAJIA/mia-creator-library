# 给 coding agent 看的说明（Mia Creator Library）

这个仓库是两个 Agent Skills（每个文件夹里一个 `SKILL.md`），不是一个要编译的项目。

## 两个 skill 各管什么

| skill | 用户说什么时用 | 第一次用之前 |
|---|---|---|
| `talking-head-shorts/` | 「把这条口播剪成短视频」「去口水词」「加字幕、加巨字」 | 跑一次 `talking-head-shorts/setup.sh`（要 Apple 芯片的 Mac、ffmpeg、node、uv、Xcode 命令行工具、Google Chrome） |
| `xiaohongshu-reverse-engineering/` | 「这条小红书的标题和首图怎么起」「查一下小红书上什么火」 | 要有 Claude in Chrome 这类能操作浏览器的工具 |

用之前完整读一遍那个 skill 的 `SKILL.md`，照它做。

## 装到哪里

- Claude Code：`claude plugin marketplace add MIAJIA/mia-creator-library`，再 `claude plugin install talking-head-shorts@mia-creator-library`（网感 skill 同理）。或者把文件夹复制到 `~/.claude/skills/`。
- Codex：把文件夹复制到 `~/.agents/skills/`。
- Cursor：放进项目里的 `.cursor/skills/` 或 `.agents/skills/`。

## 必须先跟用户说的

- `xiaohongshu-reverse-engineering` 会在**用户自己登录着小红书的 Chrome** 里自动搜索、滚动、点开笔记。全程只读，但平台能认出浏览器扩展，有被标记的风险。开始前把这一点告诉用户，等用户同意再做；遇到验证码或「限制访问」就停，不绕过。
- `talking-head-shorts` 不动原录像，工作文件另建文件夹。

## 改这个仓库时

- 不写真人姓名、账号名、本机绝对路径进任何文件。
- 改了脚本，在本机用一条真实录像跑一遍 `出片.py` 再提交；改了 `SKILL.md` 的做法，同步升 `.claude-plugin/marketplace.json` 和 README 里的版本号。
