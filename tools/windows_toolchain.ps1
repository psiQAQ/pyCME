# Only stages the reviewed compiler and redistributable inputs on an ephemeral runner.
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
if ($env:GITHUB_ACTIONS -ne 'true' -or $env:PYCME_RUNNER -ne 'github-hosted') {
    throw 'Run this script in a GitHub-hosted Windows job.'
}

$root = Join-Path $env:RUNNER_TEMP 'pycme-windows'
New-Item -Path $root -ItemType Directory | Out-Null

function Get-ReviewedArchive([string]$Uri, [string]$Sha256) {
    $name = [System.IO.Path]::GetFileName($Uri)
    $archive = Join-Path $root $name
    Write-Host "Checking $name"
    Invoke-WebRequest -Uri $Uri -OutFile $archive -MaximumRetryCount 3 -RetryIntervalSec 5
    if ((Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash -ne $Sha256) {
        throw "Unexpected SHA-256 for $name"
    }
    return $archive
}

# Microsoft.VCRedist.2015+.x64 14.44.35211.0, from Microsoft's WinGet manifest.
# Expand the bundle without changing the machine's installed runtime.
$sha = 'CC0FF0EB1DC3F5188AE6300FAEF32BF5BEEBA4BDD6E8E445A9184072096B713B'
$bundle = Get-ReviewedArchive "https://download.visualstudio.microsoft.com/download/pr/73aabf2e-9532-4f68-99f7-3247081a619c/$sha/VC_redist.x64.exe" $sha
$wix = Join-Path $env:WIX 'bin\dark.exe'
$expanded = Join-Path $root 'redist'
& $wix -nologo -x $expanded $bundle -o (Join-Path $root 'redist.wxs')
$cabinet = @(Get-ChildItem -LiteralPath $expanded -Filter cab1.cab -File -Recurse |
    Where-Object { $_.Directory.Name -eq 'vcRuntimeMinimum_amd64' })
if ($cabinet.Count -ne 1) { throw 'Expected the Microsoft x64 minimum runtime cabinet' }
$crt = Join-Path $root 'crt'
New-Item -Path $crt -ItemType Directory | Out-Null
foreach ($name in 'msvcp140.dll', 'msvcp140_1.dll', 'msvcp140_2.dll', 'vcruntime140.dll', 'vcruntime140_1.dll') {
    $library = Join-Path $crt $name
    & tar.exe -xf $cabinet[0].FullName -C $crt "$($name)_amd64"
    Rename-Item -LiteralPath "$($library)_amd64" -NewName $name
    $signature = Get-AuthenticodeSignature -LiteralPath $library
    $publisher = $signature.SignerCertificate.Subject
    $version = (Get-Item -LiteralPath $library).VersionInfo.FileVersion
    Write-Host "$name $version $($signature.Status) $publisher"
    if ($signature.Status -ne 'Valid' -or $version -ne '14.44.35211.0' -or
        $publisher -notmatch '^CN=Microsoft Windows Software Compatibility Publisher, O=Microsoft Corporation, ') {
        throw "Unverified Microsoft signature on $name"
    }
}
# windows_runtime.py also checks the exact bytes of every DLL during collection.
$env:PYCME_CRT_DIR = $crt

# NVCC and the runtime headers come from NVIDIA's redistrib_12.3.2.json.
# There is no driver installation or GPU execution in this job.
$cuda = Join-Path $root 'cuda'
New-Item -ItemType Directory -Path $cuda | Out-Null
function Expand-CudaComponent([string]$Component, [string]$Version, [string]$Sha256) {
    $folder = "$Component-windows-x86_64-$Version-archive"
    $archive = Get-ReviewedArchive "https://developer.download.nvidia.com/compute/cuda/redist/$Component/windows-x86_64/$folder.zip" $Sha256
    Expand-Archive -LiteralPath $archive -DestinationPath $root
    $source = Join-Path $root $folder
    Get-ChildItem -LiteralPath $source -Directory | Copy-Item -Destination $cuda -Recurse -Force
}
Expand-CudaComponent 'cuda_nvcc' '12.3.107' '8398faefe86092b434d6be2f0b74addae639965217b8fb8f77099c8d75eb99df'
Expand-CudaComponent 'cuda_cudart' '12.3.101' '310a71bc9c92d6e61eeddf3489cc195519665fbfaca16c618b03da0ac5ea9f7d'
$env:CUDA_PATH = $cuda

# CUDA 12.3 supports MSVC 19.3x and 19.2x. Avoid silently using a newer compiler.
$installer = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer'
$vs = & (Join-Path $installer 'vswhere.exe') -latest -version '[17,18)' -property installationPath
$tools = Get-ChildItem -LiteralPath (Join-Path $vs 'VC\Tools\MSVC') -Directory |
    Where-Object { $_.Name -match '^14\.(39|29)\.' } | Sort-Object Name -Descending | Select-Object -First 1
if (!$tools) { throw 'This runner needs the MSVC 14.39 or 14.29 x64 toolset' }
$kit = Join-Path ${env:ProgramFiles(x86)} 'Windows Kits\10'
$sdk = '10.0.22621.0'
$toolset = $tools.FullName
$env:INCLUDE = "$toolset\include;$kit\Include\$sdk\ucrt;$kit\Include\$sdk\shared;$kit\Include\$sdk\um;$kit\Include\$sdk\winrt"
$env:LIB = "$toolset\lib\x64;$kit\Lib\$sdk\ucrt\x64;$kit\Lib\$sdk\um\x64"
$env:PATH = "$cuda\bin;$toolset\bin\Hostx64\x64;$kit\bin\$sdk\x64;$env:PATH"
Write-Host "CUDA 12.3.2 / MSVC $($tools.Name) / Windows SDK $sdk"
& (Join-Path $cuda 'bin\nvcc.exe') --version
