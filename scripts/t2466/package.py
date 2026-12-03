"""Prepare paired restoration/active launchers; no execution/device calls."""
from pathlib import Path
import json,subprocess,struct,hashlib,copy,ast
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t2466-paired-terminal'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def nm(p):return {l.split()[-1]:int(l.split()[0],16) for l in subprocess.check_output(['aarch64-linux-gnu-nm',str(p)],text=True).splitlines() if len(l.split())==3}
def main():
 result=json.loads((O/'candidates.json').read_text());source=R/'out/t2463-anchored-monitor';all_generated={}
 for side,base in [('control','t2328-af-variant'),('candidate','t2438-f4-thor')]:
  dest=O/side;game=dest/'game';game.mkdir(exist_ok=True);windows='V:/masseffect/me1-sw2/out/t2466-paired-terminal/'+side
  m=json.loads((R/'out'/base/'thor-manifest.json').read_text());p=result['pairs'][side];oldsyms=nm(m['binary']['path']);symbols=nm(p['binary']['path']);raw=Path(p['binary']['path']).read_bytes();ph=struct.unpack_from('<Q',raw,32)[0];size,n=struct.unpack_from('<HH',raw,54)
  def word(va):
   for i in range(n):
    typ,flags,pos,v,pa,fs,ms,align=struct.unpack_from('<IIQQQQQQ',raw,ph+i*size)
    if typ==1 and v<=va<v+fs:return struct.unpack_from('<I',raw,pos+va-v)[0]
   raise ValueError(va)
  proofs=[]
  for x in m['application_probes']+m['task_probes']+[m['ret_probe']]:
   sym=x.get('symbol',x.get('success_symbol'));v=symbols[sym]+int(x['host_pc'],16)-oldsyms[sym];assert word(v)==int(x['original'],16),(side,sym)
   x['host_pc']=hex(v)
   if 'success_host_pc' in x:x['success_host_pc']=hex(symbols[x['success_symbol']])
   proofs.append(dict(symbol=sym,pc=hex(v),word=hex(word(v))))
  m.update(binary=p['binary'],retained_inputs=p['retained_inputs'],link_command=p['link_command'],task='T2466')
  (game/'thor-manifest.json').write_text(json.dumps(m,indent=2));(game/'symbols.json').write_text(json.dumps(dict(vo_flips=symbols['vo_flips'])))
  for name in ['save-inventory.json','heap-test.json','task-test.json']:(game/name).write_bytes((source/'game'/name).read_bytes())
  for f in (source/'tools').rglob('*.py'):
   target=dest/'tools'/f.relative_to(source/'tools');target.parent.mkdir(parents=True,exist_ok=True)
   s=f.read_text().replace('out/t2463-anchored-monitor',f'out/t2466-paired-terminal/{side}')
   if f.parent.name=='t2453':
    a=s.index(' def audio_totals(label):');b=s.index(" audio_totals('before-arm')",a)
    s=s[:a]+''' def audio_totals(label):
  text=shell('cat '+remote+'/audio-terminal.jsonl 2>/dev/null || true')
  with (O/'audio-terminal-snapshots.jsonl').open('a') as f:f.write(json.dumps(dict(label=label,host_monotonic=time.monotonic(),terminal_text=text))+'\\n')
  return dict(terminal_available=bool(text))
'''+s[b:]
    s=s.replace("[('vo_flips',8),('calls',8),('enabled',4)]","[('vo_flips',8)]").replace("    assert mem[symbols['enabled']]==1 and mem[symbols['calls']]>0\n",'').replace("ring_calls=mem[symbols['calls']]","ring_calls=0")
    s=s.replace(" assert rows[-1]['ring_calls']>rows[0]['ring_calls']\n",'').replace(" result.update(initial_typed_proof=initial,ring_calls_start=rows[0]['ring_calls'],ring_calls_end=rows[-1]['ring_calls'],displacement_observed=True)"," result.update(initial_typed_proof=initial,displacement_observed=True,scope='terminal-only diagnostic; ring witness not installed')")
   ast.parse(s);target.write_text(s)
  for name in ['launch','run','collect']:
   s=(source/'game'/(name+'.py')).read_text().replace('out/t2463-anchored-monitor',f'out/t2466-paired-terminal/{side}').replace('t2463-anchored-monitor/game',f't2466-paired-terminal/{side}/game')
   if name=='launch':s=s.replace("env=dict(prior['environment']);", "env=dict(prior['environment']);env.update(ME1_AUDIO_TERMINAL=remote+'/audio-terminal.jsonl');")
   if name=='run':
    # Prepared Windows repr path includes doubled backslashes.
    a=s.index(' subprocess.run([sys.executable,');b=s.index('],check=True)',a)
    s=s[:a]+' subprocess.run([sys.executable,'+repr(windows+'/tools/t2453/monitor.py')+s[b:]
   if name=='collect':s=s.replace("'active-pad.jsonl']","'active-pad.jsonl','audio-terminal.jsonl']")
   ast.parse(s);(game/(name+'.py')).write_text(s)
  p['probe_proof']=proofs;p['command']=['python',windows+'/game/run.py'];p['protocol']='same save, original typed restoration, before-arm snapshot, 8s left/neutral/right/neutral; threshold1'
  for f in dest.rglob('*.py'):all_generated[str(f)]=sha(f)
 result['generated']=all_generated;result['terminal_kinds']={'0':'native start/create success (actor tid, target slot/generation)','1':'stop 5eb7c7','2':'last read 5ebb05','3':'last read 5ebb56','4':'guest RET 5ebb7d','5':'runtime completed','6':'successful join/reap'}
 result['limits']=['Diagnostic timing perturbed, no performance claim','Return uses last observed object in native TLS; creation/completion/join use guest_arg; do not infer equality without matching values','1024 actor-tid/target-slot/generation/object identities; last event per kind, hit counts; overflow explicit, no PASS if nonzero','No guest join PC asserted; hooks at actual native runtime join/reap success','Terminal file flushed at audio completion and successful collection, independent of general trace; abrupt exit before flush may lose records','No Thor or FTP; actual terminal-path coverage awaits E1','Source/object provenance diagnostic partial; no global provenance PASS']
 (O/'delivery.json').write_text(json.dumps(result,indent=2)+'\n');p=W/'metadata/tasks/T2466';p.mkdir(parents=True,exist_ok=True);(p/'receipt.json').write_text(json.dumps(result,indent=2)+'\n')
 print('PASS paired relocated probe words and standalone recipe AST; not executed')
if __name__=='__main__':main()
