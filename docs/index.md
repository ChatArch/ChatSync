# ChatSync 文档

ChatSync 把本地目录同步变成一个可审阅、可验证、可追溯的周期：先注册 endpoint，再生成确定性 plan，执行原子 run，最后独立 verify。SQLite 保存全部生命周期状态，CLI、Python、HTTP 和 Web 共用同一个 service。

## 选择入口

<div class="grid cards" markdown>

- :material-rocket-launch: **第一次同步**

    从两个空目录开始，注册 endpoint、执行 run 并验证结果。

    [打开快速开始](quickstart.md)

- :material-console: **命令行自动化**

    查看真实命令树、`--json` 和删除确认边界。

    [查看 CLI 树](cli-tree.md)

- :material-sync: **理解完整周期**

    了解 manifest、plan、run、verify、history 和状态转换。

    [查看同步周期](lifecycle.md)

- :material-language-python: **嵌入 Python**

    直接调用 `ChatSyncService` 和 typed result，不通过 shell。

    [查看 Python 接口树](interface-tree.md)

- :material-web: **HTTP 与 Web**

    使用结构化 `/api/v1` 和只读 lifecycle dashboard。

    [查看 HTTP API 与 Web](web-api.md)

- :material-shield-check: **校对边界**

    快速确认已验证能力、安全默认值和明确不负责的范围。

    [查看能力地图](capability-map.md)

</div>

## 当前状态

| 表面 | 状态 | 入口 |
| --- | --- | --- |
| Python service | 已实现 | `ChatSyncService` |
| CLI | 已实现 | `endpoint`、`sync`、`web` |
| HTTP API | 已实现 | `/health`、`/api/v1/*` |
| Web dashboard | 已实现 | `http://127.0.0.1:8765/` |
| 双语文档 | 已实现 | 中文根路径、英文 `/en/` |

## 核心安全值

- endpoint 必须显式注册且不能重叠。
- symlink 和路径逃逸直接失败。
- delete 默认关闭，CLI 需要 `--delete --yes`。
- write/update 使用临时文件、fsync、最终目标复核和原子替换。
- Web 默认 loopback；非回环必须配置敏感 API key。

英文入口：<https://arch.gh.wzhecnu.cn/ChatSync/en/>。
