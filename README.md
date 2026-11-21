# Auto Version Control + 聚合搜索

零第三方依赖、复制即用的工具集：**Git 自动版本管理** + **本地聚合搜索**（可选 SearXNG 提质）。
全部只用 Python 标准库（urllib/re/json）和系统 bash + git，克隆下来就能跑。

---

## 一、自动版本管理（5 个 bash 脚本）

| 命令 | 说明 |
|------|------|
| `./git-save.sh "描述"` | 手动存档 |
| `./git-log.sh [条数]` | 查看提交历史 |
| `./git-diff.sh` | 查看未提交改动 |
| `./git-start.sh [间隔秒]` | 启动自动监听（默认每 5 秒检查一次，可传参调整） |
| `./git-stop.sh` | 停止自动监听 |

**自动监听原理（跨平台）**：`git-start.sh` 用 `git status --porcelain` 轮询检测变化（比 md5 全文件扫描更准，且 macOS / Linux 通用），发现变化后防抖 2 秒再自动 `git commit`，日志写入 `auto-commit.log`。

**运行时产物排除**：自动提交与手动存档统一排除 `search_history.json`、`auto-commit.log`、`.auto-commit.pid`、`*.db`、`*.sqlite`、`*.sqlite3`、`__pycache__/`、`venv/` 等运行时产物（脚本内 pathspec 排除 + `.gitignore` 双保险）。三处排除清单统一来自 `exclude-common.sh`，这些文件不会被提交进仓库。

## 二、聚合搜索（无需 API Key）

| 命令 | 说明 |
|------|------|
| `python3 search.py "关键词"` | 搜索（默认百度，5 条） |
| `python3 search.py "关键词" 10 bing` | 指定数量与引擎（baidu / bing / sogou / all） |
| `python3 scraper.py "网址"` | 抓取网页全文 |
| `python3 scraper.py "网址" "h1"` | 抓取指定标签 |
| `python3 scraper.py "网址" ".title"` / `"#main"` | 按 class / id 抓取（标准库 `html.parser`，零第三方依赖） |
| `python3 search-history.py [条数]` | 查看搜索历史（含来源与结果 URL） |

**搜索路径自动选择**：

1. **优先 SearXNG**：`search.py` 每次先探测本地 SearXNG（默认 `http://127.0.0.1:8888`，可用环境变量 `SEARXNG_URL` 覆盖），调用其 JSON API 拿真实 URL、多引擎聚合结果，无反爬。
2. **自动降级爬虫**：SearXNG 连接拒绝、返回非 JSON 或**返回 0 条结果**时，自动降级为百度/必应/搜狗 HTML 正则直抓（stderr 提示区分「服务不可用」与「引擎无结果」）。降级路径下百度/搜狗返回的站内跳转链接会标注 `(跳转链)`。
3. **按 charset 解码**：网页正文优先按响应头 `Content-Type` 的 charset 解码，其次回退 HTML `<meta charset>`，最后回退 UTF-8 —— GBK/GB2312 中文站点不再乱码。

`scraper.py` 仅接受 `http` / `https` 链接（`file://` 等本地协议会被拒绝并以非 0 退出）。

每次搜索都会写入**脚本同目录**的 `search_history.json`（该文件已 gitignore，不入库；写入采用「先写 `.tmp` 再原子替换」的方式，避免写到一半崩溃损坏历史文件），记录包含：时间、请求引擎、搜索路径（searxng / crawler）、结果数和**结果 URL 列表**，可用 `search-history.py` 回查。历史文件损坏时 `search-history.py` 会给出提示与重置方法，不会抛栈。

## 三、SearXNG 配置（可选，推荐）

`searxng/settings.yml` 已配置好 JSON 输出（`formats: [html, json]`）和百度/必应/Google/DuckDuckGo/Wikipedia 引擎，一行 Docker 命令即可起服务：

```bash
docker run -d --name searxng -p 8888:8080 \
  -v "$PWD/searxng:/etc/searxng" \
  -e SEARXNG_BASE_URL="http://localhost:8888/" \
  searxng/searxng:latest
```

- `-v "$PWD/searxng:/etc/searxng"` 把本目录的 `settings.yml` 挂载进容器（覆盖默认配置，开启 JSON 格式）。
- `-p 8888:8080`：settings.yml 中服务端口为 8080（容器内），映射到宿主机 8888 —— 与 `search.py` 默认探测地址一致。
- 起服务后无需任何配置，`python3 search.py "关键词"` 会自动走 SearXNG；没起服务也能用（自动降级爬虫）。
- 非 Docker 部署若监听在其他地址/端口（如直接安装默认 8080），设置环境变量即可：

```bash
export SEARXNG_URL="http://127.0.0.1:8080"
```

## 远程仓库

https://github.com/PoeticAlps/auto-version-control
