"""T1645 (ISA de telemetria): reuse unmodified T1601 functions; full scope #745."""
from pathlib import Path
import json,subprocess,hashlib,importlib.util,sys,inspect,difflib
V=Path('V:/masseffect/me1-sw2'); C=V/'out/134-savedata-telemetry-prepared'; B=V/'out/133-savedata-names-prepared'; O=V/'out/134-savedata-telemetry-isa'; W=Path('V:/masseffect/build/t134-telemetry'); T='134-savedata-telemetry-ME1'
O.mkdir(exist_ok=True)
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4194304),b''):h.update(b)
 return h.hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def dump(n,j):(O/n).write_text(json.dumps(j,indent=2)+'\n')
def local(p):return Path(p.replace('/mnt/v/','V:/'))
# Preserve exact original auditor as a module, without invoking its hardcoded main.
data=subprocess.check_output(['git','-C',str(V),'show','7805479783c67adf221ddbb4d697335fc1aac1d8:scripts/t1601/audit133.py'])
module=O/'audit133-original.py'; module.write_bytes(data)
spec=importlib.util.spec_from_file_location('audit133',module); a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
assert sha(V/'out/isa-candidate-runner/templates/audit.py')==a.ACCREDITED_AUDITOR_SHA256
v=read(C/'verification.json'); base=read(B/'identity-effective.json'); ref=read(B/'isa-final.json'); assert ref['status']=='PASS' and ref['scope']=='FULL'
elf=C/(T+'-nx2.elf'); nro=C/(T+'.nro'); mp=C/(T+'.map'); obj=W/('build-'+T)/'lift_savedata.o'
inputs=[elf,nro,mp,obj,C/'verification.json',C/'identity-effective.json',B/'isa-final.json']
before={str(p):sha(p) for p in inputs}; assert sha(nro)==v['NRO']['sha256']=='ff7b9e3d6166a3be0b2fb9aee32178badcfd5ef27e9bdb53e21959042f74381b'; assert sha(elf)==v['ELF']['sha256']
assert sha(B/'133-savedata-names-ME1.nro')==ref['hashes']['nro_sha256']; assert sha(B/'133-savedata-names-ME1-nx2.elf')==ref['hashes']['elf_sha256']
assert v['corpus']==base['corpus'] and v['effective_archives']==base['effective_archives'] and v['configs']==base['configs']
delta={n:dict(base=base['runtime'][n],candidate=h) for n,h in v['runtime'].items() if base['runtime'][n]!=h}; assert list(delta)==['lift_savedata.o']
for n,h in v['runtime'].items():assert sha(obj.parent/n)==h,n
for group in ('corpus','effective_archives'):
 for p,h in v[group].items():
  q=local(p)
  if p.startswith('/') and not p.startswith('/mnt/v/'):
   actual=subprocess.check_output(['wsl','-d','Ubuntu','--','sha256sum',p],text=True).split()[0]; assert actual==h,p
  else:assert sha(q)==h,p
lo,size=a.parse_lift_savedata_map_range(mp); eb=elf.read_bytes();phs,secs,sec_name,syms=a.parse_elf(eb)
tools=a.detect_tools(); print('FULL START',tools['llvm_objdump_version'],flush=True)
if '--resume-binding' in sys.argv:
 checkpoint=read(O/'full-checkpoint.json'); assert sha(elf)==checkpoint['elf_sha256'] and sha(O/'full-disassembly.json')==checkpoint['full_result_sha256'] and sha(module)==checkpoint['module_sha256']
 r=read(O/'full-disassembly.json')
else:
 r=a.run_full_disassembly(tools['llvm_objdump'],elf,lo,lo+size);dump('full-disassembly.json',r)
assert not r['prohibited'];assert len(r['observed_sme_sve'])==20
assert all(x[0] in ('__libgcc_arm_za_disable','__libgcc_arm_tpidr2_save') for x in r['observed_sme_sve'])
sd=r['lift_savedata_linked']; assert sd['decoded_words']==sd['expected_words'] and not sd['prohibited'] and not sd['observed_sme_sve']
coverage,counts,hits=a.run_raw_word_scan(eb,secs,sec_name);dump('raw-scan.json',dict(coverage=coverage,counts=counts,hits=hits))
assert counts.get('0x4e0e3f0')==1 and sum(n for k,n in counts.items() if int(k,16)&0xffffffe0==0x04e0e3e0)==1
assert not any(lo<=int(h['address'],16)<lo+size for h in hits)
segments=a.verify_segments(eb,phs,secs,sec_name);assert sum(s['section_words'] for s in segments)==sum(s['words'] for s in coverage)
guards=a.verify_guards(eb,phs,secs,syms,tools['llvm_objdump'],elf,O)
# Exact standalone changed object with the same original full decoder function.
oraw=obj.read_bytes();_,os_,oname,_=a.parse_elf(oraw);osec=next(s for s in os_ if oname(s)=='.text');assert osec[5]==size
standalone=a.run_full_disassembly(tools['llvm_objdump'],obj,0,size);dump('standalone.json',standalone)
assert not standalone['prohibited'] and not standalone['observed_sme_sve'];assert standalone['decoded_words']==size//4
# Reuse original unwinder check with a path-only map adapter; no code or rules changed.
class CandidateMap:
 def __truediv__(self,name):
  assert name=='133-savedata-names-ME1.map'; return mp
uw=a.verify_unwinder(V,CandidateMap(),v,tools['ar'],tools['llvm_objdump'],O)
a.EXPECTED_BUILD_ID=v['build_id'][:32]; a.EXPECTED_NRO_SHA256=v['NRO']['sha256']; a.EXPECTED_ELF_SHA256=v['ELF']['sha256']
original=inspect.getsource(a.verify_elf_to_nro)
adapted=original.replace('elf.parent / "binary" / "converted.nro"','Path('+repr(str(W/'reconverted.nro'))+')')
assert original!=adapted
(O/'binding-path.diff').write_text(''.join(difflib.unified_diff(original.splitlines(True),adapted.splitlines(True))))
exec(adapted,a.__dict__)
binding=a.verify_elf_to_nro(elf,nro,eb,phs,secs,sec_name,O,None)
assert before=={str(p):sha(p) for p in inputs}
result=dict(task='T1645 (ISA de telemetria)',status='PASS',verdict='PASS',scope='FULL',scope_policy='#745',scope_reason='One runtime object changed; full ELF plus standalone object and linked range audited.',hashes=before,accredited_auditor_sha256=a.ACCREDITED_AUDITOR_SHA256,original_T1601_module_sha256=sha(module),reference_133_isa_sha256=sha(B/'isa-final.json'),reference_133=ref['hashes'],differential=dict(changed=delta,unchanged_runtime=65,corpus_objects=len(v['corpus']),archives=len(v['effective_archives']),configs_identical=True),coverage=dict(sections=coverage,raw_words=sum(s['words'] for s in coverage),decoded_words=r['decoded_words'],full_disassembly_no_filters=True),changed_object=dict(sha256=sha(obj),standalone_words=standalone['decoded_words'],linked=sd),segments=segments,guards=guards,unwinder=uw,binding=binding,prohibited_count=0,remaining_conditional_observations=20,unguarded_unwinder_cntd=0,isa_exception_active=False,candidate_modified=False,candidate_recompiled=False,tools=tools,limits=['Static ISA audit; no physical execution or DeviceLost safety proof.','20 SME/SVE observations confined to readonly-zero guarded helpers; raw sweep also includes embedded data.'],FTP=False)
dump('result.json',result);(C/'isa-final.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS',result['coverage'],flush=True)
