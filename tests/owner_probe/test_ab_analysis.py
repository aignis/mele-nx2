from pathlib import Path
import runpy
ns=runpy.run_path(str(Path(__file__).resolve().parents[2]/'scripts/e1_native_audio_ab_analyze.py'))
row={k+str(i):str(v) for k,v in dict(blocks=64,grain=4096,minimum=1024,write_byte=0,read_block=0,enabled=1,paused=0,channels=2).items() for i in [0,1]};row['coherent']='1'
x=ns['ring_candidate'](row);assert x['usable'] and x['availability_candidate_i32']==258048 and x['threshold_from_current_channels_i32']==109056 and x['candidate_loop']
row['write_byte0']=row['write_byte1']='200000';assert not ns['ring_candidate'](row)['candidate_loop']
row['enabled0']=row['enabled1']='0';assert ns['ring_candidate'](row)['availability_candidate_i32']==0
row['grain1']='0';assert not ns['ring_candidate'](row)['usable']
assert ns['signed32'](0xffffffff)==-1
print('AB_OFFLINE_ANALYSIS_CONTRACT_PASS')
