#include <assert.h>
#include <stdio.h>
extern int lift_savedata_set_root(const char *);
extern int t1943_preflight_savedata(void);
int main(int argc,char **argv) {
 assert(argc==2);assert(lift_savedata_set_root(argv[1])==0);
 int rc=t1943_preflight_savedata();printf("T1943_ENUM_TEST rc=%d\n",rc);return rc?1:0;
}
