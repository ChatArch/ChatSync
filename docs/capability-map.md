# 能力地图

<div class="grid cards" markdown>

- **安全目录边界**

    注册时规范化 endpoint，拒绝 symlink、重复与嵌套根；所有相对路径再次执行 containment 检查。

- **确定性计划**

    普通文件按相对 POSIX 路径排序并计算 SHA-256，输出 `copy/update/delete` 动作和预期 manifest。

- **可靠执行与验证**

    同目录临时写入、fsync、最终目标复核、原子替换；完成后重新扫描验证。

- **多入口复用**

    `ChatSyncService` 同时支撑 Python、Click CLI、FastAPI 和只读 dashboard。

</div>

## 当前能力

| 能力 | 状态 | 说明 |
| --- | --- | --- |
| endpoint 注册/查询/移除 | 已验证 | SQLite 持久化，拒绝重叠根。 |
| manifest 与 plan | 已验证 | 排序、哈希、删除 opt-in。 |
| run 与失败历史 | 已验证 | stale-plan、部分失败计数、错误路径脱敏。 |
| 独立 verify | 已验证 | missing/mismatched/unexpected 分类并持久化。 |
| CLI/Python API | 已验证 | 同一 service，结构化 JSON。 |
| HTTP API/Web | 已验证 | 写路由 key 鉴权、只读 dashboard、安全 bind。 |
| ChatEnv | 已验证 | process env 高于 active profile；API key 标记敏感。 |

## 不在当前范围

- 双向冲突合并、文件监控和调度 daemon。
- 跨主机传输、S3、WebDAV 或云厂商插件。
- 删除回滚或整个 run 的事务回滚。
- 默认公网暴露 Web。
