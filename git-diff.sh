#!/bin/bash
# 查看未提交改动 - ./git-diff.sh
cd "$(dirname "$0")"
echo "📝 未提交的改动:"
echo "─────────────────────────────────────"
git status --short
echo "─────────────────────────────────────"
CHANGES=$(git status --short | wc -l | tr -d ' ')
echo "共 $CHANGES 个文件有改动"
if [ "$CHANGES" -gt 0 ]; then
    echo "运行 ./git-save.sh \"描述\" 立即存档"
fi
