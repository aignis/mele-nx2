"""Diagnostic-only post-access probes. No loads from guest memory in probes."""
import json,re,hashlib,subprocess,shutil
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t2456-audio-gate';O.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def hook(row,index):
 obj=int(re.search(r'mov x16, x(\d+)',row['after'])[1]);val=int(re.search(r'[wx](\d+)',row['ordinary'])[1]);width=row['width'];pc=int(row['pc'],16)
 lines=['    sub sp, sp, #800']
 for i in range(0,30,2):lines.append(f'    stp x{i}, x{i+1}, [sp, #{i*8}]')
 lines+=['    str x30, [sp, #240]','    mrs x0, nzcv','    str x0, [sp, #248]','    mrs x0, fpcr','    str x0, [sp, #256]','    mrs x0, fpsr','    str x0, [sp, #264]']
 for i in range(0,32,2):lines.append(f'    stp q{i}, q{i+1}, [sp, #{272+i*16}]')
 lines +=[f'    mov x0, #{index}',f'    ldr x1, [sp, #{obj*8}]',f'    add x2, x1, #{row["offset"]}','    ldr x5, [sp, #224]','    add x2, x2, x5',f'    ldr x3, [sp, #{val*8}]']
 if width<8:lines.append(f'    and x3, x3, #{(1<<(width*8))-1}')
 lines+= [f'    mov x4, #{width}','    bl t2456_audio_record']
 for i in range(0,32,2):lines.append(f'    ldp q{i}, q{i+1}, [sp, #{272+i*16}]')
 for name,off in [('fpcr',256),('fpsr',264),('nzcv',248)]:lines +=[f'    ldr x0, [sp, #{off}]',f'    msr {name}, x0']
 for i in range(0,30,2):lines.append(f'    ldp x{i}, x{i+1}, [sp, #{i*8}]')
 lines+=['    ldr x30, [sp, #240]','    add sp, sp, #800']
 return '\n'.join(lines)+'\n'
def main():
 delta=json.loads((R/'out/t2423-audio-order/delta.json').read_text());recipe=json.loads((R/'out/t2423-audio-order/replacement-recipe.json').read_text());row=recipe['rows'][0];assert sha(row['object'])==row['object_sha256'];source=Path(row['source']).read_text();assert sha(row['source'])==row['source_sha256'];original=source
 for i,r in enumerate(delta['sites']):
  assert source.count(r['after'])==1,r['pc'];assert r['after'].count(r['sequence'])==1
  source=source.replace(r['after'],r['after'].replace(r['sequence'],r['sequence']+hook(r,i)),1)
 (O/'code_124.s').write_text(source)
 cmds=[['aarch64-linux-gnu-gcc','-c','-march=armv8.4-a+rcpc+lse',str(O/'code_124.s'),'-o',str(O/'code_124.o')],['aarch64-linux-gnu-gcc','-c','-O2','-march=armv8-a','-mno-outline-atomics',str(W/'scripts/t2456/recorder.c'),'-o',str(O/'recorder.o')],['aarch64-linux-gnu-gcc','-static','-O2','-pthread','-march=armv8.4-a+rcpc+lse','-mno-outline-atomics',str(R/'out/t2423-audio-order/bank.c'),str(R/'out/t2423-audio-order/arm.S'),'-o',str(O/'audio-bank-arm64')]]
 for c in cmds:subprocess.run(c,check=True,capture_output=True)
 slot=json.loads((R/'out/t2438-thor2/audio-slot.json').read_text());slot['current']=[row['object'],row['object_sha256']];slot['identity_source']='out/t2423-audio-order/replacement-recipe.json rows[0], exact effective T2438 input';slot['diagnostic_replacement']=[str(O/'code_124.o'),sha(O/'code_124.o')];(O/'audio-slot.json').write_text(json.dumps(slot,indent=2)+'\n')
 r=dict(task='T2456',status='PREPARED_NOT_NATIVE_ARM_RUN',base=row,objects={str(O/n):sha(O/n) for n in ['code_124.o','recorder.o','audio-bank-arm64']},sites=[dict(pc=x['pc'],width=x['width'],role=x['role'],offset=x['offset'],object_register='x'+re.search(r'mov x16, x(\d+)',x['after'])[1]) for x in delta['sites']],commands=cmds,connect_to_T2453='Replace only code_124.o in isolated diagnostic corpus and add recorder.o; ME1_AUDIO_TRACE=/absolute/new/path.jsonl; keep measured ELF/NRO unchanged',native_bank_command=str(O/'audio-bank-arm64'),limits=['ARM native bank execution and active playback loop remain pending E1','stop/restart, errors, close and unreached indirect calls remain explicit limits','Diagnostic probes perturb timing; no performance measurement','Object/EA/value are scalar captured registers, not identity claims','Recorder dump after quiescence required; bounded records and losses reported'])
 (O/'delivery.json').write_text(json.dumps(r,indent=2)+'\n');print('PASS diagnostic code_124 + recorder + native ARM bank prepared')
if __name__=='__main__':main()
