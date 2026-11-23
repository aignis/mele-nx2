#!/usr/bin/env python3
import argparse,re,sys
from pathlib import Path

def fields(line):
 return {k:v for k,v in re.findall(r'([A-Za-z_]+)=([^\s]+)',line)}
def validate(text,expected):
 lines=text.splitlines()
 if len(lines)!=5 or not lines[0].startswith('ID ') or not lines[1].startswith('THREAD ') or not lines[2].startswith('CASE positive ') or not lines[3].startswith('CASE invalid_handle ') or lines[4]!='COMPLETE PASS in_range=1': raise ValueError('missing or duplicate records')
 if lines[0].split()[1]!=expected:raise ValueError('identity')
 hdr=fields(lines[0]);t=fields(lines[1]);a=fields(lines[2]);b=fields(lines[3]);num=lambda x:int(x,0)
 if num(hdr['tick_hz'])<=0 or any(num(t[k]) for k in ('create','start','join','close')):raise ValueError('thread or clock')
 for s in (a,b):
  if s['pause_ok']!='1' or num(s['pause']) or num(s['resume_last']) or int(s['attempts'])<1 or s['progress']!='1' or int(s['after'])<=int(s['paused']):raise ValueError('pause or resume or progress')
  ticks=[int(x) for x in s['ticks'].split(',')]
  if len(ticks)!=6 or ticks!=sorted(ticks):raise ValueError('ticks')
 if num(a['dump']) or a['pc_valid']!='1' or not num(hdr['loop_begin'])<=num(a['pc'])<num(hdr['loop_end']):raise ValueError('positive PC')
 if not num(b['dump']) or b['pc_valid']!='0' or num(b['pc'])!=0:raise ValueError('negative stale PC or unexpected success')
 return 'THREADCTX_REPORT_PASS'
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('report',type=Path);ap.add_argument('--build-id',required=True);a=ap.parse_args()
 try:print(validate(a.report.read_text(),a.build_id))
 except (ValueError,KeyError,UnicodeError) as e:sys.exit('THREADCTX_REPORT_FAIL '+str(e))
