"""Retain diagnostic OFF branches from the actual executable and selected consumers."""
from pathlib import Path
import json,subprocess,re,hashlib
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3439';T='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump';d=json.loads((O/'link-selection.json').read_text());h=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
provider=next(p for p in d['selected']['switch'] if p.endswith('/lift_nro_io.o'));text=subprocess.check_output([T,'-d','--disassemble=lift_diag_enabled',str(O/'switch-nx2.elf')],text=True);(O/'linked-diag-provider.txt').write_text(text);assert re.search(r'ldr\s+w0,',text) and 'ret' in text
nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','-a',str(O/'switch-nx2.elf')],text=True);assert sum(l.endswith(' lift_diag_enabled') for l in nm.splitlines())==1
branches=[]
for row in d['objects']:
 text=(O/(row['member']+'.dis.txt')).read_text();sites=[]
 for m in re.finditer(r'R_AARCH64_CALL26\s+lift_diag_enabled',text):
  tail=text[m.end():].splitlines()[1:6]
  sites.append(dict(instructions=tail,conditional=any(re.search(r'\b(cbz|cbnz|tbz|tbnz|b\.eq|b\.ne)\b',l)for l in tail)))
 branches.append(dict(member=row['member'],guard_sites=sites))
assert sum(s['conditional'] for x in branches for s in x['guard_sites'])==179
source=R/'out/t2309-f3/source/runtime/switch/source/lift_nro_io.c';s=source.read_text();assert 'static int g_diag_on;' in s and '__atomic_store_n(&g_diag_on, 0' in s and '__atomic_store_n(&g_diag_on, 1' in s
bank=R/'out/t3367/bank.json';assert json.loads(bank.read_text())['status']=='PASS_DIRECTED_RECORDING_AND_FORWARDING'
(O/'diagnostic-off.json').write_text(json.dumps(dict(status='PASS_STATIC_OFF_BRANCHES_NOT_FUNCTIONAL_VALIDATION',provider=dict(path=provider,sha256=h(provider),source=str(source),source_sha256=h(source),linked_disassembly_sha256=h(O/'linked-diag-provider.txt')),branches=branches,bank=dict(path=str(bank),sha256=h(bank)),limits=['Dynamic provider, not a constant OFF binary; diagnostic must remain OFF','Two provider calls discard their result in startup_progress and Buffer::Fill; retained as residual work, not claimed removed','No fatal protocol or Vulkan-device execution','R0 or approved alternative, review and ISA still required']),indent=2));print('PASS static OFF branches',sum(len(x['guard_sites'])for x in branches))
base=R/'out/t2643/switch.map'
loads=lambda p:{l[5:].strip() for l in p.read_text().splitlines() if l.startswith('LOAD ')}
expected=loads(base)
for old,new in d['replacements'].items():expected.remove(old);expected.add(new)
assert loads(O/'switch.map')==expected
for p,v in d['selected']['switch'].items():assert h(p)==v
(O/'load-census.json').write_text(json.dumps(dict(status='PASS_EXACT_BASE_LOAD_CENSUS_WITH_ONE_ARCHIVE_REPLACEMENT',base=str(base),base_sha256=h(base),inputs=len(expected),replacements=d['replacements']),indent=2))
lookup='_ZN11Blackbox1166LookupEmmbNS_8ResourceE'
t=subprocess.check_output([T,'-d','--disassemble='+lookup,str(O/'switch-nx2.elf')],text=True)
(O/'linked-blackbox-lookup.txt').write_text(t)
a=t.split('<lift_diag_enabled>',1);assert len(a)==2 and re.search(r'ccmp\s+w0, #0x0, #0x4, ne',a[1]) and re.search(r'\bb\.ne\b',a[1].splitlines()[3])
print('PASS linked Lookup guard calls real provider and branches on w0')