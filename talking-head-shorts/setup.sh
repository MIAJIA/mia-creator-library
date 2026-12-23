#!/bin/bash
# 装一次就行：编三个本机小工具（找脸、抠人、抠主体，用苹果自带的 Vision），装画玻璃卡用的 puppeteer-core。
# 要求：Apple 芯片的 Mac（mlx-whisper 只能在 Apple 芯片上跑）、Xcode 命令行工具、Homebrew 的 ffmpeg、node、uv、Google Chrome。
set -e
cd "$(dirname "$0")"
for t in ffmpeg node npm uv swiftc; do command -v $t >/dev/null || { echo "缺 $t：先装上（ffmpeg/node/uv 用 brew install，swiftc 用 xcode-select --install）"; exit 1; }; done
[ "$(uname -m)" = arm64 ] || echo "提醒：这台不是 Apple 芯片，mlx-whisper 跑不了"
mkdir -p bin
for t in facebox personcut subjectcut; do swiftc -O tools/$t.swift -o bin/$t; echo "编好 bin/$t"; done
npm install --silent --no-audit --no-fund puppeteer-core@23
[ -x "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" ] || echo "提醒：没找到 Google Chrome，画玻璃卡要用它；装在别处就设 CHROME_PATH"
echo "装好了。"
