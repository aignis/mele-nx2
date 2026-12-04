"""Read-only preflight of final-bank HUD inputs. Never manufacture candidate images."""
from pathlib import Path
import argparse,json,hashlib,subprocess
p=argparse.ArgumentParser();p.add_argument('--selection',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
R=Path('/mnt/v/masseffect/me1-sw2');G=['git','--git-dir='+str(R/'.git')];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
s=json.loads(a.selection.read_text());selected=s['selected']['switch'];issues=[];observations=[]
for path,h in selected.items():
 if not Path(path).exists()or sha(path)!=h:issues.append('selected input changed: '+path)
archive=s['archive'];backend=archive.get('backend')or next(r for r in archive['selected']if r['member']=='backend.cpp.o');rec=json.loads(Path(backend['receipt']).read_text());source=rec['sources'][0];body=subprocess.check_output(G+['show',source['commit']+':'+source['git_path']],text=True)
headers=[h for h in rec['headers']if h['git_path'].endswith('/t8_fps_hud.h')];assert len(headers)==1
h=headers[0];hud=subprocess.check_output(G+['show',h['commit']+':'+h['git_path']],text=True)
if 'lift_capture_present_trace_adopt'not in body:issues.append('selected backend lacks lift_capture_present_trace_adopt definition')
if 'lift_capture_exit_presented_revision'not in hud:issues.append('selected HUD lacks rendered-revision presentation acknowledgment')
if 'drawn_exit_revision'not in hud:issues.append('selected HUD does not carry the revision read before text')
if '.Presented('not in body or 'state.Presented('not in body:issues.append('selected backend lacks HUD acknowledgment after successful swapchain presentation')
result=dict(task='T3231',status='WAITING_FINAL_CANDIDATE'if issues else 'PREFLIGHT_READY_FINAL_NRO_PENDING',selection=str(a.selection),selection_sha256=sha(a.selection),backend=backend,hud_header=h,issues=issues,required=['Final NRO, ELF and check_nro PASS receipt with exact hashes','Final bank frame PNGs after B, with menu_open=false for progress and result','Complete presentation/revision/exit trace; final matching revision visible at least 2000 ms','Image inspection for complete readable text; no synthetic image can attest NRO execution'],scope='Input preflight only. No NRO execution, image or dwell claim.')
a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n');print(result['status']);print('\n'.join(issues))
