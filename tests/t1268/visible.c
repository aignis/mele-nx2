#include <assert.h>
#include <stdio.h>
#include <string.h>
int lift_overlay_cpu_metrics_line(char *,size_t,unsigned);
int main(void){char row[128],screen[256];for(unsigned on=0;on<2;on++){lift_overlay_cpu_metrics_line(row,sizeof row,on);snprintf(screen,sizeof screen,"\n%c %s",'>',row);assert(strcmp(screen,on?"\n> Métricas CPU < ON >":"\n> Métricas CPU < OFF >")==0);puts(screen);}return 0;}
