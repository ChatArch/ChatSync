<div align="center">
    <a href="https://pypi.python.org/pypi/ChatSync"><img src="https://img.shields.io/pypi/v/ChatSync.svg" alt="PyPI version" /></a>
    <a href="https://github.com/ChatArch/ChatSync/actions/workflows/ci.yml"><img src="https://github.com/ChatArch/ChatSync/actions/workflows/ci.yml/badge.svg" alt="Tests" /></a>
    <a href="https://arch.gh.wzhecnu.cn/ChatSync/"><img src="https://img.shields.io/badge/docs-mkdocs-blue.svg" alt="Documentation" /></a>
</div>

<div align="center">[English](README.en.md) | [简体中文](README.md)</div>

# ChatSync

ChatSync is a local-first, reviewable directory synchronization tool. It separates synchronization into endpoint registration, deterministic planning, safe execution, independent verification, and durable history. One Python API powers the CLI, HTTP API, and read-only Web dashboard.

Documentation: <https://arch.gh.wzhecnu.cn/ChatSync/en/>

## Quick Start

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

The Web UI defaults to `http://127.0.0.1:8765/`. A non-loopback bind requires the sensitive `CHATSYNC_API_KEY` setting through ChatEnv or the process environment.

## Safe Defaults

- Operate only inside explicitly registered directory roots.
- Reject symlinks, path escape, and overlapping endpoints.
- Preserve target-only files by default; deletion requires `--delete --yes`.
- Copy through same-directory temporary files, then atomically replace after a final target check.
- Verify independently after execution; copying successfully is not proof of consistency.

## Documentation Map

| Task | Document |
| --- | --- |
| Run the complete lifecycle | [Quick Start](docs/quickstart.en.md) |
| Inspect the real command tree | [CLI Tree](docs/cli-tree.en.md) |
| Understand states and flow | [Sync Lifecycle](docs/lifecycle.en.md) |
| Call the Python service | [Python Interface Tree](docs/interface-tree.en.md) |
| Integrate HTTP/Web | [HTTP API and Web](docs/web-api.en.md) |
| Review scope and boundaries | [Capability Map](docs/capability-map.en.md) |
