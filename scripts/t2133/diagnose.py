import pathlib,subprocess,os,json,hashlib,datetime
R=pathlib.Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';O=R/'out/t2133-framebuffer';O.mkdir(exist_ok=True);M=W/'metadata/tasks/T2133';M.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
N=R/'out/t2128-sparse/sparse-probe.nro';E=N.with_suffix('.elf');old=json.loads((W/'metadata/tasks/T2130/receipt.json').read_text());assert sha(N)==old['artifacts'][N.name]['sha256']
cmd=['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',str(R/'out/t2130-qemu/loader/src/hosrun'),'--sdmc',str(O/'sdmc'),str(N)];(O/'sdmc').mkdir(exist_ok=True)
env=os.environ.copy();env['HOS_LOG_LEVEL']='trace'
p=subprocess.run(cmd,env=env,capture_output=True,timeout=55);log=O/'qemu-trace.log';log.write_bytes(p.stdout+p.stderr)
S=R/'out/movie-arch-compare/switch2pc'
d=dict(task='T2133',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),candidate_commit='91123cc3343c319a64375f309a7e73de57d1fe6b',candidate={'path':str(N.relative_to(R)),'sha256':sha(N),'elf_sha256':sha(E)},command=cmd,environment={'HOS_LOG_LEVEL':'trace'},returncode=p.returncode,output_path=str(log.relative_to(R)),output_sha256=sha(log),loader_sha256=sha(pathlib.Path(cmd[3])),candidate_changed=False,bank_changed=False,status='SECOND_FAILURE_STOP_INVESTIGATION_REQUIRED',scope='Diagnostic execution of exact NRO with retained hosrun, not host simulation; no Vulkan/physical capability claim',limits=['Stop after this second null framebuffer failure; no further execution attempts.','libounce framebuffer uses cpuwin/vi2; retained bank implements Switch1 VI Binder/nvmap. No vi2/gsv adapter found.','No sparse query omitted or stubbed; no candidate changes, 14-case repetition, or FTP.'])
for f in [O/'receipt.json',M/'receipt.json']:f.write_text(json.dumps(d,indent=2)+'\n')
(M/'qemu-trace.log').write_bytes(log.read_bytes());print('rc',p.returncode)
lines=log.read_text(errors='replace').splitlines();print('\n'.join(lines[-65:]));print('lines',len(lines))
