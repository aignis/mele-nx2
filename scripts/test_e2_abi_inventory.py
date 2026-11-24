#!/usr/bin/env python3
"""Real host objects/ar/ld map/ELF: provenance and stale-layout negative controls."""
from pathlib import Path
import importlib.util,copy,json,subprocess,sys
r=Path(__file__).resolve().parents[1];out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=False)
spec=importlib.util.spec_from_file_location('abi',r/'scripts/e2_abi_inventory.py');abi=importlib.util.module_from_spec(spec);spec.loader.exec_module(abi)
results=[]
def rejection(label,code,fn):
 try:fn()
 except abi.AbiError as error:
  assert code in str(error),(label,str(error));results.append({'control':label,'expected':code,'result':str(error)});return
 raise AssertionError('accepted negative '+label)
def command(args):return abi.invoke(list(map(str,args)),out)
def capture(name):
 obj=out/(name+'.o');receipt=out/(name+'.receipt.json');abi.capture(['gcc','-O2','-ffreestanding','-fno-stack-protector','-fno-pie','-c',str(out/(name+'.c')),'-o',str(obj)],str(out),receipt);return receipt
(out/'layout.h').write_text('typedef struct {int a; int b;} Foo;\n')
(out/'foo.c').write_text('#include "layout.h"\nint foo(Foo* p){return p->b;}\n')
(out/'start.c').write_text('#include "layout.h"\n__thread int fixture_tls=7;\nextern int foo(Foo*); void _start(void){Foo s={.a=1,.b=7}; long code=foo(&s)!=7; __asm__ volatile("syscall"::"a"(60),"D"(code):"rcx","r11","memory"); __builtin_unreachable();}\n')
foo=capture('foo');start=capture('start');lib=out/'libfixture.a';command(['ar','rcs',lib,out/'foo.o'])
def link(name,archive=lib,extra=()):
 elf=out/(name+'.elf');mapfile=out/(name+'.map');cmd=list(map(str,['ld','-L',out,'-e','_start','-o',elf,'-Map',mapfile,out/'start.o',archive,*extra]));inputs=[out/'start.o',archive,*extra]
 if archive.name=='wrapper.a':inputs.append(lib)
 return abi.capture_link({'command':cmd,'cwd':str(out),'elf':str(elf),'map':str(mapfile),'inputs':list(map(str,inputs))},out/(name+'.link.json'))
def registry(cat):
 entries=[]
 for row in cat['providers']:
  entries.append({'kind':row['kind'],'path':row['path'],**({'member':row['member']} if 'member' in row else {}),'sha256':row['sha256'],'receipt':str(foo if row['kind']=='member' else start)})
 for entry in entries:entry['command_sha256']=json.loads(Path(entry['receipt']).read_text())['command_sha256']
 return {'providers':entries}
def layouts():return {'headers':[{'logical':'layout.h','path':str(out/'layout.h'),'sha256':abi.sha(out/'layout.h')}],'sources':[{'logical':n+'.c','path':str(out/(n+'.c')),'sha256':abi.sha(out/(n+'.c'))} for n in ['foo','start']]}
cat=link('valid');reg=registry(cat);layout=layouts();assert abi.verify(cat,reg,layout)['status']=='ABI_INPUTS_VERIFIED';command([cat['elf']['path']]);abi.save(out/'positive-inventory.json',cat);abi.save(out/'positive-registry.json',reg);abi.save(out/'positive-layouts.json',layout)
ambiguous=copy.deepcopy(reg);ambiguous['providers'].append(ambiguous['providers'][0]);rejection('ambiguous registry provenance','AMBIGUOUS_PROVENANCE',lambda:abi.verify(cat,ambiguous,layout))
wrongplan=copy.deepcopy(reg);wrongplan['providers'][0]['command_sha256']='0'*64;rejection('compile flags differ from plan','COMPILE_PLAN_MISMATCH',lambda:abi.verify(cat,wrongplan,layout))
rejection('unknown object','UNKNOWN_OBJECT_OR_MEMBER',lambda:abi.verify(cat,{'providers':[]},layout))
# An actually linked object outside the source registry must also be rejected.
(out/'unknown.c').write_text('int hidden(void){return 3;}\n');command(['gcc','-c',out/'unknown.c','-o',out/'unknown.o']);unknown=link('unknown',extra=[out/'unknown.o']);rejection('linked object without receipt','UNKNOWN_OBJECT_OR_MEMBER',lambda:abi.verify(unknown,reg,layout))
# ar q deliberately adds duplicate basenames; link can choose one, gate cannot.
command(['ar','qc',out/'libambiguous.a',out/'foo.o',out/'foo.o']);rejection('duplicate archive member','AMBIGUOUS_ARCHIVE_MEMBER',lambda:link('ambiguous',out/'libambiguous.a'))
# The catalog itself cannot omit an input while keeping the map/ELF hashes.
omitted=copy.deepcopy(cat);omitted['providers']=omitted['providers'][1:];rejection('catalog omits map input','CATALOG_INPUT_SET_CHANGED',lambda:abi.verify(omitted,reg,layout))
# Map must refer to this exact ELF path and agree on symbol addresses.
copyelf=out/'foreign.elf';copyelf.write_bytes(Path(cat['elf']['path']).read_bytes());rejection('foreign ELF map','MAP_OUTPUT_ELF_MISMATCH',lambda:abi.catalog(cat['map']['path'],copyelf,out,'/usr/bin/llvm-nm-19'))
raw=Path(cat['elf']['path']).read_bytes();Path(cat['elf']['path']).write_bytes(raw+b'\0');rejection('ELF changed after inventory','STALE_ELF',lambda:abi.verify(cat,reg,layout));Path(cat['elf']['path']).write_bytes(raw)
# Same sources and object files, but b moved: every consuming receipt is stale.
(out/'layout.h').write_text('typedef struct {int a; int padding; int b;} Foo;\n');rejection('stale layout consumer','HEADER_CLOSURE_CHANGED',lambda:abi.verify(cat,reg,layouts()))
foo=capture('foo');start=capture('start');command(['ar','rcs',lib,out/'foo.o']);new=link('rebuilt');newreg=registry(new);newlayout=layouts();result=abi.verify(new,newreg,newlayout);command([new['elf']['path']]);abi.save(out/'rebuilt-inventory.json',new);abi.save(out/'rebuilt-registry.json',newreg);abi.save(out/'rebuilt-layouts.json',newlayout);abi.save(out/'rebuilt-verification.json',result)
(out/'missing.cpp').write_text('int missing_overlay(){return 1;}\n');missing=copy.deepcopy(newlayout);missing['sources'].append({'logical':'missing.cpp','path':str(out/'missing.cpp'),'sha256':abi.sha(out/'missing.cpp')});rejection('omitted generated TU','MISSING_GENERATED_OVERLAY_SOURCE',lambda:abi.verify(new,newreg,missing))
# A lower-case assembly TU resolves .include through the assembler's own deps.
(out/'offset.inc').write_text('.set OFFSET, 8\n');(out/'asm.s').write_text('.include "offset.inc"\n.text\n.globl asm_offset\nasm_offset:\n mov $OFFSET, %eax\n ret\n');assembly=abi.capture(['gcc','-c',str(out/'asm.s'),'-o',str(out/'asm.o')],str(out),out/'asm.receipt.json');assert str(out/'offset.inc') in assembly['dependencies'];results.append({'control':'assembler include closure','result':'PASS'})
snapshot=abi.layout_snapshot([out],[],['foo.c='+str(out/'foo.c'),'start.c='+str(out/'start.c')]);assert any(h['logical']=='layout.h' for h in snapshot['headers']);assert abi.verify(new,newreg,snapshot)['status']=='ABI_INPUTS_VERIFIED';abi.save(out/'layout-snapshot.json',snapshot)
# Explicit linker-script aliases have their own pinned provenance, never ar members.
(out/'wrapper.a').write_text('INPUT(-lfixture)\n');scriptcat=link('script-alias',out/'wrapper.a');scriptreg=registry(scriptcat)
for entry in scriptreg['providers']:
 if entry['kind']=='linker_script':entry.pop('receipt');entry['external']={'reason':'test linker script alias, no compiled code','package_identifier':'host-fixture','package_sha256':entry['sha256'],'no_project_layout_headers':True}
assert abi.verify(scriptcat,scriptreg,newlayout)['status']=='ABI_INPUTS_VERIFIED'
# Unit manifest binding uses an ordinary .bin fixture, never an official NRO/build.
finalelf=out/'unit-final.elf';proof=abi.transform({'command':['cp',new['elf']['path'],str(finalelf)],'cwd':str(out)},new['elf']['path'],finalelf,out/'copy-transform.json')
fixture=out/'unit-packaged-fixture.bin';fixture.write_bytes(b'ABI-unit-fixture-only');manifest={'build_id':'0123456789abcdef0123456789abcdef','elf':{'path':str(finalelf),'sha256':abi.sha(finalelf),'bytes':finalelf.stat().st_size},'nro':{'path':str(fixture),'sha256':abi.sha(fixture),'bytes':fixture.stat().st_size}}
sealed=abi.finalize(new,newreg,newlayout,manifest,[proof]);assert sealed['status']=='FINAL_ABI_INPUTS_VERIFIED';abi.save(out/'unit-manifest-binding.json',sealed)
rejection('missing postlink proof','FINAL_ELF_NOT_BOUND_TO_RAW_LINK',lambda:abi.finalize(new,newreg,newlayout,manifest,[]))
fixture_bytes=fixture.read_bytes();fixture.write_bytes(b'changed');rejection('packaged artifact changed','FINAL_MANIFEST_ARTIFACT_MISMATCH',lambda:abi.finalize(new,newreg,newlayout,manifest,[proof]));fixture.write_bytes(fixture_bytes)
# Horizon's linker uses .tdata + __tdata_lma with no PT_TLS; policy is explicit.
script=out/'horizon-style.ld';script.write_text('PHDRS {text PT_LOAD FLAGS(5); data PT_LOAD FLAGS(6); } SECTIONS { . = 0x400000; .text : { *(.text*) } :text . = ALIGN(4096); .tdata : { *(.tdata*) } :data __tdata_lma = ADDR(.tdata); .tbss : { *(.tbss*) } :data .data : { *(.data*) } :data .bss : { *(.bss*) } :data }\n')
elf=out/'horizon-style.elf';mapfile=out/'horizon-style.map';command(['ld','-T',script,'-e','_start','-o',elf,'-Map',mapfile,out/'start.o',lib])
rejection('TLS requires explicit script policy','TLS_POLICY_REQUIRED_WITHOUT_PT_TLS',lambda:abi.catalog(mapfile,elf,out,'/usr/bin/llvm-nm-19'))
policy={'base_symbol':'__tdata_lma','linker_script':str(script),'linker_script_sha256':abi.sha(script)};tls=abi.capture_link({'command':list(map(str,['ld','-T',script,'-e','_start','-o',elf,'-Map',mapfile,out/'start.o',lib])),'cwd':str(out),'elf':str(elf),'map':str(mapfile),'inputs':[str(out/'start.o'),str(lib)],'configuration_files':[str(script)],'tls_policy':policy},out/'horizon-style.link.json');assert abi.verify(tls,registry(tls),newlayout)['status']=='ABI_INPUTS_VERIFIED';abi.save(out/'explicit-tls-policy.json',tls)
badpolicy={**policy,'base_symbol':'missing_tls_base'};rejection('wrong TLS base symbol','TLS_BASE_SYMBOL_NOT_UNIQUE',lambda:abi.catalog(mapfile,elf,out,'/usr/bin/llvm-nm-19',badpolicy))
# A raw TLS offset of zero must not be accepted as a virtual map address.
badmap=out/'bad-tls-address.map';text=mapfile.read_text();import re
text,count=re.subn(r'0x[0-9a-fA-F]+(\s+fixture_tls\s*$)',r'0x0000000000000000\1',text,flags=re.M);assert count==1;badmap.write_text(text)
rejection('wrong TLS map address','MAP_ELF_SYMBOL_MISMATCH',lambda:abi.catalog(badmap,elf,out,'/usr/bin/llvm-nm-19',policy))
script_bytes=script.read_bytes();script.write_bytes(script_bytes+b'/* changed */\n');rejection('changed TLS linker script','TLS_LINKER_SCRIPT_CHANGED',lambda:abi.catalog(mapfile,elf,out,'/usr/bin/llvm-nm-19',policy));script.write_bytes(script_bytes)
unproven=copy.deepcopy(new);unproven.pop('link_evidence');rejection('catalog is not a link receipt','MISSING_EXECUTED_LINK_RECEIPT',lambda:abi.verify(unproven,newreg,newlayout))
abi.save(out/'results.json',results);print('ABI_REAL_OBJECTS_AR_MAP_ELF_AND_NEGATIVE_CONTROLS_PASS',len(results))
