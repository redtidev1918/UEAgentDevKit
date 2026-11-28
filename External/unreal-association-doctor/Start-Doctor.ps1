#requires -Version 5.1
[CmdletBinding()]
param([switch]$RepairNow, [switch]$LauncherError)
$ErrorActionPreference = 'Stop'
$core = Join-Path $PSScriptRoot 'Repair-UnrealAssociation.ps1'
$backups = Join-Path $env:LOCALAPPDATA 'UnrealAssociationDoctor\Backups'

function Write-Title([string]$Text) {
    Write-Host ''
    Write-Host ('==== ' + $Text + ' ====') -ForegroundColor Cyan
}
function Write-Good([string]$Text) { Write-Host ('[正常] ' + $Text) -ForegroundColor Green }
function Write-Bad([string]$Text)  { Write-Host ('[问题] ' + $Text) -ForegroundColor Red }
function Write-Note([string]$Text) { Write-Host ('[提示] ' + $Text) -ForegroundColor Yellow }

# Yes/no question. $DefaultYes controls what a bare Enter means; the hint shows it.
function Confirm-Choice([string]$Question, [bool]$DefaultYes) {
    $hint = if ($DefaultYes) { '（输入 Y 表示是，N 表示否；直接回车 = 是）' } else { '（输入 Y 表示是，N 表示否；直接回车 = 否）' }
    $answer = "$(Read-Host ($Question + $hint))".Trim()
    if (-not $answer) { return $DefaultYes }
    return ($answer -match '^(y|yes|是)$')
}

function Test-Administrator {
    $principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
    return $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

# Plain-language summary of the registry state. Returns the full diagnosis for callers.
function Show-Diagnosis([bool]$LauncherReportsError = $false, [switch]$Detailed) {
    # Named parameters need a hashtable; an array would be passed positionally.
    $diagArgs = @{ Mode = 'Diagnose' }
    if ($LauncherReportsError) { $diagArgs.LauncherReportsError = $true }
    $result = & $core @diagArgs | ConvertFrom-Json
    Write-Host ''
    if ($result.Before.ExtensionClass -eq 'Unreal.ProjectFile') {
        Write-Good '.uproject 文件已关联到 Unreal。'
    } else {
        Write-Bad '.uproject 文件还没有关联到 Unreal。'
    }
    if ($result.Before.TargetExists) {
        Write-Good '关联的程序存在，路径有效。'
    } else {
        Write-Bad '关联指向的程序找不到，可能是启动器被移动或重装过。'
    }
    $overrides = @($result.Before.UserOverrides).Count
    if ($overrides -gt 0) {
        if ($result.Before.MonacoPreviewKeys) {
            Write-Note ('发现 ' + $overrides + ' 个用户级设置，其中有 PowerToys 的预览项；它们有时会干扰修复，但不一定是原因。')
        } else {
            Write-Note ('发现 ' + $overrides + ' 个用户级设置，它们可能覆盖系统关联。')
        }
    }
    if ($result.Before.UserChoice -and $result.Before.UserChoice -ne 'Unreal.ProjectFile') {
        Write-Bad ('Windows 的“默认应用”把 .uproject 指给了别的程序：' + $result.Before.UserChoice + '。需要在 Windows 设置里改回。')
    }
    if ($Detailed) {
        Write-Host ''
        Write-Host '详细信息：' -ForegroundColor DarkGray
        Write-Host ('  打开命令：' + $result.Before.OpenCommand) -ForegroundColor DarkGray
        Write-Host ('  找到的关联工具：' + @($result.Candidates).Count + ' 个') -ForegroundColor DarkGray
        foreach ($candidate in $result.Candidates) { Write-Host ('    ' + $candidate) -ForegroundColor DarkGray }
        Write-Host ('  当前是否管理员：' + $result.Before.IsElevated) -ForegroundColor DarkGray
    }
    return $result
}

# Optional last step: open a real project the way a double-click does.
function Test-ProjectPrompt {
    Write-Host ''
    Write-Host '想确认真的修好了吗？把任意一个 .uproject 文件拖进这个窗口，再按回车，我会帮你打开试试（会启动 Unreal 编辑器）。'
    $answer = Read-Host '不想测试就直接按回车'
    $path = "$answer".Trim().Trim('"')
    if (-not $path) { return }
    if (-not (Test-Path -LiteralPath $path -PathType Leaf) -or [IO.Path]::GetExtension($path) -ne '.uproject') {
        Write-Note '这不是一个存在的 .uproject 文件，已跳过测试。'
        return
    }
    Write-Host '正在打开项目，最多等待 90 秒（编辑器启动可能较慢）……'
    $opened = & $core -Mode Diagnose -OpenProject $path -OpenTimeoutSeconds 90 | ConvertFrom-Json
    if ($opened.ProjectOpenVerified) {
        Write-Good '项目已经用 Unreal 编辑器打开，关联可以正常使用。'
    } else {
        Write-Note '90 秒内没有检测到编辑器打开这个项目。如果弹出了“选择应用”，请选 UnrealVersionSelector.exe 并勾选“始终使用”；也可能只是编辑器还在启动。'
    }
}

# Shown after a repair (in either window) so the user knows exactly what is left to do.
function Show-NextSteps {
    Write-Title '最后两步'
    Write-Host '1. 在系统托盘里完全退出 Epic 启动器，再重新打开，进入“虚幻引擎 → 库”。'
    Write-Host '2. 双击一个正常的 .uproject，能用 Unreal 打开就说明成功了。'
    Write-Host '   如果项目能打开、Epic 里仍有提示，可以忽略它，关联本身是好的。' -ForegroundColor DarkGray
}

function Start-Repair([bool]$LauncherReportsError = $false) {
    $diagnosis = Show-Diagnosis $LauncherReportsError
    if (-not $diagnosis.RepairReason) {
        Write-Host ''
        Write-Good '不需要修复，也不会申请管理员权限。'
        Write-Host '如果 Epic 里仍有提示：先双击一个 .uproject，能打开就可以忽略。'
        return
    }
    if (-not (Test-Administrator)) {
        Write-Host ''
        Write-Host '修复需要管理员权限。接下来 Windows 会弹出权限提示，请选“是”。'
        Write-Host '修复会在一个新窗口里进行，完成后这里会自动重新检查结果。'
        $escaped = $PSCommandPath.Replace("'", "''")
        $command = "& '$escaped' -RepairNow"
        if ($LauncherReportsError) { $command += ' -LauncherError' }
        $encoded = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($command))
        try {
            $hostName = if ($PSVersionTable.PSEdition -eq 'Core') { 'pwsh.exe' } else { 'powershell.exe' }
            $process = Start-Process -FilePath (Join-Path $PSHOME $hostName) -ArgumentList @('-NoLogo','-NoProfile','-ExecutionPolicy','RemoteSigned','-EncodedCommand',$encoded) -Verb RunAs -PassThru
        } catch {
            Write-Note '没有拿到管理员权限（可能点了“否”）。没有做任何修改，需要时重新运行并选“是”。'
            return
        }
        Write-Host '等待修复窗口完成……' -ForegroundColor DarkGray
        $process.WaitForExit()
        Write-Title '重新检查'
        $after = Show-Diagnosis
        if ($after.RegistryVerified) {
            Write-Good 'Windows 里的关联现在是正确的。'
            Show-NextSteps
            Test-ProjectPrompt
        } else {
            Write-Bad '关联仍然不正确。请查看修复窗口里的提示，或选下面的 4 看常见问题。'
        }
        return
    }
    $candidates = @($diagnosis.Candidates)
    $selected = $diagnosis.Selected
    if (-not $selected) {
        if ($candidates.Count) {
            Write-Host ''
            Write-Host '找到了多个关联工具，请选择要用的那个：'
            for ($i = 0; $i -lt $candidates.Count; $i++) { Write-Host ("  {0}. {1}" -f ($i + 1), $candidates[$i]) }
            $answer = Read-Host '输入编号，或直接回车取消'
            $index = 0
            if (-not [int]::TryParse("$answer", [ref]$index) -or $index -lt 1 -or $index -gt $candidates.Count) { return }
            $selected = $candidates[$index - 1]
        } else {
            Write-Note '没有自动找到关联工具 UnrealVersionSelector.exe。它通常在 Epic 启动器目录的 Engine\Binaries\Win64 里。'
            $selected = "$(Read-Host '粘贴 exe 的完整路径，或直接回车取消')".Trim().Trim('"')
            if (-not $selected) { return }
        }
    }
    Write-Host ''
    if ($diagnosis.RepairReason -eq 'LauncherErrorWithUserOverrides') {
        Write-Host '关联本身是对的，但有用户级设置可能干扰。接下来会：'
        Write-Host '  1. 备份相关设置  2. 把它们改名移开（不会删除）  3. 重新运行 Epic 官方工具一次'
    } else {
        Write-Host '接下来会：'
        Write-Host '  1. 备份相关设置  2. 运行 Epic 官方工具修复关联。不会修改你的项目文件'
    }
    Write-Host '开始前请关闭之前弹出的“Couldn''t update file associations”之类的旧窗口。' -ForegroundColor DarkGray
    if (-not (Confirm-Choice '现在开始吗？' $true)) { Write-Host '已取消，没有做任何修改。'; return }
    $repairArgs = @{ Mode = 'Repair'; SelectorPath = $selected }
    if ($LauncherReportsError) { $repairArgs.LauncherReportsError = $true }
    $result = & $core @repairArgs | ConvertFrom-Json
    if ($result.RegistryVerified) {
        Write-Host ''
        Write-Good 'Windows 文件关联检查已通过。'
        if ($result.Backup) { Write-Host ('备份保存在：' + $result.Backup) -ForegroundColor DarkGray }
        Show-NextSteps
        Test-ProjectPrompt
    } else { throw '修复后关联检查仍未通过，详情见备份目录里的 report.json。' }
}

# Default flow: check first, ask at most one question, repair only when it can change something.
function Invoke-OneClick {
    Write-Title '第 1 步：检查'
    $check = Show-Diagnosis
    if (-not $check.RegistryVerified) {
        Write-Title '第 2 步：修复'
        Start-Repair $false
        return
    }
    Write-Host ''
    Write-Host 'Windows 这边没有发现问题。' -ForegroundColor Green
    if (Confirm-Choice 'Epic 启动器里现在还显示“项目文件未关联”或修复报错吗？' $false) {
        Write-Title '第 2 步：修复'
        Start-Repair $true
        return
    }
    Write-Host ''
    Write-Good '一切正常，不需要修复。'
    Test-ProjectPrompt
}

function Export-LauncherReport {
    Write-Host '这会保存一份诊断报告，方便你反馈问题。只读取设置，不会修改任何东西。'
    $answer = "$(Read-Host '双击 .uproject 能正常打开吗？Y=能，N=不能，回车=没试过')".Trim()
    $projectResult = 'NotTested'
    if ($answer -match '^(y|yes)$') { $projectResult = 'UserReportedWorking' }
    if ($answer -match '^(n|no)$') { $projectResult = 'UserReportedFailure' }
    $result = & $core -Mode Diagnose -LauncherReportsError | ConvertFrom-Json
    $result | Add-Member -NotePropertyName UserReportedProjectOpen -NotePropertyValue $projectResult
    $processes = @(Get-Process EpicGamesLauncher,UnrealVersionSelector -ErrorAction SilentlyContinue | ForEach-Object {
        [pscustomobject]@{ Name=$_.ProcessName; Id=$_.Id; Path=$_.Path; Version=if ($_.Path) { (Get-Item -LiteralPath $_.Path).VersionInfo.FileVersion } else { $null } }
    })
    $result | Add-Member -NotePropertyName Processes -NotePropertyValue $processes
    $result | Add-Member -NotePropertyName CapturedAt -NotePropertyValue ([DateTimeOffset]::Now.ToString('o'))
    $directory = Join-Path $env:LOCALAPPDATA 'UnrealAssociationDoctor\Diagnostics'
    New-Item -ItemType Directory -Path $directory -Force | Out-Null
    $file = Join-Path $directory ('launcher-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '-' + [guid]::NewGuid().ToString('N').Substring(0,8) + '.json')
    $result | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath $file -Encoding UTF8
    Write-Host ''
    if ($result.RegistryVerified) {
        Write-Note 'Windows 里的关联是正确的；已记下“Epic 仍报错”。具体原因暂时无法确定。'
    } else { Write-Bad 'Windows 里的关联不正确，可以回到上一级选“重新检查并修复”。' }
    Write-Host ('报告已保存：' + $file)
    Write-Host '报告只保存在你的电脑上，没有上传。发给别人前，请先检查里面的用户名和安装路径。' -ForegroundColor DarkGray
}

# Translate the common failures into what the user should do next. The raw message stays visible.
function Show-Failure($failure) {
    $message = $failure.Exception.Message
    Write-Host ''
    Write-Bad '这一步没有完成。'
    $advice = switch -Regex ($message) {
        'elevated'                  { '需要管理员权限。请重新运行，在 Windows 权限提示里选“是”。'; break }
        'Close existing'            { '之前的修复窗口还开着。请先关掉它；看不到窗口的话，在任务管理器里结束 UnrealVersionSelector.exe，再重试。'; break }
        'UserChoice'                { '请打开 Windows 设置 → 应用 → 默认应用，搜索 .uproject，把默认应用改成 Unreal 的关联程序，然后重试。'; break }
        'No unique selector'        { '没有找到唯一的关联程序。请选择其中一个，或手动填写 UnrealVersionSelector.exe 的完整路径。'; break }
        'not named|Epic Games signed' { '这个程序不是 Epic 官方签名的关联工具，为了安全不会自动运行。请确认它来自本机的 Epic 启动器安装。'; break }
        'Unknown'                   { '发现了无法确认来源的自定义关联。为避免破坏你的设置，没有做任何修改。'; break }
        'Backup failed'             { '备份失败，所以没有做任何修改。请检查磁盘空间和权限后重试。'; break }
        'still running'             { '官方工具还在运行。请查看它的弹窗，先不要重复启动。'; break }
        '64-bit'                    { '请使用 64 位的 PowerShell。直接双击 Start.cmd 即可。'; break }
        default                     { '请不要反复重试。选下面的 4 看常见问题，或选 5 保存诊断报告。' }
    }
    Write-Host $advice -ForegroundColor Yellow
    Write-Host ('技术详情：' + $message) -ForegroundColor DarkGray
}

if ($RepairNow) {
    Write-Title '管理员修复窗口'
    try { Start-Repair ([bool]$LauncherError) } catch { Show-Failure $_ }
    Write-Host ''
    Write-Host '这个窗口的工作结束了。回到原来的窗口可以看到最终检查结果。' -ForegroundColor Cyan
    $null = Read-Host '按回车关闭此窗口'
    return
}

Write-Host ''
Write-Host '==================================================' -ForegroundColor Cyan
Write-Host '  Unreal 文件关联修复助手' -ForegroundColor Cyan
Write-Host '  解决 Epic 提示“.uproject 未关联 / 无法更新文件关联”' -ForegroundColor Cyan
Write-Host '==================================================' -ForegroundColor Cyan
Write-Host '会先检查；只有确实需要时才修复，修复前自动备份。' -ForegroundColor DarkGray
try { Invoke-OneClick } catch { Show-Failure $_ }

while ($true) {
    Write-Host ''
    Write-Title '还需要做别的吗？'
    Write-Host '  1  重新检查并修复'
    Write-Host '  2  查看详细检查结果'
    Write-Host '  3  打开备份文件夹'
    Write-Host '  4  查看常见问题'
    Write-Host '  5  保存诊断报告（反馈问题时用）'
    Write-Host '  回车  退出'
    $choice = "$(Read-Host '请输入数字')".Trim()
    if (-not $choice -or $choice -eq '0') { break }
    try {
        switch ($choice) {
            '1' { Invoke-OneClick }
            '2' { $null = Show-Diagnosis $false -Detailed }
            '3' {
                if (Test-Path -LiteralPath $backups) { Start-Process explorer.exe -ArgumentList ('"' + $backups + '"') }
                else { Write-Note '还没有备份。只有执行过修复才会生成备份。' }
            }
            '4' { Start-Process notepad.exe -ArgumentList ('"' + (Join-Path $PSScriptRoot 'docs\TROUBLESHOOTING.md') + '"') }
            '5' { Export-LauncherReport }
            default { Write-Note '请输入 1 到 5，或直接回车退出。' }
        }
    } catch { Show-Failure $_ }
}
Write-Host '已退出。'
