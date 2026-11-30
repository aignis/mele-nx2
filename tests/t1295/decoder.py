"""Offline partial logical occupancy, including waits. Python 3, standard library.
Usage: python analyze.py CAPTURE --out NEW_DIRECTORY [--synthetic]
Reference metadata is external context, never proof of capture executable identity.
Framing derived from reference/original_decode.py; no resynchronization after damage.
"""
import argparse
import csv
import hashlib
import json
import struct
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIELDS = "magic version record_size depth capacity hz owner guest_ns start_ns duration_ns actual_start_ns end_ns ticks missed count lost state reason".split()
SAMPLE = "ns thread fiber generation function depth coverage lost overflows".split()
STATES = {1:"VALID",2:"UNROOTED",4:"EXIT",8:"OVERFLOW",16:"MISMATCH",32:"HLE",64:"BUSY",128:"INACTIVE",256:"PENDING"}
IMMUTABLE = FIELDS[:10]

def meta(b, pos):
    return dict(zip(FIELDS, struct.unpack_from('<18Q', b, pos)))

def supported(h):
    return h['magic'] == 0x32314650 and h['version'] == 2 and h['record_size'] == 72 and h['depth'] > 0 and h['capacity'] > 0 and h['hz'] > 0

def analyze(b, synthetic=False):
    errors=[]; rows=[]; footer=None; h=None; pos=0; blocks=0
    if len(b) < 144:
        errors.append('missing_or_torn_header')
    else:
        h=meta(b,0)
        if not supported(h): errors.append('unsupported_header')
        else:
            pos=144
            while pos < len(b):
                if len(b)-pos >= 8 and struct.unpack_from('<Q',b,pos)[0] == 0x32314650:
                    if len(b)-pos != 144: errors.append('torn_footer_or_trailing_bytes')
                    else: footer=meta(b,pos);pos+=144
                    break
                if len(b)-pos < 32:
                    errors.append('torn_block_header');break
                magic,index,count,size=struct.unpack_from('<4Q',b,pos)
                if magic != 0x424b4650 or index != len(rows) or not 1 <= count <= 64 or size != 72 or len(rows)+count > h['capacity']:
                    errors.append('invalid_block_header');break
                end=pos+32+count*size
                if end+8 > len(b): errors.append('uncommitted_torn_block');break
                if struct.unpack_from('<Q',b,end)[0] != 0x454e4650:
                    errors.append('missing_commit_marker');break
                rows.extend(dict(zip(SAMPLE,v)) for v in struct.iter_unpack('<9Q',b[pos+32:end]))
                blocks+=1;pos=end+8
    footer_errors=[]
    if footer:
        if not supported(footer) or any(footer[k] != h[k] for k in IMMUTABLE): footer_errors.append('footer_configuration_mismatch')
        if footer['count'] != len(rows): footer_errors.append('footer_record_count_mismatch')
        if footer['state'] not in (3,4,5) or footer['reason'] > 5: footer_errors.append('invalid_terminal_state_or_reason')
        if footer['state']==3:
            if footer['reason'] or footer['lost']: footer_errors.append('inconsistent_complete_state')
            if footer['ticks'] < len(set(r['ns'] for r in rows)): footer_errors.append('insufficient_ticks')
            if rows and not footer['actual_start_ns']: footer_errors.append('missing_actual_start')
            if footer['end_ns'] < h['start_ns']+h['duration_ns']: footer_errors.append('premature_complete')
        if footer['actual_start_ns'] and not h['start_ns'] <= footer['actual_start_ns'] <= footer['end_ns']: footer_errors.append('invalid_window')
        if any(r['ns'] > footer['end_ns'] for r in rows): footer_errors.append('sample_after_end')
    valid_footer=bool(footer and not footer_errors)
    invalid=Counter(); states=Counter(); guests=Counter(); attributed=0
    previous=None
    for row in rows:
        state=STATES.get(row['coverage'],'UNKNOWN_'+str(row['coverage'])); states[state]+=1
        issues=[]
        if row['coverage'] not in STATES: issues.append('unknown_coverage')
        if row['depth'] > h['depth']: issues.append('depth_out_of_range')
        if not 1 <= row['fiber'] <= 64 or not row['generation']: issues.append('invalid_fiber_or_generation')
        if h['owner'] and row['thread'] != h['owner']: issues.append('unexpected_owner')
        if row['ns'] < h['start_ns'] or row['ns'] >= h['start_ns']+h['duration_ns']: issues.append('sample_outside_window')
        if previous is not None and row['ns'] < previous: issues.append('timestamp_regression')
        previous=row['ns']
        if row['coverage']==1 and (not row['function'] or not row['depth']): issues.append('invalid_valid_state')
        if row['coverage']!=1 and row['function']: issues.append('address_in_unattributable_state')
        invalid.update(issues);row['state']=state;row['issues']=issues
        row['attributed']=row['coverage']==1 and not issues
        if row['attributed']: guests[row['function']]+=1;attributed+=1
    loss_values=[r['lost'] for r in rows]
    loss_observed=max(loss_values+[footer['lost'] if valid_footer else 0],default=0)
    if any(r['lost'] for r in rows) and valid_footer and footer['lost'] < max(r['lost'] for r in rows):
        invalid['lost_counter_regression']+=1
    complete=bool(valid_footer and footer['state']==3 and not errors and not invalid and not loss_observed)
    cut=not valid_footer or bool(errors)
    status='complete' if complete else 'cut' if cut else 'loss' if loss_observed else 'partial'
    times=[r['ns'] for r in rows];unique=len(set(times));span=max(times)-min(times) if times else None
    missing=['capture_build_hash','full_guest_coverage','executed_cpu_time','BUSY_and_PENDING_attribution']
    if not valid_footer: missing+=['final_ticks','final_missed','final_lost','actual_capture_end','final_record_count']
    final=footer if valid_footer else None
    config=json.loads((HERE/'reference/configuration.json').read_text())
    comparisons={} if not h or not supported(h) else {k:{'captured':h[k],'reference':v,'matches':h[k]==v} for k,v in dict(hz=config['hz'],depth=config['depth'],capacity=config['records'],duration_ns=config['duration_seconds']*10**9).items()}
    if h and supported(h): comparisons['delay_ns']={'captured':h['start_ns']-h['guest_ns'],'reference':config['delay_seconds']*10**9,'matches':h['start_ns']-h['guest_ns']==config['delay_seconds']*10**9}
    return dict(schema_version=1,label='Ocupaci?n l?gica parcial, incluidas esperas; sin CPU por funci?n ni cobertura completa',synthetic=synthetic,
        capture_sha256=hashlib.sha256(b).hexdigest(),capture_bytes=len(b),configuration=h,footer=footer,footer_valid=valid_footer,
        reference_identity=json.loads((HERE/'reference/identity.json').read_text()),capture_identity={'build_hash':None,'owner':h['owner'] if h else None},reference_configuration_comparison=comparisons,
        status=status,complete=complete,partial=not complete,cut=cut,loss_observed=bool(loss_observed),lost_counter_observed_lower_bound=loss_observed,
        final_lost=final['lost'] if final else None,errors=errors+footer_errors,
        committed_blocks=blocks,committed_records=len(rows),parsed_prefix_bytes=pos,unparsed_bytes=len(b)-pos,
        denominators={'committed_records':len(rows),'attributed_records':attributed,'unattributed_records':len(rows)-attributed,'unique_sample_timestamps':unique,'final_ticks':final['ticks'] if final else None,'final_missed':final['missed'] if final else None,'note':'Records may include several fibers per tick; valid-record denominator excludes uncovered states. No CPU percentages.'},
        timing={'requested_duration_ns':h['duration_ns'] if h else None,'closed_observed_duration_ns':final['end_ns']-final['actual_start_ns'] if final and final['actual_start_ns'] else None,'committed_sample_span_ns':span,'first_sample_ns':min(times) if times else None,'last_sample_ns':max(times) if times else None,'configured_hz':h['hz'] if h else None,'observed_distinct_timestamp_intervals_hz':(unique-1)*1e9/span if span else None,'note':'Observed timestamp rate is not CPU frequency; sample span is not a closed capture duration.'},
        coverage=dict(sorted(states.items())),unattributable_states={k:v for k,v in sorted(states.items()) if k!='VALID'},invalid_records=sum(bool(r['issues']) for r in rows),invalid_states=dict(invalid),
        guest_addresses=[{'guest_address':hex(fn),'samples':n,'committed_record_denominator':len(rows),'attributed_record_denominator':attributed} for fn,n in sorted(guests.items(),key=lambda kv:(-kv[1],kv[0]))],missing_data=missing,
        limitations=['Only committed prefix recovered; no scan past malformed framing.','ABI has no checksum: framing cannot detect all payload corruption.','Build identity is external and cannot be bound to this capture.','Owner is a native TLS token, not a stable OS thread id.'],samples=rows)

def write_report(report,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    (out/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    def csvfile(name,fields,rows):
        with (out/name).open('w',newline='',encoding='utf-8') as f:
            w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
    csvfile('guest-addresses.csv',['guest_address','samples','committed_record_denominator','attributed_record_denominator'],report['guest_addresses'])
    csvfile('coverage.csv',['state','records','committed_record_denominator'],[dict(state=k,records=v,committed_record_denominator=report['committed_records']) for k,v in report['coverage'].items()])
    csvfile('samples.csv',SAMPLE+['state','issues','attributed'],[dict(r,issues=';'.join(r['issues']),function=hex(r['function'])) for r in report['samples']])
    flat=[]
    def flatten(prefix,obj):
        if isinstance(obj,dict):
            for k,v in obj.items(): flatten(prefix+'.'+k if prefix else k,v)
        else: flat.append(dict(field=prefix,value='MISSING' if obj is None else json.dumps(obj,ensure_ascii=False)))
    flatten('',{k:v for k,v in report.items() if k not in ('samples','guest_addresses')})
    csvfile('summary.csv',['field','value'],flat)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('capture',type=Path);p.add_argument('--out',required=True,type=Path);p.add_argument('--synthetic',action='store_true');a=p.parse_args()
    b=a.capture.read_bytes();digest=hashlib.sha256(b).hexdigest()
    known=json.loads((HERE/'fixtures/manifest.json').read_text())
    synthetic=a.synthetic or any(r['sha256']==digest for r in known)
    report=analyze(b,synthetic);report['source_path']=str(a.capture.resolve());write_report(report,a.out)
    print(json.dumps({k:report[k] for k in ['status','synthetic','committed_records','footer_valid']}))

if __name__=='__main__': main()
