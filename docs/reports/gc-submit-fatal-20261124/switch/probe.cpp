#include "t8_gc_request.h"
static bool persist(const char*,size_t) { return true; }
extern "C" bool probe(uint64_t submit) {
 auto source=[](uint32_t ordinal){return T8::GcTrace::Source{0,ordinal,1,2,65536,65536};};
 T8::GcTrace::Scope request(submit,65536,131072,65536,131072,1,source);
 bool result=T8::GcTrace::persist_context(persist);
 request.complete(2,3,0);
 return result;
}
