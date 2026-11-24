#!/usr/bin/env python3
"""Decode E3 v3 additive events; transport/CRC/terminal checks remain E2-owned."""
import json,struct,sys
from read_gc_trace import iter_trace
NAMES="submit age_sample_submit age_period_submits age_threshold".split()
def decode(record):
 kind=record["kind"];payload=record["payload"]
 if kind==11:
  return dict(zip("request address requested final_address final_size sources origin".split(),struct.unpack("<5Q2I",payload)))
 if kind==12:
  return dict(zip("request ordinal id generation address size".split(),struct.unpack("<QIIQQQ",payload)))
 if kind==13:
  return dict(zip("request id generation result".split(),struct.unpack("<QIQi",payload)))
 if kind==14:
  fields=struct.unpack("<II23Q",payload)
  if fields[:2]!=(1,192):raise ValueError("unknown submit sample ABI")
  q=fields[2:]
  out=dict(zip(NAMES,q[:4]));out.update(version=fields[0],size=fields[1],age_bytes=list(q[4:9]),eligible_clean_bytes=q[9],eligible_clean_count=q[10],evicted_bytes=q[11],evicted_count=q[12],omitted_bytes=q[13],omitted_count=q[14],omitted_reason_bytes=list(q[15:21]),dma_marked_count=q[21],dma_marked_bytes=q[22])
  return out
 return None
if __name__=="__main__":
 for r in iter_trace(sys.argv[1]):
  if "kind" not in r:continue
  data=decode(r)
  if data is not None:print(json.dumps(dict(kind=r["kind"],seq=r["seq"],envelope_submit=r["submit"],**data)))
