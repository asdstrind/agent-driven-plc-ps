param([ValidateSet('show','all','quick','pair','manual','hand','pace')][string]$Mode='show',
      [ValidateRange(1,16)][int]$Slot=2,[ValidateRange(.25,100)][double]$Factor=12,
      [string]$Study='Warehouse40.psz',[string]$RunName='',[int]$Timeout=0,[switch]$TestRun)
$ErrorActionPreference='Stop'
$root=$PSScriptRoot
if($Mode -eq 'pace'){$Factor=1.0}
if(Get-Process -Name Tune -ErrorAction SilentlyContinue){throw 'Please close other PS16 windows before this demonstration.'}
if($RunName -eq ''){$RunName='local_'+(Get-Date -Format yyyyMMdd-HHmmss-fff)}
if($RunName -notmatch '^[a-zA-Z0-9_-]+$' -or (Test-Path -LiteralPath "$root\evidence\$RunName")){throw 'Use a new run name, letters, digits, - or _.'}
if($Mode -eq 'hand' -and $TestRun){throw 'Hand mode needs an interactive terminal.'}
$psz=(Resolve-Path -LiteralPath "$root\$Study").Path
if(!$psz.StartsWith("$root\",[StringComparison]::OrdinalIgnoreCase) -or (Split-Path $psz -Leaf) -ne 'Warehouse40.psz'){throw 'Select the local Warehouse40.psz.'}
$opt='HKCU:\Software\Tecnomatix\TUNE\NewAssembler\Options\Plc Resource'
$eng='Plc Simulation Engine Index'
$sim='Plc Simulation Mode Index'
$prior=Get-ItemProperty -LiteralPath $opt
$bytes=$prior.'Plc Simulation OPC connections'
if(!$bytes -or $null -eq $prior.$eng -or $null -eq $prior.$sim){throw 'Import lab\PS16-Loopback-Connection.xlsx in PS16 first.'}
$config=[Text.Encoding]::ASCII.GetString([byte[]](([Text.Encoding]::ASCII.GetString($bytes) -split '[^\d]+' | Where-Object {$_}) | ForEach-Object {[byte]$_}))
if(!$config.Contains('WarehouseStage191UacLab') -or !$config.Contains('opc.tcp://127.0.0.1:4842') -or ($config.Replace('opc.tcp://127.0.0.1:4842','') -match 'opc.tcp://')){throw 'Only the loopback connection WarehouseStage191UacLab is allowed. Check PS16 options.'}
$python=(Get-Command python.exe -CommandType Application | Select-Object -First 1).Source
& $python -B -c "import sys,struct; assert sys.version_info[:2]==(3,13) and struct.calcsize('P')==8, 'CPython 3.13 x64 required'"
if($LASTEXITCODE){throw 'Use Python 3.13 x64 for the included server.'}
if(!(Test-Path -LiteralPath "$root\work\PS16\.warehouse40")){& "$root\Prepare.ps1"}
$folder=New-Item -ItemType Directory -Path "$root\evidence\$RunName" -Force
$dir=$folder.FullName
$log="$dir\ua.jsonl"
if($Timeout -le 0){$Timeout=[int](300+32*(85+340/$Factor))}
$hist=[ordered]@{study=$psz;mode=$Mode;slot=$Slot;factor=$Factor;engine_before=$prior.$eng;mode_before=$prior.$sim;ps_sha256=(Get-FileHash -LiteralPath $psz).Hash;extension_sha256=(Get-FileHash -LiteralPath "$root\src\Warehouse40.dll").Hash}
$hist | ConvertTo-Json | Set-Content -LiteralPath "$dir\start.json" -Encoding utf8
$argline='-B "'+$root+'\lab\demo.py" --mode '+$Mode+' --slot '+$Slot+' --factor '+$Factor.ToString([CultureInfo]::InvariantCulture)+' --out "'+$dir+'" --wait 120'
$opts=@{WindowStyle='Normal'}
if($Mode -ne 'hand'){$opts=@{WindowStyle='Hidden';RedirectStandardOutput="$dir\server.out";RedirectStandardError="$dir\server.err"}}
$server=$null
$changed=$false
$oldUtf8=$env:PYTHONUTF8
try{
    $env:PYTHONUTF8='1'
    $server=Start-Process @opts -FilePath $python -ArgumentList $argline -WorkingDirectory $root -PassThru
    Write-Host "Stage40 | $Mode | x$Factor | OPC UA 127.0.0.1:4842 | $dir"
    for($i=0;$i -lt 100;$i++){
        if($server.HasExited){throw 'Test server failed to start.'}
        if((Test-Path -LiteralPath $log) -and (Select-String -LiteralPath $log -Quiet -Pattern 'listening')){break}
        Start-Sleep -Milliseconds 300
    }
    if($i -eq 100){throw 'No loopback listener.'}
    $changed=$true
    Set-ItemProperty -LiteralPath $opt -Name $eng -Value 0
    Set-ItemProperty -LiteralPath $opt -Name $sim -Value 1
    $action=if($TestRun){'run'}else{'lesson'}
    & "$root\Native.ps1" -Task $action -Study $psz -Output $dir -Limit $Timeout
    if(!(Select-String -LiteralPath "$dir\ps.tsv" -Pattern '^FINISH' -Quiet)){throw 'Playback ended before the demonstration completed.'}
    if(Select-String -LiteralPath "$dir\ps.tsv" -Pattern '\tREJECT\t' -Quiet){throw "PS reported a material mismatch. Check $dir\ps.tsv."}
}finally{
    $env:PYTHONUTF8=$oldUtf8
    try{
        if($changed){
            Set-ItemProperty -LiteralPath $opt -Name $eng -Value $prior.$eng
            Set-ItemProperty -LiteralPath $opt -Name $sim -Value $prior.$sim
            $back=Get-ItemProperty -LiteralPath $opt
            $hist['engine_after']=$back.$eng
            $hist['mode_after']=$back.$sim
            $hist['restored']=($prior.$sim -eq $back.$sim -and $prior.$eng -eq $back.$eng)
            $hist | ConvertTo-Json | Set-Content -LiteralPath "$dir\options.json" -Encoding utf8
            if(!$hist.restored){throw 'PS16 simulation preferences differ after cleanup.'}
        }
    }finally{
        if($server){
            if(!$server.HasExited -and !(Test-Path "$dir\complete") -and !(Test-Path "$dir\stop")){'abort' | Out-File -FilePath "$dir\stop" -Encoding ascii}
            if(!$server.WaitForExit(6500) -and !$server.HasExited){Stop-Process -InputObject $server;[void]$server.WaitForExit(4000)}
            if($server.HasExited){$server.ExitCode | Out-File -FilePath "$dir\server-exit.txt" -Encoding ascii}
            if(Test-Path -LiteralPath "$dir\server.err"){Get-Content -LiteralPath "$dir\server.err" -Tail 10 -Encoding utf8}
        }
    }
}
if(!(Test-Path "$dir\complete") -or $server.ExitCode -ne 0){throw 'Incomplete server sequence.'}
Write-Host "Loopback complete. See $dir"

