"""T1234: reconstruct generator input from accredited rows, never recapture data.
The recovered manifest is derived evidence, not an original producer manifest.
"""
from pathlib import Path
import importlib.util,json,re,subprocess,sys
from t1234_prepare import R,O,B,sha,write
from t1223_elf_compare import elf,compare

def main():
 d=O/'regenerated-producer';d.mkdir(exist_ok=False)
 old=(B/'snapshot/home/icasula/e2-t72-all-in-one/out/pd3-gen/imports_gen.c').read_text()
 matches=re.findall(r'^    \{ 0x([0-9a-f]+), (\d+), \(void \(\*\)\(void\)\)_shim_nid_([A-Za-z0-9_]+), "(.*)" \},$',old,re.M);assert len(matches)==3657
 spec=importlib.util.spec_from_file_location('generator',R/'tools/gen_imports.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 imports=[];names={}
 for address,kind,symbol,name in matches:
  nid=re.sub(r'_x(2b|2f|2d)',lambda m:chr(int(m[1],16)),symbol);assert module.sanitize(nid)==symbol
  imports.append(dict(vaddr=int(address,16),type=int(kind),nid=nid))
  assert nid not in names or names[nid]==name;names[nid]=name
 write(d/'reconstructed-manifest.json',dict(imports=imports));(d/'reconstructed-names.csv').write_text(''.join(k+' '+v+'\n' for k,v in names.items()))
 cmd=[sys.executable,str(R/'tools/gen_imports.py'),str(d/'reconstructed-manifest.json'),str(d/'reconstructed-names.csv'),str(d)];z=subprocess.run(cmd,text=True,capture_output=True);(d/'generate.log').write_text(z.stdout+z.stderr);assert z.returncode==0
 new=(d/'imports_gen.c').read_text();assert re.findall(r'^    \{.*$',old,re.M)==re.findall(r'^    \{.*$',new,re.M)
 assert re.findall(r'^void _shim_.*$',old,re.M)==re.findall(r'^void _shim_.*$',new,re.M),'stub emission changed'
 assert (d/'imports_gen.h').read_bytes()==(O/'generated-contract/imports_gen.h').read_bytes()
 row=next(x for x in json.loads((O/'inputs.json').read_text())['objects'] if x['name']=='imports_gen.o')
 args=row['base_arguments']+['-MF',str(d/'imports_gen.d'),'-c',str(d/'imports_gen.c'),'-o',str(d/'imports_gen.o')]
 z=subprocess.run(args,cwd=d,text=True,capture_output=True);(d/'compile.log').write_text(z.stdout+z.stderr);assert z.returncode==0
 comparison=compare(elf(O/'originals/imports_gen.o'),elf(d/'imports_gen.o'));write(d/'comparison.json',comparison);assert comparison['status']=='PASS_NORMALIZED'
 # The future generator must retain guest addresses wider than 32 bits.
 fixture=O/'generated-contract';(fixture/'consumer.c').write_text('#include "imports_gen.h"\nint main(void) { return import_slots_len!=2 || import_slots[0].vaddr!=0x123456789abcULL || import_slots[0].type!=7 || import_slots[1].vaddr!=0x2200048 || import_slots[1].type!=1; }\n')
 test=['aarch64-linux-gnu-gcc','-static','-O2','-Wall','-Wextra','-Werror',str(fixture/'imports_gen.c'),str(fixture/'consumer.c'),'-o',str(fixture/'gate')]
 z=subprocess.run(test,text=True,capture_output=True);(fixture/'compile.log').write_text(z.stdout+z.stderr);assert z.returncode==0
 run=['qemu-aarch64-static','-cpu','max',str(fixture/'gate')];z=subprocess.run(run,text=True,capture_output=True);(fixture/'qemu.log').write_text(z.stdout+z.stderr);assert z.returncode==0
 write(d/'receipt.json',dict(status='PASS',reconstructed_input='Derived from original accredited source rows; identifiers roundtrip through original sanitize; not historical build inputs.',rows=len(imports),row_initializers_and_order_identical=True,stub_emission_identical=True,command=cmd,compile_command=args,output_sha256=sha(d/'imports_gen.o'),comparison=comparison['status'],synthetic_high_address_fixture=dict(synthetic=True,command=test,run_command=run,returncode=z.returncode)))
 print('PASS real generator: 3657 rows, order, stubs, exact84 loaded equivalence; synthetic high-address QEMU PASS',flush=True)
if __name__=='__main__':main()
