"""Read-only C incremental ISA identity, member, map and packaging checks (WSL)."""
from pathlib import Path
import json, hashlib, struct, subprocess, re

R = Path('/mnt/v/masseffect/me1-sw2')
O = R/'out/night-20261201/C-profiler-on133'
E = O/'isa-evidence-t1929'
AUDITOR = R/'out/133-savedata-names-isa/audit.py'
def load(p): return json.loads(Path(p).read_text())
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def put(n, v): (E/n).write_text(json.dumps(v, indent=2)+'\n')
v = load(O/'verification.json')
ns = {}
exec((R/'out/139-no-stack-dmb/startup-dossier-t1750.py').read_text().split("base=R/'133-savedata")[0], ns)
read = ns['read']
b, secs, syms, ph = read(R/v['artifacts']['elf_final']['path'])
frozen = load(O/'frozen-inputs.json')
manifest = load(R/'out/139-no-stack-dmb/base-133-manifest.json')
assert sha(R/'out/139-no-stack-dmb/base-133-manifest.json') == 'f3f9ab5e9dc5235dfdb422bf0323a4048990cb647a6bd083ef783691fd6792cb'
archives = manifest['effective_archives_14']
parent = manifest['corpus_objects_466']+manifest['runtime_objects_66']+[
    dict(path=z['path'], sha256=archives[z['path']]) if z['path'] in archives else
    next(dict(path=p,sha256=h) for p,h in archives.items() if Path(p).name==Path(z['path']).name)
    for z in frozen[532:]]
assert len(parent) == len(frozen) == 546
preserved, changed = [], []
for a, z in zip(parent, frozen):
    assert Path(a['path']).name == Path(z['path']).name
    assert sha(z['path']) == z['sha256'], z['path']
    (preserved if a['sha256'] == z['sha256'] else changed).append(dict(parent=a, candidate=z))
assert len(preserved) == 538 and len(changed) == 8
baseisa = load(R/'out/133-savedata-names-prepared/isa-final.json')
assert baseisa['status'] == 'PASS'
assert manifest['base_elf_sha256'] == baseisa['hashes']['elf_sha256']
assert manifest['base_nro_sha256'] == baseisa['hashes']['nro_sha256']
for x in load(O/'crt-inputs.json'): assert sha(x['path']) == x['sha256']
maplines = (R/v['artifacts']['map']['path']).read_text().splitlines()
loads = [l.strip() for l in maplines if l.startswith('LOAD ')]
assert loads == load(O/'expected-loads.json') and len(loads) == 554
put('input-preservation.json', dict(status='PASS', preserved=preserved, changed=changed,
    parent_isa_sha256=sha(R/'out/133-savedata-names-prepared/isa-final.json'),
    base_manifest_sha256=sha(R/'out/139-no-stack-dmb/base-133-manifest.json'), LOAD_count=len(loads)))

# Compare archive members against exact133, not against an intermediate ON archive.
def members(path):
    p = Path(path).read_bytes(); assert p[:8] == b'!<arch>\n'
    pos=8; names=b''; out={}
    while pos < len(p):
        h=p[pos:pos+60]; assert h[58:60] == b'`\n'
        name=h[:16].decode().strip(); size=int(h[48:58]); data=p[pos+60:pos+60+size]
        if name == '//': names=data
        elif name not in ('/', '/SYM64/'):
            if name.startswith('/') and name[1:].isdigit():
                off=int(name[1:]); name=names[off:names.index(b'/\n',off)].decode()
            else: name=name.rstrip('/')
            assert name not in out, name
            out[name]=data
        pos+=60+size+(size&1)
    return out

objects=[]; archive_reports=[]
for row in changed:
    z=row['candidate']; p=Path(z['path'])
    if p.suffix != '.a': objects.append((p.name, p, p.name)); continue
    assert sha(row['parent']['path']) == row['parent']['sha256']
    before=members(row['parent']['path']); after=members(p)
    delta=[k for k in sorted(before.keys()|after.keys()) if before.get(k)!=after.get(k)]
    archive_reports.append(dict(path=str(p), before_members=len(before), after_members=len(after),
        changed_vs_exact133=delta, unchanged=sum(before.get(k)==val for k,val in after.items())))
    for k in delta:
        assert k in after, ('removed member',k)
        dest=E/(p.stem+'--'+k); dest.write_bytes(after[k])
        objects.append((p.name+'('+k+')', dest, str(p)+'('+k+')'))
put('archive-deltas.json', archive_reports)

# Map all retained executable contributions of each changed object/member.
# Full final-ELF scan also audits relocations, linker stubs, and inherited code.
start=next(i for i,l in enumerate(maplines) if 'Linker script and memory map' in l)
contributions=[]; discarded=[]; section=''
for lineno,line in enumerate(maplines):
    m=re.match(r'^ (\.[^\s]+)(?:\s|$)',line)
    if m: section=m[1]
    m=re.search(r'(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+(.+?)\s*$',line)
    if m: (contributions if lineno>=start else discarded).append((section,int(m[1],16),int(m[2],16),m[3]))
reports=[]
for i,(label,path,provider) in enumerate(objects):
    dest=E/('object-%02d-isa.json'%i)
    subprocess.run(['python3',str(AUDITOR),str(path),str(dest)],check=True,stdout=subprocess.DEVNULL)
    a=load(dest); assert not a['prohibited'] and not a['observed_sme_sve'], label
    ob, os, _, _=read(path)
    spans=[]
    for section,addr,size,owner in contributions:
        if owner != provider or not size: continue
        s=os.get(section)
        if not s or not s[2]&4: continue
        assert size == s[5], (label,section,size,s[5])
        assert any(p[0]==1 and p[1]&1 and p[3]<=addr and addr+size<=p[3]+p[5] for p in ph)
        spans.append(dict(section=section,address=hex(addr),bytes=size))
    assert spans, ('no executable contribution',label)
    kept={x['section'] for x in spans}
    dropped={s for s,addr,size,owner in discarded if owner==provider and size}
    all_exec={s for s,x in os.items() if x[2]&4 and x[5]}
    assert all_exec <= kept|dropped, (label,all_exec-kept-dropped)
    reports.append(dict(object=label,sha256=sha(path),standalone_decoded_words=a['decoded_words'],
        executable_sections_total=len(all_exec),discarded_executable_sections=sorted(all_exec-kept),
        all_executable_input_sections_accounted=True,
        linked_executable_spans=spans, linked_bytes=sum(s['bytes'] for s in spans),
        linkage='Exact selected input hash plus final map provider/section/size; linked ISA covered by full final scan'))
put('changed-object-audits.json',reports)

n=(R/v['artifacts']['nro']['path']).read_bytes(); segments=[]
for i,p in enumerate([p for p in ph if p[0]==1]):
    off,size=struct.unpack_from('<II',n,0x20+i*8); assert off==p[3] and size>=p[5]
    skip=128 if i==0 else 0
    if i==0:
        assert n[:16]==b[p[2]:p[2]+16]
        entry=struct.unpack_from('<I',n)[0]
        assert entry==0x14000020  # branch to +0x80 skips generated NRO metadata
    assert n[off+skip:off+p[5]]==b[p[2]+skip:p[2]+p[5]]
    assert not any(n[off+p[5]:off+size])
    segments.append(dict(offset=off,bytes=size,elf_bytes=p[5],generated_header_bytes=skip,padding_zero=True))
assert len(segments)==3
put('nro-elf-binding.json',dict(status='PASS',segments=segments,
    entry_preamble_equal=True,entry_branch_target='0x80',generated_metadata_range=['0x10','0x80'],
    limitation='First 16 bytes including entry branch equal; +0x10..+0x80 is generated NRO metadata skipped by entry; all remaining mapped bytes verified, assets not executable'))
coverage=[]
for p in ph:
    if p[0]!=1 or not p[1]&1: continue
    spans=sorted((s[3],s[5],name) for name,s in secs.items() if s[2]&4 and s[5] and p[3]<=s[3]<p[3]+p[5])
    cursor=p[3]; pad=0
    for addr,size,name in spans+[(p[3]+p[5],0,'end')]:
        assert cursor<=addr and addr+size<=p[3]+p[5]
        gap=b[p[2]+cursor-p[3]:p[2]+addr-p[3]]
        assert len(gap)%4==0 and all(w[0] in (0,0xd503201f) for w in struct.iter_unpack('<I',gap))
        pad+=len(gap); cursor=addr+size
    coverage.append(dict(address=hex(p[3]),bytes=p[5],section_bytes=sum(s[1] for s in spans),padding_bytes=pad,sections=[s[2] for s in spans]))
assert all(any(p[0]==1 and p[1]&1 and p[3]<=s[3] and s[3]+s[5]<=p[3]+p[5] for p in ph) for s in secs.values() if s[2]&4 and s[5])
put('segment-coverage.json',dict(status='PASS',executable_segments=coverage,all_executable_segments_covered=True))
raw=(R/v['artifacts']['elf_raw']['path']).read_bytes(); pn={}
script=R/'out/night-20261201/I01-dispatch-control/tools/patch_replay_libgcc.py'
exec(script.read_text().split('if __name__')[0],pn)
assert pn['patch'](bytearray(raw)) == b
put('libgcc-final.json',dict(status='PASS',exact_five_guarded_patch_output=True,patcher_sha256=sha(script),
    archive_sha256=sha(R/'out/t1417-unwinder-nosve/libgcc.a')))
d=load(O/'dictionary-C-profiler-on133.json'); dr=load(O/'dictionary-receipt.json')
assert sha(O/'dictionary-C-profiler-on133.json')==dr['dictionary_sha256']
assert d['elf_sha256']==v['artifacts']['elf_final']['sha256'] and d['nro_sha256']==v['artifacts']['nro']['sha256']
expected={k:val[3] for k,val in syms.items() if re.fullmatch(r'_fn_0x[0-9a-fA-F]+',k) and val[2]!=0}
actual={x['name']:int(x['host'],16) for x in d['guest_functions']}
assert expected==actual and len(actual)==len(d['guest_functions'])==75320
note=secs['.note.gnu.build-id']; nb=b[note[4]:note[4]+note[5]]; namesz,descsz,_=struct.unpack_from('<III',nb)
bid=nb[12+((namesz+3)//4)*4:12+((namesz+3)//4)*4+descsz].hex()
assert bid==d['build_id']==dr['build_id']
native=load(O/'final-native-symbols.json')
assert native == {k:list(val) for k,val in syms.items()}
put('dictionary-binding.json',dict(status='PASS',sha256=dr['dictionary_sha256'],build_id=bid,
    guest_functions=len(actual),exact_final_ELF_symbols=True,native_addresses_inherited=False,
    native_symbol_index_sha256=sha(O/'final-native-symbols.json'),native_symbol_index_entries=len(native),
    native_symbol_index_complete=True,
    limits='697 guest import metadata entries inherited; not a native symbol dictionary; no runtime relocation/physical capture validated'))
print('BINDING_INPUTS_OBJECTS_DICTIONARY_PASS',len(objects),flush=True)
