from base37 import *
def body(withalarm=True):
    s='''FUNCTION "按键与反馈" : Void
{ S7_Optimized_Access := 'TRUE' }
VERSION : 1.0
VAR_TEMP
    xF,xB,xH,yF,yB,yH,zF,zB,zH : Bool;
    countKeys : Int;
    resetKey, noJob, oneKey, ready, life, expired : Bool;
END_VAR
BEGIN
// FC1 已刷新各轴使能。复位、设零及点动的反馈来自上一拍 FC2。
// 同一拍只接受一个动作键。启动与停止按钮直接接驱动器，不在 PLC 里解释。
#xF := "xForward";
#xB := "xBackward";
#xH := "xSetHome";
#yF := "yForward";
#yB := "yBackward";
#yH := "ySetHome";
#zF := "zForward";
#zB := "zBackward";
#zH := "zSetHome";
#countKeys := BOOL_TO_INT(#xF) + BOOL_TO_INT(#xB) + BOOL_TO_INT(#xH)
           + BOOL_TO_INT(#yF) + BOOL_TO_INT(#yB) + BOOL_TO_INT(#yH)
           + BOOL_TO_INT(#zF) + BOOL_TO_INT(#zB) + BOOL_TO_INT(#zH);
"手动状态".Conflict := #countKeys > 1;
"手动状态".Reopen := "使能按钮" AND NOT "手动状态".EnableCmd;
#resetKey := "复位按钮" OR "面板复位";
"手动状态".Ack := #resetKey AND NOT "手动状态".LastReset AND "急停按钮" AND "自动手动" AND (#countKeys = 0);
"手动状态".LastReset := #resetKey;

// 仅防按住期间面板失联。生命位由 KTP700 协调字提供，正常长按不定时切断。
#life := "手动状态".HmiCoord.%X2;
"手动状态".KeyTimer.TON(IN := (#countKeys > 0) AND (#life = "手动状态".LastLife), PT := T#3s, Q => #expired);
"手动状态".LastLife := #life;
"手动状态".HeldTooLong := (#countKeys > 0) AND (#expired OR "手动状态".HeldTooLong);
#oneKey := (#countKeys = 1) AND NOT "手动状态".HeldTooLong;
#noJob := NOT ("X_Jog".Busy OR "Y_Jog".Busy OR "Z_Jog".Busy
            OR "X_Home".Busy OR "Y_Home".Busy OR "Z_Home".Busy);
'''
    for a,(pos,neg,default,mx) in argsAxis.items():
        x=a.lower()
        alarm=f'UDINT_TO_DINT("{x}axis".ErrorDetail.Number)' if withalarm else f'DWORD_TO_DINT("{x}axis".ErrorWord)'
        s+=f'''
// {a} 轴。错误灯为当前故障，指令错误号保留到复位成功。限位方向取自本轴工艺对象。
"手动状态".{a}Error := "{x}axis".StatusWord.%X1 OR "{a}_Power".Error OR "{a}_Reset".Error OR "{a}_Home".Error OR "{a}_Jog".Error;
"手动状态".{a}Alarm := {alarm};
IF "{a}_Power".Error THEN
    "手动状态".{a}Code := WORD_TO_DINT("{a}_Power".ErrorId);
ELSIF "{a}_Reset".Error THEN
    "手动状态".{a}Code := WORD_TO_DINT("{a}_Reset".ErrorId);
ELSIF "{a}_Home".Error THEN
    "手动状态".{a}Code := WORD_TO_DINT("{a}_Home".ErrorId);
ELSIF "{a}_Jog".Error THEN
    "手动状态".{a}Code := WORD_TO_DINT("{a}_Jog".ErrorId);
ELSIF "{a}_Reset".Done THEN
    "手动状态".{a}Code := 0;
END_IF;
"手动状态".{a}PlusClear := "{pos}";
"手动状态".{a}MinusClear := "{neg}";
"手动状态".{a}SpeedOK := ("轴速度".v{x} >= 0.1) AND ("轴速度".v{x} <= {mx}.0);
#ready := "手动状态".EnableCmd AND "手动状态".{a}Enabled AND NOT "手动状态".{a}Error
      AND NOT #resetKey AND NOT "{a}_Reset".Busy AND NOT "{a}_Home".Busy
      AND "{x}axis".StatusDrive.CommunicationOK AND "{x}axis".StatusSensor[1].CommunicationOK
      AND ("{x}axis".StatusSensor[1].State = 2);
// 首次按键需此前已松开，持续按压仅能维持原方向。失效后须松开，不会排队。
"手动状态".{a}JogF := #ready AND #oneKey AND #{x}F AND "手动状态".{a}PlusClear AND "手动状态".{a}SpeedOK
                AND ("手动状态".{a}Free OR "手动状态".{a}JogF);
"手动状态".{a}JogB := #ready AND #oneKey AND #{x}B AND "手动状态".{a}MinusClear AND "手动状态".{a}SpeedOK
                AND ("手动状态".{a}Free OR "手动状态".{a}JogB);
// 只允许停稳后的新按压。Mode 7 将当前位置设为零，不寻找原点，不退叉。
"手动状态".{a}Zero := #ready AND #oneKey AND #{x}H AND "手动状态".{a}Free AND #noJob AND "{x}axis".StatusWord.%X7;
"手动状态".{a}ZeroDone := ("手动状态".{a}ZeroDone OR "{a}_Home".Done)
                    AND "手动状态".{a}Enabled AND NOT ("手动状态".{a}Zero OR "手动状态".Ack OR "{a}_Home".Error
                    OR "手动状态".{a}JogF OR "手动状态".{a}JogB);
"手动状态".{a}Free := #ready AND (#countKeys = 0) AND #noJob;
'''
    return s+'END_FUNCTION\n'
def make(n,alarm):
    d=E/n;d.mkdir()
    (d/'S37_Input.scl').write_text(body(alarm),encoding='utf-8-sig')
if __name__=='__main__':make(sys.argv[1],len(sys.argv)==2)

