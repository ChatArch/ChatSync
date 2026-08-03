# CLI 树

## 顶层命令

```text
chatsync                                      # 本地目录同步入口
├── --home PATH                               # 覆盖状态目录
├── --version                                 # 输出包版本
├── endpoint                                  # 管理显式目录根
├── sync                                      # 计划、执行、验证、历史
└── web                                       # HTTP API 与只读 dashboard
```

## Endpoint

```text
chatsync endpoint
├── add NAME PATH [--json]                    # 注册存在的非 symlink 目录
├── list [--json]                             # 按名称列出 endpoint
├── show NAME [--json]                        # 读取一个 endpoint
└── remove NAME [--json]                      # 只删元数据，不删文件
```

## Sync

```text
chatsync sync
├── plan SOURCE TARGET [--delete] [--json]    # 扫描并保存确定性 plan
├── run SOURCE TARGET [--delete --yes] [--json] # 计划并原子执行
├── verify RUN_ID [--json]                    # 重新扫描目标并验证
└── history [--json]                          # 读取持久 run 历史
```

`--delete` 默认关闭。执行删除时必须同时提供 `--yes`，否则 CLI 在调用 Python service 前退出。

## Web

```text
chatsync web serve [--host HOST] [--port PORT]
```

默认 `127.0.0.1:8765`。非回环 host 没有 `CHATSYNC_API_KEY` 时拒绝启动。密钥只从 ChatEnv/process env 读取，不接受 URL 参数。

## 接口合约

每条业务命令都映射到 `ChatSyncService` 方法；Click 回调只解析参数、执行删除门禁并格式化输出。自动化调用优先使用 `--json`。
