"""Join T3332 original artifact contract only to the same native endpoint witnesses."""
import json
from pathlib import Path
def integrate(spec,result,module,require):
 result['presentation_cut_coverage']=False;result['scene_coverage']=False
 if 'renderer_evidence'not in spec:
  result['issues'].append('missing renderer_evidence producer contract');return
 try:
  evidence=spec['renderer_evidence'];expected={k:spec[k]for k in ('build','run','marker','phase','epoch','generation')};require(evidence['identity']==expected,'foreign renderer phase identity')
  native=[r for l in Path(spec['joint_trace']).read_text().splitlines()if (r:=json.loads(l)).get('kind')=='common_endpoint']
  witness=[r for l in Path(evidence['cuts']['path']).read_text().splitlines()if (r:=json.loads(l)).get('kind')=='common_endpoint']
  require([(r['cut'],r['endpoint'])for r in native]==[(r['cut'],r['endpoint'])for r in witness],'renderer/native endpoint mismatch')
  report=module('t3332').read(evidence);result['renderer_report']=report
  require(report['evidence_valid'],'renderer originals: '+str(report['issues']))
  result['presentation_cut_coverage']=True;result['scene_coverage']=report['scene_coverage'];result['issues'].append('scene_ready and physical camera/save identity unaccredited')
 except (ValueError,KeyError,TypeError,OSError)as e:result['issues'].append('renderer contract: '+str(e))
