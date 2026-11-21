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

# 失败退避参数：连续失败达上限后退避等待，避免刷日志/死循环（可用环境变量覆盖）
MAX_FAILS="${AUTO_COMMIT_MAX_FAILS:-3}"
BACKOFF="${AUTO_COMMIT_BACKOFF:-60}"
case "$MAX_FAILS" in ''|*[!0-9]*) MAX_FAILS=3 ;; esac
case "$BACKOFF" in ''|*[!0-9]*) BACKOFF=60 ;; esac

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

# 启动即校验提交身份：缺失 user.email/user.name 时 git commit 必然失败，
# 与其让自动提交静默失效，不如启动即报错退出
MISSING_CFG=""
[ -n "$(git config user.email 2>/dev/null)" ] || MISSING_CFG="$MISSING_CFG user.email"
[ -n "$(git config user.name 2>/dev/null)" ] || MISSING_CFG="$MISSING_CFG user.name"
if [ -n "$MISSING_CFG" ]; then
    echo "❌ 缺少 git 提交身份配置:$MISSING_CFG" >&2
    echo "   自动提交无法工作，请先执行:" >&2
    echo "     git config user.email \"you@example.com\"" >&2
    echo "     git config user.name \"Your Name\"" >&2
    exit 1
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
    # 基线视为 "clean"：启动时若工作区已有未提交改动（上次提交失败遗留等），
    # 会在第一轮就补提交，避免"重启监听后永久卡住"
    LAST_STATE="clean"
    FAIL_COUNT=0
    while true; do
        CURRENT_STATE=$(current_state)
        UPDATE_STATE=1   # 本轮是否用 CURRENT_STATE 覆盖 LAST_STATE（失败时保持旧值以触发重试）
        # 状态有变化且非干净才提交
        if [ "$CURRENT_STATE" != "clean" ] && [ "$CURRENT_STATE" != "$LAST_STATE" ] && [ "$FAIL_COUNT" -lt "$MAX_FAILS" ]; then
            sleep 2  # 防抖：等编辑器/脚本写完
            ADD_ARGS=(add -A -- .)
            for p in "${STAGE_EXCLUDES[@]}"; do
                # 必须用 glob magic：字面量 :(exclude) 命中被 .gitignore 忽略的文件时
                # git add 会直接报错退出（导致自动提交整体失效），且无法覆盖目录内文件
                ADD_ARGS+=(":(exclude,glob)**/$p" ":(exclude,glob)**/$p/**")
            done
            if git "${ADD_ARGS[@]}"; then
                if ! git diff --cached --quiet; then
                    CHANGED=$(git diff --cached --stat | tail -1)
                    COMMIT_MSG="auto: $(date '+%Y-%m-%d %H:%M:%S') - $CHANGED"
                    if COMMIT_OUT=$(git commit -m "$COMMIT_MSG" --quiet 2>&1); then
                        echo "[$(date '+%H:%M:%S')] ✅ auto commit" >> auto-commit.log
                        FAIL_COUNT=0
                        CURRENT_STATE=$(current_state)  # 提交后重取状态，避免下轮误判
                    else
                        # 提交失败：记真实错误，且不更新 LAST_STATE，下一轮自然重试
                        FAIL_COUNT=$((FAIL_COUNT + 1))
                        UPDATE_STATE=0
                        ERR_TEXT=$(printf '%s' "$COMMIT_OUT" | tr '\n' ' ' | cut -c1-200)
                        [ -n "$ERR_TEXT" ] || ERR_TEXT="git commit 返回非 0 且无错误输出（常见原因: 缺少 user.email/user.name、pre-commit hook 拒绝）"
                        echo "[$(date '+%H:%M:%S')] ❌ 提交失败: $ERR_TEXT" >> auto-commit.log
                    fi
                else
                    FAIL_COUNT=0
                fi
            else
                FAIL_COUNT=$((FAIL_COUNT + 1))
                UPDATE_STATE=0
                echo "[$(date '+%H:%M:%S')] ❌ 暂存失败: git add 返回非 0" >> auto-commit.log
            fi
        fi

        if [ "$FAIL_COUNT" -ge "$MAX_FAILS" ]; then
            # 连续失败达上限：退避后再重试（日志不刷屏，也不放弃重试）
            echo "[$(date '+%H:%M:%S')] ⚠️ 连续 ${FAIL_COUNT} 次自动提交失败，退避 ${BACKOFF} 秒后重试" >> auto-commit.log
            FAIL_COUNT=0
            UPDATE_STATE=0
            sleep "$BACKOFF"
        fi

        if [ "$UPDATE_STATE" -eq 1 ]; then
            LAST_STATE="$CURRENT_STATE"
        fi
        sleep "$INTERVAL"
    done
) &
echo $! > "$PID_FILE"
echo "✅ 自动监听已启动 (PID: $!)"
echo "   模式: git status --porcelain 轮询（每 ${INTERVAL} 秒检查）"
echo "   排除: search_history.json / auto-commit.log / *.db / venv/ 等运行时产物"
echo "   停止: ./git-stop.sh"
