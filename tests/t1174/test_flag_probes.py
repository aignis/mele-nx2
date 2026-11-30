from pathlib import Path
import argparse,json,subprocess,sys,hashlib
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tests/t1087'));from region import analyze,REG;from emit import emit
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();o=a.out.resolve();o.mkdir(parents=True,exist_ok=False)
cfg=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t1087/cfg.json').read_text());spec=json.loads((R/'tests/t1174/regions/core_605120.json').read_text());by={i['PC']:i for b in cfg['blocks'] for i in b['Instructions']};source=Path('/home/icasula/me1-permanent/switch-two-core-corpus/b1/sources/code_125.s');raw=source.read_text();dispatch=Path('/home/icasula/e2-t897-equivalence/out/t899/integration-03/build/build/dispatch_gen_patched.c');base=Path('/mnt/v/masseffect/me1-sw2/out/t1117/inputs/f_replay.s').read_text();oldentry='L_fn_0x604f60_loc_0x605120';oldend='L_fn_0x604f60_loc_0x6053af';sdk='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-';rows=[]
pcs=[0x60512c,0x60513b,0x605147,0x605269,0x605172,0x605236,0x605238,0x60522f,0x605266,0x605223,0x605227,0x6052bf,0x6052ce,0x605164,0x60516b,0x605350,0x605365]
def boundary(pc):
 label='L_fn_0x604f60_loc_'+hex(pc)+':'
 return raw.index(label) if label in raw else raw.index('    // '+hex(pc)+':')
for pc in pcs:
 i=by[pc];end=i['End'];d=o/format(pc,'x');d.mkdir();region={**spec,'entry':pc,'end':end,'exits':[end]};plan=analyze(cfg,region,source,dispatch);assert len(plan['instructions'])==1
 fn='t1174_flag_'+format(pc,'x');(d/'core.cpp').write_text(emit(plan,fn,ordered=True));(d/'analysis.json').write_text(json.dumps(plan,indent=2)+'\n')
 entry_label='L_fn_0x604f60_loc_'+hex(pc);end_label='L_fn_0x604f60_loc_'+hex(end);body=raw[boundary(pc):boundary(end)]
 if not body.startswith(entry_label+':'):body=entry_label+':\n'+body
 replay=(base[:base.index(oldentry+':')]+body.replace('_recomp_guest_context_v2','t1111_f_context')+base[base.index(oldend+':'):]).replace(oldentry,entry_label).replace(oldend,end_label)
 replay=replay.replace('movz x0,#0x53af\nmovk x0,#0x60,lsl #16','movz x0,#'+hex(end&65535)+'\nmovk x0,#'+hex((end>>16)&65535)+',lsl #16');(d/'replay.s').write_text(replay)
 adapter=(R/'runtime/switch/source/lift_cpp_core_adapter.S').read_text().replace('lift_cpp_core_guest_entry','t1111_f_guest_entry').replace('_recomp_guest_context_v2','t1111_f_context').replace('lift_cpp_core_605120',fn);(d/'adapter.s').write_text(adapter)
 reg0,width0=REG[i['Args'][0]['Reg']];reg1=REG[i['Args'][1]['Reg']][0] if len(i['Args'])>1 and i['Args'][1]['Kind']=='reg' else 99;shift=reg1 if i['Op'] in ['SHL','SHR'] and reg1!=99 else 99
 (d/'probe_parameters.h').write_text('\n'.join('#define '+k+' '+str(v) for k,v in [('REG0',reg0),('WIDTH0',width0),('REG1',reg1),('SHIFTREG',shift),('PROBE_PC',pc)])+'\n')
 cmds=[[sdk+'g++','-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-O3','-fno-exceptions','-fno-rtti','-Wno-unused-label','-I'+str(R/'runtime/switch/source'),'-c',str(d/'core.cpp'),'-o',str(d/'core.o')],['/usr/lib/llvm-19/bin/clang++','--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-nostdinc++','-nostdlib++','-O2','-static','-I'+str(d),str(R/'tests/t1174/flag_probe.cpp'),str(d/'core.o'),str(d/'adapter.s'),str(d/'replay.s'),'-o',str(d/'probe.elf')]]
 with (d/'build.log').open('w') as f:
  for cmd in cmds:subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True)
 v=subprocess.run(['/usr/bin/qemu-aarch64-static','-cpu','max',str(d/'probe.elf')],capture_output=True,text=True,timeout=60);(d/'qemu.log').write_text(v.stdout+v.stderr);assert v.returncode==0,v.stdout+v.stderr;rows.append(dict(pc=hex(pc),instruction=i['Text'],kind=plan['instructions'][0]['flags']['kind'],cases=4096,elf_sha256=hashlib.sha256((d/'probe.elf').read_bytes()).hexdigest(),commands=cmds));print(hex(pc),i['Op'],'PASS',flush=True)
(o/'result.json').write_text(json.dumps(dict(status='PASS',cases=4096*len(rows),probes=rows,rejected_boundary=dict(pc='0x6051d6',reason='External branch targets this entry; the production fallthrough selector cannot cover it and analysis rejects it.'),scope='Closed single-instruction register regions expose raw intermediate NZCV/PF/AF instead of relying on the historical core exit. Original source and unchanged ABI frame are used. No memory or game performance claim.'),indent=2)+'\n')
