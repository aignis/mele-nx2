"""Write a separate observer copy, preserving audio instrumentation unchanged."""
from pathlib import Path
import sys,hashlib,json

def patch(s,validator):
 marker=" shell('touch '+remote+'/t2453.arm')"
 assert s.count(marker)==1
 # Before-arm capture is AFTER asset uploads/audio pre-counter, immediately before marker.
 insertion=''' symbols=json.loads((O/'symbols.json').read_text())
 t0=time.monotonic()
 pre=json.loads(shell(remote+'/semantic-reader '+pid+' '+base));assert pre['status']=='PASS_TYPED_RESTORATION'
 assert all(pre[k]==initial[k] for k in ['world','controller','pawn','logical_map'])
 text=shell(remote+'/read '+pid+' '+f"{symbols['vo_flips']:x}:8")
 flip=int.from_bytes(bytes.fromhex(text.split()[1]),'little')
 boundary=dict(boundary='before-arm',sampler_armed=False,host_monotonic=t0,capture_end=time.monotonic(),witness=pre,counters=dict(vo_flips=flip))
 boundary['arm_request']=time.monotonic()
 (O/'movement-boundary.json').write_text(json.dumps(boundary,indent=2))
'''
 s=s.replace(marker,insertion+marker)
 needle='_module=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(_module);validate=_module.validate'
 assert s.count(needle)==1
 s=s.replace(needle,needle+"\n_spec2=importlib.util.spec_from_file_location('t2462_monitor',"+repr(str(validator))+ ")\n_module2=importlib.util.module_from_spec(_spec2);_spec2.loader.exec_module(_module2);validate=_module2.validate")
 assert s.count('result=validate(measured)')==1
 return s.replace('result=validate(measured)','result=validate(measured,boundary)')
if __name__=='__main__':
 src,out,validator=map(Path,sys.argv[1:]);assert src.resolve()!=out.resolve()
 s=src.read_text();new=patch(s,validator);compile(new,str(out),'exec')
 assert [l for l in s.splitlines() if 'audio' in l]==[l for l in new.splitlines() if 'audio' in l]
 out.write_text(new)
 print(json.dumps(dict(source=str(src),source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),output=str(out),output_sha256=hashlib.sha256(out.read_bytes()).hexdigest(),audio_lines_unchanged=True)))
