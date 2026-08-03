# CLI Tree

## Top-Level Commands

```text
chatsync                                      # Local directory synchronization
├── --home PATH                               # Override the state directory
├── --version                                 # Print the package version
├── endpoint                                  # Manage explicit directory roots
├── sync                                      # Plan, run, verify, and inspect
└── web                                       # HTTP API and read-only dashboard
```

## Endpoint

```text
chatsync endpoint
├── add NAME PATH [--json]                    # Register an existing non-symlink directory
├── list [--json]                             # List endpoints by name
├── show NAME [--json]                        # Read one endpoint
└── remove NAME [--json]                      # Remove metadata, never files
```

## Sync

```text
chatsync sync
├── plan SOURCE TARGET [--delete] [--json]    # Scan and persist a deterministic plan
├── run SOURCE TARGET [--delete --yes] [--json] # Plan and execute atomically
├── verify RUN_ID [--json]                    # Rescan and verify the target
└── history [--json]                          # Read durable run history
```

Deletion is disabled by default. A deleting run requires both `--delete` and `--yes`; otherwise the CLI exits before calling the Python service.

## Web

```text
chatsync web serve [--host HOST] [--port PORT]
```

The default is `127.0.0.1:8765`. A non-loopback host without `CHATSYNC_API_KEY` is rejected. The key is loaded only from ChatEnv/process env and never from a URL argument.

## Interface Contract

Every business command maps to a `ChatSyncService` method. Click callbacks only parse arguments, enforce the deletion gate, and format output. Automation should prefer `--json`.
