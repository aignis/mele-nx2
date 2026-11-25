#!/usr/bin/env python3
from pathlib import Path
import json,sys
path=Path(sys.argv[1]) if len(sys.argv)>1 and sys.argv[1] else None
if path is None or not path.is_file():raise SystemExit("T40_NATIVE2_BLOCKED: store coverage manifest required; pending host writer scePadGetControllerInformation guest output under IO4")
m=json.loads(path.read_text())
if not m.get('host_writers_complete'):raise SystemExit('T40_NATIVE2_BLOCKED: '+m.get('pending_writer','host/async writers not certified'))
if not m.get('ordinary_non_sp_stores') or not m.get('runtime_guest_stack_writer'):raise SystemExit('T40_NATIVE2_BLOCKED: corpus/runtime writer coverage missing')
raise SystemExit('T40_NATIVE2_BLOCKED: final object/host-writer certification is not closed in this cut')
