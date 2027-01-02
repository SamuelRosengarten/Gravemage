# Runs Blender at low priority, and not while somebody plays:  quiet.ps1 <script.py> <arguments>
# Waits up to 90 minutes until nobody plays and at most one other worker has a Blender open. Never stops either of them
$until = (Get-Date).AddMinutes(90)
while ((Get-Process -Name "RPG", "RPG-Win64-Shipping" -ErrorAction SilentlyContinue) -or @(Get-Process -Name "blender" -ErrorAction SilentlyContinue).Count -ge 2) {
    if ((Get-Date) -gt $until) { Write-Output "THE GAME OR TWO OTHER BLENDERS ARE STILL RUNNING"; exit 9 }
    Start-Sleep -Seconds 5
}
$script = Join-Path $PSScriptRoot $args[0]
$rest = ($args | Select-Object -Skip 1 | ForEach-Object { '"' + $_ + '"' }) -join ' '
$info = New-Object System.Diagnostics.ProcessStartInfo "D:\Blender\blender-5.3.1-windows-x64\blender.exe", "--background --factory-startup --python `"$script`" -- $rest"
$info.UseShellExecute = $false; $info.RedirectStandardOutput = $true; $info.RedirectStandardError = $true
$run = [System.Diagnostics.Process]::Start($info)
$run.PriorityClass = "BelowNormal"
$errors = $run.StandardError.ReadToEndAsync()
$text = $run.StandardOutput.ReadToEnd()
$run.WaitForExit()
($text -split "`n") + ($errors.Result -split "`n") | Where-Object { $_ -match "Error|error|Traceback|File |faces|baked|in all|triangles|PROBLEM|:.*\{|through" -and $_ -notmatch "Saved:" } | Select-Object -Last 40
exit $run.ExitCode
