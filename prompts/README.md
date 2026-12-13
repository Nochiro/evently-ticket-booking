# Assessment AI conversations

This register identifies every assessment conversation reported by the owner or
verified in native Codex metadata. The linked JSONL files are full native saved
checkpoints with only permitted privacy redactions. This register is not a
replacement for original conversation history.

## Conversation register

| Conversation | Assessment coverage | Corresponding original-format evidence | Current completeness |
|---|---|---|---|
| ChatGPT — one owner-confirmed conversation | Planning, architecture, implementation guidance, deployment troubleshooting and submission preparation | [Owner-provided share link](https://chatgpt.com/share/6b1ea9f5-aa60-83ec-822e-5cc7c0b012bf) | HTTP 200 and share-page title verified; full conversation content/coverage not independently established. Refresh after the final discussion and verify recipient access. No additional ChatGPT sessions are reported. |
| Codex `01a26575-41a3-78f0-9b64-19f314971fc5` | Phase 0 requirements, approved architecture and final review | [Complete Phase 0 native JSONL](native/codex-phase-0-final-review.redacted.jsonl) | Complete saved checkpoint; 314 records; exact private source verified |
| Codex `01a265d3-affc-7061-a042-09759145282a` | Phase 1 implementation and resumed completion | [Complete Phase 1 native JSONL](native/codex-phase-1-final.redacted.jsonl), [differing earlier native capture](native/codex-phase-1.redacted.jsonl) | Authoritative complete source: 367 records. Earlier differing saved capture: 368 records; preserved separately without combining/reconstructing versions |
| Codex `01a267be-1025-78d0-b5da-d6d5d9d46577` | Phases 2, 3, 4, 5, 5B and final venue/capacity polish, including debugging and verification | [Entire continuing native JSONL](native/codex-phase-2.redacted.jsonl) | Complete saved thread; 3,141 records. Phase-2 and Phase-5B-polish private files are identical copies, not separate conversations. |
| Codex `01a26ded-864a-7472-a822-093f20eed33b` | Phase 6 integration, cookie persistence, security/craftsmanship audit; Phase 7 production setup; later Render debugging and final submission preparation | [Phase 6 checkpoint](native/codex-phase-6.redacted.jsonl), [Phase 7 checkpoint](native/codex-phase-7.redacted.jsonl) | 920 / 1,462-record complete earlier checkpoints only. Later deployment debugging and final preparation remain in the active native source; final whole-thread capture is pending. |

No separate Phase 3/4/5/5B conversation is missing: those phases share the full
continuing thread above. Do not split, reconstruct or summarize it. The current
Phase 6/7 thread likewise must be captured whole, including its later debugging,
previous final preparation and this compliance request. A Phase 7 checkpoint
does not by itself cover later work.

## Privacy review and archive inventory

[The full private-original inventory](session-inventory.md) identifies all eight
archived Codex files across four unique threads, including duplicate and incomplete
snapshots, plus six original request attachments. All private originals remain
unchanged and Git-ignored. The byte-identical duplicate and incomplete prefix snapshot remain
private; the differing Phase 1 saved version is also supplied separately, preserving
both native versions without combining/reconstructing records.

[Privacy review manifest](native/privacy-review.json) records original/reviewed
SHA-256 hashes, byte/record counts, permitted redaction categories and verification.
Only credential material, personal contact information and local path prefixes
were redacted, directly within original JSON string-token spans. Test/example
connection credential values were also masked where matched; required AI trailer
addresses and documented fictional example identities remain. No records, code,
messages, timestamps, roles or ordering were removed, reconstructed or reformatted
apart from those exact permitted spans. Native JSONL stays native JSONL.

Each copy parsed successfully, preserved original record count, timestamps, order
and conversation identity, and passed last-user/final-reply/terminal-completion
checks. All 14 known local secret inputs and token/key/hash patterns were checked;
the prepared copies have no residual detected sensitive candidates. Forty distinct
embedded images were checked: 21 match approved tracked screenshots byte-for-byte;
19 additional images were visually inspected and show fictional Evently UI, with
no observed credentials/private-data findings. Image payloads remain unchanged.
This automated
review with targeted inspection is not a guarantee that every possible private
value has been detected. Archives include the assessment instructions and tool
output; do not publish them without owner approval. No push/publication occurred.

`private-originals/` is excluded from Git; `native/` is intentionally includable.
The production build allowlist excludes all prompts. Never force-add private
originals. Git bundles contain only committed files, so verify the reviewed native
files and this manifest are committed before the final delivery artifact.

## Capture this final Codex session after completion

1. Finish this conversation and let the client save the final reply. Do not start
   another turn during capture. From the repository root run:

   ```powershell
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File ./prompts/archive-session.ps1 -Session submission
   ```

   This exact allowlisted source is the continuing Phase 6/7 thread. The helper
   reads with sharing, checks the last request/final reply and terminal task_complete,
   refuses an active source or overwrite, and verifies stable source/copy hashes.
   It creates ignored `private-originals/codex-submission-final.original.jsonl`.
   The premature-capture guard was tested; no complete final export is claimed yet.
2. Privacy-review that entire new original before copying anything into tracked
   `prompts/native/`. The current workspace has the review helper at
   `.verification/compliance-prepare-native.py`; run it with `--final` only after
   capture. It prepares the final native copy and updated manifest in ignored
   `.verification/`, checks permitted spans and completeness, and does not stage,
   commit, publish or alter the private original. This is a workspace helper,
   not a distributed application dependency; on another machine perform the same
   review directly against the unchanged native original.
3. Inspect the prepared report and new material privately. Allow only credentials,
   personal information and local paths to be redacted; never shorten, convert or
   remove records. Preserve the unredacted original. Copy the reviewed
   `codex-submission-final.redacted.jsonl` into `prompts/native/` and update
   `native/privacy-review.json` with the new verified entry. Record both SHA-256
   hashes and original/reviewed record counts; validate every JSONL record and
   preserve final ordering. Update this register and the inventory to mark the
   final capture complete only after those checks actually pass.
4. Run `git check-ignore prompts/private-originals/codex-submission-final.original.jsonl`
   (must identify the ignored original) and
   `git check-ignore prompts/native/codex-submission-final.redacted.jsonl`
   (must return exit 1: reviewed copy is not ignored). Stage only the reviewed
   copy, manifest and updated register. Commit with two empty lines before
   `Co-authored-by: Codex <AI@users.noreply.github.com>`, using
   `git commit --cleanup=verbatim --file <reviewed-message-file>`.
5. Refresh the single ChatGPT share after its final discussion and verify the
   recipient can see the complete assessment conversation. A complete original
   export is an alternative if the share cannot provide that evidence. Update its
   link/verification status without fabricating additional sessions.

If a completed final filename already exists and work later continues, preserve
that original and allowlist a new destination for a new whole-thread capture.
Never overwrite an original or label an active snapshot complete. No archive,
repository, share update or bundle is pushed/published automatically by this procedure.
