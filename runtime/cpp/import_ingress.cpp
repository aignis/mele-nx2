// SPDX-License-Identifier: GPL-3.0-or-later
#include "import_ingress.h"
extern "C" {
#include "import_map.h"
void host_shim_hit(const void *,uint64_t,LiftHleCall *);
}
namespace lift_cpp {
static const SyntheticImport *synthetic;static size_t synthetic_count;
void bind_synthetic_imports(const SyntheticImport *p,size_t n){synthetic=p;synthetic_count=n;}
static const SyntheticImport *find_synthetic(uint64_t pc){for(size_t i=0;i<synthetic_count;i++)if(synthetic[i].pc==pc)return synthetic+i;return nullptr;}
bool resolve_import(uint64_t pc,Route &route){
 const Me1Import *imp=me1_import_by_entry(pc);
 if(!imp){const auto *s=find_synthetic(pc);if(!s)return false;
 if(!s->name || !s->shim)Executor::reject("unresolved synthetic import",pc);
 route={s->name,pc,0};return true;}
 if(imp->binding!=ME1_IMPORT_NAMED || !imp->resolved_name)
  Executor::reject("unresolved real import",pc);
 route={imp->resolved_name,pc,imp->symbol};return true;
}
uint64_t dispatch_import(Executor &,const Route &route,const uint64_t *args,LiftHleResult &out){
 Route actual{};
 if(!resolve_import(route.site,actual) || actual.operation!=route.operation || strcmp(actual.name,route.name))
  Executor::reject("import route changed",route.site);
 LiftHleCall frame{};memcpy(frame.args,args,sizeof frame.args);
 // With no shim pointer, production resolve_name uses the real guest PC map.
 const auto *s=find_synthetic(route.site);
 host_shim_hit(s?(const void *)s->shim:nullptr,route.site,&frame);
 out=frame.result;return frame.result.value;
}
void capture_import(FILE *file,const Route &r,const LiftHleCall &call,const uint8_t *arena,size_t size,bool entering){
 const uint64_t rsp=call.args[7];
 if(rsp>size || size-rsp<8)Executor::reject("capture import stack",rsp);
 uint64_t resume;memcpy(&resume,arena+rsp,8);
 fprintf(file,"{\"event\":\"%s\",\"pc\":\"%016llx\",\"resume\":\"%016llx\",\"args\":[",entering?"import-enter":"import-return",(unsigned long long)r.site,(unsigned long long)resume);
 for(unsigned i=0;i<38;i++)fprintf(file,"%s\"%016llx\"",i?",":"",(unsigned long long)call.args[i]);
 fprintf(file,"],\"value\":\"%016llx\",\"fp_set\":%llu,\"fp_bits\":\"%016llx\"}\n",(unsigned long long)call.result.value,(unsigned long long)call.result.fp_set,(unsigned long long)call.result.fp_bits);
 fflush(file);
}
}
