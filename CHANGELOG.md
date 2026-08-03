# Changelog

## 0.1.0 - 2026-08-03

### 新增

- endpoint 注册、查询和移除，状态持久化到用户目录中的 SQLite。
- 确定性 manifest 与 `copy/update/delete` 同步计划。
- 原子文件执行、stale-plan 防护、失败计数和脱敏错误历史。
- 独立 verify 与 missing/mismatched/unexpected 差异报告。
- 可复用 `ChatSyncService` Python API 与完整 Click CLI。
- 带写路由 key 鉴权的 HTTP API，以及响应式只读 Web dashboard。
- ChatEnv host/port/home/API key 配置，其中 key 标记为敏感字段。
- Quickstart、CLI 树、生命周期、接口树、能力图和 Web/API 的完整双语 MkDocs。

### 变更

- 包版本从占位版 `0.0.1` 更新为首个功能版本 `0.1.0`。
- 默认删除策略保持关闭；CLI 删除需要 `--delete --yes`。
- 默认 Web bind 固定为 `127.0.0.1:8765`，非回环监听需要 API key。

### 修复

- update 在原子替换前再次核对目标摘要，避免静默覆盖计划后发生的外部修改。
