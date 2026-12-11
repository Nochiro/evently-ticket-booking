# Environment inspection

Initial inspection observed 11 December 2026; no global configuration or software was changed. The table below is a historical snapshot. Final-review updates at the end supersede its PDF, Docker-engine, disk and session-path findings.

| Item | Observed result | Implication |
|---|---|---|
| Host / execution | Native Windows x64, version 10.0.26200.9457; Node reports win32/x64 and no WSL_DISTRO_NAME | Workspace is on Windows filesystem, not running through WSL |
| Shell | Requested PowerShell launches did not return normal command output; cmd.exe fallback executed successfully | PowerShell startup remains unresolved; do not infer it is uninstalled |
| WSL | `wsl --status` outside sandbox: default Ubuntu, default version 2 | WSL is available, but this task did not run inside it or inspect its packages |
| Initial workspace | Only PROJECT_SPEC.md (34,277 bytes); no existing source, manifests, locks or assessment PDFs | Original PDF and FAQ not reviewed |
| Existing Git | `git rev-parse --show-toplevel` outside sandbox: not a repository or parent repository | No inherited history |
| Git version | 2.49.0.windows.1 | Fresh repository initialized on main in this workspace |
| Python tools | `where` found no python, python3, py, pip, pipx, uv or poetry on PATH | No native Python version established; does not prove absent elsewhere |
| Node / npm | 22.17.1 / 10.9.2 | Vite engine baseline satisfied, but latest jsdom/router need newer patch; propose isolated Node 24 |
| Docker CLI | 29.8.1 | CLI installed; engine not verified usable |
| Compose | 5.5.1 via `docker compose version` | Compose command available |
| Docker engine | Outside sandbox, desktop-linux context; named pipe dockerDesktopLinuxEngine not found | Engine unavailable; no containers or PostgreSQL integration tests run |
| PostgreSQL | psql not on PATH; no reachable Docker engine | Local server existence not established; container-based PostgreSQL suitable once engine/resources ready |
| Disk | Initial directory listing reported 4,140,044,288 bytes free on C: | About 4.14 GB decimal; image builds may need more; recheck before Phase 1 |
| Network | Web documentation available; Node registry reads failed in sandbox and succeeded with read-only escalation | Version research completed; no packages downloaded/installed |
| AI history | Exact active thread filename found under date-scoped local sessions; no global history.jsonl; session index contents not read | Full export still pending; no unrelated sessions inspected |

Sandbox initially denied Git parent traversal and Docker/WSL config access. Read-only checks were rerun with escalation to distinguish access limits from actual state. No credentials/config contents were printed. The Docker engine failure persisted outside the sandbox. Git initialization succeeded without importing history; no commit/remote/push was created.

Freshness covers the inspected workspace and Git parent check, not a claim about every file on this computer. Ancestor AGENTS.md checks found no applicable file; the root AGENTS.md was created for this project. WSL performance warning is conditional: if future work moves into WSL while staying under `/mnt/c`, heavy install/watch operations may be slower; choose one consistent environment and avoid sharing Linux/Windows node_modules. No workspace move was performed.

Final Git checks warned that LF document endings would be converted to CRLF under the current Git settings. Files remain as written and no global Git configuration was changed. Establish reviewed repository-local line-ending rules in Phase 1 before introducing Linux shell scripts or container entrypoints.

Phase 1 prerequisites: running Docker Linux engine, adequate disk/memory, approved pinned runtime/dependency set and schema assumptions. Docker installation, WSL setup, host runtime upgrades and cleanup of unrelated files are not authorized by this Phase 0 work.

## Final source-review update — 11 December 2026

Both PDFs are present under docs/reference and were read completely using the existing Git-bundled pdftotext executable (no installation). `docker version` now succeeds for the server: Docker Desktop 4.93.0, Engine 29.8.1, linux/amd64. The reviewer did not start Docker or any containers. A filesystem check reported 360,681,472 free bytes on C: (about 0.36 GB); disk capacity is now the material local build concern. No cleanup was performed. Native Python/PostgreSQL installs are unnecessary for the proposed container workflow.

The active session's metadata path differs only in drive-letter casing; normalized Windows paths match. The native JSONL parsed successfully with expected conversation checkpoints. Preserve it by copying exact bytes after the final reply, following prompts/README.md; no unrelated sessions were read.
