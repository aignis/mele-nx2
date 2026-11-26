from pathlib import Path
import subprocess,json
R=Path(__file__).resolve().parents[2];T=Path(__file__).parent;U=Path('/home/icasula/e3-t5-f952-20261123/upstream/externals');O=R/'out/t290/m2-test'
c=['g++','-O2','-std=c++20','-I'+str(R/'runtime/switch/source'),'-I'+str(U/'vma/include'),'-I'+str(U/'vulkan-headers/include'),'-I'+str(R/'renderer/switch_videocore/diagnostics'),str(T/'m2.cpp'),'-o',str(O)];p=subprocess.run(c,capture_output=True,text=True);assert p.returncode==0,p.stderr;p=subprocess.run([str(O)],capture_output=True,text=True);assert p.returncode==0,p.stderr
s=(R/'out/t290/library/overlay/src/video_core/buffer_cache/buffer.cpp').read_text();assert 'M2::Snapshot' not in s and s.count('t8_oom_report(')==1 and 'lift_session_failure(' not in s
(T/'evidence/m2.json').write_text(json.dumps(dict(status='PASS',command=c,success_snapshots=0,oom_snapshots=1,dedicated_oom_snapshots=1,retry_unchanged=True,duplicate_session_reports=0,scope='Production M2 helper with injected VMA returns; exact generated buffer source checked.'),indent=2));print('PASS M2 failure-only snapshots, retry unchanged, duplicate reports removed')
