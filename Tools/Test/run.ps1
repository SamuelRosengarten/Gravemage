<#
Plays a script from this folder in the real renderer, off screen, and collects its screenshots and log.
  .\Tools\Test\run.ps1 forest
  .\Tools\Test\run.ps1 autoplay -TimeoutSeconds 3000
#>
param([string]$Name = 'forest', [int]$Width = 1920, [int]$Height = 1080, [int]$TimeoutSeconds = 900, [string[]]$Extra = @())

$root = (Resolve-Path "$PSScriptRoot\..\..").Path
$engine = 'C:\Users\User\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe'
$out = "$root\Saved\Test\$Name"
New-Item -ItemType Directory -Force $out | Out-Null
# The engine numbers a screenshot instead of replacing it
Get-ChildItem $out -Filter *.png | ForEach-Object { Remove-Item -LiteralPath $_.FullName }
$script = "$out\script.txt"
(Get-Content "$PSScriptRoot\$Name.txt") -replace '@OUT@', ($out -replace '\\', '/') | Set-Content $script -Encoding ascii

$arguments = @("`"$root\RPG.uproject`"", '-game', '-RenderOffscreen', '-ForceRes', "-ResX=$Width", "-ResY=$Height", '-unattended',
    '-nosplash', '-nosound', '-saveddirsuffix=Test', "-RPGScript=`"$script`"", "-abslog=`"$out\log.txt`"") + $Extra
$process = Start-Process $engine $arguments -PassThru
if (-not $process.WaitForExit($TimeoutSeconds * 1000)) { $process.Kill(); 'TIMED OUT' }
"exit $($process.ExitCode)"
Select-String "$out\log.txt" -Pattern 'LogRPG|Fatal|Ensure|Assertion|Error: ' | Select-Object -First 80 | ForEach-Object Line
# The play-test bot reports at the end, long after the first 80 lines
Select-String "$out\log.txt" -Pattern 'Autoplay:|Encounter:' | ForEach-Object { $_.Line -replace '^.*?LogRPG: (\w+: )?(?=Autoplay|Encounter)', '' }
# Drop the number the engine appends
Get-ChildItem $out -Filter *00000.png | ForEach-Object { Move-Item -LiteralPath $_.FullName ($_.FullName -replace '00000\.png$', '.png') -Force }
Get-ChildItem $out -Filter *.png | Select-Object Name, Length
