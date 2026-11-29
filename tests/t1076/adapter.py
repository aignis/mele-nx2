
import ast,subprocess,json
from pathlib import Path
R=Path(__file__).resolve().parents[2];P=R/'scripts/patch_dispatch_counter.py'
tree=ast.parse(P.read_text())
variants={}
for node in tree.body:
 if isinstance(node,ast.Assign) and isinstance(node.targets[0],ast.Name) and node.targets[0].id in ['legacy','atomic','sampled']:
  variants[node.targets[0].id]=ast.literal_eval(node.value)
def patch(s):
 return subprocess.run(['python3',str(P)],input=s,capture_output=True,text=True)
for name,value in variants.items():
 result=patch('prefix'+value+'suffix')
 assert result.returncode==0 and result.stdout=='prefix'+variants['sampled']+'suffix',name
for value in ['', 'unknown',variants['atomic']+variants['legacy'],variants['sampled']*2]:
 assert patch(value).returncode!=0
print('ADAPTER_3_LAYOUTS_4_NEGATIVES_PASS')
