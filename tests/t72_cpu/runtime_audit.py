from pathlib import Path
import json,hashlib,subprocess,sys,re,copy
r=Path(__file__).resolve().parents[2];o=r/'out/t72_cpu';b=Path('/home/icasula/e2-t72-all-in-one/runtime/switch/build-72-all-in-one-ME1')
sys.path.insert(0,str(r/'scripts'));from t882_runtime_policy import BASE,KEYS,require
from cpu_abi import require as abi_require,tags
sys.path.insert(0,str(r/'tests/t80'));from elf import sections,relocations
h=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
rows=json.loads((o/'final/runtime.json').read_text())['objects'];baseline=json.loads((o/'baseline72/runtime.json').read_text())['objects'];refs={x['name']:x for x in baseline};byname={x['name']:x for x in rows}
abi_require([x['object'] for x in rows]);assert len(rows)==16
for p in b.glob('*.o'):
 if tags(p):assert p.name in byname,p
for p in b.glob('*.d'):
 if any(x in p.read_text() for x in ['guest_context_abi.h','guest_context_asm.h','guest_context.h','hle_call.h']):assert p.stem+'.o' in byname,p
footprints=[];diffs={}
for x in rows:
 a=o/'final/compiler-audit'/(x['name']+'.json');m=json.loads(a.read_text())['macros'];ref=o/'baseline72/compiler-audit'/(x['name']+'.json');m0=json.loads(ref.read_text())['macros']
 delta={k:[m0.get(k),m.get(k)] for k in KEYS if m0.get(k)!=m.get(k)}
 if x['name'] in ['lift_fixed720_probe.o','lift_spin_yield.o']:assert m0.get('ME1_FAST_HLE') is None # original implicit assembler rule; no HLE decisions
 else:assert not delta,(x['name'],delta)
 diffs[x['name']]=delta
 footprints.append(dict(name=x['name'],object=x['object'],sha256=x['sha256'],audit=str(a),audit_sha256=h(a),hle_fingerprint=hashlib.sha256(json.dumps({k:m.get(k) for k in KEYS},sort_keys=True).encode()).hexdigest(),baseline_object=refs[x['name']]['object'],baseline_sha256=refs[x['name']]['sha256'],baseline_audit=str(ref),baseline_audit_sha256=h(ref)))
# Same initializer bytes and resolved relocations as the installed72 and reconstructed72.
objdump='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump';sec='.text.lift_patch_imports'
def relocs(p):
 s=subprocess.check_output([objdump,'-r',str(p)],text=True).split('RELOCATION RECORDS FOR ['+sec+']:')[1].split('\n\n')[0]
 def target(m):
  off=int(m[2] or '0',16);data=sections(Path(p))[m[1]][off:];return 'STRING:'+repr(data.split(b'\0')[0])
 return re.sub(r'(\.rodata\.str[\w.]+)(?:\+0x([0-9a-f]+))?',target,s)
refs72=[b/'lift_dispatch.o',Path(refs['lift_dispatch.o']['object']),Path(byname['lift_dispatch.o']['object'])]
assert len({sections(p)[sec] for p in refs72})==1
assert len({relocs(p) for p in refs72})==1
for x in ['guest_context_asm.o']:
 assert sections(b/x)['.text']==sections(Path(byname[x]['object']))['.text']
# Dispatch rows must retain exact72 addresses and lookup payloads.
extract=lambda s:s[s.index('const dispatch_row recomp_dispatch_rows[]'):s.index('const size_t recomp_dispatch_count')]
a=extract(Path('/home/icasula/e2-t72-all-in-one/out/lift-gen/dispatch_gen.c').read_text());c=extract((o/'final/runtime/build-runtime-lift-gfx/dispatch_gen_patched.c').read_text());assert a==c
source=(r/'runtime/switch/source/lift_dispatch.c').read_text();base=Path('/home/icasula/e2-t72-all-in-one/runtime/switch/source/lift_dispatch.c').read_text()
initializer=lambda s:s[s.index('static void lift_fast_init(void)'):s.index('\n/* GOT/slot patching')]
assert initializer(source)==initializer(base)
receipt=dict(authorized_base=BASE,policy='effective72_FAST_HLE1',objects=footprints,macro_differences=diffs,initializer_bytes_equal_installed72=True,initializer_relocations_equal_installed72=True,initializer_sha256=hashlib.sha256(sections(refs72[-1])[sec]).hexdigest(),dispatch_rows_sha256=hashlib.sha256(a.encode()).hexdigest(),baseline_probe_exception='72 probe and spin implicit assembler have no CPP policy; candidate uses explicit ABI3 wrapper rules, no HLE decision code added')
assert require(receipt)==16
neg=[]
for kind in ['other-base','other-policy','other-object','bad-fingerprint']:
 bad=copy.deepcopy(receipt)
 if kind=='other-base':bad['authorized_base']='3e9e0ba6'
 if kind=='other-policy':bad['policy']='FAST_HLE0'
 if kind=='other-object':bad['objects'][0]['object']=str(b/'sw_trampoline.o')
 if kind=='bad-fingerprint':bad['objects'][0]['hle_fingerprint']='0'*64
 try:require(bad)
 except ValueError:neg.append(kind)
 else:raise AssertionError(kind)
receipt['negative_rejections']=neg
(o/'final/runtime-policy72.json').write_text(json.dumps(receipt,indent=2));print('RUNTIME72_PASS16 ABI3, macros+HLE fingerprints, installed72 initializer equal;4 negatives')
