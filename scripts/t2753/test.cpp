#include "submit_lifetime.h"
#include <cassert>
#include <initializer_list>
int main(){for(int result:{0,-1})for(bool journal:{false,true})for(bool timeout:{false,true}){
 bool submitted=false,pending=false,complete=false;
 bool ok=ProbeLifetime::Submitted(result,submitted,pending,[&](int rc){assert(rc==result);assert(submitted==(result==0));assert(pending==(result==0));return journal&&rc==0;});
 assert(ok==(journal&&result==0));
 if(ok&&!timeout){complete=true;pending=false;}
 bool resources_destroyed=false,device_destroyed=false,instance_destroyed=false;
 if(!ProbeLifetime::Retain(submitted,complete))resources_destroyed=true;
 if(!pending){device_destroyed=true;instance_destroyed=true;}
 if(result==0&&(!journal||timeout)){assert(!resources_destroyed&&!device_destroyed&&!instance_destroyed);assert(pending);}
 else {assert(resources_destroyed&&device_destroyed&&instance_destroyed);}
 } }
