# Quick Start

## Install

```bash
python -m pip install ChatSync
chatsync --version
```

For source development:

```bash
python -m pip install -e ".[dev,docs]"
```

## Complete a Sync

```bash
mkdir -p ./demo/source ./demo/target
printf 'hello\n' > ./demo/source/hello.txt

chatsync --home ./demo/state endpoint add source ./demo/source --json
chatsync --home ./demo/state endpoint add target ./demo/target --json
chatsync --home ./demo/state sync plan source target --json
chatsync --home ./demo/state sync run source target --json
chatsync --home ./demo/state sync history --json
```

Read the run `id` from JSON, then verify independently:

```bash
chatsync --home ./demo/state sync verify <run-id> --json
```

## Open the Web Dashboard

```bash
chatsync --home ./demo/state web serve
```

Open `http://127.0.0.1:8765/`. The dashboard is read-only: it displays endpoints and recent runs without exposing an arbitrary-path mutation form.

## Explicit Deletion

Plans preserve target-only files by default. Use deletion only when the target should mirror the source:

```bash
chatsync --home ./demo/state sync plan source target --delete --json
chatsync --home ./demo/state sync run source target --delete --yes --json
```

Without `--yes`, the CLI fails before calling the service or mutating files.

## State Directory

Without `--home`, ChatSync reads `CHATSYNC_HOME` and then falls back to `~/.chatarch/chatsync/`. SQLite, its WAL, and lifecycle history stay inside that user-owned directory.
