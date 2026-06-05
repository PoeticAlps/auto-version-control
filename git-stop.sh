#!/bin/bash
# 停止自动监听 - ./git-stop.sh
cd "$(dirname "$0")"
PID_FILE=".auto-commit.pid"

if [ -f "$PID_FILE" ]; then
    PID=$(cat "$PID_FILE")
    if kill -0 "$PID" 2>/dev/null; then
        kill "$PID" 2>/dev/null
        rm -f "$PID_FILE"
        echo "✅ 自动监听已停止 (PID: $PID)"
    else
        rm -f "$PID_FILE"
        echo "⚪ 监听进程已不存在，清理PID文件"
    fi
else
    echo "⚪ 自动监听未在运行"
fi
