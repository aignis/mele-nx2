#!/usr/bin/env python3
"""Bind completed host-bank objects and implicit driver inputs to map + ELF."""
from pathlib import Path
from collections import Counter
import hashlib,json,re,shlex,subprocess,sys
from t8_link_inventory import digest,ProvenanceError,compare_map_elf,normalized_dependencies

def finalize(root):
    root=Path(root);recipe=json.loads((root/'link-command.json').read_text());build=Path(recipe['cwd']);link=recipe['command']
    closure=json.loads((root/'dependency-closure.json').read_text());by_relative={row['relative']:row for row in closure}
    by_original={str((build/row['entry']['output']).resolve()):row for row in closure}
    jobs=json.loads((root/'compile-jobs.json').read_text());by_rebuilt={job[2]:by_relative[job[0]] for job in jobs}
    customs={row['output']:row for row in json.loads((root/'custom-origins.json').read_text())};records=[]
    for item in link:
        if not item.endswith('.o'):continue
        absolute=str((build/item).resolve())
        if absolute in customs:
            row=dict(customs[absolute]);row.update(map_identity=item,linked_sha256=digest(absolute),layout_headers=[])
        else:
            origin=by_rebuilt.get(item) or by_original.get(absolute)
            if not origin:raise ProvenanceError('unknown explicit object at finalization: '+item)
            row=dict(map_identity=item,linked_sha256=digest(absolute),entry=origin['entry'],source=origin['source'],source_sha256=digest(origin['source']),layout_headers=origin['overlay_dependencies'],rebuilt=item in by_rebuilt)
        records.append(row)
    archives=json.loads((root/'archive-provenance-final.json').read_text())
    by_output={row['entry']['output']:row for row in closure}
    for rel,archive in archives.items():
        if digest(archive['packed'])!=archive['packed_sha256']:raise ProvenanceError('packed archive changed')
        for member in archive['rows']:
            row=dict(member);row['map_identity']=archive['packed']+'('+member['unique_member']+')'
            if member['entry']:
                dep=by_output[member['entry']['output']];row.update(source=dep['source'],source_sha256=digest(dep['source']),layout_headers=dep['overlay_dependencies'])
            else:row['layout_headers']=[];row['binary_boundary']='pinned FFmpeg package; no per-TU source/header recipe claim'
            records.append(row)
    expanded=subprocess.run([*link,'-###'],cwd=build,capture_output=True,text=True)
    if expanded.returncode:raise ProvenanceError(expanded.stderr)
    (root/'compiler-expanded-link.log').write_text(expanded.stdout+expanded.stderr)
    words=re.findall(r'"([^"\n]+)"',expanded.stderr)
    driver_objects={str((build/x).resolve()) for x in words if x.endswith('.o')}
    driver_libs={x[2:] for x in words if x.startswith('-l')}
    dependencies=normalized_dependencies((root/'final-link.d').read_text(),build)
    scripts=[]
    for item in dependencies:
        path=Path(item)
        if not path.is_file() or path.name not in {'lib'+name+'.so' for name in driver_libs}:continue
        data=path.read_bytes()
        if not data.startswith(b'\x7fELF'):scripts.append((path,data.decode(errors='replace')))
    identities=set(re.findall(r'^\s*(?:0x[0-9a-f]+|0)\s+\d+\s+\d+\s+(.+):\([^)]+\)\s*$',(root/'g3-link.map').read_text(),re.M))
    known={row['map_identity'] for row in records}
    for identity in sorted(identities-known):
        match=re.fullmatch(r'(.+\.a)\(([^)]+)\)',identity)
        path=Path(match[1] if match else identity)
        if not path.is_absolute() or not str(path.resolve()).startswith(('/usr/lib/','/lib/')):raise ProvenanceError('unregistered map input: '+identity)
        row=dict(map_identity=identity,resolved_path=str(path.resolve()),layout_headers=[])
        if not match:
            if str(path.resolve()) not in driver_objects:raise ProvenanceError('object not injected by compiler driver: '+identity)
            row.update(kind='implicit-system-toolchain-object',linked_sha256=digest(path))
        else:
            member=match[2];names=subprocess.check_output(['ar','t',str(path)],text=True).splitlines()
            if names.count(member)!=1:raise ProvenanceError('ambiguous implicit system archive member: '+identity)
            direct_lib=next((name for name in driver_libs if path.name=='lib'+name+'.a'),None)
            via_script=next(((script,text) for script,text in scripts if str(path) in text or str(path.resolve()) in text),None)
            if not direct_lib and not via_script:raise ProvenanceError('archive not supplied by driver/library script: '+identity)
            payload=subprocess.check_output(['ar','p',str(path),member]);row.update(kind='implicit-system-archive-member',unique_member=member,original_sha256=hashlib.sha256(payload).hexdigest(),package_archive_path=str(path),package_archive_sha256=digest(path))
            if direct_lib:row['driver_library']='-l'+direct_lib
            if via_script:row.update(linker_script=str(via_script[0]),linker_script_sha256=digest(via_script[0]))
        package=subprocess.run(['dpkg-query','-S',str(path.resolve())],capture_output=True,text=True)
        if package.returncode:raise ProvenanceError('system input without package ownership: '+identity)
        row['package_owner']=package.stdout.strip();records.append(row)
    (root/'all-link-inputs.json').write_text(json.dumps(records,indent=2))
    return compare_map_elf(root/'g3-link.map',root/'native/t8-gc-g3-unique-buffer',records,root/'map-elf-verification.json')
if __name__=='__main__':print(json.dumps(finalize(Path(sys.argv[1])),indent=2))
