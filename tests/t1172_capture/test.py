from pathlib import Path
import subprocess,json,sys,hashlib,shutil
R=Path(__file__).resolve().parents[2];O=Path(sys.argv[1]).resolve();O.mkdir(parents=True,exist_ok=False)
TREE=Path(sys.argv[2]).resolve();rows=[]
def run(cmd):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True);rows.append(dict(command=list(map(str,cmd)),rc=p.returncode,out=p.stdout,err=p.stderr));(O/'commands.json').write_text(json.dumps(rows,indent=2));assert p.returncode==0,p.stderr[-3000:]
shutil.copyfile(R/'renderer/switch_videocore/diagnostics/t1172/capture.h',O/'t1172_capture.h')
D='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
run(['/usr/bin/clang++-19','--target=aarch64-linux-gnu','-D_GNU_SOURCE','-std=c++23','-O1','-g','-DT1059_TEST_IO','-DFMT_HEADER_ONLY','-DSPDLOG_HEADER_ONLY','-I/home/icasula/e3-t5-f952-20261123/upstream/externals/spdlog/include','-nostdinc++','-isystem','/usr/aarch64-linux-gnu/include','-isystem','/usr/include/c++/13','-isystem','/usr/include/x86_64-linux-gnu/c++/13','-I'+str(O),'-I'+str(TREE),'-I/home/icasula/e3-t5-f952-20261123/build/_deps/fmt-src/include','-c',R/'tests/t1172_capture/integrated.cpp','-o',O/'test.o'])
run(['aarch64-linux-gnu-gcc','-std=gnu11','-ffunction-sections','-fdata-sections','-c',R/'tests/t1132/writer.c','-I'+str(R/'runtime/switch/source'),'-o',O/'writer.o'])
run(['aarch64-linux-gnu-gcc',O/'test.o',O/'writer.o','-Wl,--gc-sections','-l:libstdc++.so.6','-lm','-Wl,--wrap=write,--wrap=fsync,--wrap=close','-o',O/'test'])
modes=['success','short','short_fail','zero','corrupt','fsync','close','dirsync','marker','lost','journal','invalidate','bounds','limit','unconfirmed','minimal0','minimalmax','complete_fsync','dirsync2','collision']
for mode in modes:
 root=O/mode;root.mkdir();run(['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',O/'test',root,mode,'/mnt/v/masseffect/me1-sw2/out/t1172/candidate.spv']);capture=root/'dispatch-input-9472'
 assert (capture/'complete').exists()==(mode in ['success','short']),mode
 if mode in ['success','short']:
  for line in (capture/'hashes').read_text().splitlines():
   n,_,h,_,size=line.split();data=(capture/n).read_bytes();assert len(data)==int(size) and hashlib.sha1(data).hexdigest()==h
  assert (capture/'binding-2.bin').read_bytes()==bytes(range(128,160))
receipt=dict(status='PASS',qemu_modes=modes,writer='real 89 T1059 Persist and SyncDirectory',wait='real 96 T1141 Drain + lift_session fatal writer',fixtures='timeline, mapped bytes, module and build/run; no GPU or Horizon',Horizon='PENDING',reads_after_DeviceLost=0)
(O/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print('PASS',len(modes),'QEMU persistence/failure modes')

# Exercise the offline acceptance gate with explicitly labelled fixture identity/events.
log=O/'success/cpu.log';text=log.read_text();text='fixture-build fixture-run\n'+text+'T1172_INTERVAL seq=2 op=inputs_durable a=9472 b=51791\n';log.write_text(text)
run(['python3',R/'tests/t1172_capture/verify.py',O/'success/dispatch-input-9472',log])
for label,bad in [('no_durable',text.split('T1172_INTERVAL seq=2')[0]),('wrong_tick',text.replace('tick=51791','tick=51790'))]:
 path=O/(label+'.log');path.write_text(bad);p=subprocess.run(['python3',R/'tests/t1172_capture/verify.py',O/'success/dispatch-input-9472',path],capture_output=True);assert p.returncode!=0
# Generated integration order: persistence is unreachable before a successful preparation.
src=(TREE/'video_core/renderer_vulkan/vk_rasterizer.cpp').read_text().split('void Rasterizer::DispatchDirect()',1)[1].split('void Rasterizer::DispatchIndirect',1)[0]
order=['pipelineBarrier2(dep)','drain(T1141::Preparation)','T1172::ReadInputs','T1172::Persist','inputs_durable','pipeline->BindResources','cmdbuf.dispatch(','drain(T1141::Dispatch)']
assert [src.index(s) for s in order]==sorted(src.index(s) for s in order)
assert all(a not in src for a in ['0x4f6f7280','0xa72e7400','0xd32af000'])
print('PASS acceptance gate and integrated source order')
