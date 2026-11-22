#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,subprocess,sys,shutil
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import link_guard
r=Path(__file__).resolve().parents[1];d=Path(sys.argv[1]).resolve();d.mkdir(parents=True,exist_ok=True);asbin='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-as';ld='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ld';ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
def run(args,ok=True):
 p=subprocess.run(args,cwd=d,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);print('CMD',args,'exit',p.returncode, p.stdout.strip(),flush=True)
 if (p.returncode==0)!=ok:raise RuntimeError('unexpected result')
 return p.stdout
(d/'main.s').write_text('.global _start\n_start: bl foo\n ret\n');(d/'foo.s').write_text('.global foo\nfoo: mov x0, #1\n ret\n');(d/'bar.s').write_text('.global bar\nbar: ret\n')
for name in ['main','foo','bar']:run([asbin,'-o',name+'.o',name+'.s'])
run([ar,'rcs','libdemo.a','foo.o']);(d/'objs.rsp').write_text('main.o\n');cmd=[ld,'-Map=result.map','-o','app.elf','main.o','libdemo.a'];run(cmd);shutil.copyfile(d/'result.map',d/'plan.map')
snap=link_guard.snapshot(d/'plan.map',d/'objs.rsp',d);assert len(snap['members'])==1,snap['members'];policy={'files':{k:v['sha256'] for k,v in snap['files'].items()},'members':snap['members']};(d/'policy.json').write_text(json.dumps(policy,indent=2));guard=[sys.executable,str(r/'link_guard.py'),'--plan-map','plan.map','--map','result.map','--rsp','objs.rsp','--policy','policy.json','--manifest','passed.json','--elf','app.elf','--']+cmd
(d/'passed.json').unlink(missing_ok=True);run(guard)
new=json.loads(json.dumps(snap));new['files']['new.o']={'path':str(d/'bar.o'),'sha256':link_guard.verify.digest(d/'bar.o'),'bytes':(d/'bar.o').stat().st_size}
try:link_guard.enforce_policy(new,policy);raise AssertionError('new object accepted')
except ValueError as e:assert 'unapproved new files' in str(e);print('NEGATIVE new-input PASS',e)
changed=json.loads(json.dumps(snap));changed['files']['main.o']['sha256']='0'*64
permit=json.loads(json.dumps(policy));permit['changed_files']={'main.o':'1'*64}
try:link_guard.enforce_policy(changed,permit);raise AssertionError('wrong hash accepted')
except ValueError as e:assert 'unapproved changed files' in str(e);print('NEGATIVE wrong-substitution-hash PASS',e)
member=next(iter(snap['members'])); bad=json.loads(json.dumps(snap));bad['members'][member]='f'*64
try:link_guard.enforce_policy(bad,policy);raise AssertionError('archive member accepted')
except ValueError as e:assert 'unapproved changed members' in str(e);print('NEGATIVE archive-member PASS',e)
# Exercise mutations of real isolated files, not just policy dictionaries.
def expect_fail(command, needle):
 result=run(command,ok=False);assert needle in result,result
(d/'new-plan.map').write_text((d/'plan.map').read_text()+'\nLOAD bar.o\n')
args=guard.copy();args[args.index('plan.map')]='new-plan.map';args[args.index('passed.json')]='negative-new.json';expect_fail(args,'unapproved new files')
original=(d/'main.o').read_bytes();(d/'main.o').write_bytes(original[:-1]+bytes([original[-1]^1]));(d/'wrong-policy.json').write_text(json.dumps(permit));args=guard.copy();args[args.index('policy.json')]='wrong-policy.json';args[args.index('passed.json')]='negative-hash.json';expect_fail(args,'unapproved changed files');(d/'main.o').write_bytes(original)
oldlib=(d/'libdemo.a').read_bytes();(d/'foo.s').write_text('.global foo\nfoo: mov x0, #2\n ret\n');run([asbin,'-o','foo.o','foo.s']);run([ar,'rcs','libdemo.a','foo.o']);permit2=json.loads(json.dumps(policy));permit2['changed_files']={'libdemo.a':link_guard.verify.digest(d/'libdemo.a')};(d/'archive-policy.json').write_text(json.dumps(permit2));args=guard.copy();args[args.index('policy.json')]='archive-policy.json';args[args.index('passed.json')]='negative-archive.json';expect_fail(args,'unapproved changed members');(d/'libdemo.a').write_bytes(oldlib)
print('UNIT_GUARD_PASS')

# Real package forms used by OunceVK/libounce: strict INPUT scripts and ET_REL .a.
(d/'forward.a').write_text('INPUT(libdemo.a)\n')
run([ld,'-Map=script.map','-o','script.elf','main.o','forward.a'])
s=link_guard.snapshot(d/'script.map',d/'objs.rsp',d)
assert 'forward.a' in s['files'] and any(k.endswith('libdemo.a(foo.o)') for k in s['members'])
(d/'forward.a').write_text('INPUT(not-in-map.a)\n')
try:link_guard.snapshot(d/'script.map',d/'objs.rsp',d);raise AssertionError('unrecorded script expansion accepted')
except ValueError as e:assert 'expansion absent' in str(e);print('NEGATIVE linker-script-expansion PASS')
shutil.copyfile(d/'foo.o',d/'relocatable.a')
run([ld,'-Map=relocatable.map','-o','relocatable.elf','main.o','relocatable.a'])
s=link_guard.snapshot(d/'relocatable.map',d/'objs.rsp',d);assert not s['members'] and 'relocatable.a' in s['files']
b=bytearray((d/'relocatable.a').read_bytes());b[18:20]=(62).to_bytes(2,'little');(d/'relocatable.a').write_bytes(b)
try:link_guard.snapshot(d/'relocatable.map',d/'objs.rsp',d);raise AssertionError('wrong-machine library accepted')
except ValueError as e:assert 'invalid relocatable' in str(e);print('NEGATIVE ELF-library-machine PASS')
# Genuine duplicate names with different symbols, followed by execution of staged payloads.
for directory,symbol,value in [('a','foo',1),('b','bar',2)]:
 path=d/directory;path.mkdir();(path/'foo.s').write_text('.global '+symbol+'\n'+symbol+': mov x0, #'+str(value)+'\n ret\n')
 run([asbin,'-o',directory+'/foo.o',directory+'/foo.s'])
run([ar,'rcs','libdups.a','a/foo.o','b/foo.o'])
(d/'both.s').write_text('.global _start\n_start: bl foo\n mov x19,x0\n bl bar\n add x0,x0,x19\n mov x8,#93\n svc #0\n')
run([asbin,'-o','both.o','both.s']);(d/'both.rsp').write_text('both.o\n')
run([ld,'-Map=dups.map','-o','dups.elf','both.o','libdups.a'])
try:link_guard.snapshot(d/'dups.map',d/'both.rsp',d);raise AssertionError('duplicate archive ambiguity accepted')
except ValueError as e:assert 'ambiguous selected archive member' in str(e);print('NEGATIVE duplicate-member PASS')
run([sys.executable,str(r/'stage_link_archive.py'),'--input',str(d/'libdups.a'),'--out',str(d/'libdups_unique.a'),'--ar',ar])
run([ld,'-Map=unique.map','-o','unique.elf','both.o','libdups_unique.a'])
s=link_guard.snapshot(d/'unique.map',d/'both.rsp',d);assert len(s['members'])==2
assert subprocess.run(['qemu-aarch64-static',str(d/'unique.elf')],timeout=10).returncode==3
print('ARCHIVE_STAGE_EXECUTION_PASS symbols=2 return=3 order_and_payload_fixed=1')
print('LINK_CONTRACTS_INTEGRATED_PASS')

# A duplicate LOAD cannot compensate for a missing response-file input.
(d/'count.rsp').write_text('main.o\nbar.o\n')
run([ld,'-Map=count.map','-o','count.elf','main.o','bar.o','libdemo.a'])
(d/'bad-count.map').write_text((d/'count.map').read_text().replace('LOAD bar.o','LOAD main.o'))
try:link_guard.snapshot(d/'bad-count.map',d/'count.rsp',d);raise AssertionError('missing input hidden by duplicate LOAD')
except ValueError as e:assert 'rsp/map mismatch' in str(e);print('NEGATIVE missing-plus-duplicate-LOAD PASS')
