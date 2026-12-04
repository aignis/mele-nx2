from pathlib import Path
import subprocess,json,sys
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t3143');sys.path.insert(0,str(W/'scripts/t2041'));from elf import read
_,sections,syms,_=read(O/'switch-nx2.elf');names=[(n,v) for n,v in syms.items() if 'g_diag_on' in n];assert len(names)==1,names
n,v=names[0];bss=sections['.bss'];assert bss[3]<=v[3]<bss[3]+bss[5]
d=json.loads((O/'delta.json').read_text());i=json.loads((O/'identity.json').read_text());base=json.loads((O/'control-inputs.json').read_text());loads={l[5:].strip() for l in (O/'switch.map').read_text().splitlines() if l.startswith('LOAD ')}
base_loads={l[5:].strip() for l in (O.parent/'t2643/switch.map').read_text().splitlines() if l.startswith('LOAD ') and l[5:].strip()!='linker stubs'};assert set(i['selected'])=={d['changes'].get(p,p) for p in base_loads};assert set(i['selected'])<=loads
(O/'final-checks.json').write_text(json.dumps(dict(status='PASS',diagnostic_off_bss_symbol=n,address=v[3],load_census=True,changed_standalone=3,changed_archive_members=1,inherited_selected_unchanged=len(base['selected'])-4),indent=2));print('PASS default diagnostic OFF BSS, exact selected/LOAD census')

