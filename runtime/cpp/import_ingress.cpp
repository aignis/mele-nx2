// SPDX-License-Identifier: GPL-3.0-or-later
#include "import_ingress.h"
extern "C" {
#include "import_map.h"
void host_shim_hit(const void *,uint64_t,LiftHleCall *);
}
namespace lift_cpp {
bool resolve_import(uint64_t pc,Route &route){
 const Me1Import *imp=me1_import_by_entry(pc);
 if(!imp)return false;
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
 host_shim_hit(nullptr,route.site,&frame);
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
