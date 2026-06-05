# Auto Version Control
自动版本控制系统 - 文件变动自动存档

## 使用方式
- **自动**：后台监听，文件改动即自动commit
- **手动**：运行 `./git-save.sh "说明"` 立即存档
- **查看历史**：运行 `./git-log.sh`
- **恢复**：`git checkout <commit-hash> -- <file>`

## 命令
| 命令 | 说明 |
|------|------|
| `./git-save.sh "描述"` | 手动存档 |
| `./git-log.sh` | 查看提交历史 |
| `./git-start.sh` | 启动自动监听 |
| `./git-stop.sh` | 停止自动监听 |
| `./git-diff.sh` | 查看未提交改动 |
