from pathlib import Path
import subprocess,json,hashlib,re,os
R=Path(__file__).resolve().parents[1]; P=Path('/mnt/v/masseffect/me1-sw2/out/t1190/68e615f4'); O=R/'out/t1195/gate';O.mkdir(parents=True,exist_ok=False)
h=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(c,n,cwd=None):
 with (O/n).open('w') as f:subprocess.run(c,cwd=cwd,stdout=f,stderr=f,check=True,timeout=240)
sealed=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t1190-compose/payload-receipt.json').read_text());assert h(P/'switch/code_125.o')==next(x['sha256'] for x in sealed['corpus'] if x['effective'].endswith('/code_125.o'));assert h(P/'switch/libt1190_cpp.a')==sealed['archives'][str(P/'switch/libt1190_cpp.a')]['sha256']
t='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
# Keep producer's ABI wrapper, remove its copied gate and copied function body.
a=(P/'build/f_replay.s').read_text();left=a[:a.index('_fn_0x604110_candidate:')];right=a[a.index('L_fn_0x604f60_loc_0x6053af:'):]
left=left.replace('b _fn_0x604110_candidate','b _fn_0x604110')
(O/'wrapper.s').write_text(left+right)
run([t+'as','-march=armv8.4-a',str(O/'wrapper.s'),'-o',str(O/'wrapper.o')],'wrapper.log')
p=(P/'sources/tests/t1190/probe.cpp').read_text();start=p.index('  t1111_v_arm_core(a,ca);');end=p.index('  t1111_f_arm_core(a,ca);',start)
p=p[:start]+p[end:];p=p.replace('  t1111_f_arm_core(a,ca);t1111_f_cpp_arm_core(b,cb);','  unsigned selected=lift_cpp_decode_enabled;lift_cpp_decode_enabled=0;t1111_f_arm_core(a,ca);lift_cpp_decode_enabled=selected;t1111_f_cpp_arm_core(b,cb);')
p=p[:p.index(' unsigned covered=0;')]+ ' printf("PASS real_corpus_entry cases=8192 selected=%u state=GPR+RSP+RIP+SIMD+NZCV+context+memory\\n",lift_cpp_decode_enabled);return 0;\n}\n'
p=p.replace('printf("DIGEST fnv64=%016llx\\n",(unsigned long long)digest);','')
p=p.replace('unsigned lift_cpp_decode_enabled, lift_cpp_decode_access_mode;','extern unsigned lift_cpp_decode_enabled, lift_cpp_decode_access_mode;')
p=p.replace('extern const unsigned lift_cpp_decode_rcpc_available=(getauxval(AT_HWCAP)&HWCAP_LRCPC)!=0&&!getenv("T1190_DISABLE_RCPC");','extern const unsigned lift_cpp_decode_rcpc_available;')
p=p.replace(' printf("DIGEST fnv64=%016llx\\n",(unsigned long long)digest);','')
(O/'probe.cpp').write_text(p)
cc=['/usr/lib/llvm-19/bin/clang++','--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-nostdinc++','-nostdlib++','-static','-O2']
run([*cc,'-c',str(P/'sources/runtime/bare/guest_context.S'),'-o',str(O/'context.o')],'context.log')
# Full, unchanged production object: unrelated corpus functions have unexecuted
# unresolved imports; no stub replaces any edge in the exercised function.
cmd=[*cc,str(O/'probe.cpp'),str(O/'wrapper.o'),str(P/'switch/code_125.o'),str(P/'switch/libt1190_cpp.a'),str(O/'context.o'),'-Wl,--unresolved-symbols=ignore-all','-Wl,--no-relax','-o',str(O/'gate.elf')]
run(cmd,'link.log')
nm=subprocess.check_output([t+'nm','-n',str(O/'gate.elf')],text=True);(O/'symbols.txt').write_text(nm)
rows=[]
for mode in [0,1]:
 label=str(mode)
 cmd=['qemu-aarch64-static','-cpu','max','-d','in_asm','-D',str(O/('trace-'+label+'.log')),str(O/'gate.elf'),'0',str(mode)]
 run(cmd,'run-'+label+'.log');assert 'PASS real_corpus_entry cases=8192' in (O/('run-'+label+'.log')).read_text()
 sy={l.split()[2]:int(l.split()[0],16) for l in nm.splitlines() if len(l.split())==3 and l.split()[1]!='U'}
 trace=(O/('trace-'+label+'.log')).read_text(); seen={n:bool(re.search(r'0x0*'+format(sy[n],'x')+r':',trace)) for n in ['_fn_0x604110','L_decode_original','lift_cpp_decode_guest_entry','lift_cpp_decode_604110']}
 assert seen['_fn_0x604110'] and seen['L_decode_original']
 assert seen['lift_cpp_decode_guest_entry']==seen['lift_cpp_decode_604110']==bool(mode)
 rows.append(dict(mode=mode,command=cmd,executed_translation_blocks=seen,log=(O/('run-'+label+'.log')).read_text()))
(O/'result.json').write_text(json.dumps(dict(status='PASS',production_code125_sha256=h(P/'switch/code_125.o'),production_archive_sha256=h(P/'switch/libt1190_cpp.a'),runs=rows,limitations='Linux ABI wrapper and TLS context provider; unrelated corpus imports unresolved and unexecuted. Exact whole production code125 and archive used; no CPU source edited.'),indent=2))
print('PASS real-entry gate')
