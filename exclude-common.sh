# =============================================================================
# 运行时产物排除清单（共享源，被 source 复用，不要直接执行）
#
# 检测侧（git-start.sh 的 current_state 过滤）、暂存侧（git-start.sh 的 git add）
# 与手动存档（git-save.sh 的 git add）三处统一从这里取，避免各处清单漂移。
#
# 用法: source "$(dirname "$0")/exclude-common.sh"
# =============================================================================

# 统一的运行时产物清单（与 .gitignore 对齐）
# 注意: .gitignore 只对"未跟踪"文件生效，已被误跟踪的运行时产物仍会被再次提交，
#       所以脚本内必须再挡一次
RUNTIME_ARTIFACTS=(
    search_history.json
    auto-commit.log
    .auto-commit.pid
    '*.db'
    '*.sqlite'
    '*.sqlite3'
    __pycache__
    venv
    .venv
)

# 检测侧: 从 git status --porcelain 输出中过滤（配合 .gitignore 双保险）
# 边界含空格类字符，兼容行首状态码前缀（如 "?? dummy.db"、"M  auto-commit.log"）
EXCLUDE_RE='(^|[/[:space:]])(search_history\.json|auto-commit\.log|\.auto-commit\.pid|[^/]*\.db|[^/]*\.sqlite[0-9]*|__pycache__|venv|\.venv)(/|$)'

# 暂存侧: git add 用的 exclude pathspec
# 必须用 glob magic：
#   1) 字面量 :(exclude) 命中被 .gitignore 忽略的文件时，git add 会直接报错退出
#      （git 2.54 实测），导致整次暂存失败；
#   2) 目录类产物（venv/、__pycache__/）需要 "**/名字/**" 才能覆盖目录内的文件
STAGE_EXCLUDES=()
for _artifact in "${RUNTIME_ARTIFACTS[@]}"; do
    STAGE_EXCLUDES+=(":(exclude,glob)**/$_artifact" ":(exclude,glob)**/$_artifact/**")
done
unset _artifact
