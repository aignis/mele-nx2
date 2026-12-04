"""Validate and preserve actual final-bank PNGs and presentation trace, bound to NRO hash."""
from pathlib import Path
import argparse,json,hashlib,shutil
import struct,zlib
def validate_png(path):
 raw=Path(path).read_bytes();assert raw[:8]==b"\x89PNG\r\n\x1a\n";offset=8;size=None;ended=False
 while offset<len(raw):
  n=struct.unpack_from(">I",raw,offset)[0];kind=raw[offset+4:offset+8];payload=raw[offset+8:offset+8+n];crc=struct.unpack_from(">I",raw,offset+8+n)[0];assert zlib.crc32(kind+payload)&0xffffffff==crc
  if kind==b"IHDR":size=struct.unpack(">II",payload[:8]);assert all(0<x<=16384 for x in size)
  offset+=12+n
  if kind==b"IEND":ended=True;break
 assert size and ended and offset==len(raw);return size
p=argparse.ArgumentParser();p.add_argument('--package',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--png-dir',type=Path,default=Path('/mnt/v/masseffect/me1-sw2/out/png'));a=p.parse_args();d=json.loads(a.package.read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert d['task']=='T3231'and d['check_nro']=='PASS'
for key in ['nro','elf','trace']:
 assert sha(d[key]['path'])==d[key]['sha256'],key
assert d['bank']['nro_sha256']==d['nro']['sha256']
assert d['bank']['execution']in ['nro','bank_selected_code']
events=[json.loads(line)for line in Path(d['trace']['path']).read_text().splitlines()];present=[e for e in events if e['kind']=='present'];assert present
assert [e['sequence']for e in present]==list(range(present[0]['sequence'],present[0]['sequence']+len(present))),'missing presentation rows'
assert all(b['time_ms']>=x['time_ms']for x,b in zip(present,present[1:]));end=[e for e in events if e['kind']=='exit_decision'];assert len(end)==1
last=end[0];assert last['allow_exit']and last['writers_closed']and last['expected_streams']==last['finished_streams']==8 and last['open_streams']==0
assert (last['error_code']!=0)==(d['case']=='frame-failure')
revision=last['revision'];final=[e for e in present if e['revision']==revision and e['final']and e['menu_open']is False];assert final
first=final[0];assert ('incompleta'in first['status_text'].lower())if d['case']=='frame-failure'else ('guardada'in first['status_text'].lower())
assert last['time_ms']-first['time_ms']>=2000,'result dwell below 2 seconds'
interval=[e for e in present if first['sequence']<=e['sequence'] and e['time_ms']<=last['time_ms']];assert all(e['revision']==revision and e['final']and e['menu_open']is False and e['status_text']==first['status_text'] and e['status_text'] in e['text']for e in interval),'result changed or menu covered dwell'
images=[];a.png_dir.mkdir(parents=True,exist_ok=True)
for phase in ['progress','result']:
 frame=d['images'][phase];assert sha(frame['path'])==frame['sha256'];event=next(e for e in present if e['sequence']==frame['sequence']);assert event['menu_open']is False and event['text']
 if phase=='progress':assert not event['final']and ('curso'in event['text']or 'Guardando'in event['text'])
 else:assert event['revision']==revision and event['final']and event['status_text']==first['status_text'] and event['status_text'] in event['text']
 dimensions=validate_png(frame['path'])
 target=a.png_dir/('t3231-'+d['nro']['sha256'][:12]+'-'+('progress'if phase=='progress'else 'incompleta'if d['case']=='frame-failure'else 'guardada')+'.png');shutil.copyfile(frame['path'],target);images.append(dict(phase=phase,path=str(target),sha256=sha(target),dimensions=dimensions,sequence=event['sequence'],text=event['text'],status_text=event['status_text'],manual_legibility='PENDING_IMAGE_INSPECTION'))
result=dict(task='T3231',status='DWELL_AND_IDENTITY_PASS_LEGIBILITY_PENDING',nro=d['nro'],elf=d['elf'],bank=d['bank'],trace=d['trace'],dwell_ms=last['time_ms']-first['time_ms'],final_revision=revision,images=images,limits='Bank-selected-code images do not attest execution of the NRO. Inspect full text in both PNGs before accepting legibility.')
a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n');print(result['status'])
