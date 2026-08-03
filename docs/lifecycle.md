# 同步周期

!!! success "状态：已实现并通过测试"
    `0.1.0` 已实现 endpoint、plan、run、verify 和 history 周期；CLI、Python API、HTTP API 使用同一个 service。删除仍是显式 opt-in。

## 周期总览

```text
注册 endpoint
      │
      v
扫描 source / target
      │
      v
生成确定性 plan ──> 人工或自动化审阅
      │
      v
执行 run ──> 原子替换；delete 必须显式启用
      │
      v
重新扫描并 verify
      │
      v
保存 history / failure
```

## 按任务进入

<div class="grid cards" markdown>

- **注册 endpoint**

    给一个已经存在的目录分配稳定名称。后续命令只接受已注册名称，避免 Web/API 请求直接操作任意路径。

- **预览 plan**

    扫描普通文件并计算 SHA-256。相同输入必须产生相同顺序和内容的动作列表。

- **执行 run**

    新文件使用 `copy`，内容变化使用 `update`；目标独有文件只有在明确选择删除时才产生 `delete`。

- **验证与历史**

    执行完成后重新计算目标摘要。只有摘要一致才标记为 verified；失败信息进入持久历史。

</div>

## 状态模型

| 状态 | 含义 |
| --- | --- |
| `planned` | 计划已持久化，尚未执行。 |
| `running` | 正在执行动作。 |
| `completed` | 动作执行完成，但尚未独立验证。 |
| `failed` | 执行失败，保存脱敏错误摘要。 |
| `verified` | 重新扫描后与预期摘要一致。 |
| `verification_failed` | 执行结束，但验证发现缺失、变化或多余文件。 |

## 安全不变量

- endpoint 根目录必须存在、不同且不能互相包含。
- 扫描只接受普通文件；遇到 symlink 直接失败。
- 相对路径规范化后不得包含 `..` 或逃逸 endpoint。
- 默认不删除目标独有文件。
- 写入同目录临时文件后使用原子替换，避免暴露半写文件。
- “复制成功”不等于“验证成功”。

## CLI 映射

```text
chatsync endpoint add|list|show|remove
chatsync sync plan
chatsync sync run
chatsync sync verify
chatsync sync history
```

这些命令都由 `ChatSyncService` 实现；CLI 只处理参数、删除确认和输出格式。
