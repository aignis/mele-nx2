"""Transform the preserved native harness; never alter video_core or guest addresses."""
from pathlib import Path
import re
HERE=Path(__file__).resolve().parent

def apply(harness,root):
    # Check the Switch shim contract against the preserved f952 address-space source.
    shim=(root/'renderer/switch_videocore/include/core/memory.h').read_text()
    upstream=(harness.parent/'upstream/src/core/address_space.cpp').read_text()
    managed=int(re.search(r'ManagedMinimum=(0x[0-9a-fA-F]+)',shim)[1],16)
    native=int(re.search(r'SYSTEM_MANAGED_MIN = (0x[0-9a-fA-F]+)',upstream)[1],16)
    assert managed==native, 'ManagedMinimum differs from native video_core'
    p=harness/'main.cpp';s=p.read_text()
    assert 'T850_MAP_PLAN' not in s,'already transformed'
    # T772's generated source had moved reservation earlier; retain that change
    # when rebuilding from the pinned original source, too.
    load='std::ifstream file(argv[1]);nlohmann::json m;file>>m;Me1::Capture cap(m.at("capture"));'
    memory='t800_va("before_Memory_Instance"); auto* memory=Core::Memory::Instance(); t800_va("after_Memory_Instance");'
    if 'address");'+load in s:
        s=s.replace(load,'').replace(memory,'')
        anchor='  auto* controls='
        assert anchor in s
        s=s.replace(anchor,'  '+memory+'\n  '+load+'\n'+anchor)
    start=s.index('  struct Region');end=s.index('  const auto& info=',start)
    snippet=(HERE/'t850_ranges.inc').read_text()
    s=s[:start]+snippet+s[end:]
    s=f'static constexpr unsigned long long T850ManagedMinimum=0x{managed:x}ULL;\n'+s
    s=s.replace('trace("register_buffers",lift_vc_register_buffers', 'require_mapped(target,u64(attr.pitch)*attr.height*4,"register_buffers target");\n  trace("register_buffers",lift_vc_register_buffers')
    p.write_text(s)

if __name__=='__main__':
    root=HERE.parents[1]
    apply(root/'out/t772/harness',root)
