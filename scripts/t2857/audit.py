from pathlib import Path
import sys,json,hashlib,subprocess,re,shlex
W=Path(__file__).resolve().parents[2];sys.path.insert(0,str(W/'scripts/t2041'));from elf import read
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2857';O.mkdir(exist_ok=True);C=R/'out/t2850/switch';B=R/'out/t2643'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
d=json.loads((C/'lto-receipt.json').read_text());assert sha(C/'switch.elf')==d['binary_sha256']=='f0291cb740119839069c04bee242744bc01b6b8bbddc3bcfdf684172a91c9c13';assert sha(C/'lto.map')==d['map_sha256'];assert sha(B/'switch.elf')==d['base_binary_sha256'];assert sha(B/'run-link.sh')==json.loads((C/'receipt.json').read_text())['base_link_sha256']
audit=R/'out/133-savedata-names-isa/audit.py';assert sha(audit)=='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c'
base_review=B/'receipt.json';print('base files', [p.name for p in B.glob('*json')],flush=True)
loads=lambda p:[l[5:].strip() for l in p.read_text().splitlines() if l.startswith('LOAD ')]
bloads=loads(B/'switch.map');cloads=loads(C/'lto.map');normal=json.loads((C/'receipt.json').read_text());replacements={x['original']:x['command'][x['command'].index('-o')+1] for x in d['objects']}
for p,h in d['selected'].items():assert sha(p)==h
implicit=json.loads((B/'isa/implicit-inputs.json').read_text());assert all(sha(p)==h for p,h in implicit.items())
removed=set(bloads)-set(cloads);added=set(cloads)-set(bloads);assert removed==set(replacements),(removed,replacements)
assert set(replacements.values())<=added
debug_added={p for p in added if p.endswith('.debug.temp.o')};debug_rows=[]
for p in debug_added:debug_rows.append(dict(path=p,available=Path(p).exists(),limitation='Temporary debug input absent'))
assert debug_added=={p+'.debug.temp.o' for p in replacements.values()}
codegen_added=added-set(replacements.values())-debug_added;assert all(re.search(r'lto\.elf\.ltrans\d+\.ltrans\.o$',p) for p in codegen_added)
for p in (set(bloads)&set(cloads))-{'linker stubs'}:assert p in d['selected'] or p in implicit,p
elf,ss,syms,ph=read(C/'switch.elf');assert not any('.gnu.lto_' in s for s in ss)
base_symbols=set(read(B/'switch.elf')[2]);derived_roots=set()
for original in replacements:
 nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','-g','--defined-only',original],text=True)
 derived_roots|={l.split()[-1] for l in nm.splitlines() if len(l.split())==3}&base_symbols
assert derived_roots==set(d['roots'])
roots=set(d['roots']);assert roots<=set(syms);assert (C/'roots.rsp').read_text().splitlines()==['-Wl,--undefined='+s for s in sorted(roots)]
cmd=shlex.split((B/'run-link.sh').read_text().splitlines()[2]);expected=[replacements.get(x,x).replace(str(B/'switch.elf'),'/home/icasula/me1-build/t2850-switch/lto.elf').replace(str(B/'switch.map'),str(C/'lto.map')) for x in cmd]+['-O2','-flto','-Werror=lto-type-mismatch','@'+str(C/'roots.rsp'),'-save-temps=obj','-v'];assert d['link_command']==expected
lines=(C/'lto.map').read_text().splitlines();start=next(i for i,l in enumerate(lines) if 'Linker script and memory map' in l);kept={};section=''
for i,l in enumerate(lines):
 m=re.match(r'^ (\.[^\s]+)(?:\s|$)',l)
 if m:section=m[1]
 m=re.search(r'(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+(.+?)\s*$',l)
 if m and i>=start and int(m[2],16)>0:kept[(m[3],section)]=(int(m[1],16),int(m[2],16))
rows=[]
for row in d['native_codegen']:
 asm=Path(row['path']);assert sha(asm)==row['sha256'];key='/home/icasula/me1-build/t2850-switch/'+asm.name.replace('.ltrans.s','.ltrans.o')
 spans=[dict(section=name,address=v[0],bytes=v[1]) for (owner,name),v in kept.items() if owner==key and name.startswith('.text')]
 assert spans,key
 rows.append(dict(assembly=str(asm),sha256=sha(asm),spans=spans,scope='All final executable bytes scanned in final.json; native temporary object unavailable'))
assert len(rows)==2
assert [l.strip() for l in lines if 'linker stubs' in l or 'veneer' in l.lower()]==['LOAD linker stubs']
# Full linked ELF scan also covers relocation products and any synthesized code.
if not (O/'final.json').exists() or json.loads((O/'final.json').read_text()).get('elf')!=str(C/'switch.elf'):
 subprocess.run(['python3',str(audit),str(C/'switch.elf'),str(O/'final.json')],check=False)
final=json.loads((O/'final.json').read_text())
flagged=final['prohibited']+final['observed_sme_sve']
for function,line in flagged:
 pc=int(line.split(':')[0],16);assert not any(span['address']<=pc<span['address']+span['bytes'] for row in rows for span in row['spans']),(function,line)
functions=sorted({x[0] for x in flagged});base_disasm=subprocess.check_output(['/usr/bin/llvm-objdump-19','-d','--disassemble-symbols='+','.join(functions),str(B/'switch.elf')],text=True);(O/'base-flagged-functions.asm').write_text(base_disasm)
for function,line in flagged:assert line.split(':')[1].strip().split()[0] in base_disasm,line

r=dict(task='T2857',status='PASS_LTO_PATTERNS_INHERITED_GUARDS_NOT_CERTIFIED',elf=str(C/'switch.elf'),elf_sha256=sha(C/'switch.elf'),map_sha256=sha(C/'lto.map'),producer_receipt_sha256=sha(C/'lto-receipt.json'),base_elf_sha256=sha(B/'switch.elf'),base_implicit_receipt_sha256=sha(B/'isa/implicit-inputs.json'),selected_inputs_verified=len(d['selected']),implicit_inputs_verified=len(implicit),removed=sorted(removed),added=sorted(added),debug_inputs=debug_rows,base_isa_receipt_sha256=sha(B/'receipt.json'),roots_verified=len(roots),link_command_exact=True,ltrans=rows,final_scan=final,uncertified_functions=functions,base_flagged_disassembly_sha256=sha(O/'base-flagged-functions.asm'),auditor_sha256=sha(audit),limits=['ISA restriction audit only, not QEMU, semantics, final review, provenance completion or physical performance.','Baseline ISA inherited only for identical input hashes; full final scan checks established forbidden opcode/system-register patterns, not every architecture extension.','No claim of exhaustive extension/unknown-opcode certification. Saved codegen .o files are IR, not machine code; native temporary .ltrans.o and debug inputs absent. Final executable bytes are scanned instead.'])
(O/'receipt.json').write_text(json.dumps(r,indent=2)+'\n');print('PASS receipt',flush=True)
