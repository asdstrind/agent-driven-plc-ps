param([Parameter(Mandatory)][ValidateSet('local','field','inspect','inspectField','run','demo','lesson','labconnection')][string]$Task,
      [Parameter(Mandatory)][string]$Study,[Parameter(Mandatory)][string]$Output,[int]$Limit=150,
      [switch]$TeacherApproved)
$ErrorActionPreference='Stop'
$root=$PSScriptRoot
$runtime=Join-Path $root 'work\PS16'
if(!(Test-Path -LiteralPath "$runtime\.warehouse40")){throw 'Prepare this Stage40 workspace first.'}
if(Get-Process -Name Tune -ErrorAction SilentlyContinue){throw 'Close other PS16 sessions first.'}
$path=(Resolve-Path -LiteralPath $Study).Path
$base=(Resolve-Path -LiteralPath $Output).Path
if(!$base.StartsWith("$root\evidence\",[StringComparison]::OrdinalIgnoreCase) -or !$path.StartsWith("$root\",[StringComparison]::OrdinalIgnoreCase) -or !$path.EndsWith('.psz')){throw 'Requires a Stage40 study and a new evidence directory.'}
if($Task -in @('local','field') -and (Get-FileHash -LiteralPath $path).Hash -ne 'BE41917EB6D3C09C7EE8164ABCFE1DDE26CFB919C5B66474D7783E5D7AEA1A38'){throw 'Unexpected unbound study'}
$log="$base\ps.tsv"
if((Test-Path -LiteralPath $log) -or (Test-Path -LiteralPath "$base\ps.stdout")){throw 'New run folder required'}
$interactive=$Task -in @('lesson','labconnection')
if($Task -eq 'labconnection' -and !$TeacherApproved){throw 'Only the laboratory operator may approve the field channel.'}
foreach ($q in @('Warehouse40.dll')){
  $target="$runtime\$q"
  if((Get-FileHash $target).Hash -ne (Get-FileHash "$root\src\$q").Hash){throw "Local component mismatch: $q"}
}
if ($Task -in @('run','demo','lesson','labconnection')){
    $options=Get-ItemProperty -LiteralPath 'HKCU:\Software\Tecnomatix\TUNE\NewAssembler\Options\Plc Resource'
    $raw=[Text.Encoding]::ASCII.GetString($options.'Plc Simulation OPC connections')
    $conf=[Text.Encoding]::ASCII.GetString([byte[]](($raw -split '[^\d]+' | Where-Object {$_}) | ForEach-Object {[byte]$_}))
    if($options.'Plc Simulation Engine Index' -ne 0 -or $options.'Plc Simulation Mode Index' -ne 1){throw 'Select PLC / External Connection in PS16 first.'}
    if($Task -eq 'labconnection'){
        if(!$conf.Contains('Warehouse40_PLC') -or $conf -notmatch 'opc\.tcp://192\.168\.2\.100:4840/?(?=[\x00-\x20]|$)' -or ($conf.Replace('opc.tcp://192.168.2.100:4840','') -match 'opc\.tcp://') -or (Split-Path $path -Leaf) -ne 'Warehouse40_PLC.psz'){throw 'Check the approved laboratory endpoint, study and connection name.'}
    }else{
        if(!$conf.Contains('WarehouseStage191UacLab') -or $conf -notmatch 'opc\.tcp://127\.0\.0\.1:4842/?(?=[\x00-\x20]|$)' -or ($conf.Replace('opc.tcp://127.0.0.1:4842','') -match 'opc\.tcp://')){throw 'PS16 loopback only. Use the Stage40 launcher.'}
        if(!(Test-Path -LiteralPath "$base\ua.jsonl") -or !(Select-String -LiteralPath "$base\ua.jsonl" -Pattern 'listening' -Quiet)){throw 'Stage40 loopback server required'}
    }
}
if($interactive){
    # Keep the master study intact even if someone chooses Save in the classroom.
    $session=Join-Path $base (Split-Path $path -Leaf)
    if(Test-Path -LiteralPath $session){throw 'New study copy required.'}
    Copy-Item -LiteralPath $path -Destination $session
    if((Get-FileHash -LiteralPath $session).Hash -ne (Get-FileHash -LiteralPath $path).Hash){throw 'Session copy failed.'}
    $path=$session
}
$keys=@{WH40_ROOT=$root;WH40_OUT=$base;WH40_TASK=$Task;WH40_STUDY=$path;WH40_LIMIT=[string]$Limit;WH40_LAB_APPROVED=$(if($Task -eq 'labconnection' -and $TeacherApproved){'1'}else{'0'})}
$prev=@{}
foreach($k in $keys.Keys){$prev[$k]=[Environment]::GetEnvironmentVariable($k);[Environment]::SetEnvironmentVariable($k,$keys[$k])}
try{
    $style=if($interactive){'Normal'}else{'Hidden'}
    $p=Start-Process -FilePath "$runtime\Tune.exe" -WorkingDirectory $runtime -ArgumentList ('/c NewAssembler /l offline -file "'+$path+'"') -WindowStyle $style -PassThru -RedirectStandardOutput "$base\ps.stdout" -RedirectStandardError "$base\ps.stderr"
}finally{foreach($k in $keys.Keys){[Environment]::SetEnvironmentVariable($k,$prev[$k])}}
[ordered]@{PID=$p.Id;started=(Get-Date).ToString('o');study=$path;task=$Task;runtime=$runtime} | ConvertTo-Json | Set-Content -LiteralPath "$base\ps.json" -Encoding UTF8
Write-Host "$Task PS16 PID $($p.Id) $path"
$sw=[Diagnostics.Stopwatch]::StartNew()
while(!$p.WaitForExit(500)){
    if(!$interactive -and (Test-Path $log) -and ((Get-Content $log -Tail 1 -Encoding UTF8) -match '^(FAIL|DONE)')){
       if(!$p.WaitForExit(3500) -and $p.Path -eq "$runtime\Tune.exe"){
           $closed=$p.CloseMainWindow()
           if(!$p.WaitForExit(3500) -and $p.Path -eq "$runtime\Tune.exe"){
               'Exit timeout after native DONE/FAIL. Ended only this private unattended worker.' | Out-File -LiteralPath "$base\worker-close.txt" -Encoding ascii
               Stop-Process -InputObject $p
               [void]$p.WaitForExit(5000)
           }
       }
       break
    }
    if(!$interactive -and $sw.Elapsed.TotalSeconds -gt ($Limit+45)){throw "PS16 timeout. Check the PS16 dialog and this run's evidence: $base"}
    if($interactive -and (Test-Path $log) -and (Get-Content $log -Tail 1 -Encoding UTF8) -match '^(DONE|FAIL)'){
        Write-Host 'Close the PS16 demonstration window. Leave this launcher open until PS16 exits.'
        # PS16 saves its mode at shutdown. Restore preferences only *after* it exits.
        $p.WaitForExit()
        break
    }
}
if($p.HasExited){$p.ExitCode | Out-File -LiteralPath "$base\exit.txt" -Encoding ascii}
if(!(Test-Path $log)){throw "PS16 command was not loaded. Inspect $base"}
Get-Content -LiteralPath $log -Encoding UTF8 -Tail 5
if((Get-Content $log -Tail 1 -Encoding UTF8) -notmatch '^DONE'){throw "Native PS16 work incomplete: $base"}

