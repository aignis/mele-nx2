#include <stdio.h>
#include <stdlib.h>
unsigned pf_enabled;
void pf_event(void){abort();}
extern int test_bridge(void);
int main(void){int rc=test_bridge();puts(rc?"FAIL bridge OFF ABI":"PASS bridge OFF ABI: inline16 LR SP NZCV x16 x17 q0 q31");return rc;}
