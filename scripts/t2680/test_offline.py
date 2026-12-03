from pathlib import Path
import tempfile
from verify import protocol
with tempfile.TemporaryDirectory() as d:
 p=Path(d);mark='OVERLAY MARK tramo=1 ts=1000000000000\n';(p/'overlay.log').write_text(mark)
 rows=['GFX_DIAG enabled',mark]
 for i in range(21):
  rows.append('build=a run=b tick='+str(1000000+i*5000)+' SAMPLER seq='+str(i+1)+' valid=1 frames='+str(100+i*100)+' clk_cpu_mhz=998 clk_gpu_mhz=1007 clk_emc_mhz=3200 errno=0 snapshot_busy=0 snapshot_error=0 final=0 T63 tick=3')
 (p/'t8-telemetry.log').write_text('\n'.join(rows));r=protocol(p);assert r['protocol_correct'] and len(r['mark_events'])==1 and len(r['windows'])==3
 (p/'overlay.log').write_text(mark+'OVERLAY MARK tramo=2 ts=1001000000000\n');assert not protocol(p)['protocol_correct']
 (p/'overlay.log').write_text(mark);(p/'t8-telemetry.log').write_text('\n'.join(rows[:-3]));assert not protocol(p)['protocol_correct']
print('PASS fixed windows, identical mark deduplication, ambiguous mark rejection, insufficient95s coverage rejection, header tick; no comparison')
