
int main(){
 lift_instrumentation_set(1);t537_work(0);t537_allocate(10,0,0,1);t33_submit(1,0);assert(vma_calls==0 && t33_seq==0 && alloc_seq==0);
 t537_bink_handle(3,1);assert(t537_bink_active());t537_bink_handle(3,0);assert(!t537_bink_active());
 t33_fatal("light-test",-7);assert(fatal_text.find("history_status=not_collected")!=std::string::npos && fatal_text.find("operation=light-test result=-7")!=std::string::npos);
 lift_instrumentation_set(0);t537_work(0);t537_allocate(10,0,0,1);t33_submit(2,0);assert(vma_calls==1 && t33_seq==1 && alloc_seq==1 && t33_rows[0].draws==1);
 lift_instrumentation_set(1);t537_work(0);t537_allocate(20,0,0,1);t33_submit(3,0);assert(vma_calls==1);
 lift_instrumentation_set(0);t33_submit(4,0);assert(t33_seq==1 && alloc_seq==0 && t33_rows[0].draws==0 && vma_calls==2);
 t33_dump_state=0;t33_fatal("full-test",-9);assert(fatal_text.find("history_status=current_generation")!=std::string::npos && fatal_text.find("operation=full-test result=-9")!=std::string::npos);
 puts("PASS actual T33 skips light histories/VMA, preserves Bink gate, resets resumed history, fatal retained and omitted history labeled");}
