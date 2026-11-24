#!/usr/bin/env python3
"""Additive E3 coverage fields, little endian, transport unchanged (kinds 16..23)."""
import struct,json,sys
from read_gc_trace import iter_trace
LAYOUTS={
16:('<IQQQIQQQI','id generation gc_id retire_submit cause allocation_bytes block_bytes memory dedicated'),
17:('<5Q9I','image allocation allocation_bytes block_bytes memory usage width height depth levels layers samples format dedicated'),
18:('<5Q9I','image allocation allocation_bytes block_bytes memory usage width height depth levels layers samples format dedicated'),
19:('<4Q4I','uid image address guest_bytes phase roles usage cause'),
20:('<Q4I','pipeline phase compute uses_dma stages'),
21:('<4Q2I','exposure pipeline ranges requested_bytes phase uses_dma'),
22:('<12Q','sample_submit threshold bytes_0_31 bytes_32_79 bytes_80_159 bytes_160_319 bytes_320_plus count_0_31 count_32_79 count_80_159 count_160_319 count_320_plus'),
23:('<QQIQQI','exposure pipeline id generation bytes first')}
def decode(r):
 layout=LAYOUTS.get(r.get('kind'))
 if not layout:return None
 fmt,names=layout;return dict(zip(names.split(),struct.unpack(fmt,r['payload'])))
if __name__=='__main__':
 for r in iter_trace(sys.argv[1]):
  data=decode(r)
  if data is not None:print(json.dumps(dict(kind=r['kind'],seq=r['seq'],observed_submit=r['submit'],**data)))
