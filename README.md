<div align="center">
    <a href="https://pypi.python.org/pypi/ChatSync"><img src="https://img.shields.io/pypi/v/ChatSync.svg" alt="PyPI 版本" /></a>
    <a href="https://github.com/ChatArch/ChatSync/actions/workflows/ci.yml"><img src="https://github.com/ChatArch/ChatSync/actions/workflows/ci.yml/badge.svg" alt="测试" /></a>
    <a href="https://arch.gh.wzhecnu.cn/ChatSync/"><img src="https://img.shields.io/badge/docs-mkdocs-blue.svg" alt="文档" /></a>
</div>

<div align="center">[英文版](README.en.md) | [简体中文](README.md)</div>

# ChatSync

ChatSync 是一个本地优先、可审阅的目录同步工具。它把同步拆成 endpoint 注册、确定性计划、安全执行、独立验证和持久历史，并通过同一套 Python API 支撑 CLI、HTTP API 与只读 Web dashboard。

文档入口：<https://arch.gh.wzhecnu.cn/ChatSync/>

## 快速开始

```bash
python -m pip install -e ".[dev,docs]"
mkdir -p ./demo/source ./demo/target
printf 'hello\n' > ./demo/source/hello.txt

chatsync --home ./demo/state endpoint add source ./demo/source
chatsync --home ./demo/state endpoint add target ./demo/target
chatsync --home ./demo/state sync plan source target --json
chatsync --home ./demo/state sync run source target --json
chatsync --home ./demo/state sync history --json
chatsync --home ./demo/state web serve
```

默认 Web 地址是 `http://127.0.0.1:8765/`。非回环监听必须先通过 ChatEnv 或 process env 配置敏感字段 `CHATSYNC_API_KEY`。

## 安全默认值

- 只操作显式注册的目录根。
- 拒绝 symlink、路径逃逸和重叠 endpoint。
- 默认保留目标独有文件；删除必须同时指定 `--delete --yes`。
- 写入同目录临时文件后原子替换，并在替换前再次核对目标。
- run 完成后仍需独立 verify，不能以复制成功代替一致性验证。

## 文档地图

| 任务 | 文档 |
| --- | --- |
| 第一次运行完整同步 | [快速开始](docs/quickstart.md) |
| 查看真实命令树 | [CLI 树](docs/cli-tree.md) |
| 理解周期与状态 | [同步周期](docs/lifecycle.md) |
| 调用 Python service | [Python 接口树](docs/interface-tree.md) |
| 接入 HTTP/Web | [HTTP API 与 Web](docs/web-api.md) |
| 校对范围与边界 | [能力地图](docs/capability-map.md) |
