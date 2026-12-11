import subprocess,json,time,hashlib
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3211';B=Path('/tmp/me1-build/t3211/bank');B.mkdir(parents=True,exist_ok=True);S=B/'source';S.mkdir(exist_ok=True);G=['git','--git-dir='+str(R/'.git')];c=json.loads((O/'plan.json').read_text())['commit']
for base,names in [('7cb1c622',['t3187_frame.cpp','t3187_ledger.h','lift_frame_accounting.h']),('c9c22855',['lift_capture_context.c','lift_capture_context.h','lift_session.h']), (c,['t3161_joint.cpp','t3161_joint.h','lift_joint_capture.h','lift_vc_profile.h','lift_capture_exit.h','lift_capture_exit.c'])]:
 for name in names:(S/name).write_bytes(subprocess.check_output(G+['show',base+':runtime/switch/source/'+name]))
def run(cmd,name,cwd=None):
 p=subprocess.run(cmd,capture_output=True,text=True,cwd=cwd);(O/name).write_text(p.stdout+p.stderr);assert p.returncode==0,(name,p.stderr[-3000:])
objects=[]
for source in [S/'t3187_frame.cpp',S/'t3161_joint.cpp',S/'lift_capture_context.c',S/'lift_capture_exit.c',W/'scripts/t3211/fixture.cpp']:
 obj=B/(source.stem+'.o')
 if source.suffix=='.cpp':
  cmd=json.loads((R/'out/t3089-bank/receipt.json').read_text())['compile'];cmd=[('-I'+str(S))if x.startswith('-I')else x for x in cmd];cmd[cmd.index('-c')+1]=str(source);cmd[cmd.index('-o')+1]=str(obj)
 else:cmd=['aarch64-linux-gnu-gcc','-g','-O1','-pthread','-I'+str(S),'-c',str(source),'-o',str(obj)]
 run(cmd,source.stem+'.bank-build.log');objects.append(str(obj))
elf=O/'writer-bank.elf';run(['aarch64-linux-gnu-gcc','-pthread',*objects,'/home/icasula/e3-t235-arm-toolchain/root/usr/lib/gcc-cross/aarch64-linux-gnu/13/libstdc++.a','-lm','-o',str(elf)],'bank-link.log');out=O/('bank-'+str(time.time_ns()));out.mkdir();run(['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',str(elf)],'bank-qemu.log',out)
rows=lambda name:[json.loads(l)for l in (out/name).read_text().splitlines()];j=rows('joint-main.jsonl');f=rows('frame-cpu-waits.jsonl');identity=j[0];assert identity['kind']=='identity' and identity['capture']==999 and identity['generation']==9 and identity['marker']==dict(tramo=2,timestamp_ns=999);assert identity['build']=='a'*32 and identity['run']=='b'*32
assert [r['cut']for r in j if r['kind']=='cut']==[0,1,2,3];assert [r['ticks']for r in j if r['kind']=='cut']==[10,20,30,40];assert len([r for r in j if r['kind']=='closed'])==1
assert [r['admitted']for r in j if r['kind']=='present']==[[101],[102],[103]];assert [r['waited']for r in j if r['kind']=='present']==[[101],[102],[103]]
cuts=[r for r in f if r['kind']=='cut'];assert len(cuts)==4 and all(r['errors']==0 for r in cuts);assert sum(r['exclusive_cpu_ticks'][6] for r in cuts)==30;assert f[-1]['kind']=='closed' and f[-1]['open_waits']==0
(O/'bank-result.json').write_text(json.dumps(dict(status='PASS_QEMU',trace=str(out),cuts=4,timer_cpu_ticks=30,identity=identity,closed_once=True,scope='Real writer, E1 collector, identity context and E4 close tracker; mocked OS CPU/presentation/scene observation. No NRO or physical claim.'),indent=2));print('PASS_QEMU C0..C3 identity, TIMER CPU=30, close once')


