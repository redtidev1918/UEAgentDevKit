param(
    [Parameter(Mandatory)]
    [string] $Output
)

$ErrorActionPreference = 'Stop'
$template = Join-Path $PSScriptRoot '../Tools/TestHost'
$destination = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Output)
if (Test-Path -LiteralPath $destination) {
    throw 'Choose a new directory for the disposable UE 5.9 TestHost.'
}
New-Item -ItemType Directory -Path $destination | Out-Null
Copy-Item -LiteralPath (Join-Path $template 'Source') -Destination $destination -Recurse

$project = Get-Content -LiteralPath (Join-Path $template 'AgentDevTestHost.uproject') -Raw | ConvertFrom-Json
$project.EngineAssociation = '5.9'
foreach ($name in @('BlueprintToolsets', 'PythonScriptPlugin', 'EditorScriptingUtilities')) {
    $project.Plugins += [pscustomobject]@{Name = $name; Enabled = $true; TargetAllowList = @('Editor')}
}
$descriptor = Join-Path $destination 'AgentDevTestHost.uproject'
[IO.File]::WriteAllText($descriptor, ($project | ConvertTo-Json -Depth 6))

$python = (New-Item -ItemType Directory -Path (Join-Path $destination 'Content/Python') -Force).FullName
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'ue59-testhost-fixture.py') -Destination (Join-Path $python 'init_unreal.py')
Write-Output $descriptor
