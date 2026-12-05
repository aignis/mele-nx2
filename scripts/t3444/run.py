from pathlib import Path
import subprocess,json,hashlib,datetime
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3444';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3444');B.mkdir(parents=True,exist_ok=True);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
N=R/'out/t3439/T3439-N3.3-BLACKBOX-ME1.nro';expected='8f68c2ed136abfc12a1d8c141966278418688b93d48794348d3caf6e1768e712';assert sha(N)==expected
G=['git','--git-dir='+str(R/'.git')];sources={}
for n in ['commands116.h','blackbox116.h','journal115.h','va1354.h','sparse1357.h']:
 p='renderer/base133/layers/01/'+n;a=(W/p).read_bytes();b=subprocess.check_output(G+['show','107e14a7:'+p]);assert a.replace(b"\r\n",b"\n")==b.replace(b"\r\n",b"\n"),n;sources[p]=sha(W/p)
cmd=['clang++-19','-std=c++23','-O1','-g','-pthread','-fsanitize=address,undefined','-I'+str(W/'renderer/base133/layers/01'),str(W/'scripts/t3444/bank.cpp'),'-o',str(B/'bank')];p=subprocess.run(cmd,capture_output=True,text=True);(O/'compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-2000:]
rows=[]
for mode in ['forward','empty','followers','followers-error','error','timeout','reentrant']:
 p=subprocess.run([str(B/'bank'),mode],capture_output=True,text=True,timeout=25);(O/(mode+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(mode,p.stderr);rows.append(dict(case=mode,returncode=p.returncode,stdout=p.stdout))
probe=subprocess.run(['sh','-c','command -v aarch64-linux-gnu-g++; ls /usr/lib/aarch64-linux-gnu/libvulkan* /usr/aarch64-linux-gnu/lib/libvulkan* 2>/dev/null'],capture_output=True,text=True);(O/'qemu-prerequisites.log').write_text(probe.stdout+probe.stderr+'returncode='+str(probe.returncode)+'\n')
assert sha(N)==expected
(O/'receipt.json').write_text(json.dumps(dict(status='DIRECTED_NATIVE_PASS_QEMU_VULKAN_BLOCKED',nro_sha256=expected,sources=sources,compile=cmd,binary_sha256=sha(B/'bank'),results=rows,reused_bank=dict(path='out/t3367/bank.json',sha256=sha(R/'out/t3367/bank.json')),limits=['Real complete headers; real POSIX IO and 10-second timeout','Vulkan-Hpp forwarding uses fake vkCmdFillBuffer dispatch, not GPU','Timeout seeds Writing state/foreign owner; no real blocked owner thread','No existing QEMU Vulkan recipe or AArch64 Linux Vulkan library/C++ GNU compiler found','Not R0, not integral equivalence; alternative gate incomplete']),indent=2));print('DIRECTED_NATIVE_PASS_QEMU_VULKAN_BLOCKED')
