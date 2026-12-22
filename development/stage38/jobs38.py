from graph38 import *
def expand(s):
    return s.replace('J.','"自动任务".').replace('P.','"自动参数".').replace('M.','"手动状态".')
def place():
    return expand('''FUNCTION "库位计算" : Bool
{ S7_Optimized_Access := 'TRUE' }
VERSION : 1.0
VAR_INPUT
    slot : DInt;
    inbound : Bool;
END_VAR
VAR_TEMP
    colNo,rowNo : DInt;
END_VAR
BEGIN
// 在成功受理时只调用一次。先检查范围，再计算下标。两方向用同一张货架表。
#库位计算 := FALSE;
IF (#slot < 1) OR (#slot > 16) THEN
    RETURN;
END_IF;
#colNo := ((#slot - 1) MOD 4) + 1;
#rowNo := ((#slot - 1) / 4) + 1;
J.ShelfX := P.RackX[#colNo];
J.ShelfZ := P.RackZ[#rowNo];
J.ShelfHigh := J.ShelfZ + P.Lift;
IF #inbound THEN
    J.BeltX := P.InX;
    J.BeltZ := P.InZ;
ELSE
    J.BeltX := P.OutX;
    J.BeltZ := P.OutZ;
END_IF;
J.BeltHigh := J.BeltZ + P.Lift;
J.BackY := P.YBack;
J.FrontY := P.YFront;
J.RestX := P.HomeX;
J.RestZ := P.HomeZ;
J.Tol := P.ForkTol;
J.XVel := P.Vx;
J.YVel := P.Vy;
J.ZVel := P.Vz;
#库位计算 := TRUE;
END_FUNCTION''')
hints={1:'请切自动档并重新发单',2:'急停按下，请检查现场',3:'请使能，旧请求先关再开',4:'请在手动页检查轴故障',5:'三轴参考未齐，请核对基准',6:'限位触发，请检查方向',7:'请松键并等待三轴停稳',8:'货叉未收回，先手动检查',9:'检查自动参数及速度范围',10:'库位应为 1 至 16',11:'入出库同时请求，请重发',12:'任务已停，检查后重新发单',13:'旋钮切换，旧工单已取消',14:'定位报错，检查轴号和错误号',15:'运动被中止，请检查轴状态',16:'顺控异常，任务已撤销',17:'货叉位置偏差，已中止',18:'停轴异常，请核查设备状态',19:'伺服失能，工单已取消',20:'检查驱动及编码器状态'}
def program():
    s='''FUNCTION "自动任务管理" : Void
{ S7_Optimized_Access := 'TRUE' }
VERSION : 1.0
VAR_TEMP
    reqIn,reqOut,stopKey,clearKey,attempt,newJob,cancel : Bool;
    autoMode,powered,drivesOK,axisFault,refs,limitsOK,still,keysUp : Bool;
    busyMC,haltMC,manualMC,atBack,atFront,paramsOK,canRelease : Bool;
    active,seqFault,fire,wasMoving,allowed : Bool;
    slot,reason,n,axisNo,prev : DInt;
    target : LReal;
END_VAR
BEGIN
// 1. 采样。只认自动档松开后的一次新按压，忙时的命令不排队。
#reqIn := J.InReq;
#reqOut := J.OutReq;
#stopKey := J.StopReq;
#clearKey := J.ClearReq;
#autoMode := NOT "自动手动";
#attempt := J.Armed AND (#reqIn OR #reqOut);
J.Armed := #autoMode AND NOT (J.Running OR J.Stopping OR #reqIn OR #reqOut OR #stopKey OR #clearKey);
#newJob := FALSE;
#cancel := FALSE;
#reason := 0;
#axisNo := 0;
#n := 0;
#target := 0.0;
#prev := J.StepNo;
#wasMoving := J.XExec OR J.YExec OR J.ZExec;
#fire := FALSE;

// 2. 这些条件用于自动动作。伺服使能在 FC1 独立处理。
#powered := M.EnableCmd AND M.XEnabled AND M.YEnabled AND M.ZEnabled;
#axisFault := M.XError OR M.YError OR M.ZError;
#drivesOK := "xaxis".StatusDrive.CommunicationOK AND "yaxis".StatusDrive.CommunicationOK AND "zaxis".StatusDrive.CommunicationOK
 AND "xaxis".StatusSensor[1].CommunicationOK AND "yaxis".StatusSensor[1].CommunicationOK AND "zaxis".StatusSensor[1].CommunicationOK
 AND ("xaxis".StatusSensor[1].State = 2) AND ("yaxis".StatusSensor[1].State = 2) AND ("zaxis".StatusSensor[1].State = 2);
#refs := "xaxis".StatusWord.%X5 AND "yaxis".StatusWord.%X5 AND "zaxis".StatusWord.%X5;
#limitsOK := M.XPlusClear AND M.XMinusClear AND M.YPlusClear AND M.YMinusClear AND M.ZPlusClear AND M.ZMinusClear;
#still := "xaxis".StatusWord.%X7 AND "yaxis".StatusWord.%X7 AND "zaxis".StatusWord.%X7;
#keysUp := NOT ("xForward" OR "xBackward" OR "xSetHome" OR "yForward" OR "yBackward" OR "ySetHome"
 OR "zForward" OR "zBackward" OR "zSetHome" OR "面板复位" OR "复位按钮");
#manualMC := "X_Jog".Busy OR "Y_Jog".Busy OR "Z_Jog".Busy OR "X_Home".Busy OR "Y_Home".Busy OR "Z_Home".Busy
 OR "X_Reset".Busy OR "Y_Reset".Busy OR "Z_Reset".Busy;
#busyMC := J.XBusy OR J.YBusy OR J.ZBusy;
#haltMC := J.XHaltBusy OR J.YHaltBusy OR J.ZHaltBusy;
#canRelease := NOT (#busyMC OR #haltMC)
 AND ("xaxis".StatusWord.%X7 OR NOT M.XEnabled)
 AND ("yaxis".StatusWord.%X7 OR NOT M.YEnabled)
 AND ("zaxis".StatusWord.%X7 OR NOT M.ZEnabled);
IF J.Running THEN
    #atBack := ABS("yaxis".ActualPosition - J.BackY) <= J.Tol;
    #atFront := ABS("yaxis".ActualPosition - J.FrontY) <= J.Tol;
ELSE
    #atBack := ABS("yaxis".ActualPosition - P.YBack) <= P.ForkTol;
    #atFront := FALSE;
END_IF;
J.Homed := #refs;
J.ForkBack := #atBack;

// 3. 撤单优先。保持占用到定位和停止指令均已结束。停轴失败保留诊断。
IF J.Stopping THEN
'''
    for i,a in enumerate('XYZ',1):
        s+=f'''    {'IF' if i==1 else 'ELSIF'} J.{a}HaltError OR J.{a}HaltAbort THEN
        J.Code := 18;
        J.ErrorAxis := {i};
        J.ErrorID := WORD_TO_DINT(J.{a}HaltID);
'''
    s+='''    END_IF;
    IF #canRelease THEN
        J.Stopping := FALSE;
    END_IF;
ELSIF J.Running THEN
    IF J.Kind = 1 THEN
        #n := INT_TO_DINT(J.InNo);
        #active := J.InActive;
        #seqFault := J.InErr;
        #target := J.InTarget;
    ELSE
        #n := INT_TO_DINT(J.OutNo);
        #active := J.OutActive;
        #seqFault := J.OutErr;
        #target := J.OutTarget;
    END_IF;
    IF NOT "急停按钮" THEN
        #reason := 2;
    ELSIF #stopKey THEN
        #reason := 12;
    ELSIF NOT #autoMode THEN
        #reason := 13;
    ELSIF NOT #limitsOK THEN
        #reason := 6;
'''
    for i,a in enumerate('XYZ',1):
        s+=f'''    ELSIF J.{a}Error OR J.{a}Abort THEN
        IF J.{a}Error THEN
            #reason := 14;
        ELSE
            #reason := 15;
        END_IF;
        J.ErrorAxis := {i};
        J.ErrorID := WORD_TO_DINT(J.{a}ID);
'''
    s+='''    ELSIF #axisFault THEN
        #reason := 4;
    ELSIF NOT #powered THEN
        #reason := 19;
    ELSIF NOT #drivesOK THEN
        #reason := 20;
    ELSIF NOT #refs THEN
        #reason := 5;
    ELSIF #manualMC OR #haltMC THEN
        #reason := 7;
    ELSIF #seqFault OR NOT #active OR (#n < 1) OR (#n > 13)
        OR ((#n <> #prev) AND (#n <> (#prev + 1))) THEN
        #reason := 16;
    ELSIF #n = 13 THEN
        // 只有第 12 步由本轴真实完成转移后方可走到这里。
        IF (#prev = 12) AND #atBack AND NOT #busyMC THEN
            J.Running := FALSE;
            J.Done := TRUE;
            J.StepNo := 13;
        ELSE
            #reason := 16;
        END_IF;
    ELSE
        // 转步后让三只 Execute 都低至少一拍。即便目标等于当前位置，也不要求看到 Busy 上升。
        #allowed := FALSE;
        CASE #n OF
            1, 6, 11:
                #axisNo := 1;
                #allowed := #atBack;
            2, 7, 12:
                #axisNo := 3;
                #allowed := #atBack;
            3, 8:
                #axisNo := 2;
                #allowed := #wasMoving OR #atBack;
            4, 9:
                #axisNo := 3;
                #allowed := #atFront;
            5, 10:
                #axisNo := 2;
                #allowed := #wasMoving OR #atFront;
        END_CASE;
        J.StepNo := #n;
        IF (#prev = #n) THEN
            IF NOT #allowed THEN
                #reason := 17;
            ELSIF #wasMoving OR (#still AND NOT #busyMC AND NOT (J.XDone OR J.YDone OR J.ZDone)) THEN
                #fire := TRUE;
                CASE #axisNo OF
                    1: J.XPos := #target;
                    2: J.YPos := #target;
                    3: J.ZPos := #target;
                END_CASE;
            END_IF;
        END_IF;
    END_IF;
    IF #reason <> 0 THEN
        J.Code := #reason;
        J.Running := FALSE;
        J.Stopping := TRUE;
        J.Done := FALSE;
        #cancel := TRUE;
    END_IF;
ELSIF #stopKey THEN
    J.Done := FALSE;
    J.Code := 12;
ELSIF #clearKey THEN
    // 只清任务显示，不复位驱动器，不清参考位置，不移动。
    J.Code := 0;
    J.Kind := 0;
    J.Slot := 0;
    J.StepNo := 0;
    J.Done := FALSE;
    J.ErrorID := 0;
    J.ErrorAxis := 0;
ELSIF #attempt THEN
    // 4. 本次按压只受理一次。不满足条件即拒绝，状态恢复后也要重新按。
    J.Done := FALSE;
    J.ErrorID := 0;
    J.ErrorAxis := 0;
    IF #reqIn THEN
        #slot := J.InSlot;
    ELSE
        #slot := J.OutSlot;
    END_IF;
    #paramsOK := (P.Vx >= 0.1) AND (P.Vx <= 20.0) AND (P.Vy >= 0.1) AND (P.Vy <= 10.0)
     AND (P.Vz >= 0.1) AND (P.Vz <= 20.0) AND (P.Lift > 0.0) AND (P.Lift <= 15.0)
     AND (P.ForkTol > 0.0) AND (P.ForkTol <= 1.0) AND (P.YFront > (P.YBack + 2.0 * P.ForkTol))
     AND (P.RackX[1] < P.RackX[2]) AND (P.RackX[2] < P.RackX[3]) AND (P.RackX[3] < P.RackX[4])
     AND (P.RackZ[1] > P.RackZ[2]) AND (P.RackZ[2] > P.RackZ[3]) AND (P.RackZ[3] > P.RackZ[4]);
    IF NOT #autoMode THEN
        #reason := 1;
    ELSIF NOT "急停按钮" THEN
        #reason := 2;
    ELSIF #reqIn AND #reqOut THEN
        #reason := 11;
    ELSIF (#slot < 1) OR (#slot > 16) THEN
        #reason := 10;
    ELSIF NOT #limitsOK THEN
        #reason := 6;
    ELSIF #axisFault THEN
        #reason := 4;
    ELSIF NOT #powered THEN
        #reason := 3;
    ELSIF NOT #drivesOK THEN
        #reason := 20;
    ELSIF NOT #refs THEN
        #reason := 5;
    ELSIF NOT #paramsOK THEN
        #reason := 9;
    ELSIF NOT #keysUp OR NOT #still OR #manualMC OR #busyMC OR #haltMC THEN
        #reason := 7;
    ELSIF NOT #atBack THEN
        #reason := 8;
    ELSIF "库位计算"(slot := #slot, inbound := #reqIn) THEN
        #newJob := TRUE;
        J.Running := TRUE;
        IF #reqIn THEN
            J.Kind := 1;
        ELSE
            J.Kind := 2;
        END_IF;
        J.Slot := #slot;
        J.StepNo := 0;
        J.XPos := "xaxis".ActualPosition;
        J.YPos := "yaxis".ActualPosition;
        J.ZPos := "zaxis".ActualPosition;
    ELSE
        #reason := 10;
    END_IF;
    J.Code := #reason;
END_IF;

// 5. 一个方向、一个轴。中止只给仍有定位命令的已使能轴发停止沿。
// 急停或请求撤销时 FC1 已通过 POWER 处理，不用执行沿代替安全回路。
J.XHalt := #cancel AND M.EnableCmd AND M.XEnabled AND (J.XBusy OR J.XExec);
J.YHalt := #cancel AND M.EnableCmd AND M.YEnabled AND (J.YBusy OR J.YExec);
J.ZHalt := #cancel AND M.EnableCmd AND M.ZEnabled AND (J.ZBusy OR J.ZExec);
J.XExec := J.Running AND #fire AND (#axisNo = 1);
J.YExec := J.Running AND #fire AND (#axisNo = 2);
J.ZExec := J.Running AND #fire AND (#axisNo = 3);
J.InRun := J.Running AND (J.Kind = 1);
J.OutRun := J.Running AND (J.Kind = 2);
J.InInit := #newJob AND J.InRun;
J.OutInit := #newJob AND J.OutRun;
J.InOff := NOT J.InRun;
J.OutOff := NOT J.OutRun;
'''
    return s
def display():
    s='''
// 6. 两张自动画面显示同一个当前任务。选位不改已受理的目标。
IF J.Running THEN
    IF J.Kind = 1 THEN
        J.HintText := WSTRING#'入库执行中，请观察位置';
    ELSE
        J.HintText := WSTRING#'出库执行中，请观察位置';
    END_IF;
    CASE J.StepNo OF
'''
    for i,(a,b) in enumerate(zip(route('In'),route('Out')),1):
        if a[2]==b[2]:s+=f"        {i}: J.ActionText := WSTRING#'{a[2]}';\n"
        else:s+=f'''        {i}:
            IF J.Kind = 1 THEN
                J.ActionText := WSTRING#'{a[2]}';
            ELSE
                J.ActionText := WSTRING#'{b[2]}';
            END_IF;
'''
    s+='''        ELSE
            J.ActionText := WSTRING#'初始化';
    END_CASE;
ELSIF J.Stopping THEN
    J.ActionText := WSTRING#'正在停止';
    J.HintText := WSTRING#'等待制动结束';
ELSIF J.Code <> 0 THEN
    J.ActionText := WSTRING#'未运行';
    CASE J.Code OF
'''
    for i,c in hints.items():
        assert len(c)<=20
        s+=f"        {i}: J.HintText := WSTRING#'{c}';\n"
    s+='''        ELSE
            J.HintText := WSTRING#'检查任务状态';
    END_CASE;
ELSIF J.Done THEN
    IF J.Kind = 1 THEN
        J.ActionText := WSTRING#'入库完成';
    ELSE
        J.ActionText := WSTRING#'出库完成';
    END_IF;
    J.HintText := WSTRING#'核对库位后可再次发单';
ELSE
    J.ActionText := WSTRING#'待命';
    IF NOT "急停按钮" THEN
        J.HintText := WSTRING#'急停按下，请检查现场';
    ELSIF NOT #autoMode THEN
        J.HintText := WSTRING#'核对参考后切至自动档';
    ELSIF NOT #limitsOK THEN
        J.HintText := WSTRING#'限位触发，请检查方向';
    ELSIF #axisFault THEN
        J.HintText := WSTRING#'请在手动页检查轴故障';
    ELSIF NOT #powered THEN
        J.HintText := WSTRING#'请使能，旧请求先关再开';
    ELSIF NOT #refs THEN
        J.HintText := WSTRING#'三轴参考未齐，请核对基准';
    ELSIF NOT #atBack THEN
        J.HintText := WSTRING#'货叉未收回，先手动检查';
    ELSE
        J.HintText := WSTRING#'选库位，核对后发单';
    END_IF;
END_IF;
END_FUNCTION'''
    return s
if __name__=='__main__':
    d=E/sys.argv[1];d.mkdir()
    sclfile(d,'S38_Slot.scl',place())
    # STEP 7 WSTRING excludes FF0C. Separate clauses with a space.
    body=expand(program()+display().replace('，',' '))
    assert all(ord(c)<0xd000 for s in re.findall("WSTRING#'([^']*)'",body) for c in s)
    assert 'J.' not in body and 'M.' not in body and 'P.' not in body
    sclfile(d,'S38_Task.scl',body)
    dump(d/'codes.json',{i:c.replace('，',' ') for i,c in hints.items()})
    print(len(body.splitlines()),'lines, no timers or simulated inputs')


