# CLI 树

`chatsync --tree` 从真实 Click 注册命令面生成，用来在本地 gate、CI 和发布 readback 中锁定公开接口。

```text
chatsync  # ChatArch synchronization tooling CLI.
├── --version  # Print the current package version.
├── --tree  # Print the registered CLI tree.
└── --help  # Show CLI help and registered options.
```

## 基础入口

```text
chatsync --help     # 显示 CLI 帮助和已注册选项
chatsync --version  # 验证当前安装版本
chatsync --tree     # 输出当前真实 CLI 树
```

## 当前边界

ChatSync 当前只有 root-level 验证入口和 ChatEnv 配置提供者，没有已实现的业务子命令。新增命令时必须先补可 import 的 Python API、测试，再用真实 `chatsync --tree` 输出同步 README 和文档。
