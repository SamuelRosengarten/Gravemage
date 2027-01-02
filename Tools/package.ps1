<#
Builds a standalone game that runs without Unreal.
  .\Tools\package.ps1 [-Configuration Shipping|Development] [-Out D:\RPG-Demo] [-Dlss]
-Dlss is only for the user's own copy, never for a release: the plugin is a beta that NVIDIA does not want shipped.
Runs at low priority, so that the PC stays usable.
#>
param([ValidateSet('Shipping', 'Development')][string]$Configuration = 'Shipping', [string]$Out = 'D:\RPG-Demo', [switch]$Dlss)

$project = (Resolve-Path "$PSScriptRoot\..\RPG.uproject").Path
$uat = 'C:\Users\User\Epic Games\UE_5.9\Engine\Build\BatchFiles\RunUAT.bat'
[Diagnostics.Process]::GetCurrentProcess().PriorityClass = 'BelowNormal'   # Inherited by everything it starts
$kept = [IO.File]::ReadAllText($project)
if ($Dlss) {
    $open = [regex]::Replace($kept, '(?s)("Name":\s*"DLSS".*?"TargetAllowList":\s*\[)(\s*)"Editor"', '$1$2"Editor", "Game"')
    if ($open -eq $kept) { throw 'DLSS is not in RPG.uproject as expected' }
    [IO.File]::WriteAllText($project, $open)
}
try {
& $uat BuildCookRun "-project=$project" -noP4 -utf8output -nocompileeditor -installed -platform=Win64 "-clientconfig=$Configuration" `
    -build -cook -stage -pak -iostore -compressed -prereqs -archive "-archivedirectory=$Out" -unattended
"exit $LASTEXITCODE"
}
finally { if ($Dlss) { [IO.File]::WriteAllText($project, $kept) } }
