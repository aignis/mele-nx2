from check_report import validate
x='''ID EXAMPLE run=000 tick_hz=100 loop_begin=0x1000 loop_end=0x1020
THREAD create=0x0 start=0x0 join=0x0 close=0x0
CASE positive pause=0x0 pause_ok=1 dump=0x0 pc_valid=1 pc=0x1004 resume_first=0x0 resume_last=0x0 attempts=1 progress=1 before=3 paused=4 after=9 ticks=1,2,3,4,5,6
CASE invalid_handle pause=0x0 pause_ok=1 dump=0xf001 pc_valid=0 pc=0x0 resume_first=0x0 resume_last=0x0 attempts=1 progress=1 before=9 paused=10 after=15 ticks=10,11,12,13,14,15
COMPLETE PASS in_range=1
'''
assert validate(x,'EXAMPLE')=='THREADCTX_REPORT_PASS'
changes=[x.replace('pc_valid=0 pc=0x0','pc_valid=0 pc=0x1004'),x.replace('dump=0xf001','dump=0x0'),x.replace('resume_last=0x0 attempts=1 progress=1 before=9','resume_last=0xf001 attempts=1 progress=1 before=9'),x.replace('after=15','after=10'),x.replace('ticks=10,11,12,13,14,15','ticks=10,11,12,9,14,15'),x.replace('loop_end=0x1020','loop_end=0x1004'),x.replace('COMPLETE PASS','COMPLETE FAIL')]
for s in changes:
 try:validate(s,'EXAMPLE')
 except ValueError:continue
 raise AssertionError('negative accepted')
print('CHECK_REPORT_CONTROLS_PASS positive=1 negative='+str(len(changes)))
