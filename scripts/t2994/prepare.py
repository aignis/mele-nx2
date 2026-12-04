"""Compile only the T2994 delta against T2971's inputs; no link/FTP."""
import hashlib, json, os, pathlib, subprocess

root=pathlib.Path('/home/icasula/e4-t2889-masseffect-nx')
out=pathlib.Path('/mnt/v/masseffect/me1-sw2/out/t2994')
out.mkdir(exist_ok=True)
os.environ['DEVKITPRO']='/opt/devkitpro'
def sha(p): return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def git(*args): return subprocess.check_output(['git','-C',str(root),*args],text=True).strip()
assert not git('status','--porcelain')
commit=git('rev-parse','HEAD')
assert commit in git('ls-remote','origin','refs/heads/entrega/2994-profiler-marks')
base=json.loads((out.parent/'t2971/link-receipt.json').read_text())
old=json.loads((out.parent/'t2968/receipt.json').read_text())
records=[]; replacements={}
for e in old['objects']:
    src=pathlib.Path(e['source'])
    if src.name not in {'switch_perf.cpp','t2957_marks.c'}: continue
    variant=e['variant']; target=out/variant/(src.name+'.o'); target.parent.mkdir(exist_ok=True)
    command=e['command'].copy(); command[command.index('-o')+1]=str(target)
    command[command.index('-MF')+1]=str(target)+'.d'
    before=sha(src)
    blob=subprocess.check_output(['git','-C',str(root),'show',commit+':'+str(src.relative_to(root))])
    assert before==hashlib.sha256(blob).hexdigest()
    subprocess.run(command,cwd='/home/icasula/e4-t2968-build',check=True)
    assert sha(src)==before
    header=root/'sdk/src/ui/t2957_probe_marks.h'
    header_blob=subprocess.check_output(['git','-C',str(root),'show',commit+':'+str(header.relative_to(root))])
    assert sha(header)==hashlib.sha256(header_blob).hexdigest()
    nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm',str(target)],text=True)
    symbols=[s for s in nm.splitlines() if 'T2957' in s]
    if variant=='OFF': assert not symbols
    if variant=='ON' and src.name=='switch_perf.cpp':
        assert ' U T2957MarkResult' in nm and ' U T2957Mark' in nm
    records.append(dict(source=str(src),source_sha256=before,blob_sha256=before,header_sha256=sha(header),object=str(target),object_sha256=sha(target),variant=variant,command=command,symbols=symbols))
    if variant=='ON': replacements[e['object']]=str(target)
assert len(records)==3
link=[replacements.get(x,x) for x in base['link_command']]
assert all(x in link for x in replacements.values())
link[link.index('-o')+1]=str(out/'t2994-composed.elf')
link=[('-Wl,-Map,'+str(out/'t2994-composed.map')) if x.startswith('-Wl,-Map,') else x for x in link]
inherited=[x for x in base['inputs'] if x['path'] not in replacements]
for x in inherited: assert sha(x['path'])==x['sha256']
receipt=dict(task='T2994',fork_commit=commit,base='T2971',objects=records,link_command=link,link_cwd=base['link_cwd'],inherited=inherited,link_executed=False,provenance='PARTIAL_DIAGNOSTIC: inherited inputs conserved by hash, no global source-object claim')
(out/'prepare-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('PASS: 2 ON objects; 1 OFF object without probe symbols; T2971 inherited hashes intact; link recipe only')
