#!/bin/bash
# 启动自动监听（兼容版，不依赖fswatch）
cd "$(dirname "$0")"
PID_FILE=".auto-commit.pid"

# 检查是否已在运行
if [ -f "$PID_FILE" ]; then
    OLD_PID=$(cat "$PID_FILE")
    if kill -0 "$OLD_PID" 2>/dev/null; then
        echo "⚠️  自动监听已在运行 (PID: $OLD_PID)"
        exit 0
    fi
fi

# 启动后台轮询监听（每5秒检查一次）
(
    LAST_HASH=""
    while true; do
        CURRENT_HASH=$(find . -not -path './.git/*' -not -name '.DS_Store' -not -name 'auto-commit.log' -not -name '*.pid' -type f -exec md5 -q {} \; 2>/dev/null | sort | md5)
        if [ "$CURRENT_HASH" != "$LAST_HASH" ] && [ -n "$LAST_HASH" ]; then
            sleep 2  # 防抖
            git add -A
            if ! git diff --cached --quiet; then
                CHANGED=$(git diff --cached --stat | tail -1)
                git commit -m "auto: $(date '+%Y-%m-%d %H:%M:%S') - $CHANGED" --quiet
                echo "[$(date '+%H:%M:%S')] ✅ auto commit" >> auto-commit.log
            fi
        fi
        LAST_HASH="$CURRENT_HASH"
        sleep 5
    done
) &
echo $! > "$PID_FILE"
echo "✅ 自动监听已启动 (PID: $!)"
echo "   模式: 轮询（每5秒检查）"
echo "   停止: ./git-stop.sh"
