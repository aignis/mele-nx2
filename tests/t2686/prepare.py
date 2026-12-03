from pathlib import Path
import sys,json,re,subprocess,hashlib,argparse
D=Path(__file__).resolve().parent;W=D.parents[1];R=Path('V:/masseffect/me1-sw2') if sys.platform=='win32' else Path('/mnt/v/masseffect/me1-sw2')
PINNED={'out/t2354-f41/sources/code_149.s': '65eaac892c5c555f3cf0ae2a37a2d821339fc7f902502970eb55987579be4c97', 'out/t2581-calls-02/selected.exe': 'ff5a14a4c6acce7c4fe1a5aaa050bc57827a49669885d136b77f76028463a129', 'out/wt-yield/out/lift/guest_image.bin': 'f0ebd7260812d4a0e9eab4b81b6c76ba2743bd320ee1803ff2f3b7f90aa6563a', 'out/t2581-calls-02/core.cpp': '592b983c81021f0dc90160f634b116cc6fc5d2e84593905c53dd132c52231520', 'out/t2581-calls-02/adapter.S': '63ffb235256ff86cd71066c5332481c79ae81a7d455677c387baa60800281e11'}
for name,expected in PINNED.items():assert hashlib.sha256((R/name).read_bytes()).hexdigest()==expected,name
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();O=a.out;O.mkdir(exist_ok=True,parents=True)
sys.path.insert(0,str(D.parent/'t2581'));from generate import emit_function
sys.path.insert(0,str(D.parent/'t2581'));from assembly import host_save,host_restore,load,save
raw=(R/'out/t2354-f41/sources/code_149.s').read_text();k=raw.index('_fn_0x771910:');e=raw.find('\n.globl ',k);raw=raw[k:e];(O/'original.s').write_text(raw)
pcs=[dict(PC=int(pc,16),Text=t) for pc,t in re.findall(r'// (0x[0-9a-f]+): (.*)',raw)];assert len(pcs)==103
(O/'pcs.json').write_text(json.dumps(pcs))
if sys.platform=='win32':subprocess.run([str(R/'out/t2581-calls-02/selected.exe'),str(R/'out/wt-yield/out/lift/guest_image.bin'),str(O/'pcs.json'),str(O)],check=True)
rows=json.loads((O/'instructions.json').read_text());body,contracts=emit_function(rows,raw,0x771910,set())
# The production helper definitions and memory proxy are reused byte-for-byte.
pre=(R/'out/t2581-calls-02/core.cpp').read_text().split('extern "C" uint64_t c_1753e10(')[0]
(O/'core.cpp').write_text(pre+body+'\n');(O/'contracts.json').write_text(json.dumps(contracts,indent=2))
# Reuse T2581 full SIMD/FP adapter; no dispatch or call bridge needed for this leaf.
adapter=(R/'out/t2581-calls-02/adapter.S').read_text();adapter=adapter[:adapter.index('.text',5)].replace('t2581_guest_entry','t2686_entry').replace('c_1753e10','c_771910')
(O/'adapter.S').write_text(adapter)
asm=['.text','.arch armv8.4-a']
for name,target in [('run_original','_fn_0x771910'),('run_candidate','t2686_entry')]:
 asm+=['.global '+name,name+':']+host_save()+['mov x17,x0']+load('x17')+['bl '+target,'ldr x17,[sp,#176]']+save('x17')+host_restore()
asm+=['.global _recomp_guest_context_v2','_recomp_guest_context_v2:','add x16,x27,#0x70','ldr x16,[x28,x16]','ret',raw]
# Isolate each original SHR plus the original RET to expose otherwise overwritten flags.
from generate import segments
ss=segments(raw,rows[0]['PC'],rows[-1]['End'])
for j,row in enumerate(x for x in rows if x['Op']=='SHR'):
 tail=rows[-1]; isolated='// '+hex(row['PC'])+': '+row['Text']+'\n'+ss[row['PC']][1]+'\n// '+hex(tail['PC'])+': RET\n'+ss[tail['PC']][1]
 fn,_=emit_function([row,tail],isolated,0x900000+j,set())
 with (O/'core.cpp').open('a')as f:f.write(fn+'\n')
 with (O/'adapter.S').open('a')as f:f.write(adapter.replace('t2686_entry',f't2686_shr_{j}').replace('c_771910',f'c_{0x900000+j:x}'))
 for name,target in [(f'run_shr_original{j}',f'shr_original{j}'),(f'run_shr_candidate{j}',f't2686_shr_{j}')]:
  asm+=['.global '+name,name+':']+host_save()+['mov x17,x0']+load('x17')+['bl '+target,'ldr x17,[sp,#176]']+save('x17')+host_restore()
 asm += [f'shr_original{j}:','str x30,[sp,#-16]!',isolated]
(O/'bridge.S').write_text('\n'.join(asm)+'\n')
print('generated 103 instructions; contracts',len(contracts))

(O/'generation.json').write_text(json.dumps(dict(pinned_inputs=PINNED,generator_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=W).decode().strip(),artifacts={n:hashlib.sha256((O/n).read_bytes()).hexdigest()for n in ['core.cpp','adapter.S','bridge.S','historical.c','instructions.json','contracts.json']}),indent=2))

# Fresh banks carry immutable Git identity automatically. Preserve an existing
# receipt when checking deterministic regeneration of an already compiled bank.
if not (O/'identity.json').exists():
 commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=W).decode().strip()
 names=subprocess.check_output(['git','ls-files','tests/t2548','tests/t2581','tests/t2686'],cwd=W).decode().splitlines()
 sources=[]
 for name in names:
  blob=subprocess.check_output(['git','show',commit+':'+name],cwd=W,stderr=subprocess.DEVNULL)
  path=W/name
  assert path.read_text()==blob.decode().replace('\r\n','\n') if path.suffix not in ['.gz'] else path.read_bytes()==blob,name
  path.write_bytes(blob)
  sources.append(dict(path=name,sha256=hashlib.sha256(blob).hexdigest()))
 (O/'identity.json').write_text(json.dumps(dict(commit=commit,sources=sources),indent=2))
