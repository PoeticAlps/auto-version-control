#!/bin/bash
# 启动自动监听（跨平台版：基于 git status --porcelain 检测，不依赖 fswatch/md5 轮询哈希）
# 用法: ./git-start.sh [轮询间隔秒数]   默认 5 秒
cd "$(dirname "$0")"
PID_FILE=".auto-commit.pid"

# 轮询间隔参数（默认 5 秒，非数字则回退默认值）
INTERVAL="${1:-5}"
case "$INTERVAL" in
    ''|*[!0-9]*) INTERVAL=5 ;;
esac

# 运行时产物排除清单
# 1) 检测侧: 从 git status --porcelain 输出中过滤（配合 .gitignore 双保险）
#    边界含空格类字符，兼容行首状态码前缀（如 "?? dummy.db"、"M  auto-commit.log"）
EXCLUDE_RE='(^|[/[:space:]])(search_history\.json|auto-commit\.log|\.auto-commit\.pid|[^/]*\.db|[^/]*\.sqlite[0-9]*|__pycache__|venv|\.venv)(/|$)'
# 2) 暂存侧: git add 时用 exclude pathspec 排除（对已被误跟踪的运行时产物也有效）
STAGE_EXCLUDES=(search_history.json auto-commit.log .auto-commit.pid '*.db' '*.sqlite' '*.sqlite3' venv .venv)

# 检查是否已在运行
if [ -f "$PID_FILE" ]; then
    OLD_PID=$(cat "$PID_FILE")
    if kill -0 "$OLD_PID" 2>/dev/null; then
        echo "⚠️  自动监听已在运行 (PID: $OLD_PID)"
        exit 0
    fi
fi

# 跨平台哈希兜底：macOS/BSD 的 md5 -q，Linux/GNU 的 md5sum，都没有则原样透传
state_hash() {
    if command -v md5 >/dev/null 2>&1; then
        md5 -q 2>/dev/null || md5sum | cut -d' ' -f1
    elif command -v md5sum >/dev/null 2>&1; then
        md5sum | cut -d' ' -f1
    else
        cat
    fi
}

# 当前工作区状态指纹：干净 → "clean"；有变化 → 状态清单的哈希
current_state() {
    local s
    s=$(git status --porcelain 2>/dev/null | grep -Ev "$EXCLUDE_RE")
    if [ -n "$s" ]; then
        printf '%s\n' "$s" | state_hash
    else
        echo "clean"
    fi
}

# 启动后台轮询监听
(
    LAST_STATE=""
    while true; do
        CURRENT_STATE=$(current_state)
        # 首轮只记基线；之后状态有变化且非干净才提交
        if [ -n "$LAST_STATE" ] && [ "$CURRENT_STATE" != "clean" ] && [ "$CURRENT_STATE" != "$LAST_STATE" ]; then
            sleep 2  # 防抖：等编辑器/脚本写完
            ADD_ARGS=(add -A -- .)
            for p in "${STAGE_EXCLUDES[@]}"; do
                ADD_ARGS+=(":(exclude)$p")
            done
            git "${ADD_ARGS[@]}"
            if ! git diff --cached --quiet; then
                CHANGED=$(git diff --cached --stat | tail -1)
                git commit -m "auto: $(date '+%Y-%m-%d %H:%M:%S') - $CHANGED" --quiet
                echo "[$(date '+%H:%M:%S')] ✅ auto commit" >> auto-commit.log
            fi
            CURRENT_STATE=$(current_state)  # 提交后重取状态，避免下轮误判
        fi
        LAST_STATE="$CURRENT_STATE"
        sleep "$INTERVAL"
    done
) &
echo $! > "$PID_FILE"
echo "✅ 自动监听已启动 (PID: $!)"
echo "   模式: git status --porcelain 轮询（每 ${INTERVAL} 秒检查）"
echo "   排除: search_history.json / auto-commit.log / *.db / venv/ 等运行时产物"
echo "   停止: ./git-stop.sh"
