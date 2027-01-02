# Run in Windows PowerShell or PowerShell 7. Keep the original application ZIP.
[CmdletBinding()]
param(
    [ValidateRange(0, 999999999)][int]$Device = 0,
    [string]$Output,
    [string]$Archive,
    [switch]$FromSource
)
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$exe = Join-Path $root 'pyCME.exe'
if ($FromSource) {
    if ($Archive) { throw 'A source run cannot certify a ZIP.' }
    $root = Split-Path -Parent $root
    $exe = Join-Path $root '.venv\Scripts\python.exe'
    if (!(Test-Path -LiteralPath (Join-Path $root 'pycme_app.py') -PathType Leaf)) {
        throw 'Use -FromSource only from a pyCME checkout.'
    }
} elseif (!$Archive) {
    $build = Get-Content -LiteralPath (Join-Path $root 'BUILD.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    $name = "pyCME-$($build.version)-windows-x64.zip"
    $parent = Split-Path -Parent $root
    $candidates = @(Join-Path $parent $name)
    $above = Split-Path -Parent $parent
    if ($above) { $candidates += Join-Path $above $name }
    $Archive = $candidates | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -First 1
    if (!$Archive) { throw "Specify -Archive with the path to the original $name" }
}
if (!$Output) {
    $base = if ($FromSource) { Join-Path $root 'build' } else { Split-Path -Parent $root }
    $Output = Join-Path $base "pyCME-GPU-$Device-$(Get-Date -Format yyyyMMdd-HHmmss)-$PID"
}
$Output = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Output).TrimEnd('\')
if (Test-Path -LiteralPath $Output) { throw "Choose an unused output directory: $Output" }
if (!$FromSource -and $Output.StartsWith("$root\", [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Choose an output directory outside the extracted application.'
}
$arguments = "--self-test-gpu ""$Output"" --device $Device"
if ($FromSource) {
    $arguments = "-B ""$root\pycme_app.py"" $arguments"
} else {
    $zip = (Resolve-Path -LiteralPath $Archive).Path
    $arguments += " --archive ""$zip"""
}
$oldPlatform = $env:QT_QPA_PLATFORM
$oldFontDir = $env:QT_QPA_FONTDIR
try {
    $env:QT_QPA_PLATFORM = 'offscreen'
    # Qt's offscreen plugin may not find Windows fonts in an SSH session.
    if (!$oldFontDir) {
        $env:QT_QPA_FONTDIR = Join-Path $env:SystemRoot 'Fonts'
    }
    Write-Host "Running desktop, numerical and sweep checks on device $Device"
    Write-Host "Results: $Output"
    $process = Start-Process -FilePath $exe -WorkingDirectory $root -ArgumentList $arguments -WindowStyle Hidden -PassThru
    Write-Host "pyCME PID $($process.Id)"
    $process.WaitForExit()
} finally {
    $env:QT_QPA_PLATFORM = $oldPlatform
    $env:QT_QPA_FONTDIR = $oldFontDir
}
$report = Join-Path $Output 'report.json'
if (!(Test-Path -LiteralPath $report -PathType Leaf)) {
    throw "No report was written (exit code $($process.ExitCode)). Check the folder and installation."
}
$result = Get-Content -LiteralPath $report -Raw -Encoding UTF8 | ConvertFrom-Json
if ($process.ExitCode -ne 0 -or $result.status -ne 'passed' -or !$result.worker_stopped -or
    $result.runtime.device_index -ne $Device -or $result.runtime.backend -ne 'cuda' -or
    (!$FromSource -and (!$result.frozen -or !$result.candidate.zip_sha256))) {
    throw "GPU check failed. $($result.error) See $report"
}
Get-Content -LiteralPath (Join-Path $Output 'summary.md') -Encoding UTF8
