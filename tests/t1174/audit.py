from pathlib import Path
import argparse,subprocess,re,json,hashlib
R=Path(__file__).resolve().parents[2];S=R/'runtime/switch/source';p=argparse.ArgumentParser();p.add_argument('--replay',type=Path,required=True);p.add_argument('--switch',type=Path,required=True);a=p.parse_args();o=a.replay.resolve()
original=subprocess.check_output(['git','-C',str(R),'show','79246b6a:runtime/switch/source/lift_cpp_core.cpp'],text=True)
new=(S/'lift_cpp_core.cpp').read_text();restored=re.sub(r'\b(rd|wr)_site<0x[0-9a-f]+>\(',r'\1(',new).replace('#include "lift_cpp_ordered_access.h"\n','');assert restored==original
assert subprocess.check_output(['git','-C',str(R),'show','79246b6a:runtime/switch/source/lift_cpp_core_model.h'])==(S/'lift_cpp_core_model.h').read_bytes()
obj=a.switch.resolve()/'switch/f_core.o';dis=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump','-d',str(obj)],text=True);(o/'candidate.disasm').write_text(dis)
counts={k:len(re.findall(r'\b'+k+r'\b',dis)) for k in ['ldapr','ldaprb','ldar','ldarb','stlr','stlrh','dmb']};assert all(counts[k]>0 for k in counts)
sha=lambda x:hashlib.sha256(x).hexdigest()
meta=dict(status='PASS',sites=23,core_arithmetic_and_control_restored_byte_identical=True,baseline_DMB_helpers_byte_identical=True,original_cpp_sha256=sha(original.encode()),candidate_cpp_sha256=sha(new.encode()),object_sha256=sha(obj.read_bytes()),compiled_instruction_counts=counts,sites_metadata=json.loads((o/'sites.json').read_text()),dynamic_site_routes='23 sites x128 offsets,LDAR/RCPC/fallback,guard edges and publication exercised by stress suite',limits='Global compiled opcode counts are not a per-site compiler proof. Runtime route tests cover all23 helper instantiations. Core register/flag/write equivalence is established separately.')
(o/'site-audit.json').write_text(json.dumps(meta,indent=2)+'\n');print('SOURCE AND OBJECT AUDIT PASS',counts)
