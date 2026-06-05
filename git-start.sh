#!/bin/bash
# 启动自动监听 - ./git-start.sh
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

# 检查 fswatch 是否安装
if ! command -v fswatch &>/dev/null; then
    echo "❌ 需要安装 fswatch: brew install fswatch"
    exit 1
fi

# 启动后台监听
(
    while true; do
        fswatch -1 --event Created --event Updated --event Removed \
            --exclude '\.git' --exclude '\.DS_Store' --exclude 'auto-commit\.log' \
            . | while read -r event; do
            sleep 1  # 防抖：等1秒让批量改动合并
            DESC="auto: $(date '+%Y-%m-%d %H:%M:%S') - $(basename "$event")"
            git add -A
            if ! git diff --cached --quiet; then
                git commit -m "$DESC" --quiet
                echo "[$(date '+%H:%M:%S')] ✅ auto: $(basename "$event")" >> auto-commit.log
            fi
        done
    done
) &
echo $! > "$PID_FILE"
echo "✅ 自动监听已启动 (PID: $!)"
echo "   停止: ./git-stop.sh"
