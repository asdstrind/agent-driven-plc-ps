# Optional developer build. It leaves the tested module and installed PS16 unchanged.
param([string]$Destination = '')
$ErrorActionPreference='Stop'
$cc="$env:SystemRoot\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
$sdk='C:\Program Files\Tecnomatix_16.0\eMPower'
$source=Join-Path $PSScriptRoot 'src'
if (!$Destination) {$Destination=Join-Path $PSScriptRoot ('build_'+(Get-Date -Format 'yyyyMMdd-HHmmss-fff'))}
if (Test-Path -LiteralPath $Destination){throw 'Choose an empty, new build directory.'}
$dest=(New-Item -ItemType Directory -Path $Destination).FullName
$files=(Get-ChildItem -LiteralPath $source -File -Filter '*.cs' | Sort-Object Name).FullName
if ($files.Count -ne 7){throw 'Incomplete sources'}
$references=@("/reference:$sdk\Tecnomatix.Engineering.dll","/reference:$sdk\EngineeringInternalExtension.dll","/reference:System.Web.Extensions.dll","/reference:System.Drawing.dll","/reference:System.Windows.Forms.dll")
& $cc /nologo /codepage:65001 /target:library /platform:x64 /optimize+ "/out:$dest\Warehouse40.dll" @references @files
if($LASTEXITCODE -ne 0){throw 'Stage40 SDK compilation failed.'}
& $cc /nologo /codepage:65001 /target:exe /platform:x64 /optimize+ "/out:$dest\GeometryTest.exe" "$source\Transfer.cs" "$PSScriptRoot\tests\TransferTest.cs"
if($LASTEXITCODE -ne 0){throw 'Stage40 test compilation failed.'}
if(Test-Path -LiteralPath "$PSScriptRoot\tests\fixture.tsv"){
  & "$dest\GeometryTest.exe" "$PSScriptRoot\tests\fixture.tsv" | Tee-Object -FilePath "$dest\geometry.log" | Select-Object -Last 1
  if($LASTEXITCODE -ne 0){throw 'Offline geometry tests failed.'}
}
Get-FileHash -LiteralPath "$dest\Warehouse40.dll"

