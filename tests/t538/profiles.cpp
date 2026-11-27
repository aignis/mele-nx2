#define T8_CACHE_IO_TEST
#include "t8_cache_io.h"
#include "t521_vkpc_save.h"
#include <cassert>
static const char* build="t538-A";
static bool fail_write=false;
extern "C" const char* lift_session_build(){return build;}
namespace T8::Cache {bool Fail(const char* stage){return fail_write && !strcmp(stage,"write");}int Rename(const char*a,const char*b){return rename(a,b);}}
int main(int argc,char**argv){assert(argc==2);using namespace T8::Cache;std::filesystem::path root=argv[1];unsigned profile=123;build=nullptr;assert(SelectProfile(root,&profile,sizeof profile).empty());assert(profile_status==ProfileStatus::MissingBuild);build="t538-A";assert(SelectProfile(root,nullptr,0).empty());assert(profile_status==ProfileStatus::MissingProfile);fail_write=true;assert(SelectProfile(root,&profile,sizeof profile).empty());assert(profile_status==ProfileStatus::ProfileWrite);fail_write=false;auto a=SelectProfile(root,&profile,sizeof profile);assert(!a.empty());assert(a.filename()=="generation-1");assert(SelectProfile(root,&profile,sizeof profile)==a);build="t538-B";auto b=SelectProfile(root,&profile,sizeof profile);assert(b!=a && !b.empty());T521::Skip(T521::Reason::EmptyDirectory);T521::Skip(T521::Reason::Interval);T521::Skip(T521::Reason::WriteError);assert(T521::first_skip==T521::Reason::EmptyDirectory && T521::last_skip==T521::Reason::WriteError);assert(T521::skip_counts[1]==1 && T521::skip_counts[3]==1 && T521::skip_counts[4]==1);}
