n=(O/'F1a-quota-no-profiler-ME1.nro').read_bytes(); segments=[]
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
raw=(O/'F1a-quota-no-profiler-ME1.elf').read_bytes(); pn={}
script=R/'out/night-20261201/I01-dispatch-control/tools/patch_replay_libgcc.py'
exec(script.read_text().split('if __name__')[0],pn)
assert pn['patch'](bytearray(raw)) == b
put('libgcc-final.json',dict(status='PASS',exact_five_guarded_patch_output=True,patcher_sha256=sha(script),
    archive_sha256=sha(R/'out/t1417-unwinder-nosve/libgcc.a')))
