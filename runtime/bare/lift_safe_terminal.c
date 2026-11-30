// SPDX-License-Identifier: GPL-2.0-or-later
#include "lift_safe_dispatch.h"
#if defined(LIFT_SAFE_DISPATCH) && LIFT_SAFE_DISPATCH
#include <stdio.h>
#include <inttypes.h>
/* Called by the control thread, not by a stopped or blocked guest producer.
 * The record is already immutable in host memory. No guest SP dereference. */
int lift_safe_terminal_publish(const LiftSafeState *s,FILE *out){
 if(!out || atomic_load_explicit(&s->fault_state,memory_order_acquire)!=2)return 0;
 const LiftSafeFrame *f=&s->fault;
 if(fprintf(out,"SAFE_DISPATCH target=%016"PRIx64" owner=%016"PRIx64" site=%016"PRIx64" guest_sp=%016"PRIx64" op=%"PRIu64" error=%"PRIu64" host_sp=%016"PRIx64" nzcv=%016"PRIx64" fpcr=%016"PRIx64" fpsr=%016"PRIx64" soft=%016"PRIx64"\n",f->target,f->owner,f->site,f->gpr[4],f->operation,f->error,f->host_sp,f->nzcv,f->fpcr,f->fpsr,f->soft_flags)<0)return 0;
 for(unsigned i=0;i<16;i++)if(fprintf(out,"SAFE_GPR %u %016"PRIx64"\n",i,f->gpr[i])<0)return 0;
 for(unsigned i=0;i<32;i++){if(fprintf(out,"SAFE_VEC %u ",i)<0)return 0;for(unsigned j=0;j<16;j++)if(fprintf(out,"%02x",f->vectors[i][j])<0)return 0;if(fputc('\n',out)==EOF)return 0;}
 return fflush(out)==0 && !ferror(out);
}

#endif /* LIFT_SAFE_DISPATCH */
