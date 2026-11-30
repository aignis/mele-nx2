"""T1223 (LTO runtime y HLE): force real LTO code generation via GCC/plugin/ld.
Optional --library validates combined relocatable link with the E3 archive.
This gate permits unresolved externals and is not a final NRO link.
"""
import argparse,json,subprocess
from pathlib import Path
from t1223_prepare import R,O,BD,T,write,sha
from t1223_elf_compare import elf
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--library',type=Path);p.add_argument('--tag',default='runtime');p.add_argument('--strict',action='store_true');p.add_argument('--inputs',type=Path);a=p.parse_args()
if a.inputs: O=a.inputs.resolve()
inputs=json.loads((O/'inputs.json').read_text());lto=json.loads((O/'lto-receipt.json').read_text());assert lto['status']=='PASS_LTO'
d=O/('link-'+a.tag);d.mkdir(exist_ok=False)
objects=[O/'lto'/x['name'] for x in lto['objects']]
for x in lto['objects']:assert sha(O/'lto'/x['name'])==x['output_sha256']
objects += [O/'originals'/x for x in inputs['unchanged_assembly']]
args=[T+'g++','-v','-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-O2','-flto','-flinker-output=nolto-rel','-nostdlib','-r']+list(map(str,objects))
if a.strict: args+=['-Werror=lto-type-mismatch']
lib=None
if a.library:
 assert a.library.is_file();lib=dict(path=str(a.library.resolve()),sha256=sha(a.library));args+=['-Wl,--whole-archive',str(a.library),'-Wl,--no-whole-archive']
args+=['-o',str(d/'combined.o')]
z=subprocess.run(args,cwd=O,capture_output=True,text=True);(d/'link.log').write_text(z.stdout+z.stderr)
r=dict(command=args,cwd=str(O),returncode=z.returncode,library=lib,scope='Relocatable link with forced LTO codegen; unresolved external symbols allowed. Final integration NRO link remains required.',status='BLOCKED')
if z.returncode==0:
 e=elf(d/'combined.o');r['remaining_lto_sections']=[s['name'] for s in e['sections'] if s['name'].startswith('.gnu.lto_')]
 r['combined_sha256']=sha(d/'combined.o');r['allocated_bytes']=sum(s['size'] for s in e['sections'] if s['flags']&2);r['executable_bytes']=sum(s['size'] for s in e['sections'] if s['flags']&4)
 r['warnings']=[l for l in z.stderr.splitlines() if 'warning:' in l or 'error:' in l]
 r['material_warnings']=[l for l in r['warnings'] if 'using serial compilation of' not in l]
 r['plugin_visible']='liblto_plugin.so' in z.stderr;r['lto_codegen_visible']='lto1' in z.stderr
 r['status']='PASS_CODEGEN' if not r['remaining_lto_sections'] and r['plugin_visible'] and r['lto_codegen_visible'] and not r['material_warnings'] else 'REVIEW_REQUIRED'
write(d/'receipt.json',r);print(json.dumps(r,indent=2)[:1800],flush=True)
