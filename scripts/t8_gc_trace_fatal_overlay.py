"""Bind E3 context to the existing E2 preopened fatal journal; no descriptor owner."""
from pathlib import Path

def apply(root: Path):
    p = root / "include/t8_buffer_fatal_diag.cpp"
    text = p.read_text()
    anchor = '#include "t8_buffer_fatal_diag.h"'
    assert text.count(anchor) == 1
    text = text.replace(anchor, anchor + '\n#ifdef T8_GC_PREVENTIVE\n#include "t8_gc_request.h"\n#endif')
    anchor = '    std::abort();'
    assert text.count(anchor) == 1
    text = text.replace(anchor, """#ifdef T8_GC_PREVENTIVE
    // Same preopened fatal writer, each context line fsync'ed before SIGABRT.
    // Context does not depend on trace admission, queue drainage or session quota.
    if (buffer_fatal_fd >= 0) (void)T8::GcTrace::persist_context(persist_fatal);
    if (T8::GcTrace::current_context()) {
        const auto& c = *T8::GcTrace::current_context();
        T8::GcTrace::Result failed{c.request.request, 0, 0, result};
        (void)lift_session_trace_emit(13, c.submit, 0, &failed, sizeof failed);
    }
    (void)lift_session_trace_flush(0, 1);
#endif
""" + anchor)
    p.write_text(text)
