#!/usr/bin/env python3
"""Link-time input guard. Plan map and strict hash policy are explicit prerequisites."""
import argparse, hashlib, json, re, subprocess, sys, shutil, struct, shlex
from pathlib import Path
import link_verify as verify
import cpu_abi

def sha(b): return hashlib.sha256(b).hexdigest()
def read_ar(path):
 b=path.read_bytes()
 if not b.startswith(b'!<arch>\n'): raise ValueError('unsupported or thin archive '+str(path))
 pos=8; names=None; members={}
 while pos<len(b):
  if pos+60>len(b) or b[pos+58:pos+60]!=b'`\n':raise ValueError('invalid archive header')
  hdr=b[pos:pos+60]; raw=hdr[:16].decode('ascii').strip(); size=int(hdr[48:58].decode('ascii').strip()); start=pos+60; end=start+size
  if end>len(b):raise ValueError('truncated archive member')
  data=b[start:end];pos=end+(size&1)
  if raw=='//':names=data;continue
  if raw in ('/','/SYM64/','__.SYMDEF','__.SYMDEF SORTED'):continue
  if raw.startswith('#1/'):
   n=int(raw[3:]);name=data[:n].decode('utf8').rstrip('\0');data=data[n:]
  elif re.fullmatch(r'/\d+',raw):
   if names is None:raise ValueError('missing GNU ar name table')
   n=int(raw[1:]);endname=names.find(b'/\n',n)
   if endname<0:raise ValueError('invalid GNU ar long name')
   name=names[n:endname].decode('utf8')
  else:name=raw.removesuffix('/')
  members.setdefault(name,[]).append(sha(data))
 return members

def snapshot(map_path,rsp_path,working_dir):
 text=map_path.read_text(encoding='utf8');loads=[x.strip() for x in re.findall(r'^LOAD (.+)$',text,re.M) if x.strip()!='linker stubs'];rsp=verify.parse_rsp(rsp_path)
 if not loads:raise ValueError('missing LOAD lines')
 if any(loads.count(x)!=1 for x in rsp):raise ValueError('rsp/map mismatch')
 codes=[x for x in loads if re.search(r'(^|/)code_\d+\.o$',x)]
 if not set(codes)<=set(rsp):raise ValueError('unlisted code object')
 if len({Path(x).name for x in rsp})!=len(rsp):raise ValueError('duplicate rsp object basename')
 files={};members={}
 archive_refs={}
 for archive,member in re.findall(r'(?<!\S)([^\s()]+\.a)\(([^()]+)\)',text):
  ap=Path(archive);ap=(ap if ap.is_absolute() else working_dir/ap).resolve(strict=True)
  archive_refs.setdefault(str(ap),set()).add(member)
 loaded_archives=set()
 for name in dict.fromkeys(loads):
  path=Path(name);path=(path if path.is_absolute() else working_dir/path).resolve(strict=True)
  files[name]={'path':str(path),'sha256':verify.digest(path),'bytes':path.stat().st_size}
  if path.suffix=='.a':
   with path.open('rb') as f:prefix=f.read(64)
   if prefix.startswith(b'\x7fELF'):
    if len(prefix)<20 or prefix[4:6]!=b'\x02\x01' or struct.unpack_from('<HH',prefix,16)!=(1,183):raise ValueError('invalid relocatable ELF library '+str(path))
    if str(path) in archive_refs:raise ValueError('ELF library has archive member references '+str(path))
    continue # OunceVK ships a single relocatable ELF object with an .a suffix.
   if not prefix.startswith(b'!<arch>\n'):
    if path.stat().st_size>65536:raise ValueError('unsupported non-archive library '+str(path))
    script=path.read_text(encoding='ascii').strip()
    match=re.fullmatch(r'INPUT\s*\(([^()]+)\)',script)
    if not match:raise ValueError('unsupported library linker script '+str(path))
    if str(path) in archive_refs:raise ValueError('linker script has archive member references '+str(path))
    for token in shlex.split(match[1]):
     basename='lib'+token[2:]+'.a' if token.startswith('-l') else Path(token).name
     if not basename or not any(Path(x).name==basename for x in loads):raise ValueError('linker script expansion absent from LOAD list: '+token)
    continue # Script and every expanded LOAD file remain hash-fixed in files/load_order.
   allmembers=read_ar(path); loaded_archives.add(str(path)); selected=archive_refs.get(str(path),set())
   for member in sorted(selected):
    if member not in allmembers:raise ValueError('map archive member missing: '+name+'('+member+')')
    candidates=allmembers[member]
    if len(candidates)!=1:raise ValueError('ambiguous selected archive member '+name+'('+member+') has '+str(len(candidates))+' candidates')
    members[name+'('+member+')']=candidates[0]
 if set(archive_refs)-loaded_archives:raise ValueError('archive references not present in LOAD list: '+str(sorted(set(archive_refs)-loaded_archives)))
 return {'load_order':loads,'rsp':rsp,'files':files,'members':members}

def enforce_policy(actual,policy):
 # Full path names are mandatory; an exemption binds the new identity to a digest.
 for field in ('files','members'):
  current={k:(v['sha256'] if isinstance(v,dict) else v) for k,v in actual[field].items()}
  baseline=policy[field];allow_new=policy.get('new_'+field,{});allow_change=policy.get('changed_'+field,{})
  missing=set(baseline)-set(current)
  if missing:raise ValueError('missing '+field+': '+str(sorted(missing)))
  used_new=set();used_change=set()
  for k,v in current.items():
   if k not in baseline:
    if allow_new.get(k)!=v:raise ValueError('unapproved new '+field+': '+k+' sha256='+v)
    used_new.add(k)
   elif baseline[k]!=v:
    if allow_change.get(k)!=v:raise ValueError('unapproved changed '+field+': '+k+' sha256='+v)
    used_change.add(k)
  if set(allow_new)!=used_new or set(allow_change)!=used_change:raise ValueError('unused exceptions in '+field)

def enforce_cpu_abi(actual,policy):
 runtime=[v['path'] for k,v in actual['files'].items() if re.fullmatch(r'(bare_)?guest_context(_asm)?\.o',Path(k).name)]
 active=policy.get('cpu_abi')
 if not active:
  active=any(cpu_abi.tags(p) for p in runtime)
 if not active:return {}
 if policy.get('cpu_abi') not in (None,cpu_abi.ABI_ID.decode()):raise ValueError('unknown requested CPU ABI')
 if not runtime:raise ValueError('missing CPU ABI runtime objects')
 paths=[actual['files'][p]['path'] for p in actual['rsp']]+runtime
 return cpu_abi.require(paths)

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--plan-map',required=True,type=Path);ap.add_argument('--map',required=True,type=Path);ap.add_argument('--rsp',required=True,type=Path);ap.add_argument('--policy',required=True,type=Path);ap.add_argument('--manifest',required=True,type=Path);ap.add_argument('--elf',required=True,type=Path);ap.add_argument('command',nargs=argparse.REMAINDER);a=ap.parse_args();cmd=a.command[1:] if a.command[:1]==['--'] else a.command
 if not cmd:raise ValueError('missing linker command')
 if a.plan_map.resolve()==a.map.resolve():raise ValueError('plan map must be separate from generated map')
 if a.manifest.exists():raise ValueError('manifest already exists; choose a new output')
 wd=Path.cwd(); policy_id=verify.identity(a.policy);plan_id=verify.identity(a.plan_map);rsp_id=verify.identity(a.rsp);policy=json.loads(a.policy.read_text());before=snapshot(a.plan_map,a.rsp,wd);enforce_policy(before,policy);cpu_abi_before=enforce_cpu_abi(before,policy)
 executable=shutil.which(cmd[0]);
 if not executable:raise ValueError('linker executable not found')
 linker=verify.identity(Path(executable))
 backend=Path(executable)
 if backend.name.endswith(('-g++','-gcc')):
  backend=Path(subprocess.check_output([executable,'-print-prog-name=ld'],text=True).strip())
 backend_id=verify.identity(backend)
 tool_paths=[Path(__file__),Path(verify.__file__),Path(verify.check_nro.__file__),Path(verify.patch_replay_libgcc.__file__),Path(__file__).with_name("postlink.py"),Path(cpu_abi.__file__)]
 tools={str(p.resolve()):verify.identity(p) for p in tool_paths}
 p=subprocess.run(cmd); 
 if p.returncode:raise ValueError('link command failed: '+str(p.returncode))
 after=snapshot(a.map,a.rsp,wd);enforce_policy(after,policy);cpu_abi_after=enforce_cpu_abi(after,policy)
 if cpu_abi_before!=cpu_abi_after:raise ValueError("CPU ABI inputs changed")
 if backend_id!=verify.identity(backend):raise ValueError('linker backend changed during link')
 if any(v!=verify.identity(Path(k)) for k,v in tools.items()):raise ValueError('verification tool changed during link')
 if before!=after:raise ValueError('link inputs or LOAD order changed between pre/post snapshots')
 if linker!=verify.identity(Path(executable)):raise ValueError('linker changed during link')
 if policy_id!=verify.identity(a.policy) or plan_id!=verify.identity(a.plan_map) or rsp_id!=verify.identity(a.rsp):raise ValueError('policy, plan or rsp changed during link')
 data={'cpu_abi':cpu_abi_after,'kind':'link-guard-v2','status':'PASS','scope':'hashes immediately before and after link; transient replacement restored during link remains possible','cwd':str(wd),'command':cmd,'linker':linker,'backend_linker':backend_id,'tools':tools,'elf':verify.identity(a.elf),'policy':policy_id,'plan_map':plan_id,'result_map':verify.identity(a.map),'rsp':rsp_id,'before':before,'after':after};a.manifest.parent.mkdir(parents=True,exist_ok=True);a.manifest.write_text(json.dumps(data,indent=2)+'\n');print('LINK_GUARD_PASS files=%d archive_members=%d' %(len(after['files']),len(after['members'])))
if __name__=='__main__':
 try:main()
 except (ValueError,OSError,KeyError,subprocess.SubprocessError) as e:print('LINK_GUARD_FAIL:',e,file=sys.stderr);sys.exit(1)
