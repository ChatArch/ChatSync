# HTTP API 与 Web

!!! info "状态：接口契约已确定，服务尚未实现"
    `0.1.0` 将提供小型 HTTP API 和只读生命周期 dashboard。当前 `0.0.1` 没有启动 Web 服务的命令。

## 入口模型

<div class="grid cards" markdown>

- **健康检查**

    `GET /health` 只返回版本和服务状态，不暴露 endpoint 路径、token 或任务详情。

- **结构化 API**

    `/api/v1` 使用与 Python service 相同的 endpoint、plan、run 和 verification 数据结构。

- **Web dashboard**

    `/` 展示 endpoint 数量、最近运行、动作统计、验证状态和脱敏失败摘要。

- **安全默认值**

    默认监听 `127.0.0.1`。非回环监听必须先配置敏感字段 `CHATSYNC_API_KEY`。

</div>

## 计划中的资源

| 方法 | 路径 | 用途 | 写操作 |
| --- | --- | --- | --- |
| `GET` | `/health` | 健康状态 | 否 |
| `GET` | `/api/v1/endpoints` | endpoint 列表 | 否 |
| `POST` | `/api/v1/endpoints` | 注册 endpoint | 是 |
| `POST` | `/api/v1/plans` | 生成并保存 plan | 是 |
| `GET` | `/api/v1/runs` | 读取历史 | 否 |
| `POST` | `/api/v1/runs` | 执行已审阅的同步 | 是 |
| `POST` | `/api/v1/runs/{run_id}/verify` | 独立验证 | 是 |
| `GET` | `/` | 人类可读 dashboard | 否 |

## 鉴权边界

- token 通过请求 header 传递，不进入 URL、日志或 HTML。
- 配置 token 后，所有写 API 都必须使用恒定时间比较验证。
- loopback 是默认开发/日常入口；公网暴露不属于 `0.1.0` 默认行为。
- dashboard 首版只读，避免浏览器页面直接获得任意目录写权限。

## 计划中的启动入口

```text
chatsync web serve --host 127.0.0.1 --port 8765
```

只有命令、应用工厂、安全测试和真实浏览器 smoke 都存在后，CLI 树才会将该入口标记为已实现。
