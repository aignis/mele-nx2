"""Identity-strict T3338 bridge; never attach another run's OFF telemetry."""
import importlib.util,sys,hashlib
from pathlib import Path
def read(spec):
 p=Path(__file__).parents[1]/'t3332';sys.path.insert(0,str(p))
 try:
  s=importlib.util.spec_from_file_location('image_adapter',p/'image_adapter.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
  witness=spec['image_adapter'];identity={k:spec[k]for k in ('build','run','marker')}
  for key in ('image','receipt'):
   x=witness[key];assert hashlib.sha256(Path(x['path']).read_bytes()).hexdigest()==x['sha256'],key+' digest mismatch'
  return m.connect(identity,witness['image_run'],witness['image']['path'],witness['receipt']['path'])
 except (ValueError,KeyError,TypeError,OSError,AssertionError)as e:return dict(accepted=False,issues=[str(e)])
 finally:sys.path.pop(0)
