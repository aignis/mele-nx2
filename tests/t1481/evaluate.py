from pathlib import Path
import hashlib,csv,json,collections,subprocess
R=Path('/home/icasula/e1-t1481-import-resolution');O=R/'out/t1481';O.mkdir(exist_ok=True,parents=True)
ROOT=Path('/mnt/v/masseffect/me1-sw2');A=ROOT/'out/124-indirect-audit';S=ROOT/'out/122-savedata-real/reference/sw_libc_shims.c'
def rows(n):return list(csv.DictReader((A/n).open(),delimiter='\t'))
u=rows('missing-imports-unique.tsv');slots=rows('import-slots.tsv');imports=json.loads((A/'imports.json').read_text());targets={r['target'] for r in u};selected=[r for r in slots if r['target'] in targets]
assert len(u)==146 and len(targets)==146 and len(selected)==147
counts=collections.Counter(r['target'] for r in selected);assert sorted(counts.values())==[1]*145+[2]
assert all(imports[r['target']]['name']==r['function'] and imports[r['target']]['binding']==2 and not imports[r['target']]['host'] for r in u)
assert len({r['entry'] for r in selected})==147
text=S.read_text();assert hashlib.sha256(S.read_bytes()).hexdigest()=='6c600f8771b15f19cf4a46362247fa2bac73a924e9464c112a6b636d0025bd39'
start=text.index('static uint64_t unimpl_import_locked(');stop=text.index('\nstatic LiftMutex unimpl_lock',start);body=text[start:stop]
# Execute exact legacy fallback, not an invented model or guest API prototype.
fixture='''#include <stdint.h>\n#include <stdio.h>\n#include <string.h>\n#include <assert.h>\nunsigned me1_unimpl_count;const char *me1_unimpl_last;\nstatic int str_pref(const char*a,const char*b){return !strncmp(a,b,strlen(b));}\nstatic int str_eq(const char*a,const char*b){return !strcmp(a,b);}\nstatic void me1_log(const char*s,uint64_t v){(void)s;(void)v;}\n'''+body+'''\nint main(void){\nconst char *n[]={"__tls_get_addr","_ZN3sce4Json11InitializerD1Ev","sceGnmValidateDisableDiagnostics","sceVoiceWriteToIPort","sceVoiceDeletePort"};\nuint64_t expected[]={0,0,0,0x8002004e,0};\nfor(unsigned i=0;i<5;i++){uint64_t v=unimpl_import_locked(n[i]);assert(v==expected[i]);assert(me1_unimpl_last==n[i]);printf("%s %016llx\\n",n[i],(unsigned long long)v);}\nassert(me1_unimpl_count==5);return 0;}\n'''
(O/'legacy_fallback.c').write_text(fixture)
checks=[]
for plat,cc,prefix in [('host','gcc',[]),('qemu','aarch64-linux-gnu-gcc',['qemu-aarch64-static','-cpu','cortex-a72','-L','/usr/aarch64-linux-gnu'])]:
 exe=O/('fallback-'+plat);cmd=[cc,'-O2','-Wall','-Wextra',str(O/'legacy_fallback.c'),'-o',str(exe)]
 p=subprocess.run(cmd,capture_output=True,text=True);(O/(plat+'-compile.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
 p=subprocess.run([*prefix,str(exe)],capture_output=True,text=True,timeout=20);assert p.returncode==0,p.stderr;(O/(plat+'-fallback.log')).write_text(p.stdout)
 checks.append(dict(platform=plat,cases=5,status='PASS',scope='actual legacy unimpl_import_locked only; not full provider chain'))
with (O/'slot-coverage.tsv').open('w') as f:
 f.write('slot\tidentity\tname\tnid\tbinding\tmetadata_name_consistent\tprovider_executed\tcontract_certified\n')
 for r in selected:
  m=imports[r['target']];f.write('\t'.join([r['entry'],r['target'],m['name'],m['nid'],str(m['binding']),'true','false','false'])+'\n')
with (O/'provider-inventory.tsv').open('w') as f:
 f.write('identity\tslots\tname\tnid\tlegacy_exact_string_reference_lines\tprovider_status\n')
 for r in u:
  n=r['function'];refs=[str(i) for i,l in enumerate(text.splitlines(),1) if '"'+n+'"' in l]
  f.write('\t'.join([r['target'],str(counts[r['target']]),n,imports[r['target']]['nid'],','.join(refs),'unaccredited; literal reference is not proof of provider selection'])+'\n')
result=dict(task='T1481 (resolucion de imports)',optional_enabled=False,base='247c1135d3ae0e736787d62e44150e86d1fc2add',identities=len(targets),slots=len(selected),duplicate_identity={k:v for k,v in counts.items() if v>1},all_named=True,all_binding_not_emitted=True,tests=checks,runtime_changed=False,abi_or_provider_equivalence_accredited=False,input_hashes={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [A/'missing-imports-unique.tsv',A/'import-slots.tsv',A/'imports.json',S]})
(O/'result.json').write_text(json.dumps(result,indent=2)+'\n')
print('PASS: 146 named identities / 147 slots / duplicate accounted; 10 real-fallback cases host/QEMU. Optional disabled.')
