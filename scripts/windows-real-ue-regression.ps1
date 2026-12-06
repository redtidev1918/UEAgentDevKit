#Requires -Version 7.2
[CmdletBinding()]
param(
    [Parameter(Mandatory)] [string] $Engine,
    [Parameter(Mandatory)] [string] $TestHost,
    [Parameter(Mandatory)] [string] $Artifacts,
    [ValidateSet('native', 'editor', 'package', 'obs', 'wgc')] [string[]] $Batch = @('native'),
    [string] $Project,
    [string] $Scenario,
    [string] $Widget,
    [string] $Blueprint,
    [string] $AnimBP,
    [string] $Niagara,
    [string] $ShippingProject,
    [string] $WindowExe,
    [int] $WindowPID,
    [long] $WindowID,
    [string] $ObsScene,
    [int] $ObsPort = 4455,
    [double] $Seconds = 8
)

$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
if (-not $IsWindows -or -not [Environment]::Is64BitProcess) {
    throw 'Run this script with 64-bit PowerShell on the Windows UE workstation.'
}
$engineRoot = (Resolve-Path -LiteralPath $Engine).Path
$testHostPath = (Resolve-Path -LiteralPath $TestHost).Path
$ueagentPath = (Get-Command ueagent -CommandType Application).Source
$engineVersion = Get-Content -Raw -LiteralPath (Join-Path $engineRoot 'Engine/Build/Build.version') | ConvertFrom-Json
if ("$($engineVersion.MajorVersion).$($engineVersion.MinorVersion).$($engineVersion.PatchVersion)" -ne '5.8.4') {
    throw 'Use the UE 5.8.4 installation specified by the final regression matrix.'
}
$env:UE5_ROOT = $engineRoot
$env:UEAGENT_ARTIFACTS = (New-Item -ItemType Directory -Force -Path $Artifacts).FullName
$env:TEMP = (New-Item -ItemType Directory -Force -Path (Join-Path $env:UEAGENT_ARTIFACTS 'tmp')).FullName
$env:TMP = $env:TEMP
$run = (New-Item -ItemType Directory -Path (Join-Path $env:UEAGENT_ARTIFACTS (
    'WindowsRegression/' + [datetime]::UtcNow.ToString('yyyyMMddTHHmmssZ') + '-' + [guid]::NewGuid().ToString('N').Substring(0,8)
)) -Force).FullName
$results = [System.Collections.Generic.List[object]]::new()
$git = Get-Command git -CommandType Application -ErrorAction SilentlyContinue
$revision = if ($git) { & $git.Source -C $PSScriptRoot rev-parse HEAD 2>$null } else { $null }

function Invoke-Check([string] $Name, [string[]] $ArgumentList) {
    $stdout = Join-Path $run "$Name.stdout"
    $stderr = Join-Path $run "$Name.stderr"
    & $ueagentPath @ArgumentList 1> $stdout 2> $stderr
    $code = $LASTEXITCODE
    $results.Add([ordered]@{
        check = $Name
        exitCode = $code
        status = if ($code -eq 0) { 'COMMAND_OK' } else { 'FAIL' }
        arguments = $ArgumentList
        stdout = $stdout
        stderr = $stderr
    })
    Write-Host "$Name [$code]"
    return $code
}

function Require-Storage([string] $Path, [int] $Peak, [string] $Name) {
    if ((Invoke-Check $Name @('hygiene','preflight',$Path,'--peak-gib',"$Peak")) -ne 0) {
        throw "Storage gate failed. See $run"
    }
}

try {
    Require-Storage $run 4 'artifact-volume'
    foreach ($step in $Batch) {
        switch ($step) {
            'native' {
                Require-Storage $testHostPath 4 'native-volume'
                $case = 'DevKit.Observation.ActorLocation'
                [void](Invoke-Check 'doctor' @('doctor','--project',$testHostPath,'--engine',$engineRoot,'--verbose'))
                if ((Invoke-Check 'native' @('run','--native','--project',$testHostPath,'--engine',$engineRoot,
                        '--test',$case,'--timeout','900')) -eq 0) {
                    $nativeRun = Get-Content -LiteralPath (Join-Path $run 'native.stdout') -TotalCount 1
                    [void](Invoke-Check 'native-report' @('check-report',(Join-Path $nativeRun 'Automation/index.json'),'--test',$case))
                }
                [void](Invoke-Check 'association' @('association'))
            }
            'editor' {
                if (-not ($Project -and $Scenario -and $Widget -and $Blueprint -and $AnimBP -and $Niagara)) {
                    throw 'editor requires Project, Scenario, Widget, Blueprint, AnimBP and Niagara.'
                }
                $target = (Resolve-Path -LiteralPath $Project).Path
                $profile = (Resolve-Path -LiteralPath $Scenario).Path
                Require-Storage $target 8 'editor-volume'
                $base = @('connect','--project',$target,'--engine',$engineRoot,'--no-install','--no-register','--verbose')
                [void](Invoke-Check 'mcp-auto' ($base + @('--capability','editor')))
                [void](Invoke-Check 'blueprint' ($base + @('--capability','blueprint','--asset',$Blueprint)))
                [void](Invoke-Check 'animgraph' ($base + @('--capability','animgraph','--asset',$AnimBP)))
                [void](Invoke-Check 'niagara' ($base + @('--capability','niagara','--asset',$Niagara)))
                [void](Invoke-Check 'umg' ($base + @('--capability','umg','--widget',$Widget)))
                [void](Invoke-Check 'scenario' @('scenario',$target,'--profile',$profile,'--mode','release','--verbose'))
            }
            'package' {
                if (-not $ShippingProject) { throw 'package requires a disposable ShippingProject.' }
                $target = (Resolve-Path -LiteralPath $ShippingProject).Path
                Require-Storage $target 30 'package-volume'
                Require-Storage $run 30 'package-output-volume'
                [void](Invoke-Check 'package-before' @('hygiene','package-status',$target))
                [void](Invoke-Check 'package-build' @('hygiene','package-build',$target,'--engine',$engineRoot))
                [void](Invoke-Check 'package-after' @('hygiene','package-status',$target))
            }
            { $_ -in 'obs','wgc' } {
                if (-not ($WindowExe -and $WindowPID -gt 0 -and $WindowID -gt 0)) {
                    throw 'obs and wgc require WindowExe, WindowPID and WindowID from media windows.'
                }
                $exe = (Resolve-Path -LiteralPath $WindowExe).Path
                $identity = @('--exe',$exe,'--pid',"$WindowPID",'--hwnd',"$WindowID",'--run',$run,
                    '--seconds',$Seconds.ToString([Globalization.CultureInfo]::InvariantCulture))
                [void](Invoke-Check "$step-windows" @('media','windows','--exe',$exe))
                if ($step -eq 'obs') {
                    if (-not $ObsScene) { throw 'obs requires a dedicated ObsScene.' }
                    [void](Invoke-Check 'obs' (@('media','record','--scene',$ObsScene,'--port',"$ObsPort") + $identity))
                } else {
                    [void](Invoke-Check 'wgc' (@('media','window') + $identity))
                }
            }
        }
    }
} finally {
    [ordered]@{
        scope = 'Windows real UE invocation and evidence collection'
        engine = $engineRoot
        engineBuild = $engineVersion
        ueagent = $ueagentPath
        revision = $revision
        batches = $Batch
        acceptance = 'REQUIRES_REVIEW'
        commands = @($results.ToArray())
    } | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath (Join-Path $run 'manifest.json') -Encoding utf8
    Write-Host "Evidence $run"
}
if ($results | Where-Object status -eq 'FAIL') { exit 1 }
