#!/usr/bin/env python3
"""Run real E3/v3 fixture, semantic oracle mutation, and selector/lifetime controls."""
import json
from pathlib import Path
import struct
import subprocess
import sys
import unittest
import zlib
PROJECT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(PROJECT/'tools'))
import read_gc_trace as envelope
import replay_gc_trace_v3 as replay
OUT=Path(sys.argv.pop(1)).resolve();OUT.mkdir(parents=True,exist_ok=True)
FIXTURE=PROJECT/'docs/reports/gc-trace-20261124/trace.bin'
EVIDENCE={}

def frame(raw,payload=None,seq=None):
 header=list(envelope.RECORD.unpack(raw[:48]));data=raw[48:] if payload is None else payload
 if seq is not None:header[5]=seq
 header[4]=len(data);header[8]=0
 head=envelope.RECORD.pack(*header);crc=zlib.crc32(data,zlib.crc32(head[:40]))
 return head[:40]+struct.pack('<I',crc)+head[44:]+data

def mutate(name,kind,edit):
 raw=FIXTURE.read_bytes();parts=[raw[:128]];position=128;done=False
 while position<len(raw):
  header=envelope.RECORD.unpack_from(raw,position);length=header[4]
  chunk=raw[position:position+48+length]
  if header[3]==kind and not done:
   payload=list(replay.LAYOUTS[kind].unpack(chunk[48:]))
   if edit(payload):chunk=frame(chunk,replay.LAYOUTS[kind].pack(*payload));done=True
  parts.append(chunk);position+=48+length
 assert done
 path=OUT/(name+'.bin');path.write_bytes(b''.join(parts))
 list(envelope.iter_trace(path)) # Semantic mutation must pass E2 CRC/framing.
 return path

def synthetic(name,items):
 raw=envelope.FILE.pack(b'LIFT5B01',1,128,b'0'*32,b'1'*32,0,67108864,4096,256,bytes(20),0)
 raw=raw[:124]+struct.pack('<I',zlib.crc32(raw[:124]));data=[]
 for seq,(kind,tick,values) in enumerate(items,1):
  payload=replay.LAYOUTS[kind].pack(*values)
  header=envelope.RECORD.pack(0x35425254,1,48,kind,len(payload),seq,tick,0,0,0)
  data.append(frame(header+payload))
 n=len(data);size=sum(map(len,data));status=dict.fromkeys(envelope.STATUS_NAMES,0)
 status.update(attempted=n,accepted=n,written=n,bytes_accepted=size,bytes_written=size,flushes=1,final=1)
 payload=struct.pack('<16Q',*(status[k] for k in envelope.STATUS_NAMES))
 head=envelope.RECORD.pack(0x35425254,1,48,envelope.STATUS_KIND,128,0,0,0,0,0)
 path=OUT/(name+'.bin');path.write_bytes(raw+b''.join(data)+frame(head+payload));return path

class Tests(unittest.TestCase):
 def test_real_first_discrepancy(self):
  result=replay.replay(FIXTURE,True);d=result['first_discrepancy'];s=result['sessions'][0];g=s['passes'][0]
  self.assertEqual((d['category'],d['seq'],d['computed']['candidates'],d['recorded']['candidates']),('GC_END',2201,513,585))
  self.assertTrue(g['victims_match']);self.assertEqual(g['predicted_victims'],[(2,3,65536),(71,72,32768)])
  self.assertEqual(g['evicted_bytes'],98304);self.assertEqual(g['omitted_bytes'],16941056)
  self.assertEqual(g['processed'],512);self.assertEqual(g['live_bytes_at_begin'],g['live_bytes_at_end'])
  self.assertEqual(s['traced_physical_bytes']['peak'],19496960)
  self.assertEqual(s['traced_physical_bytes']['final_live'],19398656)
  self.assertEqual(s['traced_physical_bytes']['final_live_count'],584)
  self.assertEqual(s['data_frame_bytes'],160896)
  self.assertEqual(len(result['sessions'][0]['warnings']),1)
  (OUT/'real-replay.json').write_text(json.dumps(result,indent=2)+'\n')
  EVIDENCE['original']={'first_discrepancy':d,'predicted_victims':g['predicted_victims']}
 def test_expected_id_changed_same_bytes(self):
  def edit(f):
   if f[3]!=1:return False
   self.assertEqual((f[1],f[2],f[6]),(2,3,65536))
   f[1]=4;f[2]=5 # Another existing 64 KiB buffer, not a bogus generation.
   return True
  path=mutate('wrong-expected-victim-same-bytes',8,edit)
  base=replay.replay(FIXTURE,True);result=replay.replay(path,True);d=result['first_discrepancy']
  self.assertEqual((d['category'],d['seq']),('GC_DECISION',1182))
  self.assertEqual((d['computed']['id'],d['computed']['gen'],d['computed']['bytes']),(2,3,65536))
  self.assertEqual((d['recorded']['id'],d['recorded']['gen'],d['recorded']['bytes']),(4,5,65536))
  # All predictions AND physical memory are unchanged when only the oracle changes.
  self.assertEqual(base['sessions'][0]['passes'][0]['predictions'],result['sessions'][0]['passes'][0]['predictions'])
  self.assertEqual(base['sessions'][0]['traced_physical_bytes'],result['sessions'][0]['traced_physical_bytes'])
  (OUT/'negative-replay.json').write_text(json.dumps(result,indent=2)+'\n')
  EVIDENCE['wrong_expected_id']={'first_discrepancy':d,'valid_e2_crc':True,'all_predictions_unchanged':True,'physical_series_unchanged':True}
 def test_scan_counter_only_diagnostic_control(self):
  def edit(f):self.assertEqual(f[1],585);f[1]=513;return True
  path=mutate('counter-only-diagnostic-control',9,edit)
  result=replay.replay(path,True);self.assertTrue(result['all_comparisons_match'])
  EVIDENCE['counter_only_control']={'result':'MATCH after changing ONLY oracle GC_END.candidates 585->513; original remains discrepant'}
 def test_runtime_lru_mode_same_bank_result(self):
  result=replay.replay(FIXTURE,True,'runtime-f952')
  self.assertEqual(result['first_discrepancy']['seq'],2201)
  self.assertTrue(result['sessions'][0]['passes'][0]['victims_match'])
 def test_zero_byte_footer_is_not_production_sink_certification(self):
  with self.assertRaisesRegex(replay.ReplayError,'bank exception requires'):replay.replay(FIXTURE)
 def test_memory_only_destroy(self):
  items=[(2,0,(1,1,0x10000,4096,0,0,0)),(2,0,(2,2,0x20000,4096,0,0,0)),
   (10,0,(2,2)),(6,0,(1,3,8192,100000,200000,0,64,512)),
   (7,0,(1,1,1,0,0,bytes(3))),(8,0,(1,1,1,1,0,0,4096)),
   (7,0,(1,2,2,0,8,bytes(3))),(8,0,(1,2,2,0,8,0,4096)),
   (9,0,(1,2,2,bytes(3),1,4096,1,4096)),(3,3,(1,1,0,bytes(3),4096))]
  result=replay.replay(synthetic('delayed-destroy',items));self.assertTrue(result['all_comparisons_match'])
  mem=result['sessions'][0]['traced_physical_bytes'];g=result['sessions'][0]['passes'][0]
  self.assertEqual((g['live_bytes_at_begin'],g['live_bytes_at_end'],mem['final_live']),(8192,8192,4096))
  self.assertTrue(all(row['event']=='BUFFER_DESTROY' for row in mem['ledger'] if row['delta']<0))
 def test_join_not_physical_free(self):
  items=[(2,0,(1,1,0x10000,4096,0,0,0)),(10,0,(1,1)),
   (2,0,(2,2,0x10000,8192,0,0,0)),(5,0,(2,2,1,1,0x10000,8192,4096)),
   (3,2,(1,1,1,bytes(3),4096))]
  result=replay.replay(synthetic('fusion-delayed-release',items));mem=result['sessions'][0]['traced_physical_bytes']
  self.assertEqual((mem['peak'],mem['final_live']),(12288,8192))
  join=next(row for row in mem['ledger'] if row['event']=='JOIN_OVERLAP')
  self.assertEqual((join['delta'],join['live_bytes']),(0,12288))
 def test_quota_omissions_and_scan_limit(self):
  # Effective test config: quota 1, scan 2. Omission does not spend quota.
  items=[(2,0,(1,1,0x10000,4096,0,0,0)),(2,0,(2,2,0x20000,4096,0,0,0)),
   (2,0,(3,3,0x30000,4096,0,0,0)),(6,0,(1,3,12288,100000,200000,0,1,2)),
   (7,0,(1,1,1,0,1,bytes(3))),(8,0,(1,1,1,0,1,0,4096)),
   (7,0,(1,2,2,0,0,bytes(3))),(8,0,(1,2,2,1,0,0,4096)),
   (9,0,(1,2,0,bytes(3),1,4096,1,4096))]
  result=replay.replay(synthetic('quota-omission',items));self.assertTrue(result['all_comparisons_match'])
  self.assertEqual(result['sessions'][0]['passes'][0]['predicted_victims'],[(2,2,4096)])
 def test_recent_lru_not_visited(self):
  items=[(2,0,(1,1,0x10000,4096,0,0,0)),(2,0,(2,2,0x20000,4096,0,0,0)),
   (4,190,(2,2,190)),(6,200,(1,0,8192,1,100000,160,32,512)),
   (7,200,(1,1,1,0,0,bytes(3))),(8,200,(1,1,1,1,0,0,4096)),
   (9,200,(1,1,2,bytes(3),1,4096,0,0))]
  result=replay.replay(synthetic('age-gate',items));self.assertTrue(result['all_comparisons_match'])
  self.assertEqual(result['sessions'][0]['passes'][0]['eligible_lru'],[(1,1)])
 def test_missing_footer(self):
  path=OUT/'no-terminal.bin';path.write_bytes(FIXTURE.read_bytes()[:-176])
  with self.assertRaisesRegex(envelope.TraceError,'no terminal status'):replay.replay(path,True)
 def test_crc_rejection(self):
  data=bytearray(FIXTURE.read_bytes());data[180]^=1;path=OUT/'bad-crc.bin';path.write_bytes(data)
  with self.assertRaisesRegex(envelope.TraceError,'CRC mismatch'):replay.replay(path,True)
 def test_sequence_gap_valid_crc(self):
  data=FIXTURE.read_bytes();parts=[data[:128]];pos=128
  while pos<len(data):
   h=envelope.RECORD.unpack_from(data,pos);chunk=data[pos:pos+48+h[4]]
   if h[5]==2206:chunk=frame(chunk,seq=2207)
   parts.append(chunk);pos+=48+h[4]
  path=OUT/'sequence-gap-valid-crc.bin';path.write_bytes(b''.join(parts));list(envelope.iter_trace(path))
  with self.assertRaisesRegex(replay.ReplayError,'sequence gap'):replay.replay(path,True)
 def test_sessions_separate(self):
  path=OUT/'two-sessions.bin';path.write_bytes(FIXTURE.read_bytes()*2)
  self.assertEqual(len(replay.replay(path,True)['sessions']),2)

if __name__=='__main__':
 result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
 (OUT/'tests.json').write_text(json.dumps({'tests':result.testsRun,'successful':result.wasSuccessful(),
  'errors':len(result.errors),'failures':len(result.failures),'evidence':EVIDENCE},indent=2)+'\n')
 sys.exit(0 if result.wasSuccessful() else 1)
