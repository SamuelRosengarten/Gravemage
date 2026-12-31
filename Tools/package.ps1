<#
Builds a standalone game that runs without Unreal.
  .\Tools\package.ps1 [-Configuration Shipping|Development] [-Out D:\RPG-Demo]
Runs at low priority, so that the PC stays usable.
#>
param([ValidateSet('Shipping', 'Development')][string]$Configuration = 'Shipping', [string]$Out = 'D:\RPG-Demo')

$project = (Resolve-Path "$PSScriptRoot\..\RPG.uproject").Path
$uat = 'C:\Users\User\Epic Games\UE_5.9\Engine\Build\BatchFiles\RunUAT.bat'
[Diagnostics.Process]::GetCurrentProcess().PriorityClass = 'BelowNormal'   # Inherited by everything it starts
& $uat BuildCookRun "-project=$project" -noP4 -utf8output -nocompileeditor -installed -platform=Win64 "-clientconfig=$Configuration" `
    -build -cook -stage -pak -iostore -compressed -prereqs -archive "-archivedirectory=$Out" -unattended
"exit $LASTEXITCODE"
