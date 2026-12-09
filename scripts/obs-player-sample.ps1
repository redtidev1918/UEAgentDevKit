param(
    [Parameter(Mandatory)] [string] $Executable,
    [Parameter(Mandatory)] [int] $GamePid,
    [Parameter(Mandatory)] [long] $Hwnd,
    [Parameter(Mandatory)] [string] $Run,
    [string] $Scene = 'Game'
)

$ErrorActionPreference = 'Stop'
$gamePath = (Resolve-Path -LiteralPath $Executable).Path
$runPath = (Resolve-Path -LiteralPath $Run).Path

# The dedicated OBS profile supplies NVENC, 30 fps and the game audio source.
# This only controls recording. Use the normal controls in the visible game window.
ueagent media record --scene $Scene --exe $gamePath --pid $GamePid --hwnd $Hwnd --seconds 15 --run $runPath
if ($LASTEXITCODE -ne 0) {
    throw "OBS sample capture failed (exit $LASTEXITCODE)."
}
