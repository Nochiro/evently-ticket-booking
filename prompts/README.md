# Assessment AI history

Final submission action: after the final reply/client save, run
`powershell.exe -NoProfile -ExecutionPolicy Bypass -File ./prompts/archive-session.ps1 -Session submission`.
This continues the same exact Phase 6/7 native thread and includes deployment
diagnostics and final preparation. Earlier archives remain unchanged; the new
whole-thread original is `codex-submission-final.original.jsonl`. The active-session
guard was verified to refuse premature capture (exit 1). See the inventory for
every archived file, hash and remaining ChatGPT/delivery gaps. Earlier instructions
below are historical; do not overwrite an existing original.

Phase 6 current action: after the final reply and client save, run
`powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\prompts\archive-session.ps1 -Session phase6`.
The current thread has its own exact allowlist entry. The helper now reads a
byte snapshot with write sharing, validates that same snapshot, uses CreateNew,
and verifies snapshot/live/copy hashes without changing originals. The earlier
complete Phase 2–5B polish original is present and hash-verified; see the inventory.
ChatGPT exports, private privacy/source-material review and submission-ready
original-format delivery remain outstanding. No private transcript is published.

Final Phase 5B polish continues the same native thread. After this final reply and client save, run `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\prompts\archive-session.ps1 -Session phase5bpolish`. Its separate `codex-phase-5b-polish.original.jsonl` destination preserves the entire continuing original without overwriting earlier captures. Request bytes/hash are registered immediately in the inventory; full native capture/checksum and private original-format submission review remain pending until that post-final action. Earlier ChatGPT exports remain outstanding.

Phase 5B continues the verified native Phase 2–5B thread. After the final reply and client save, run `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\prompts\archive-session.ps1 -Session phase5b`. This captures the entire original JSONL into new ignored `private-originals/codex-phase-5b.original.jsonl`, without splitting or overwriting prior originals. CheckOnly returned expected exit 1 for the active-session guard. The exact request attachment/hash is preserved in the inventory; it is not a substitute for full history. Complete native capture/checksum, earlier ChatGPT exports and original-format submission review/delivery remain pending.

Phase 4 continues the same native thread. After the final Phase 4 reply is saved, run `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\prompts\archive-session.ps1 -Session phase4`. This creates a separate ignored `private-originals/codex-phase-4.original.jsonl` containing the entire original multi-phase thread, without splitting or overwriting previous snapshots. Capture is pending while this turn is active. Earlier ChatGPT exports and private original-format submission review remain outstanding.

Phase 3 continues the same native thread as Phase 2. After the final Phase 3 reply is saved, run `powershell.exe -NoProfile -ExecutionPolicy Bypass -File prompts/archive-session.ps1 -Session phase3` from the project root. This preserves the entire original multi-phase JSONL under a new private filename, without splitting, editing or overwriting earlier snapshots. A full active-session archive cannot be completed before that save; earlier ChatGPT exports and original-format submission review/delivery remain outstanding.

Phase 2 update: current exact session `01a267be-1025-78d0-b5da-d6d5d9d46577` is allowlisted by `archive-session.ps1`. After this turn's final response is saved, run `powershell.exe -NoProfile -ExecutionPolicy Bypass -File prompts/archive-session.ps1 -Session phase2`. The active-session guard was executed and correctly refused a premature complete capture. Phase 1's current source is now privately hash-verified in `codex-phase-1-final.original.jsonl`; the differing earlier snapshot is retained too. See the inventory for hashes and remaining ChatGPT/submission gaps. An active snapshot, if listed, is explicitly incomplete and never substitutes for post-final capture.

Phase 5 continues the same original Phase 2–5 native thread. After its final reply and client save, run `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\prompts\archive-session.ps1 -Session phase5`. The new private destination is `codex-phase-5.original.jsonl`; the script retains original bytes, checks final ordering/hashes and refuses overwrite. Its active-session CheckOnly guard was executed (expected exit 1). No complete Phase 5 archive/checksum is claimed while this turn is active. Earlier originals remain untouched. Original ChatGPT exports and reviewed original-format submission delivery are still outstanding.

Status: archival process established; complete session evidence is still missing. This directory is an evidence register, not a substitute for original conversations. See [session inventory](session-inventory.md).

## What to preserve

Preserve every assessment-related ChatGPT planning, Codex implementation/debugging and other AI session. Assessment pages 3–4 require original exports/saved files without summarizing, editing or converting. Only credentials, personal information and local file paths may be redacted; log categories without repeating sensitive values. A prompt/specification/commit trailer is not a complete history. The complete-copy fallback applies only when a tool cannot export **or store** history; it does not apply to this Codex session because its native saved JSONL is accessible. Review original files privately before deciding what may be submitted; do not silently strip records or publish unrelated/private material.

## Current session investigation

Final review on 11 December 2026 verified the exact active thread `01a26575-41a3-78f0-9b64-19f314971fc5`. Its native saved format is UTF-8 JSON Lines (`.jsonl`). The source is `C:\Users\Admin\.codex\sessions\2026\12\11\rollout-2026-12-11T19-45-13-01a26575-41a3-78f0-9b64-19f314971fc5.jsonl`. Metadata matches the workspace after case-insensitive Windows path comparison; the earlier mismatch was only `c:` versus `C:`. The checked 262 records parsed successfully and contained checkpoints for the initial request, previous final response and current review request. Counts grow during this turn and do not establish final completeness. No unrelated session/index contents were inspected. No source transcript was modified or copied automatically.

[Official configuration documentation](https://learn.chatgpt.com/docs/config-file/config-advanced) describes local Codex state under `CODEX_HOME` (normally `~/.codex`), including optional history storage. [App-server documentation](https://learn.chatgpt.com/docs/app-server) describes conversation access for clients. These do not establish a verified one-click export operation in this installed client. We did not start another session, alter history configuration, read credentials or use an account-wide history export.

## Owner steps after this turn

1. Let this turn finish and the client finish saving, so its final response is present. Do not start another turn during copying. Verify the last user request and final response are in the saved history without editing it.
2. Run the following in PowerShell from the project root. It copies only the verified session, preserves bytes/format, refuses to overwrite an earlier archive, and checks for changes during copying. The source is read only.

```powershell
$sessionSource = Join-Path $env:USERPROFILE '.codex\sessions\2026\12\11\rollout-2026-12-11T19-45-13-01a26575-41a3-78f0-9b64-19f314971fc5.jsonl'
$archiveDirectory = Join-Path (Get-Location) 'prompts\private-originals'
New-Item -ItemType Directory -Path $archiveDirectory -Force | Out-Null
$archivePath = Join-Path $archiveDirectory 'codex-phase-0-final-review.original.jsonl'
if (Test-Path -LiteralPath $archivePath) { throw 'Archive exists; use a new snapshot filename.' }
$sourceHashBefore = (Get-FileHash -Algorithm SHA256 -LiteralPath $sessionSource).Hash
Copy-Item -LiteralPath $sessionSource -Destination $archivePath -ErrorAction Stop
$sourceHashAfter = (Get-FileHash -Algorithm SHA256 -LiteralPath $sessionSource).Hash
$archiveHash = (Get-FileHash -Algorithm SHA256 -LiteralPath $archivePath).Hash
if ($sourceHashBefore -ne $sourceHashAfter -or $archiveHash -ne $sourceHashAfter) { throw 'Source changed during capture; this snapshot is incomplete. Repeat after saving stops, with a new filename.' }
$archiveHash
```

3. `private-originals/` is intentionally ignored: this preserves the original locally but **does not deliver it in a Git bundle/repository**. Privately review the native archive. This session includes assessment-source text in tool results, so excluding PDF files alone does not make a public transcript safe. Prefer owner-approved private submission if redistribution is unresolved; do not remove required history to make it public.
4. For submission, place a reviewed original-format artifact in the nonignored `prompts/` directory (or use an approved accessible share link) and record its checksum. If permitted redactions are needed, keep the untouched private original, retain the saved format and record exactly which allowed categories were redacted. A restriction that cannot be addressed by the permitted redactions needs owner/assessor resolution, not a fabricated or shortened history.
5. Verify attachment availability too: this session's initial request text is present in tool output; preserve any missing assessment-related attachment separately in its original format. Hash equality proves identical captured bytes, not completeness of a tool's logging.
6. Identify/export earlier planning sessions individually; never copy the whole sessions directory or an account-wide archive. For other tools that truly cannot export or store history, preserve a complete conversation copy and name the tool. Update the inventory with tool/dates/artifact/completeness/hash/redactions and actual review status.
7. Continued turns change the live file. Capture a new version after later work; never label a growing or pre-final snapshot complete. No original transcript or missing message is reconstructed by this procedure.

## Commit attribution

Every AI-assisted commit includes the actual contributing tools. Preserve two empty lines before co-author trailers. Current Phase 0 document generation used Codex. Earlier planning authorship must be confirmed before attributing the baseline to another tool. There is no first commit yet; the owner must review Phase 0 first.

```text
docs: establish assessment architecture and development guidelines

Document the implementation contract and AI-assisted Phase 0 planning.


Co-authored-by: Codex <AI@users.noreply.github.com>
```

If the baseline was authored with ChatGPT, also add `Co-authored-by: ChatGPT <AI@users.noreply.github.com>` to the same trailer block when committing that contribution. Do not add a tool merely because it appears in an example.

## Phase 1 preservation update ? 12 December 2026

Earlier investigation/proposed-attribution statements above are historical. The owner explicitly confirmed ChatGPT's planning contribution and authorized the foundation commit; `c33840e` credits Codex and ChatGPT. Phase 1 implementation commits credit Codex only. The completed Phase 0 native session is now preserved privately and hash-verified; see session-inventory.md. Earlier ChatGPT original exports remain missing.

Current Phase 1 thread: `01a265d3-affc-7061-a042-09759145282a`, exact native source `C:\Users\Admin\.codex\sessions\2026\12\11\rollout-2026-12-11T21-28-22-01a265d3-affc-7061-a042-09759145282a.jsonl`. It includes the resumed request; do not split it into a summary or mark a pre-final snapshot complete. After the final reply and client save:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File prompts/archive-session.ps1 -Session phase1
```

The process-scoped policy option makes no persistent policy change. The script reads only allowlisted exact sessions, verifies identity, final-response ordering and terminal task_complete, refuses overwrite, copies original bytes and checks source/copy hashes. It does not modify originals or publish anything. The phase0 CheckOnly path was executed successfully. Phase1 capture deliberately remains unexecuted until this active session finishes. If further turns append to a captured source, preserve each earlier original and use a new capture filename after saving stops; never silently overwrite it.

Both this script and the older copy instructions produce ignored private evidence only. Record the final checksum/completeness in the inventory, review privacy/assessment redistribution, then include an approved original-format artifact in nonignored prompts/ or an approved accessible share link. A Git bundle excludes ignored archives. Preserve every ChatGPT export too; private preservation alone does not satisfy submission.
