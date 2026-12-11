from pathlib import Path
import json,copy,sys,resource,faulthandler,signal,os
sys.excepthook=sys.__excepthook__
os.environ["PATH"]="/opt/devkitpro/devkitA64/bin:"+os.environ["PATH"]
os.environ["DEVKITPRO"]="/opt/devkitpro"
faulthandler.register(signal.SIGUSR1,all_threads=True)
r=Path(__file__).resolve().parents[2];sys.path.insert(0,str(r/'scripts'));import e2_abi_inventory as abi
resource.setrlimit(resource.RLIMIT_AS,(3*1024**3,3*1024**3));o=r/'out/t135/abi';cat=json.loads((o/'link-catalog.json').read_text());registry=json.loads((o/'registry.json').read_text());layouts=json.loads((o/'final-layouts.json').read_text());rows=[]
for name,expected in [('unknown_object','UNKNOWN_OBJECT_OR_MEMBER'),('ambiguous_member','AMBIGUOUS_PROVENANCE')]:
 bad=copy.deepcopy(registry)
 if name=='unknown_object':bad['providers'].pop(0)
 else:bad['providers'].append(copy.deepcopy(next(row for row in bad['providers'] if row['kind']=='member' and row['path']==str(r/'out/t135/libshadps4_videocore_sw2.a'))))
 try:abi.verify(cat,bad,layouts)
 except Exception as error:
  print('NEGATIVE_REJECTION',name,str(error),flush=True);assert expected in str(error),(name,str(error));rows.append(dict(case=name,status='PASS',rejected=str(error)));print(name,'PASS',flush=True)
 else:raise AssertionError('UNSAFE_REGISTRY_ACCEPTED '+name)
abi.save(o/'negative-final-registry.json',dict(status='PASS',results=rows))
