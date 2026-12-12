$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)

function Invoke-Docker {
    param([string[]] $DockerArguments)
    & docker @DockerArguments
    if ($LASTEXITCODE -ne 0) { throw "Docker check failed (exit $LASTEXITCODE)." }
}

Invoke-Docker -DockerArguments @('compose', 'config', '--quiet')
Invoke-Docker -DockerArguments @('compose', 'build', 'backend', 'frontend')
Invoke-Docker -DockerArguments @('compose', '--profile', 'test', 'run', '--rm', 'backend-test', 'ruff', 'check', '.')
Invoke-Docker -DockerArguments @('compose', '--profile', 'test', 'run', '--rm', 'backend-test', 'ruff', 'format', '--check', '.')
Invoke-Docker -DockerArguments @('compose', '--profile', 'test', 'run', '--rm', 'backend-test', 'pytest', '--cov=app', '--cov-branch')
foreach ($task in @('typecheck', 'lint', 'test', 'build')) {
    Invoke-Docker -DockerArguments @('compose', '--profile', 'test', 'run', '--rm', 'frontend-test', 'npm', 'run', $task)
}
Invoke-Docker -DockerArguments @('compose', 'up', '-d', '--wait')
foreach ($endpoint in @('http://localhost:8000/health/live', 'http://localhost:8000/health/ready', 'http://localhost:5173/health/ready')) {
    $response = Invoke-RestMethod -Uri $endpoint -TimeoutSec 5
    Write-Output "$endpoint : $($response.status)"
}
& git diff --check
if ($LASTEXITCODE -ne 0) { throw 'Git whitespace check failed.' }
