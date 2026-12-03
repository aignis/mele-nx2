from pathlib import Path
import json,hashlib,datetime,collections,struct,math,subprocess,shutil
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2458';W=Path(__file__).resolve().parents[2];G=O/'game2'
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
a=[json.loads(l) for l in (O/'audio-trace.jsonl').read_text().splitlines()];snap=[json.loads(l) for l in (G/'active-snapshots.jsonl').read_text().splitlines()]
sites=read(R/'out/t2456-audio-gate/delivery.json')['sites'];by_pc={int(s['pc'],16):s for s in sites}
import gzip,re
log=gzip.open(G/'device/startup.log.gz','rt',errors='replace').read()
base=int(re.search(r'HOST_ARENA_MAP rc=0 base=(0x[0-9a-f]+)',log).group(1),16)
for rec in a[:-1]:
 s=by_pc[rec['pc']];assert rec['ea']==base+rec['object']+s['offset'] and rec['width']==s['width'] and rec['tid']>0
coverage=[dict(**site,hits=a[-1]['hits'][i],retained_records=sum(rec['pc']==int(site['pc'],16) for rec in a[:-1])) for i,site in enumerate(sites)]
phases={}
for phase in ['left','neutral-after-left','right','neutral-after-right']:
 xs=[r for r in snap if r['phase']==phase];xyz=lambda r:struct.unpack('<fff',bytes.fromhex(r['witness']['transform_hex'])[:12])
 phases[phase]=dict(samples=len(xs),consumed_reads=sum(r['pad']['successful_reads'] for r in xs),distance=math.dist(xyz(xs[0]),xyz(xs[-1])),frames=xs[-1]['counters']['vo_flips']-xs[0]['counters']['vo_flips'])
pids=[read(G/'result.json')['pid'],read(R/'out/t2457-combined-stress/game/result.json')['pid']]
adb='C:/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe';ps=subprocess.check_output([adb,'-s','ff1a3e43','shell','ps -A -o PID,NAME,ARGS'],text=True)
assert not any(line.split()[0] in pids for line in ps.splitlines()[1:] if line.split())
release=dict(status='RELEASED',pids=pids,utc=datetime.datetime.now(datetime.timezone.utc).isoformat());(O/'thor-release.json').write_text(json.dumps(release,indent=2))
result=dict(task='T2458',status='PARTIAL_NATIVE_AND_ACTIVE_PASS_AUDIO_ACTIVE_OVERLAP_UNPROVEN',native=read(O/'native-result.json'),active=read(G/'active-result.json'),phases=phases,frames=snap[-1]['counters']['vo_flips']-snap[0]['counters']['vo_flips'],ring_callbacks=snap[-1]['ring_calls']-snap[0]['ring_calls'],audio=read(O/'audio-capture.json'),coverage=coverage,audio_retained_device_seconds=[min(x['time'] for x in a[:-1])/1e9,max(x['time'] for x in a[:-1])/1e9],active_device_seconds=[snap[0]['witness']['monotonic'],snap[-1]['witness']['monotonic']],limits=['First game attempt SIGINT used _exit and skipped audio destructor; trace absent, evidence preserved.','Second game captured bounded recorder read-only with all TIDs stopped; all retained records predate active movement. Counters are final totals, no baseline at active arm; active playback overlap is unproven.','Recorder lost=54021, pending=0; no record value or time may be inferred for lost entries.','Stop/restart, errors, close, unreached indirect calls remain untested per decision816. No clean-exit or performance claim.','Local relaunch setup initially rejected an already-used launch root; no game was started in that setup attempt.'],thor_release=release,evidence={str(p.relative_to(O)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in O.rglob('*') if p.is_file()},disk_free_bytes={s:shutil.disk_usage(s+':/').free for s in ['C','V']})
(O/'result.json').write_text(json.dumps(result,indent=2)+'\n');m=W/'metadata/tasks/T2458';m.mkdir(parents=True,exist_ok=True);(m/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'],phases)
