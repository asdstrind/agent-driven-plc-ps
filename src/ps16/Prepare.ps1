param([switch]$Refresh)
$ErrorActionPreference='Stop'
$root=$PSScriptRoot
$stock='C:\Program Files\Tecnomatix_16.0\eMPower'
$private=Join-Path $root 'work\PS16'
if (-not (Test-Path -LiteralPath "$stock\Tune.exe") -or -not (Test-Path -LiteralPath "$stock\Tecnomatix.Engineering.dll")){throw "PS16 required: $stock"}
if (Get-Process -Name Tune -ErrorAction SilentlyContinue){throw 'Please close PS16 before preparing this workspace.'}
if (Test-Path -LiteralPath "$root\work") {if ((Get-Item "$root\work").Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Unexpected work link'}}
else {$null=New-Item -ItemType Directory -Path "$root\work"}
if (Test-Path -LiteralPath $private) {
    if ((Get-Item $private).Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Unexpected runtime link'}
    if (!(Test-Path -LiteralPath "$private\.warehouse40")){throw 'Incomplete or unrelated runtime. Use a fresh directory.'}
} else {
    Write-Host 'First run. Preparing a private working copy of the installed PS16.'
    $null=New-Item -ItemType Directory -Path $private
    $copyLog="$root\work\copy-$(Get-Date -Format yyyyMMdd-HHmmss-fff).log"
    & robocopy.exe $stock $private /E /MT:8 /XJ /R:1 /W:1 /NFL /NDL /NP /NJH /XF DnApplicativeInfra.dll UiInternalControls.dll "/LOG:$copyLog" | Out-Null
    if($LASTEXITCODE -ge 8){throw "Copy failed. $copyLog"}
    Set-Content -LiteralPath "$private\.warehouse40" -Value $stock -Encoding ASCII
}
foreach($name in @('Tune.exe','Tecnomatix.Engineering.dll','EngineeringInternalExtension.dll')){
    if((Get-FileHash -LiteralPath "$stock\$name").Hash -ne (Get-FileHash -LiteralPath "$private\$name").Hash){throw "Installed PS16 and local build differ: $name"}
}
$src=Join-Path $root 'src\Warehouse40.dll'
$to=Join-Path $private 'Warehouse40.dll'
if((Test-Path -LiteralPath $to) -and !$Refresh -and (Get-FileHash $to).Hash -ne (Get-FileHash $src).Hash){throw 'Please refresh the private module'}
if(!(Test-Path -LiteralPath $to) -or $Refresh){Copy-Item -LiteralPath $src -Destination $to -Force}
if((Get-FileHash $to).Hash -ne (Get-FileHash $src).Hash){throw 'Module copy failed'}
[xml]$cfg=Get-Content -LiteralPath "$stock\Tune.exe.config" -Raw
foreach ($item in @{appDomainManagerAssembly='Warehouse40, Version=0.0.0.0, Culture=neutral, PublicKeyToken=null';appDomainManagerType='Warehouse40.Standalone'}.GetEnumerator()) {
  $entry=$cfg.CreateElement($item.Key)
  $entry.SetAttribute('value',$item.Value)
  [void]$cfg.configuration.runtime.AppendChild($entry)
}
$cfg.Save("$private\Tune.exe.config")
Write-Host "PS16 workspace ready: $private"

