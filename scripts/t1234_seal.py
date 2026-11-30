"""Seal T1234 (contrato com?n de imports), keeping correction/LTO evidence apart."""
from pathlib import Path
import json,shutil,subprocess
from t1234_prepare import R,O,B,sha,write

def main():
 x=json.loads((O/'inputs.json').read_text())
 for item in x['files'].values():assert sha(item['frozen'])==item['sha256']
 n=json.loads((O/'normal-receipt.json').read_text());assert n['status']=='PASS_NORMALIZED'
 for row in n['objects']:
  assert sha(O/'originals'/row['name'])==sha(B/'originals'/row['name'])==row['original_sha256'];assert sha(O/'normal'/row['name'])==row['output_sha256']
 q=json.loads((O/'qemu-normal/receipt.json').read_text());assert q['status']=='PASS' and q['rows']==3657 and q['selected_type7']==697
 for f in ['qemu-lto-sections/receipt.json','qemu-regenerated/receipt.json','regenerated-producer/receipt.json','strict-link-sections/receipt.json']:assert json.loads((O/f).read_text())['status']=='PASS'
 strict=json.loads((O/'strict-link-sections/receipt.json').read_text());assert '-Werror=lto-type-mismatch' in strict['command'] and '-ffunction-sections' in strict['command']
 assert json.loads((O/'original-strict-rejection/receipt.json').read_text())['returncode']!=0
 tools=json.loads((B/'tools.json').read_text());write(O/'tools.json',tools)
 for name in ['gcc','g++','ld','liblto_plugin.so','lto1','collect2','lto-wrapper']:assert sha(tools[name]['path'])==tools[name]['sha256']
 s=O/'scripts';s.mkdir(exist_ok=False)
 for p in (R/'scripts').glob('t1234_*.py'):shutil.copy2(p,s/p.name)
 shutil.copy2(R/'scripts/t1223_elf_compare.py',s/'t1223_elf_compare.py')
 shutil.copytree(R/'tests/t1234',O/'tests/t1234');(O/'tools').mkdir();shutil.copy2(R/'tools/gen_imports.py',O/'tools/gen_imports.py')
 # Preserve original diagnostics and the failed intermediate harness link.
 write(O/'intermediate-link-explanation.json',dict(initial_strict_type_check='PASS in strict-link/receipt.json',initial_qemu_link='Failed before execution: nolto-rel codegen without explicit -ffunction-sections merged unrelated functions into one .text section, retaining unrelated unresolved runtime services.',correction='Pass original -ffunction-sections policy explicitly during LTO codegen link. No source policy change or extra optimization.',fixed_strict_link='strict-link-sections/receipt.json',fixed_qemu='qemu-lto-sections/receipt.json',retained_failure_log='qemu-lto/corrected-lto-link.log'))
 proof=json.loads((O/'producer-rows.json').read_text())
 write(O/'receipt.json',dict(task='T1234 (contrato com?n de imports)',status='PASS_ISOLATED_CORRECTION',base_commit='6dae7ba97f9144484bb92f9070078e0dc2371f0f',reference_commit=x['reference_commit'],reference_nro_sha256=x['reference_nro_sha256'],branch='e2/t1234-import-slots',commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),reference_objects={a['name']:a['original_sha256'] for a in n['objects']},normal_correction=dict(shared_contract='Generated imports_gen.h used by producer and consumer',assertions='sizeof 32 and offsets address 0, type 8, function 16, name 24',rows=3657,selected_type7=697,producer_table_sha256=proof['table_sha256'],row_values_and_order_preserved=True,loaded_differences=0,comparison='Two PASS_NORMALIZED comparisons retain loaded bytes/alignment, symbols, relocations and ABI metadata. Differences are debug/nonallocated metadata and recorded fully.',qemu='4 production-object combinations PASS; 2 synthetic corrupted producer copies rejected. All 3657 rows compared from consumer; actual lift_patch_imports validates all 697 selected rows and writes.',real_generator='3657 rows and stub emission regenerated from source-derived inputs; production object PASS_NORMALIZED; regenerated producer with actual consumer PASS in QEMU',synthetic_high_address='Separately labelled generated fixture >32 bits PASS in QEMU'),lto_validation=dict(scope='Diagnostic validation of these same two corrected units only, after non-LTO regression. No full LTO candidate resumed.',compile_delta=['-flto'],link_policy='Explicit original -ffunction-sections, -O2, architecture, TLS and PIE options retained',strict='PASS -Werror=lto-type-mismatch with actual GCC plugin and LTO codegen',qemu='Corrected LTO pair PASS; no performance inference',original_rejection='Preserved in original-strict-rejection/'),limits=['T1223 (LTO runtime y HLE) remains paused','Graphics LTO not validated or linked','No final NRO/whole guest/Horizon run','No performance measurement or promotion','No counter files changed','No Thor or FTP','Historical artifacts and integration/me1 unchanged']))
 print('PASS sealed isolated correction and separate LTO diagnostic evidence',flush=True)
if __name__=='__main__':main()
