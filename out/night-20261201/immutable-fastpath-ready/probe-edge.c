#include <stdint.h>
typedef struct{uint64_t key;void(*fn)(void);} Row;
const Row recomp_dispatch_rows[]={{0x20,0}};
const uint32_t recomp_dispatch_index[262144]={[203708]=1};
#include <stdio.h>
extern unsigned long probe_edge(uint64_t);
int main(void){ if(probe_edge(0x20)!=0){puts("NULL_REJECTION_MUTANT_DETECTED");return 23;} if(probe_edge(0x21)!=0)return 24; puts("NULL_REJECTION_EDGE_PASS");return 0;}
