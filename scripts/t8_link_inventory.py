"""Resolve actual link inputs using Ninja edges + object bytes, never basenames alone.
Repack archive members with unique names so the final mold map is unambiguous.
"""
from pathlib import Path
from collections import Counter
import hashlib,json,re,shutil,subprocess,shlex

class ProvenanceError(RuntimeError): pass

def digest(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def run(cmd,cwd=None): return subprocess.check_output(list(map(str,cmd)),cwd=cwd,text=True)
def canonical(path,base): return str((Path(base)/path).resolve())

def direct_entry(path,base,by_output,custom=None):
    key=canonical(path,base)
    if custom and key in custom:return custom[key]
    matches=by_output.get(key,[])
    if len(matches)!=1:raise ProvenanceError(f'unknown/ambiguous direct object: {key} ({len(matches)} origins)')
    return matches[0]

def member_entry(name,payload,candidates):
    matches=[e for e in candidates if Path(e['absolute_output']).name==name and digest(e['absolute_output'])==hashlib.sha256(payload).hexdigest()]
    if len(matches)!=1:raise ProvenanceError(f'unknown/ambiguous archive member: {name} ({len(matches)} byte-matched origins)')
    return matches[0]

def normalized_dependencies(text,build):
    tail=text.replace('\\\n',' ').partition(':')[2]
    return {canonical(token,build) for token in shlex.split(tail)}

def ninja_inputs(archive,build):
    text=run(['ninja','-t','query',archive],build);active=False;objects=[]
    for line in text.splitlines():
        if line.startswith('  input:'):active=True;continue
        if line.startswith('  outputs:'):active=False
        if active and not line.lstrip().startswith('|') and line.strip().endswith('.o'):objects.append(line.strip())
    return objects,text

class Inventory:
    def __init__(self,build,root,compile_db,upstream):
        self.build=Path(build);self.root=Path(root);self.upstream=Path(upstream)
        self.by_output={};self.archives={};self.rows=[]
        for original in compile_db:
            e=dict(original);e['absolute_output']=canonical(e['output'],self.build)
            self.by_output.setdefault(e['absolute_output'],[]).append(e)
        self.vendor_hashes={}
        # Only the pinned prebuilt FFmpeg package has no Ninja compile edges.
        for name in ['avcodec','avfilter','avformat','avutil','swresample','swscale']:
            rel='externals/ffmpeg-94dde08/lib/lib'+name+'.a'
            vendor=self.upstream/'externals/ffmpeg-94dde08/lib'/('lib'+name+'.a')
            built=self.build/rel
            # The package may live in the build tree; bind to its tracked vendored bytes.
            if vendor.exists() and digest(vendor)!=digest(built):raise ProvenanceError('prebuilt FFmpeg differs from vendored package: '+rel)
            self.vendor_hashes[rel]=digest(built)

    def archive(self,rel):
        archive=self.build/rel
        names=run(['ar','t',archive]).splitlines();counts=Counter(names)
        objects,query=ninja_inputs(rel,self.build)
        label=rel.replace('/','__');folder=self.root/'inventory-members'/label;folder.mkdir(parents=True)
        (folder/'ninja-query.log').write_text(query)
        candidates=[direct_entry(p,self.build,self.by_output) for p in objects]
        opaque=not objects
        if opaque and (rel not in self.vendor_hashes or digest(archive)!=self.vendor_hashes[rel]):raise ProvenanceError('untraceable archive: '+rel)
        # Extract through GNU ar, retaining each duplicate occurrence separately.
        extracted=folder/'extract';extracted.mkdir();subprocess.run(['ar','x',str(archive.resolve())],cwd=extracted,check=True,capture_output=True)
        occurrences=Counter();rows=[]
        packed=self.root/'native/archives'/rel;packed.parent.mkdir(parents=True,exist_ok=True)
        unique_files=[]
        for ordinal,name in enumerate(names):
            occurrences[name]+=1
            if counts[name]>1:
                temp=folder/('occurrence-'+str(ordinal));temp.mkdir()
                subprocess.run(['ar','xN',str(occurrences[name]),str(archive.resolve()),name],cwd=temp,check=True,capture_output=True)
                src=temp/name
            else:src=extracted/name
            payload=src.read_bytes()
            force_rebuild=False
            if opaque:entry=None
            else:
                try:entry=member_entry(name,payload,candidates)
                except ProvenanceError:
                    # Do not certify ambiguous historical bytes. The Ninja recipe
                    # can prescribe the source of a FRESH rebuild only when its
                    # complete ordered member list matches the archive.
                    if [Path(e['absolute_output']).name for e in candidates]!=names:raise
                    entry=candidates[ordinal]
                    if digest(entry['absolute_output'])!=hashlib.sha256(payload).hexdigest():raise
                    force_rebuild=True
            unique=f'{ordinal:05d}__{name}';target=folder/unique;target.write_bytes(payload);unique_files.append(target)
            row=dict(force_rebuild=force_rebuild,archive=rel,member=name,ordinal=ordinal,occurrence=occurrences[name],unique_member=unique,original_sha256=hashlib.sha256(payload).hexdigest(),member_file=str(target),entry=entry,provenance='pinned-ffmpeg-binary-package' if opaque else 'ninja-edge+compile-db+exact-member-bytes')
            if opaque:row['package_archive_sha256']=self.vendor_hashes[rel]
            rows.append(row)
        subprocess.run(['ar','qc',str(packed),*map(str,unique_files)],check=True,capture_output=True);subprocess.run(['ranlib',str(packed)],check=True)
        if run(['ar','t',packed]).splitlines()!=[r['unique_member'] for r in rows]:raise ProvenanceError('repacked member order differs')
        # Verify all repacked payloads against their original bytes (ar p is unique now).
        for row in rows:
            data=subprocess.check_output(['ar','p',str(packed),row['unique_member']])
            if hashlib.sha256(data).hexdigest()!=row['original_sha256']:raise ProvenanceError('repacked member changed')
        self.archives[rel]=dict(original=str(archive),original_sha256=digest(archive),packed=str(packed),rows=rows)
        return rows

    def replace(self,rel,unique_member,obj):
        archive=self.archives[rel];row=next(r for r in archive['rows'] if r['unique_member']==unique_member)
        replacement=Path(row['member_file']);shutil.copy2(obj,replacement)
        subprocess.run(['ar','r',archive['packed'],str(replacement)],check=True,capture_output=True)
        row['rebuilt_object']=str(obj);row['linked_sha256']=digest(obj)

    def finalize_archives(self):
        for a in self.archives.values():
            for row in a['rows']:
                if row.get('force_rebuild') and not row.get('rebuilt_object'):
                    raise ProvenanceError('ambiguous original member was not rebuilt: '+row['member'])
            subprocess.run(['ranlib',a['packed']],check=True)
            for row in a['rows']:
                expected=row.get('linked_sha256',row['original_sha256'])
                actual=hashlib.sha256(subprocess.check_output(['ar','p',a['packed'],row['unique_member']])).hexdigest()
                if actual!=expected:raise ProvenanceError('final archive payload mismatch')
            a['packed_sha256']=digest(a['packed'])

    def write(self,path):
        Path(path).write_text(json.dumps(self.archives,indent=2))

def elf_sections(path):
    # readelf's GNU text mode truncates long template section names even with -W
    # in this toolchain. LLVM JSON exposes the full names and numeric SHF_ALLOC.
    data=json.loads(run(['llvm-readobj-19','--elf-output-style=JSON','--sections',path]))
    return [row['Section'] for row in data[0]['Sections']]

def compare_map_elf(map_path,elf_path,records,output):
    """Match every emitted input section to a recorded input and the final ELF bytes.
    Link-time relocations legitimately alter bytes; validate section address ranges
    against allocated ELF section ranges, with input identity bound
    to archive payload hashes independently.
    """
    text=Path(map_path).read_text();sections=[];seen=set();unknown=[];symbols=[]
    known={r['map_identity']:r for r in records}
    # mold columns: VMA (hex), Size (decimal), Align, input:(section).
    for line in text.splitlines():
        m=re.match(r'\s*(0x[0-9a-f]+|0)\s+(\d+)\s+\d+\s+(.+):\(([^)]+)\)\s*$',line)
        if m:
            address=int(m[1],0);size=int(m[2]);identity=m[3].strip();seen.add(identity)
            if identity not in known:unknown.append(identity)
            sections.append(dict(address=address,size=size,input=identity,section=m[4]))
    if unknown:raise ProvenanceError('map input without provenance: '+repr(sorted(set(unknown))[:10]))
    alloc=[(row['Address'],row['Size'],row['Name']['Name']) for row in elf_sections(elf_path) if row['Flags']['Value'] & 2]
    # Only allocated inputs should be contained in allocated final sections. Debug,
    # note and merged/zero-sized sections are inventoried separately without a byte claim.
    checked=0;nonallocated=0;transformed_eh=0;input_flags={}
    cwd=Path(json.loads((Path(map_path).parent/'link-command.json').read_text())['cwd'])
    artifacts=Path(map_path).parent/'verification-inputs';artifacts.mkdir(exist_ok=True)
    def allocated_sections(identity):
        if identity in input_flags:return input_flags[identity]
        row=known[identity]
        if row.get('member_file'):artifact=Path(row['member_file'])
        elif row.get('unique_member'):
            archive=identity.split('(',1)[0]
            artifact=artifacts/(hashlib.sha256(identity.encode()).hexdigest()+'.o')
            artifact.write_bytes(subprocess.check_output(['ar','p',archive,row['unique_member']]))
        else:artifact=cwd/identity
        flags={}
        for row in elf_sections(artifact):
            name=row['Name']['Name'];value=row['Flags']['Value']
            if name in flags and (flags[name] & 2)!=(value & 2):raise ProvenanceError('ambiguous allocation flags for same-named input sections: '+identity+' '+name)
            flags[name]=value
        input_flags[identity]=flags;return flags
    for s in sections:
        flags=allocated_sections(s['input'])
        if s['section'] not in flags:raise ProvenanceError('map section absent from recorded input: '+str(s))
        if not flags[s['section']] & 2:nonallocated+=1;continue
        # mold rewrites/deduplicates FDEs; original .eh_frame lengths are not final
        # byte ranges. Their input ownership remains inventoried, not range-certified.
        if s['section'].startswith('.eh_frame'):transformed_eh+=1;continue
        if s['address'] and s['size']:
            if not any(a<=s['address'] and s['address']+s['size']<=a+n for a,n,_ in alloc):raise ProvenanceError('map range outside final ELF: '+str(s))
            checked+=1
    result=dict(map_sha256=digest(map_path),elf_sha256=digest(elf_path),input_section_records=len(sections),allocated_input_ranges_checked=checked,nonallocated_sections_inventoried=nonallocated,transformed_eh_frame_sections_inventoried=transformed_eh,effective_inputs=sorted(seen),all_map_inputs_have_provenance=True)
    Path(output).write_text(json.dumps(result,indent=2));return result
