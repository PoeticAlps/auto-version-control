#!/bin/bash
# 手动存档 - ./git-save.sh "描述"
cd "$(dirname "$0")"
# 运行时产物排除清单（与 git-start.sh 共用同一份来源）
# shellcheck source=exclude-common.sh
source "$(dirname "$0")/exclude-common.sh"

DESC="${1:-auto save $(date '+%Y-%m-%d %H:%M:%S')}"

# 暂存时排除运行时产物（对已被误跟踪的文件同样有效）
ADD_ARGS=(add -A)
for p in "${STAGE_EXCLUDES[@]}"; do
    ADD_ARGS+=("$p")
done

if ! git "${ADD_ARGS[@]}"; then
    echo "❌ 暂存失败: git add 返回非 0"
    exit 1
fi

if git diff --cached --quiet; then
    echo "⚪ 无改动，跳过"
else
    if git commit -m "$DESC" --quiet; then
        echo "✅ 已存档: $DESC"
        echo "   commit: $(git rev-parse --short HEAD)"
    else
        echo "❌ 提交失败: $DESC"
        echo "   请检查 git config user.email / user.name 是否已配置"
        exit 1
    fi
fi
