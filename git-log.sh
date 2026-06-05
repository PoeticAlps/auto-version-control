#!/bin/bash
# 查看提交历史 - ./git-log.sh
cd "$(dirname "$0")"
NUM="${1:-20}"
echo "📋 最近 ${NUM} 条提交记录:"
echo "─────────────────────────────────────"
git log --oneline -${NUM} --format="%C(yellow)%h%C(reset) %C(blue)%ai%C(reset) %s"
echo "─────────────────────────────────────"
echo "总计: $(git rev-list --count HEAD) 次提交"
