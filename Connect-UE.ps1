param(
    [string]$Project,
    [string]$Capability = 'auto',
    [string]$Client = 'codex',
    [string]$Engine,
    [switch]$Preview,
    [switch]$EnablePlugins,
    [switch]$NoRegister
)
$arguments = @('connect', '--capability', $Capability, '--client', $Client)
if ($Project) { $arguments += @('--project', (Resolve-Path -LiteralPath $Project).Path) }
if ($Engine) { $arguments += @('--engine', $Engine) }
if ($Preview) { $arguments += '--dry-run' }
if ($EnablePlugins) { $arguments += '--auto-enable' }
if ($NoRegister) { $arguments += '--no-register' }
$source = Join-Path $PSScriptRoot 'ueagent.py'
if (Test-Path -LiteralPath $source) { & uv run --project $PSScriptRoot python $source @arguments }
else { & (Join-Path $PSScriptRoot 'ueagent.exe') @arguments }
exit $LASTEXITCODE
