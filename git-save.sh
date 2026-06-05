#!/bin/bash
# 手动存档 - ./git-save.sh "描述"
cd "$(dirname "$0")"
DESC="${1:-auto save $(date '+%Y-%m-%d %H:%M:%S')}"
git add -A
if ! git diff --cached --quiet; then
    git commit -m "$DESC" --quiet
    echo "✅ 已存档: $DESC"
    echo "   commit: $(git rev-parse --short HEAD)"
else
    echo "⚪ 无改动，跳过"
fi
