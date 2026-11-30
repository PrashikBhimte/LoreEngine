# Create the branded Explorer launcher for a local Windows source checkout.
$ErrorActionPreference = 'Stop'
$repository = Split-Path -Parent $PSScriptRoot
$python = Join-Path $repository '.venv\Scripts\pythonw.exe'
$icon = Join-Path $repository 'loreengine\editor\branding\LoreEngine.ico'
foreach ($file in @($python, $icon)) {
    if (-not (Test-Path -LiteralPath $file -PathType Leaf)) {
        throw "Required launcher file is missing: $file"
    }
}

$output = Join-Path $repository 'build'
New-Item -ItemType Directory -Path $output -Force | Out-Null
$shortcutPath = Join-Path $output 'LoreEngine Editor.lnk'
$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($shortcutPath)
$shortcut.TargetPath = $python
$shortcut.Arguments = '-m loreengine.editor'
$shortcut.WorkingDirectory = $repository
$shortcut.Description = 'LoreEngine Editor'
$shortcut.IconLocation = "$icon,0"
$shortcut.Save()
Write-Output $shortcutPath
