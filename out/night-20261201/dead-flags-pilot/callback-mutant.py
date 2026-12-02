from pathlib import Path
import subprocess,json
O=Path(__file__).resolve().parent;Q=O/'differential';s=(Q/'off.S').read_text();needle='    rmif x2, #63, #2\n    // 0x7ccdf:'
assert needle in s
base=(Q/'test.c').read_text()
def run(cmd):
 r=subprocess.run(cmd,cwd=Q,capture_output=True,text=True);assert r.returncode==0,(cmd,r.returncode,r.stderr)
results=[]
for kind in ['callback-observer']:
 observe=('    cset w0, vs\n    adrp x16,context\n    str w0,[x16,:lo12:context]\n' if kind=='overflow-observer' else '    bl callback_observer\n')
 control=s.replace(needle,'    rmif x2, #63, #2\n'+observe+'    // 0x7ccdf:',1)
 control=control.replace('.section .note.GNU-stack', 'callback_observer:\n    mrs x0,nzcv\n    adrp x16,context\n    str x0,[x16,:lo12:context]\n    ret\n.section .note.GNU-stack')
 mutant=control.replace('    cset w2, cs\n    adds w21, w21, #1\n    rmif x2, #63, #2','    add w21, w21, #1',1)
 for mode,code in [('control',control),('mutant',mutant)]:
  name=kind+'-'+mode;(Q/(name+'.S')).write_text(code)
  run(['aarch64-linux-gnu-gcc','-static','-O1','-march=armv8.4-a','-Wl,-Ttext-segment=0x10000000','test.c',name+'.S','-o',name]);run(['qemu-aarch64-static','-cpu','max,sve=off','./'+name,'unused',name+'.bin'])
 a=(Q/(kind+'-control.bin')).read_bytes();b=(Q/(kind+'-mutant.bin')).read_bytes();bad=sum(a[i:i+8848]!=b[i:i+8848] for i in range(0,len(a),8848));assert bad>0
 results.append({'mutant':kind,'detected':True,'mismatching_cases':bad,'scope':'Test-only deliberate observation between INC and killer; rejected by actual admission tests'})
(O/'callback-mutant.json').write_text(json.dumps({'status':'PASS','actual_BL_RET_callback':True,'mutants':results},indent=2)+'\n');print(results)
