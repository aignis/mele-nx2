"""Bind accepted scanner provenance and expose exact range/reuse decision sites."""
from pathlib import Path
import subprocess,json,hashlib
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3365';c='506238816c9fae32768354fa0b1a5591f562cff0';G=['git','--git-dir='+str(R/'.git')];h=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
receipt=json.loads((O/'receipt.json').read_text());archive=R/'out/t2181-f2/libvideocore-f2.a';identity=json.loads((R/'out/t2610-v1/identity.json').read_text());assert h(archive)==identity['selected']['switch'][str(archive)]
compiled=json.loads((R/'out/t2181-f2/src__video_core__buffer_cache__buffer_cache.cpp.o.receipt.json').read_text());gp='renderer/base133/layers/01/t8_dirty_scanner.h';dep=next(x for x in compiled['headers']if x['git_path']==gp);assert dep['commit']==c;assert dep['sha256_after']==receipt['source_sha256'][gp]==dep['git_blob_sha256']
points={gp:['const auto it = scanned_images.find(uid);','entry.gen == g_gen || (tracked && !safety_due)','const bool marked = tracked && ConsumeDirty(p);','changed.Add(start, ((end + PageMask) & ~PageMask) - start);','entry->hash = XXH3_64bits(staging_ptr + off, PageSize);'],'renderer/base133/layers/01/buffer_cache.cpp':['dirty_scanner->Scan(device_addr, size);'],'renderer/base133/layers/01/texture_cache.cpp':['dirty_scanner->ScanImage(image.image_uid, image.info.guest_address, image.info.guest_size);']}
rows=[]
for gp,needles in points.items():
 data=subprocess.check_output(G+['show',c+':'+gp]);lines=data.decode().splitlines();hits=[]
 for needle in needles:
  hits += [dict(line=i+1,text=line.strip())for i,line in enumerate(lines)if needle in line]
  assert any(needle in line for line in lines),needle
 rows.append(dict(path=gp,sha256=hashlib.sha256(data).hexdigest(),sites=hits))
receipt.update(archive_sha256=h(archive),accepted_header_receipt_sha256=h(R/'out/t2181-f2/src__video_core__buffer_cache__buffer_cache.cpp.o.receipt.json'),source_sites=rows,decision='Keep base: buffer range scoping, page/gen reuse and image review preservation already exist. Smaller image spans need tiled/mip/alias consumer footprint evidence. Skipping second writes or staged-byte hashes is not justified.',coverage_gap='Fixture writes call NotifyWrite; uninstrumented direct guest stores and real GPU/cache/closure equivalence are not established by this bank.')
(O/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print('PASS selected header identity and production range/reuse sites; base retained')
