from pathlib import Path
import subprocess,json,hashlib,datetime
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2458';O.mkdir(exist_ok=True)
ADB='C:/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe'
def call(args):
 p=subprocess.run([ADB,'-s','ff1a3e43',*args],capture_output=True,text=True,timeout=90)
 assert p.returncode==0,(args,p.stdout,p.stderr)
 return p.stdout
shell=lambda s:call(['shell',s])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
remote='/data/local/tmp/me1-t2458-bank';shell('mkdir -p '+remote)
delivery=json.loads((R/'out/t2456-audio-gate/delivery.json').read_text());runs=[]
for name in ['audio-bank-arm64','audio-bank-diagnostic']:
 src=R/'out/t2456-audio-gate'/name;expected=next(v for k,v in delivery['objects'].items() if k.endswith('/'+name) or k.endswith(chr(92)+name));assert sha(src)==expected
 call(['push',str(src),remote+'/'+name]);assert shell('sha256sum '+remote+'/'+name).split()[0]==expected
 shell('chmod 755 '+remote+'/'+name)
 text=shell('env -i PATH=/system/bin:/system/xbin ME1_AUDIO_TRACE='+remote+'/audio-trace.jsonl timeout -s KILL 60 '+remote+'/'+name+'; echo RETURN=$?')
 assert 'RETURN=0' in text and 'PASS sites=11 states=1408 stop_control_sample_cycles=12000' in text,text
 runs.append(dict(binary=name,sha256=expected,output=text))
assert runs[0]['output']==runs[1]['output']
call(['pull',remote+'/audio-trace.jsonl',str(O/'bank-audio-trace.jsonl')])
records=[json.loads(l) for l in (O/'bank-audio-trace.jsonl').read_text().splitlines()];summary=records[-1]
assert summary['pending']==0 and all(n>0 for n in summary['hits'])
sites=delivery['sites'];pcs={int(x['pc'],16):x for x in sites}
for rec in records[:-1]:
 site=pcs[rec['pc']];assert rec['ea']==rec['object']+site['offset'] and rec['width']==site['width'] and rec['tid']>0
result=dict(task='T2458',status='PASS_NATIVE_ARM_AUDIO_BANK',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),runs=runs,summary=summary,records=len(records)-1,tids=sorted({x['tid'] for x in records[:-1]}),trace_sha256=sha(O/'bank-audio-trace.jsonl'),remote=remote)
(O/'native-result.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
