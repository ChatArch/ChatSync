# 快速开始

## 安装

```bash
python -m pip install ChatSync
chatsync --version
```

源码开发使用：

```bash
python -m pip install -e ".[dev,docs]"
```

## 完整同步

```bash
mkdir -p ./demo/source ./demo/target
printf 'hello\n' > ./demo/source/hello.txt

chatsync --home ./demo/state endpoint add source ./demo/source --json
chatsync --home ./demo/state endpoint add target ./demo/target --json
chatsync --home ./demo/state sync plan source target --json
chatsync --home ./demo/state sync run source target --json
chatsync --home ./demo/state sync history --json
```

从 run JSON 读取 `id`，再独立验证：

```bash
chatsync --home ./demo/state sync verify <run-id> --json
```

## 打开 Web dashboard

```bash
chatsync --home ./demo/state web serve
```

浏览器访问 `http://127.0.0.1:8765/`。dashboard 只读，显示 endpoint 和最近 run，不提供任意路径写表单。

## 显式删除

默认计划保留目标独有文件。只有确认目标应被镜像时才使用：

```bash
chatsync --home ./demo/state sync plan source target --delete --json
chatsync --home ./demo/state sync run source target --delete --yes --json
```

没有 `--yes` 时，CLI 会在调用 service 前失败，不产生文件副作用。

## 状态目录

`--home` 未提供时使用 `CHATSYNC_HOME`，再回退到 `~/.chatarch/chatsync/`。SQLite、WAL 和运行历史都保存在该用户目录中。
