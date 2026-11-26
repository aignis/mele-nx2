from pathlib import Path
import hashlib,json,shutil
R=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=T/'evidence';N='25-ME1-19-shared-vma-blocks';v=json.loads((E/'validation.json').read_text());assert v['status']=='PASS'
D=R/'dist';D.mkdir(exist_ok=True);nro=D/(N+'.nro');shutil.copyfile(R/'runtime/switch'/(N+'.nro'),nro);elf=R/'runtime/switch'/('build-'+N)/(N+'-nx2.elf')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
source=json.loads((E/'source-delivery.json').read_text());bank=json.loads((E/'pc-bank.json').read_text())
comparisons={}
for name,variants in bank['cases'].items():
 comparisons[name]={key:{'19':variants['0'][key],'25_M2':variants['1'][key]} for key in ['driver_calls','peak','failed_step','contents']}
data=dict(task='T256',status='READY_FOR_FTP',target=N,branch='e2/t256-nro25',base19='313d3753c09c6774435b426213eb1847ab08fcd0',integration_ancestor='f5e12abc7eff12d49e448d872f2f0caa66a77944',source_commit=source['commit'],build_id=v['build'],nro=dict(path=str(nro),bytes=nro.stat().st_size,sha256=sha(nro)),elf=dict(path=str(elf),sha256=sha(elf)),library_sha256=v['library_sha256'],gates=dict(library='PASS exact delivered archive, two changed members, link map references verified',check_nro='PASS',isa='PASS zero prohibited;25 inherited observations',telemetry19='PASS linked T196 and unchanged scheduler/cache objects',qemu=v['qemu']),pc_comparison=dict(scope=bank['scope'],results=comparisons,conclusion='Fewer driver calls but higher committed peak/idle. 64MiB constrained case still fails; no physical performance or OOM recovery claim.'),limits=source['limits'],runtime_logs=source['runtime_logs'],horizon='PENDING physical execution',ftp='PENDING E4')
for p in [D/(N+'.delivery.json'),E/'delivery.json']:p.write_text(json.dumps(data,indent=2)+'\n')
print(json.dumps(data,indent=2))
