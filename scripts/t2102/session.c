#include "lift_session.h"
#include <assert.h>
#include <errno.h>
#include <string.h>
#include <stdio.h>
int main(int argc,char**argv){char out[512];
 assert(lift_session_path(out,sizeof out,"relative.log") && !strcmp(out,"relative.log"));
 assert(lift_session_path(out,sizeof out,"/tmp/absolute.log") && !strcmp(out,"/tmp/absolute.log"));
 errno=0;assert(!lift_session_path(out,3,"long") && errno==ENAMETOOLONG);
 errno=0;assert(!lift_session_path(0,3,"x") && errno==EINVAL);
 errno=0;assert(!lift_session_path(out,0,"x") && errno==EINVAL);
 errno=0;assert(!lift_session_path(out,sizeof out,0) && errno==EINVAL);
 #ifdef T2102_UNRESERVED
 puts("PASS_UNRESERVED_SESSION_PATH_ROUTES_TRUNCATION_ERRORS");return 0;
 #endif
 assert(argc==2);assert(lift_session_reserve(argv[1],"21022102210221022102210221022102",11,12));
 assert(lift_session_path(out,sizeof out,"/ignored/prefix/file.log"));assert(strstr(out,lift_session_directory())==out && strstr(out,"/file.log"));
 errno=0;assert(!lift_session_path(out,sizeof out,"..") && errno==EINVAL);
 errno=0;assert(!lift_session_path(out,sizeof out,"dir/") && errno==EINVAL);
 errno=0;assert(!lift_session_path(out,3,"file.log") && errno==ENAMETOOLONG);
 puts("PASS_EXISTING_SESSION_PATH_LINK_ROUTES_TRUNCATION_ERRORS");
}
