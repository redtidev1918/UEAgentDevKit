$ErrorActionPreference = 'Stop'
$path = Join-Path ([Environment]::GetFolderPath('DesktopDirectory')) 'Connect Unreal Engine.lnk'
$shell = New-Object -ComObject WScript.Shell
$link = $shell.CreateShortcut($path)
$target = Join-Path $PSScriptRoot 'Connect-UE.cmd'
if ((Test-Path $path) -and $link.TargetPath -ne $target) { throw "Another shortcut already exists at $path" }
$link.TargetPath = $target
$link.WorkingDirectory = $PSScriptRoot
$link.Description = 'Connect an Unreal Engine project using AUTO discovery'
$link.Save()
Write-Output $path
