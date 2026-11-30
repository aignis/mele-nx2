"""T1234 (contrato com?n de imports): only LTO diagnostic validation of fixed pair.
No full runtime/graphics rebuild, performance run or NRO promotion.
"""
from pathlib import Path
import argparse,json,shutil,subprocess
from t1234_prepare import R,O,B,sha,write
from t1223_elf_compare import elf

def main():
 p=argparse.ArgumentParser();p.add_argument('--link-only',action='store_true');p.add_argument('--tag',default='strict-link');a=p.parse_args()
 assert json.loads((O/'normal-receipt.json').read_text())['status']=='PASS_NORMALIZED'
 assert json.loads((O/'qemu-normal/receipt.json').read_text())['status']=='PASS'
 inputs=json.loads((O/'inputs.json').read_text());commands=[]
 for name in ([] if a.link_only else ['imports_gen.o','lift_dispatch.o']):
  row=next(r for r in inputs['objects'] if r['name']==name);assert sha(row['source'])==row['source_sha256']
  dst=O/'lto'/name;assert not dst.exists()
  args=row['base_arguments']+['-flto','-MF',str(dst)+'.d','-c',row['source'],'-o',str(dst)]
  z=subprocess.run(args,cwd=O,capture_output=True,text=True);(O/'logs'/('lto-'+name+'.log')).write_text(z.stdout+z.stderr);assert z.returncode==0
  assert any(s['name'].startswith('.gnu.lto_') for s in elf(dst)['sections']);commands.append(dict(name=name,command=args,output_sha256=sha(dst)))
 d=O/a.tag;d.mkdir(exist_ok=False)
 args=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc','-v','-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-O2','-ffunction-sections','-flto','-flinker-output=nolto-rel','-Werror=lto-type-mismatch','-nostdlib','-r',str(O/'lto/imports_gen.o'),str(O/'lto/lift_dispatch.o'),'-o',str(d/'combined.o')]
 z=subprocess.run(args,cwd=O,capture_output=True,text=True);(d/'link.log').write_text(z.stdout+z.stderr);assert z.returncode==0,z.stderr
 material=[l for l in z.stderr.splitlines() if ('warning:' in l or 'error:' in l) and 'using serial compilation of' not in l];assert not material,material
 assert 'liblto_plugin.so' in z.stderr and 'lto1' in z.stderr
 assert not any(s['name'].startswith('.gnu.lto_') for s in elf(d/'combined.o')['sections'])
 if not (O/'original-strict-rejection').exists():shutil.copytree(B/'link-strict',O/'original-strict-rejection')
 write(d/'receipt.json',dict(status='PASS',compilations=commands,command=args,returncode=z.returncode,output_sha256=sha(d/'combined.o'),material_warnings=material,strict_flag='-Werror=lto-type-mismatch',plugin_visible=True,lto_codegen_visible=True,scope='Only the two corrected units. Relocatable code-generation gate permits unresolved externals; final NRO/graphics link remains paused. Original strict rejection preserved separately.',original_rejection_returncode=json.loads((O/'original-strict-rejection/receipt.json').read_text())['returncode']))
 print('PASS strict corrected-pair LTO code generation',flush=True)
if __name__=='__main__':main()
