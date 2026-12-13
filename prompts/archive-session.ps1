param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('phase0', 'phase1', 'phase2', 'phase3', 'phase4', 'phase5', 'phase5b', 'phase5bpolish', 'phase6', 'phase7', 'phase7diagnostics', 'submission')]
    [string] $Session,
    [switch] $CheckOnly
)
$ErrorActionPreference = 'Stop'
$sessions = @{
    submission = @('rollout-2026-12-13T11-13-33-01a26ded-864a-7472-a822-093f20eed33b.jsonl', '01a26ded-864a-7472-a822-093f20eed33b', 'codex-submission-final.original.jsonl')
    phase7diagnostics = @('rollout-2026-12-13T11-13-33-01a26ded-864a-7472-a822-093f20eed33b.jsonl', '01a26ded-864a-7472-a822-093f20eed33b', 'codex-phase-7-diagnostics.original.jsonl')
    phase7 = @('rollout-2026-12-13T11-13-33-01a26ded-864a-7472-a822-093f20eed33b.jsonl', '01a26ded-864a-7472-a822-093f20eed33b', 'codex-phase-7.original.jsonl')
    phase6 = @('rollout-2026-12-13T11-13-33-01a26ded-864a-7472-a822-093f20eed33b.jsonl', '01a26ded-864a-7472-a822-093f20eed33b', 'codex-phase-6.original.jsonl')
    phase0 = @('rollout-2026-12-11T19-45-13-01a26575-41a3-78f0-9b64-19f314971fc5.jsonl', '01a26575-41a3-78f0-9b64-19f314971fc5', 'codex-phase-0-final-review.original.jsonl')
    phase1 = @('rollout-2026-12-11T21-28-22-01a265d3-affc-7061-a042-09759145282a.jsonl', '01a265d3-affc-7061-a042-09759145282a', 'codex-phase-1-final.original.jsonl')
    phase2 = @('rollout-2026-12-12T06-23-59-01a267be-1025-78d0-b5da-d6d5d9d46577.jsonl', '01a267be-1025-78d0-b5da-d6d5d9d46577', 'codex-phase-2.original.jsonl')
    phase3 = @('rollout-2026-12-12T06-23-59-01a267be-1025-78d0-b5da-d6d5d9d46577.jsonl', '01a267be-1025-78d0-b5da-d6d5d9d46577', 'codex-phase-3.original.jsonl')
    phase4 = @('rollout-2026-12-12T06-23-59-01a267be-1025-78d0-b5da-d6d5d9d46577.jsonl', '01a267be-1025-78d0-b5da-d6d5d9d46577', 'codex-phase-4.original.jsonl')
    phase5 = @('rollout-2026-12-12T06-23-59-01a267be-1025-78d0-b5da-d6d5d9d46577.jsonl', '01a267be-1025-78d0-b5da-d6d5d9d46577', 'codex-phase-5.original.jsonl')
    phase5b = @('rollout-2026-12-12T06-23-59-01a267be-1025-78d0-b5da-d6d5d9d46577.jsonl', '01a267be-1025-78d0-b5da-d6d5d9d46577', 'codex-phase-5b.original.jsonl')
    phase5bpolish = @('rollout-2026-12-12T06-23-59-01a267be-1025-78d0-b5da-d6d5d9d46577.jsonl', '01a267be-1025-78d0-b5da-d6d5d9d46577', 'codex-phase-5b-polish.original.jsonl')
}
$entry = $sessions[$Session]
$sessionDate = if ($Session -in @('phase6', 'phase7', 'phase7diagnostics', 'submission')) { '2026\12\13' } elseif ($Session -in @('phase2', 'phase3', 'phase4', 'phase5', 'phase5b', 'phase5bpolish')) { '2026\12\12' } else { '2026\12\11' }
$source = Join-Path $env:USERPROFILE ('.codex\sessions\' + $sessionDate + '\' + $entry[0])
function Read-SharedBytes([string] $Path) {
    $stream = [System.IO.File]::Open($Path, [System.IO.FileMode]::Open, [System.IO.FileAccess]::Read, [System.IO.FileShare]::ReadWrite)
    $buffer = [System.IO.MemoryStream]::new()
    try { $stream.CopyTo($buffer); return ,$buffer.ToArray() }
    finally { $stream.Dispose(); $buffer.Dispose() }
}
function Get-BytesHash([byte[]] $Bytes) {
    $algorithm = [System.Security.Cryptography.SHA256]::Create()
    try { return ([System.BitConverter]::ToString($algorithm.ComputeHash($Bytes))).Replace('-', '') }
    finally { $algorithm.Dispose() }
}
# The client may retain a write handle after a completed turn. Read with sharing,
# validate the same byte snapshot we copy, then prove the live source stayed equal.
$snapshot = Read-SharedBytes $source
$rows = @([System.Text.Encoding]::UTF8.GetString($snapshot).Split("`n") | Where-Object { $_.Trim() } | ForEach-Object { $_ | ConvertFrom-Json })
if ($rows[0].payload.id -ne $entry[1]) { throw 'Session identity mismatch.' }
$lastUser = -1
$lastFinal = -1
for ($index = 0; $index -lt $rows.Count; $index++) {
    $row = $rows[$index]
    if ($row.type -eq 'response_item' -and $row.payload.role -eq 'user') { $lastUser = $index }
    if ($row.type -eq 'response_item' -and $row.payload.role -eq 'assistant' -and $row.payload.phase -eq 'final_answer') { $lastFinal = $index }
}
if ($lastUser -lt 0 -or $lastFinal -le $lastUser -or $rows[-1].payload.type -ne 'task_complete') {
    throw 'Session is still active or lacks a final reply after its last request. Capture only after the turn finishes.'
}
$before = Get-BytesHash $snapshot
if ((Get-BytesHash (Read-SharedBytes $source)) -ne $before) { throw 'Source changed during validation; capture is incomplete.' }
if ($CheckOnly) { Write-Output "Verified saved session $Session : $before"; return }
$directory = Join-Path $PSScriptRoot 'private-originals'
New-Item -ItemType Directory -Path $directory -Force | Out-Null
$destination = Join-Path $directory $entry[2]
if (Test-Path -LiteralPath $destination) { throw 'Archive exists; do not overwrite an original.' }
$output = [System.IO.File]::Open($destination, [System.IO.FileMode]::CreateNew, [System.IO.FileAccess]::Write, [System.IO.FileShare]::None)
try { $output.Write($snapshot, 0, $snapshot.Length) } finally { $output.Dispose() }
$after = Get-BytesHash (Read-SharedBytes $source)
$captured = (Get-FileHash -Algorithm SHA256 -LiteralPath $destination).Hash
if ($before -ne $after -or $after -ne $captured) { throw 'Source changed; capture is incomplete. Retain it as a snapshot and capture again after saving stops.' }
Write-Output "$destination : $captured"
Write-Output 'Private preservation only. Review and prepare an original-format submission artifact, then update the inventory.'
