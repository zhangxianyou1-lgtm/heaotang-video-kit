# Windows 换机：Flow 视频与 Flow Music 连接器

在新机取得完整 R6.4 工程和所需素材。打开 PowerShell，进入含 `tools` 的项目根目录。安装 Python 3.12、Git for Windows、Node.js（实测 24.19，最低 24.4）、Google Chrome，确保 `ffmpeg` 和 `ffprobe` 在 PATH 可用。

## 安装与离线验证

```powershell
python tools/flow_connector/install.py
python tools/flow_connector/install.py --check
```

首次安装从 GitHub 获取下面两次固定提交，应用本包的补丁，根据各自的 `package-lock.json` 执行 `npm ci` 并编译 TypeScript。正常安装需要能够访问 GitHub 和 npm。第二条命令在本地核对版本、补丁、包装文件、模块载入和任务锁。音频侧的 FFmpeg、NumPy、LiteRT 与 YAMNet 另按 R6.4 主交接指南配置。

| 功能 | 上游及固定版本 | 许可证 |
|---|---|---|
| Google Flow 视频，9333 | [GTAI-1/flow-mcp @ 770e001](https://github.com/GTAI-1/flow-mcp/tree/770e00181390e6a41393be6a185e49e9987fc9c6) | 此提交的 package.json 标注 ISC |
| Flow Music，9334 | [lifespring90/Flow_Music_MCP @ 7310157](https://github.com/lifespring90/Flow_Music_MCP/tree/7310157af422406c47c420613fa7ca3d39716595) | MIT，原文见同目录 LICENSE-flow-music-MIT.txt |

新机默认安装到项目的 `.local/google-flow`。原工作机继续连已有的 `D:\codex2\tools\google-flow` 和其 SQLite 台账。若需自选位置，在运行安装、查询和生产命令的同一环境设定 `R64_FLOW_CONNECTOR`，值为本机 `flow.mjs` 的**绝对文件路径**。例如：

```powershell
$env:R64_FLOW_CONNECTOR = 'E:\production\google-flow\flow.mjs'
python tools/flow_connector/install.py
python tools/flow_connector/install.py --check
```

## 首次登录与生产

1. 在 R6.4 交接指南指定的位置挂载母库，按指南运行 `python tools/drive_vault.py --health --self-check` 和 `python tools/flow_studio.py --self-check`。
2. 运行 `python tools/flow_studio.py status`，在两个本机专用 Chrome 窗口分别人工登录。视频使用 `%USERPROFILE%\.flow-mcp\chrome-profile`（9333），进入 Google Flow 的具体项目；音乐使用 `%USERPROFILE%\.flow-music-mcp\chrome-profile`（9334），首次按 Google 提示确认 Google One 权益。可由 [Google 的 Flow Music 帮助页](https://support.google.com/flow/answer/17083868) 核对音乐入口。
3. 两个窗口登录完再执行一次 `status`。分别核对 masked account 为 `24***@qq.com`、会员权益、实际余额、当时网页显示的模型以及视频项目状态。使用 `flow_studio.py` 的常规生产入口运行具体排期。此处的登录和状态检查不会提交生成。
4. 同一账号同一时间只让一台电脑生产。每台机器的 SQLite 锁仅约束该机器的两个连接器；切换机器前应让上一台所有请求完成并对账，再关闭旧机生产进程。

## 接续旧单

全新一期可新建项目内 `jobs/<期号>/`。接续已扣分的旧单时，先从原机备份完整的该期 `jobs`、连接器 `media_ledger.sqlite`（关停生产后复制或使用 SQLite backup）和对应的源素材、收据与母库入口。选择一份权威账本交接；两台都产生过交易时应先按请求 ID 对账。已有回执保存的是绝对路径，要复核旧片可在新机复原相同盘符与目录。通过原 `request_id` 查记录，确认文件及前后余额后继续；使用空白台账恢复旧请求会失去幂等保护。

Chrome Profile、Cookie 与登录凭据留在各自电脑。交给下一台的是工程、每期素材和必要的生产台账。Blob、node_modules、已编译的 dist 与浏览器会话不在源码交接包里。
