"""Reproducible directed ABI bank and production Switch .o, with build-time receipt.
Execute prepare.py from Windows first to freeze committed source/blob identities.
"""
from pathlib import Path
import json,hashlib,subprocess,datetime,shutil,sys,struct
O=Path('/mnt/v/masseffect/me1-sw2/out/t1967/runtime-hook');T=Path('/tmp/me1-build/t1967-runtime-hook');T.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(O.parent/'tools'));from elf import Elf

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text())
cmds=[]
def run(cmd,name,expected=0):
 start=datetime.datetime.now(datetime.timezone.utc).isoformat();r=subprocess.run(cmd,capture_output=True,text=True);(O/(name+'.log')).write_text(r.stdout+r.stderr);cmds.append(dict(command=cmd,start=start,end=datetime.datetime.now(datetime.timezone.utc).isoformat(),rc=r.returncode,output=r.stdout,log=name+'.log'));assert r.returncode==expected,(name,r.stderr,r.stdout);return r.stdout
f=load(O/'frozen.json');before={n:sha(O/n) for n in ('guest_call.S','original.S','abi-bank.S')}
assert before['guest_call.S']==f['sources'][0]['source_sha256']==f['sources'][0]['blob_sha256'];assert before['abi-bank.S']==f['sources'][1]['source_sha256'];assert before['original.S']==f['original_sha256']
old=(O/'original.S').read_bytes();new=(O/'guest_call.S').read_bytes();start=old.index(b'    // PF BEGIN\n');end=old.index(b'    // PF END\n',start)+len(b'    // PF END\n');assert old[:start]+old[end:]==new
removed=old[start:end];assert removed.count(b'bl pf_bridge')==1 and b'.word 8, 0\n    .quad 0' in removed
cc=Path('/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc');tool=dict(path=str(cc),sha256=sha(cc),version=run([str(cc),'--version'],'compiler-version').splitlines()[0]);objects={}
for label,source in [('original','original.S'),('clean','guest_call.S')]:
 out=T/(label+'.o');run([str(cc),'-c','-g','-fPIE','-mcpu=cortex-a78c+crypto','-mtp=soft',str(O/source),'-o',str(out)],'assemble-'+label);objects[label]=out
# Pin the assembler actually selected by GCC, plus bank/QEMU tools.
assembler=run([str(cc),'-print-prog-name=as'],'assembler-path').strip()
tools={}
for label,path in [('gcc',str(cc)),('assembler',assembler),('bank-gcc','/usr/bin/aarch64-linux-gnu-gcc'),('qemu','/usr/bin/qemu-aarch64-static')]:
 tools[label]=dict(path=path,sha256=sha(path),version=run([path,'--version'],'version-'+label).splitlines()[0])
# Compare executable body and all remaining instruction relocations, shifted by hook length.
a=Elf(objects['original']);b=Elf(objects['clean'])
def text(e):return next((i,s) for i,s in enumerate(e.sections) if e.secname(i)=='.text')
ai,asec=text(a);bi,bsec=text(b);assert a.payload(asec)[28:]==b.payload(bsec)
assert len(a.payload(asec))-len(b.payload(bsec))==28
assert len(a.refs('pf_bridge'))==1 and not b.refs('pf_bridge')
assert not any(s['name']=='pf_bridge' for s in b.symbols())
def rels(e,idx):
 result=[]
 for sec in e.sections:
  if sec[1]!=4 or sec[7]!=idx:continue
  for off in range(sec[4],sec[4]+sec[5],sec[9]):
   addr,info,addend=struct.unpack_from('<QQq',e.data,off);name=e.tables[sec[6]][info>>32]['name'];result.append((addr,info&0xffffffff,name,addend))
 return result
ar=rels(a,ai);br=rels(b,bi);assert [(o-28,k,n,d) for o,k,n,d in ar if n!='pf_bridge']==br
assert not any(s['name'].startswith('$d') and s['idx']==bi for s in b.symbols())
for label,hook in [('original',1),('clean',0)]:
 exe=T/('abi-'+label);run(['/usr/bin/aarch64-linux-gnu-gcc','-nostdlib','-static','-Wl,--build-id=none','-DEXPECT_HOOK='+str(hook),str(O/'abi-bank.S'),str(objects[label]),'-o',str(exe)],'link-bank-'+label)
 output=run(['/usr/bin/qemu-aarch64-static',str(exe)],'qemu-'+label);assert output=='ABI_GUEST_CALLBACK_PASS 128\n',repr(output)
 shutil.copy2(exe,O/exe.name)
# Global executable checker must detect original hook while accepting the clean bank.
for label,expected in [('original',1),('clean',0)]:
 run(['python3',str(O.parent/'tools/verify_elf.py'),str(O/('abi-'+label)),'--json',str(O/('bank-'+label+'-calls.json'))],'verify-bank-'+label,expected)
 result=load(O/('bank-'+label+'-calls.json'));assert result['pf_bridge_calls']==expected
# Existing zero-call checker treats any ET_REL reference as failure.

run(['python3',str(O.parent/'tools/verify_elf.py'),str(objects['clean']),'--json',str(O/'object-zero-calls.json')],'verify-object')
assert {n:sha(O/n) for n in before}==before
for t in tools.values():assert sha(t['path'])==t['sha256']
shutil.copy2(objects['clean'],O/'bare_guest_call.o')
receipt=dict(task='T1967',status='RUNTIME_HOOK_REMOVED_FINAL_ELF_PENDING',global_pass=False,source_commit=f['source_commit'],base_commit=f['base_commit'],sources=f['sources'],compiler=tool,toolchain=tools,commands=cmds,source_hashes_before=before,source_hashes_after=before,
 object=dict(path='out/t1967/runtime-hook/bare_guest_call.o',sha256=sha(O/'bare_guest_call.o'),bytes=(O/'bare_guest_call.o').stat().st_size),
 proof=dict(removed_code_and_inline_bytes=28,removed_inline_payload_bytes=16,remaining_executable_body_byte_identical=True,remaining_text_relocations_equal_after_shift=True,pf_bridge_symbols=0,pf_bridge_relocations=0,no_remaining_inline_data_mapping=True,QEMU_cases_per_version=128,versions=['original instrumented with modeled inline-skipping hook','clean production object'],ABI=['x19-x29','d8-d15 lower64','SP and host return','FPCR and FPSR','guest argument registers','guest CALL zero slot with adjacent canaries','guest NZCV input and context writeback','guest RAX result']),
 global_gate=dict(status='PENDING_E2_F1_FINAL_ELF',command='python3 /mnt/v/masseffect/me1-sw2/out/t1967/tools/verify_elf.py F1-final-nx2.elf --json F1-zero-calls.json',required='pass_zero_calls=true and pf_bridge_calls=0 on the complete unstripped executable'),
 limits=['Directed synthetic guest bank, not translated game or physical execution.','Original hook is modeled only for payload skip/return and call count, not full profiler semantics.','Object gate does not close1.2: final global ELF must combine this runtime object with the466-object corpus prepared earlier.','compile_with_receipt.py absent in this base; this recipe captures source/blob hashes, exact command/toolchain, object hash and before/after hashes at build time.'])
receipt['proof_sha256']={p.name:sha(p) for p in O.iterdir() if p.is_file() and p.name!='receipt.json'}
(O/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(receipt['status'],receipt['object'],flush=True)
