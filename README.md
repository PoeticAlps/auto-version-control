# Auto Version Control + 本地搜索
自动版本控制系统 + 本地联网搜索

## 版本管理
| 命令 | 说明 |
|------|------|
| `./git-save.sh "描述"` | 手动存档 |
| `./git-log.sh` | 查看提交历史 |
| `./git-start.sh` | 启动自动监听 |
| `./git-stop.sh` | 停止监听 |

## 本地搜索（无需API Key）
| 命令 | 说明 |
|------|------|
| `python3 search.py "关键词"` | 百度搜索 |
| `python3 search.py "关键词" 10 bing` | 必应搜索 |
| `python3 scraper.py "网址"` | 抓取网页全文 |
| `python3 scraper.py "网址" "h1"` | 抓取指定标签 |

## 远程仓库
https://github.com/PoeticAlps/auto-version-control
