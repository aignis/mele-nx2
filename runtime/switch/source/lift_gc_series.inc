/* SPDX-License-Identifier: GPL-2.0-or-later */
/* Called only by the serialized profile sampler, after every other append. */
static int gc_submit_metrics(char *out,size_t cap,size_t *used) {
    static int seen;
    static uint64_t previous_submit;
    LiftGcSubmitSample g={0};
    const uint64_t begin=profile_now_ns();
    const int rc=lift_vc_gc_submit_snapshot(&g);
    const uint64_t read_ns=profile_now_ns()-begin;
    if(rc==0)return append(out,cap,used," GC_SUBMIT state=absent read_ns=%llu",(unsigned long long)read_ns);
    if(rc==-2)return append(out,cap,used," GC_SUBMIT state=busy read_ns=%llu",(unsigned long long)read_ns);
    if(rc!=1 || g.version!=LIFT_GC_SUBMIT_VERSION || g.size!=sizeof(g))
        return append(out,cap,used," GC_SUBMIT state=invalid rc=%d version=%u size=%u read_ns=%llu",rc,g.version,g.size,(unsigned long long)read_ns);
    if(seen && g.submit==previous_submit)
        return append(out,cap,used," GC_SUBMIT state=valid fresh=0 submit=%llu read_ns=%llu",(unsigned long long)g.submit,(unsigned long long)read_ns);
    const int reset=seen && g.submit<previous_submit;
    const uint64_t skipped=!seen?g.submit:(!reset && g.submit>previous_submit?g.submit-previous_submit-1:0);
    if(!append(out,cap,used," GC_SUBMIT state=valid fresh=1 submit=%llu sample_tick_ns=%llu read_ns=%llu skipped=%llu reset=%d age_submit=%llu age_period=%llu age_threshold=%llu eligible_clean_bytes=%llu eligible_clean_count=%llu evicted_logical_bytes=%llu evicted_count=%llu omitted_bytes=%llu omitted_count=%llu dma_first_marks=%llu dma_first_mark_bytes=%llu",(unsigned long long)g.submit,(unsigned long long)begin,(unsigned long long)read_ns,(unsigned long long)skipped,reset,(unsigned long long)g.age_sample_submit,(unsigned long long)g.age_period_submits,(unsigned long long)g.age_threshold,(unsigned long long)g.eligible_clean_bytes,(unsigned long long)g.eligible_clean_count,(unsigned long long)g.evicted_bytes,(unsigned long long)g.evicted_count,(unsigned long long)g.omitted_bytes,(unsigned long long)g.omitted_count,(unsigned long long)g.dma_marked_count,(unsigned long long)g.dma_marked_bytes))return 0;
    for(unsigned i=0;i<LIFT_GC_AGE_BUCKETS;i++)
        if(!append(out,cap,used," age_bytes_%u=%llu",i,(unsigned long long)g.age_bytes[i]))return 0;
    for(unsigned i=0;i<LIFT_GC_REASONS;i++)
        if(!append(out,cap,used," omitted_reason_bytes_%u=%llu",i,(unsigned long long)g.omitted_reason_bytes[i]))return 0;
    seen=1;previous_submit=g.submit;
    return 1;
}
