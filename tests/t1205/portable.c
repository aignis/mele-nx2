#include "profiler.h"
void fixture_sample(void);
void fixture_run(void){pf_event(PF_ENTER,0x100,1000);pf_event(PF_ENTER,0x200,900);fixture_sample();pf_event(PF_RETURN,0x200,900);pf_event(PF_RETURN,0x100,1000);}

void fixture_escape(void);
void fixture_nonlocal(void) __asm__("_fn_0x500");
void fixture_nonlocal(void){pf_event(PF_UNKNOWN,0,0);fixture_escape();}

void fixture_raw_indirect(void) __asm__("_fn_0x600");
void fixture_raw_indirect(void){pf_event(PF_UNKNOWN,0,0);fixture_sample();}
