#!/usr/bin/env python3
"""Verify effective archive/object provenance against the final mold map and ELF."""
from pathlib import Path
from collections import Counter
import hashlib,json,re,subprocess,sys,zipfile,shlex
from t8_link_inventory import normalized_dependencies
root=Path(sys.argv[1]);elf=root/'native/t8-gc-g3-unique-buffer'
hashfile=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
records=json.loads((root/'all-link-inputs.json').read_text())
# Custom bridge/main/session objects have explicit recipes too; resolve their
# header dependencies instead of treating an include flag as a layout inventory.
headers=json.loads((root/'layout-headers.json').read_text())
closure=json.loads((root/'dependency-closure.json').read_text())
critical_up=Path('/home/icasula/e3-t5-f952-20261123/upstream')
critical_pairs=[(critical_up/'src/shader_recompiler/info.h',root/'include/shader_recompiler/info.h'),(critical_up/'src/video_core/buffer_cache/buffer.h',root/'include/video_core/buffer_cache/buffer.h'),(critical_up/'externals/sirit/include/sirit/sirit.h',root/'include/sirit/sirit.h')]
critical_bypasses=[]
header_by_path={str(Path(h['path']).resolve()):h['path'] for h in headers}
for row in closure:
    text=(root/('deps-'+row['relative'].replace('/','__')+'.log')).read_text()
    resolved=normalized_dependencies(text,json.loads((root/'link-command.json').read_text())['cwd'])
    row['overlay_dependencies']=[header_by_path[p] for p in sorted(resolved) if p in header_by_path]
    for original,overlaid in critical_pairs:
        if str(original.resolve()) in resolved and str(overlaid.resolve()) not in resolved:critical_bypasses.append(row['entry']['output'])
assert not critical_bypasses,critical_bypasses
(root/'critical-header-shadow-check.json').write_text(json.dumps(dict(unoverlaid_critical_consumers=critical_bypasses),indent=2))
normalized_by_output={row['entry']['output']:row['overlay_dependencies'] for row in closure}
for row in records:
    if row.get('entry'):row['layout_headers']=normalized_by_output[row['entry']['output']]
(root/'dependency-closure-normalized.json').write_text(json.dumps(closure,indent=2))

for custom in json.loads((root/'custom-origins.json').read_text()):
    command=[];skip=False
    for arg in custom['command']:
        if skip:skip=False;continue
        if arg in ['-o','-MF','-MT','-MQ']:skip=True;continue
        if arg in ['-c','-MD','-MMD']:continue
        command.append(arg)
    command += ['-MM','-MT',custom['output']]
    dep=subprocess.check_output(command,cwd=json.loads((root/'link-command.json').read_text())['cwd'],text=True)
    (root/('custom-deps-'+Path(custom['output']).name+'.log')).write_text(dep)
    resolved=normalized_dependencies(dep,json.loads((root/'link-command.json').read_text())['cwd'])
    consumed=[header_by_path[p] for p in sorted(resolved) if p in header_by_path]
    for row in records:
        if row['map_identity']==custom['output']:row['layout_headers']=consumed
(root/'all-link-inputs.json').write_text(json.dumps(records,indent=2))
by={r['map_identity']:r for r in records}
proof=json.loads((root/'map-elf-verification.json').read_text());assert proof['elf_sha256']==hashfile(elf) and proof['map_sha256']==hashfile(root/'g3-link.map')
effective=[by[name] for name in proof['effective_inputs']]
link_recipe=json.loads((root/'link-command.json').read_text())
expanded=subprocess.run([*link_recipe['command'],'-###'],cwd=link_recipe['cwd'],capture_output=True,text=True)
assert expanded.returncode==0,expanded.stderr
(root/'compiler-expanded-link.log').write_text(expanded.stdout+expanded.stderr)
injected={str(Path(path).resolve()) for path in re.findall(r'"([^"\n]+\.o)"',expanded.stderr)}
for row in effective:
    if row.get('kind')=='implicit-system-toolchain-object':
        assert row['resolved_path'] in injected,('CRT not supplied by compiler driver',row)

for row in effective:
 if row.get('package_archive_path'):assert hashfile(row['package_archive_path'])==row['package_archive_sha256']
 if row.get('linker_script'):assert hashfile(row['linker_script'])==row['linker_script_sha256']
 if row.get('unique_member'):
  archive=row['map_identity'].split('(',1)[0]
  payload=subprocess.check_output(['ar','p',archive,row['unique_member']]);expected=row.get('linked_sha256',row['original_sha256'])
  assert hashlib.sha256(payload).hexdigest()==expected,row['map_identity']
 else:assert hashfile(Path(link_recipe['cwd'])/row['map_identity'])==row['linked_sha256'],row['map_identity']
# Precompile snapshots were taken before the closure object directory existed.
for source,digest in json.loads((root/'precompile-source-hashes.json').read_text()).items():assert hashfile(source)==digest,source
for header in json.loads((root/'layout-headers.json').read_text()):assert hashfile(header['path'])==header['sha256'],header['path']
for row in json.loads((root/'custom-origins.json').read_text()):assert hashfile(row['source'])==row['source_sha256'] and hashfile(row['output'])==row['sha256']
# ELF named providers must agree with the map, and originate in freshly rebuilt
# layout consumers. This closes the concrete RefreshFlatBuf/libsirit ODR cases.
nm=subprocess.check_output(['nm','-C','--defined-only',str(elf)],text=True)
elf_symbols=set()
for line in nm.splitlines():
 m=re.match(r'([0-9a-f]+)\s+\w\s+(.+)',line)
 if m:elf_symbols.add((int(m[1],16),m[2]))
owner=None;providers=[];wanted=['Shader::Info::RefreshFlatBuf()','Sirit::Module::','VideoCore::UniqueBuffer::Create(','t8_buffer_fatal(','t8_buffer_diag_init','t8_oom_report']
for line in (root/'g3-link.map').read_text().splitlines():
 m=re.match(r'\s*(?:0x[0-9a-f]+|0)\s+\d+\s+\d+\s+(.+):\([^)]+\)\s*$',line)
 if m:owner=m[1].strip();continue
 m=re.match(r'\s*(0x[0-9a-f]+|0)\s+0\s+0\s+(.+)',line)
 if not m or not any(m[2].startswith(x) for x in wanted):continue
 address=int(m[1],0);symbol=m[2];assert (address,symbol) in elf_symbols,(hex(address),symbol)
 row=by[owner];assert row.get('rebuilt') or row.get('rebuilt_object'),(symbol,owner,'old layout provider')
 if symbol.startswith('Shader::Info::RefreshFlatBuf'):
  assert any(path.endswith('/shader_recompiler/info.h') for path in row['layout_headers'])
 if symbol.startswith('Sirit::Module::'):
  assert any(path.endswith('/sirit/sirit.h') for path in row['layout_headers'])
 providers.append(dict(symbol=symbol,address=hex(address),input=owner,layout_headers=row['layout_headers']))
for prefix in wanted:assert any(r['symbol'].startswith(prefix) for r in providers),prefix
# Every source with an overlay-header dependency must have been selected/rebuilt,
# even when the linker ultimately discarded its COMDAT section.
rebuilt=set()
for row in records:
 if row.get('rebuilt') and row.get('entry'):rebuilt.add(row['entry']['output'])
 if row.get('rebuilt_object') and row.get('entry'):rebuilt.add(row['entry']['output'])
missing=[r['entry']['output'] for r in closure if r['overlay_dependencies'] and r['entry']['output'] not in rebuilt]
assert not missing,missing
archives=json.loads((root/'archive-provenance-final.json').read_text())
for value in archives.values():
 assert hashfile(value['packed'])==value['packed_sha256']
 for row in value['rows']:
  assert not row['force_rebuild'] or row.get('rebuilt_object'),row
# Six FFmpeg libraries are byte-identical to the local pinned release package.
up=Path('/home/icasula/e3-t5-f952-20261123/upstream');build=up.parent/'build';package=build/'externals/ffmpeg-94dde08.zip'
head=subprocess.check_output(['git','-C',str(up/'externals/ffmpeg-core'),'rev-parse','HEAD'],text=True).strip()
expected=subprocess.check_output(['git','-C',str(up),'ls-tree','f952ac205b8b31f52e47c37a15e0b22b9558f2aa','externals/ffmpeg-core'],text=True).split()[2];assert head==expected
vendor=[]
with zipfile.ZipFile(package) as zipped:
 for key,value in archives.items():
  if not key.startswith('externals/ffmpeg-94dde08/'):continue
  assert hashlib.sha256(zipped.read(Path(key).name)).hexdigest()==value['original_sha256']
  vendor.append(dict(archive=key,sha256=value['original_sha256']))
assert len(vendor)==6
(root/'ffmpeg-package-provenance.json').write_text(json.dumps(dict(module_commit=head,zip=str(package),zip_sha256=hashfile(package),cmake_sha256=hashfile(up/'externals/ffmpeg-core/CMakeLists.txt'),archives=vendor,scope='Pinned binary package; no claim of per-TU compiler/header reconstruction inside FFmpeg.'),indent=2))
embedded=[]
repo=Path(__file__).resolve().parents[1]
for name in ['t8_oom_diag.cpp','t8_buffer_fatal_diag.cpp']:
    original=subprocess.check_output(['git','-C',str(repo),'show','02cb8240:renderer/switch_videocore/diagnostics/'+name])
    path=root/'include'/name
    assert path.read_bytes()==original,name
    embedded.append(dict(path=str(path),sha256=hashfile(path),origin_commit='02cb8240',byte_identical=True))
(root/'embedded-sources.json').write_text(json.dumps(embedded,indent=2))
(root/'effective-link-inputs.json').write_text(json.dumps(effective,indent=2))
(root/'layout-provider-verification.json').write_text(json.dumps(providers,indent=2))
summary=dict(pass_=True,effective_inputs=len(effective),effective_archive_members=sum('unique_member' in r for r in effective),effective_direct_objects=sum('unique_member' not in r for r in effective),potential_archive_members=sum(len(a['rows']) for a in archives.values()),archives=len(archives),sources_checked=len(json.loads((root/'precompile-source-hashes.json').read_text())),layout_headers=len(json.loads((root/'layout-headers.json').read_text())),layout_consumers_scanned=len(closure),unrebuilt_layout_consumers=missing,provider_symbols_verified=len(providers),forced_rebuilt_ambiguous_originals=sum(r['force_rebuild'] for a in archives.values() for r in a['rows']),elf_sha256=hashfile(elf),map_sha256=hashfile(root/'g3-link.map'),switch_scope='Host GPU bank only; E2 must independently close Switch final link map/ELF, ABI, diagnostics/session bindings and ISA.')
summary['pass']=summary.pop('pass_')
summary['explicit_archives_in_command']=summary.pop('archives')
summary['effective_archives_total']=len({r['map_identity'].split('(',1)[0] for r in effective if r.get('unique_member')})
summary['effective_implicit_system_archives']=len({r['package_archive_path'] for r in effective if r.get('package_archive_path')})
(root/'closed-link-results.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2))
