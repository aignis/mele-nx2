"""Reproduce the effective 84 dispatcher, then replace only its counter gate."""
from pathlib import Path
import subprocess,json,hashlib,shutil,re
R=Path(__file__).resolve().parents[3];T=Path(__file__).resolve().parent
O=R/'out/t1076/exact84';O.mkdir(parents=True,exist_ok=True)
W=Path('/mnt/v/masseffect/me1-sw2/out/t1076/exact84');W.mkdir(parents=True,exist_ok=True)
S=Path('/home/icasula/e2-t1008-nro84/runtime/switch');B=S/'build-84-object-wakes-ME1'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
commands=[]
def run(c):
 commands.append(list(map(str,c)))
 return subprocess.check_output(list(map(str,c)),stderr=subprocess.STDOUT,text=True)
raw=(B/'dispatch_gen_patched.c').read_text();new=subprocess.check_output(['python3',str(R/'scripts/patch_dispatch_counter.py')],input=raw,text=True)
assert raw!=new
assert raw[:raw.index('unsigned long recomp_lookup_calls')]==new[:new.index('unsigned long recomp_lookup_calls')]
assert raw[raw.index('    size_t lo ='):]==new[new.index('    size_t lo ='):]
for name,s in [('control',raw),('candidate',new)]: (O/(name+'.c')).write_text(s)
native=json.loads(Path('/home/icasula/e2-t1178-hle-thor/out/t1178/build-case/build.json').read_text())['variants']['control']
assert sha(native['binary'])==native['sha256']
link=native['commands'][1];old=Path(next(x for x in link if x.endswith('/dispatch_gen.o')))
# Source in common 84 ARM64 adapter is the same sealed dispatch translation unit.
native_src=old.with_name('dispatch_gen_patched.c');assert sha(native_src)==sha(B/'dispatch_gen_patched.c')
D='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
original_dis=run([D+'objdump','-d','--disassemble=recomp_lookup_guest',S/'84-object-wakes-ME1.elf'])
(W/'reference84.lookup.txt').write_text(original_dis)
assert original_dis.index('ldadd')<original_dis.index('cbz')
variants={}
for name in ['control','candidate']:
 src=O/(name+'.c');obj=O/(name+'-switch.o')
 run([D+'gcc','-g','-Wall','-Wextra','-O2','-ffunction-sections','-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-D__SWITCH__','-c',src,'-o',obj])
 run(['aarch64-linux-gnu-gcc','-pthread','-O2','-g','-w','-fshort-wchar','-DME1_HOST_BENCH','-c',src,'-o',O/(name+'-native.o')])
 dis=run([D+'objdump','-d',obj]);(W/(name+'.lookup.txt')).write_text(dis)
 if name=='candidate': assert min(dis.index(op) for op in ['cbz','cbnz'] if op in dis)<dis.index('ldadd')
 cmd=[str(O/(name+'-native.o')) if x==str(old) else x for x in link];cmd[cmd.index('-o')+1]=str(O/('lift-host-'+name));cmd=[('-Wl,-Map='+str(O/(name+'.map'))) if x.startswith('-Wl,-Map=') else x for x in cmd];run(cmd)
 variants[name]=dict(binary=str(O/('lift-host-'+name)),sha256=sha(O/('lift-host-'+name)))
# Exact machine code reproduction, plus exact sealed table bytes and relocations.
checks={}
for label,actual,rebuilt in [('switch',B/'dispatch_gen.o',O/'control-switch.o'),('native',old,O/'control-native.o')]:
 a=run([D+'objdump','-d',actual]).split('Disassembly of section',1)[1]
 b=run([D+'objdump','-d',rebuilt]).split('Disassembly of section',1)[1]
 assert a==b,label+' control machine code differs'
 checks[label+'_control_machine_code']=True
 # objdump prints all row relocations, including target symbol identity and addend.
 for flag in ['-r','-s']:
  def payload(p):
   s=run([D+'objdump',flag,p]);return s[s.index('RELOCATION RECORDS'):s.index('RELOCATION RECORDS FOR [.debug')] if flag=='-r' else s[s.index('Contents of section .rodata'):s.index('Contents of section .debug')]
  a=payload(actual);b=payload(rebuilt);assert a==b,(label,flag)
 checks[label+'_sealed_data_and_relocations']=True
unchanged={x:sha(x) for x in link if x.endswith(('.o','.a')) and x!=str(old)}
manifest=dict(reference84_elf=str(S/'84-object-wakes-ME1.elf'),reference84_sha256=sha(S/'84-object-wakes-ME1.elf'),reference84_object_sha256=sha(B/'dispatch_gen.o'),native_reference=native,variants=variants,checks=checks,commands=commands,unchanged_inputs=unchanged,source_sha256=sha(B/'dispatch_gen_patched.c'),candidate_source_sha256=sha(O/'candidate.c'),counter_semantics='counts sampled lookups including misses; freezes OFF; modulo 65536 note cadence among counted calls; global ABI retained')
assert all(sha(p)==v for p,v in unchanged.items())
(O/'build.json').write_text(json.dumps(manifest,indent=2))
for p in [O/'build.json',O/'control-switch.o',O/'candidate-switch.o',O/'candidate.c',O/'control.c']:shutil.copyfile(p,W/p.name)
(W/'candidate.patch').write_text(subprocess.check_output(['git','-C',str(R),'diff','8588962f','HEAD','--','scripts/patch_dispatch_counter.py','tools/gen_dispatch_table.py'],text=True))
print('BUILD PASS',checks,flush=True)
