typedef void (*Fn)(void);
struct Row { int load,n,sign,bits,rd; Fn fn[8]; Fn interior[3][10]; };
struct PC { uintptr_t pc; int op,mode,row; };
extern void s0r14_old(void);
extern void s0r14_old_add(void);
extern void s0r14_old_eor(void);
extern void s0r14_old_test(void);
extern void s0r14_old_plain(void);
extern void s0r14_old_fence(void);
extern void s0r14_old_return(void);
extern void s0r14_old_host(void);
extern void s0r14_old_ordered(void);
extern void s0r14_old_done(void);
extern void s0r14_new(void);
extern void s0r14_new_add(void);
extern void s0r14_new_eor(void);
extern void s0r14_new_test(void);
extern void s0r14_new_host(void);
extern void s0r14_new_ordered(void);
extern void s0r14_new_done(void);
extern void s0r14_new_plain(void);
extern void s0r14_new_fence(void);
extern void s0r14_new_return(void);
extern void s0r14_island(void);
extern void s0r14_island_add(void);
extern void s0r14_island_eor(void);
extern void s0r14_island_test(void);
extern void s0r14_island_host(void);
extern void s0r14_island_ordered(void);
extern void s0r14_island_done(void);
extern void s0r14_island_plain(void);
extern void s0r14_island_fence(void);
extern void s0r14_island_return(void);
extern void s0r14_lost_fence(void);
extern void s0r14_lost_fence_add(void);
extern void s0r14_lost_fence_eor(void);
extern void s0r14_lost_fence_test(void);
extern void s0r14_lost_fence_host(void);
extern void s0r14_lost_fence_ordered(void);
extern void s0r14_lost_fence_done(void);
extern void s0r14_lost_fence_plain(void);
extern void s0r14_lost_fence_fence(void);
extern void s0r14_lost_fence_return(void);
extern void s0r14_wrong_cond(void);
extern void s0r14_wrong_cond_add(void);
extern void s0r14_wrong_cond_eor(void);
extern void s0r14_wrong_cond_test(void);
extern void s0r14_wrong_cond_host(void);
extern void s0r14_wrong_cond_ordered(void);
extern void s0r14_wrong_cond_done(void);
extern void s0r14_wrong_cond_plain(void);
extern void s0r14_wrong_cond_fence(void);
extern void s0r14_wrong_cond_return(void);
extern void s0r14_lost_sign(void);
extern void s0r14_lost_sign_add(void);
extern void s0r14_lost_sign_eor(void);
extern void s0r14_lost_sign_test(void);
extern void s0r14_lost_sign_host(void);
extern void s0r14_lost_sign_ordered(void);
extern void s0r14_lost_sign_done(void);
extern void s0r14_lost_sign_plain(void);
extern void s0r14_lost_sign_fence(void);
extern void s0r14_lost_sign_return(void);
extern void s0r14_lost_route(void);
extern void s0r14_lost_route_add(void);
extern void s0r14_lost_route_eor(void);
extern void s0r14_lost_route_test(void);
extern void s0r14_lost_route_host(void);
extern void s0r14_lost_route_ordered(void);
extern void s0r14_lost_route_done(void);
extern void s0r14_lost_route_plain(void);
extern void s0r14_lost_route_fence(void);
extern void s0r14_lost_route_return(void);
extern void s0r14_wrong_island(void);
extern void s0r14_wrong_island_add(void);
extern void s0r14_wrong_island_eor(void);
extern void s0r14_wrong_island_test(void);
extern void s0r14_wrong_island_host(void);
extern void s0r14_wrong_island_ordered(void);
extern void s0r14_wrong_island_done(void);
extern void s0r14_wrong_island_plain(void);
extern void s0r14_wrong_island_fence(void);
extern void s0r14_wrong_island_return(void);
extern void s0r16_old(void);
extern void s0r16_old_add(void);
extern void s0r16_old_eor(void);
extern void s0r16_old_test(void);
extern void s0r16_old_plain(void);
extern void s0r16_old_fence(void);
extern void s0r16_old_return(void);
extern void s0r16_old_host(void);
extern void s0r16_old_ordered(void);
extern void s0r16_old_done(void);
extern void s0r16_new(void);
extern void s0r16_new_add(void);
extern void s0r16_new_eor(void);
extern void s0r16_new_test(void);
extern void s0r16_new_host(void);
extern void s0r16_new_ordered(void);
extern void s0r16_new_done(void);
extern void s0r16_new_plain(void);
extern void s0r16_new_fence(void);
extern void s0r16_new_return(void);
extern void s0r16_island(void);
extern void s0r16_island_add(void);
extern void s0r16_island_eor(void);
extern void s0r16_island_test(void);
extern void s0r16_island_host(void);
extern void s0r16_island_ordered(void);
extern void s0r16_island_done(void);
extern void s0r16_island_plain(void);
extern void s0r16_island_fence(void);
extern void s0r16_island_return(void);
extern void s0r16_lost_fence(void);
extern void s0r16_lost_fence_add(void);
extern void s0r16_lost_fence_eor(void);
extern void s0r16_lost_fence_test(void);
extern void s0r16_lost_fence_host(void);
extern void s0r16_lost_fence_ordered(void);
extern void s0r16_lost_fence_done(void);
extern void s0r16_lost_fence_plain(void);
extern void s0r16_lost_fence_fence(void);
extern void s0r16_lost_fence_return(void);
extern void s0r16_wrong_cond(void);
extern void s0r16_wrong_cond_add(void);
extern void s0r16_wrong_cond_eor(void);
extern void s0r16_wrong_cond_test(void);
extern void s0r16_wrong_cond_host(void);
extern void s0r16_wrong_cond_ordered(void);
extern void s0r16_wrong_cond_done(void);
extern void s0r16_wrong_cond_plain(void);
extern void s0r16_wrong_cond_fence(void);
extern void s0r16_wrong_cond_return(void);
extern void s0r16_lost_sign(void);
extern void s0r16_lost_sign_add(void);
extern void s0r16_lost_sign_eor(void);
extern void s0r16_lost_sign_test(void);
extern void s0r16_lost_sign_host(void);
extern void s0r16_lost_sign_ordered(void);
extern void s0r16_lost_sign_done(void);
extern void s0r16_lost_sign_plain(void);
extern void s0r16_lost_sign_fence(void);
extern void s0r16_lost_sign_return(void);
extern void s0r16_lost_route(void);
extern void s0r16_lost_route_add(void);
extern void s0r16_lost_route_eor(void);
extern void s0r16_lost_route_test(void);
extern void s0r16_lost_route_host(void);
extern void s0r16_lost_route_ordered(void);
extern void s0r16_lost_route_done(void);
extern void s0r16_lost_route_plain(void);
extern void s0r16_lost_route_fence(void);
extern void s0r16_lost_route_return(void);
extern void s0r16_wrong_island(void);
extern void s0r16_wrong_island_add(void);
extern void s0r16_wrong_island_eor(void);
extern void s0r16_wrong_island_test(void);
extern void s0r16_wrong_island_host(void);
extern void s0r16_wrong_island_ordered(void);
extern void s0r16_wrong_island_done(void);
extern void s0r16_wrong_island_plain(void);
extern void s0r16_wrong_island_fence(void);
extern void s0r16_wrong_island_return(void);
extern void s0r17_old(void);
extern void s0r17_old_add(void);
extern void s0r17_old_eor(void);
extern void s0r17_old_test(void);
extern void s0r17_old_plain(void);
extern void s0r17_old_fence(void);
extern void s0r17_old_return(void);
extern void s0r17_old_host(void);
extern void s0r17_old_ordered(void);
extern void s0r17_old_done(void);
extern void s0r17_new(void);
extern void s0r17_new_add(void);
extern void s0r17_new_eor(void);
extern void s0r17_new_test(void);
extern void s0r17_new_host(void);
extern void s0r17_new_ordered(void);
extern void s0r17_new_done(void);
extern void s0r17_new_plain(void);
extern void s0r17_new_fence(void);
extern void s0r17_new_return(void);
extern void s0r17_island(void);
extern void s0r17_island_add(void);
extern void s0r17_island_eor(void);
extern void s0r17_island_test(void);
extern void s0r17_island_host(void);
extern void s0r17_island_ordered(void);
extern void s0r17_island_done(void);
extern void s0r17_island_plain(void);
extern void s0r17_island_fence(void);
extern void s0r17_island_return(void);
extern void s0r17_lost_fence(void);
extern void s0r17_lost_fence_add(void);
extern void s0r17_lost_fence_eor(void);
extern void s0r17_lost_fence_test(void);
extern void s0r17_lost_fence_host(void);
extern void s0r17_lost_fence_ordered(void);
extern void s0r17_lost_fence_done(void);
extern void s0r17_lost_fence_plain(void);
extern void s0r17_lost_fence_fence(void);
extern void s0r17_lost_fence_return(void);
extern void s0r17_wrong_cond(void);
extern void s0r17_wrong_cond_add(void);
extern void s0r17_wrong_cond_eor(void);
extern void s0r17_wrong_cond_test(void);
extern void s0r17_wrong_cond_host(void);
extern void s0r17_wrong_cond_ordered(void);
extern void s0r17_wrong_cond_done(void);
extern void s0r17_wrong_cond_plain(void);
extern void s0r17_wrong_cond_fence(void);
extern void s0r17_wrong_cond_return(void);
extern void s0r17_lost_sign(void);
extern void s0r17_lost_sign_add(void);
extern void s0r17_lost_sign_eor(void);
extern void s0r17_lost_sign_test(void);
extern void s0r17_lost_sign_host(void);
extern void s0r17_lost_sign_ordered(void);
extern void s0r17_lost_sign_done(void);
extern void s0r17_lost_sign_plain(void);
extern void s0r17_lost_sign_fence(void);
extern void s0r17_lost_sign_return(void);
extern void s0r17_lost_route(void);
extern void s0r17_lost_route_add(void);
extern void s0r17_lost_route_eor(void);
extern void s0r17_lost_route_test(void);
extern void s0r17_lost_route_host(void);
extern void s0r17_lost_route_ordered(void);
extern void s0r17_lost_route_done(void);
extern void s0r17_lost_route_plain(void);
extern void s0r17_lost_route_fence(void);
extern void s0r17_lost_route_return(void);
extern void s0r17_wrong_island(void);
extern void s0r17_wrong_island_add(void);
extern void s0r17_wrong_island_eor(void);
extern void s0r17_wrong_island_test(void);
extern void s0r17_wrong_island_host(void);
extern void s0r17_wrong_island_ordered(void);
extern void s0r17_wrong_island_done(void);
extern void s0r17_wrong_island_plain(void);
extern void s0r17_wrong_island_fence(void);
extern void s0r17_wrong_island_return(void);
extern void s0r20_old(void);
extern void s0r20_old_add(void);
extern void s0r20_old_eor(void);
extern void s0r20_old_test(void);
extern void s0r20_old_plain(void);
extern void s0r20_old_fence(void);
extern void s0r20_old_return(void);
extern void s0r20_old_host(void);
extern void s0r20_old_ordered(void);
extern void s0r20_old_done(void);
extern void s0r20_new(void);
extern void s0r20_new_add(void);
extern void s0r20_new_eor(void);
extern void s0r20_new_test(void);
extern void s0r20_new_host(void);
extern void s0r20_new_ordered(void);
extern void s0r20_new_done(void);
extern void s0r20_new_plain(void);
extern void s0r20_new_fence(void);
extern void s0r20_new_return(void);
extern void s0r20_island(void);
extern void s0r20_island_add(void);
extern void s0r20_island_eor(void);
extern void s0r20_island_test(void);
extern void s0r20_island_host(void);
extern void s0r20_island_ordered(void);
extern void s0r20_island_done(void);
extern void s0r20_island_plain(void);
extern void s0r20_island_fence(void);
extern void s0r20_island_return(void);
extern void s0r20_lost_fence(void);
extern void s0r20_lost_fence_add(void);
extern void s0r20_lost_fence_eor(void);
extern void s0r20_lost_fence_test(void);
extern void s0r20_lost_fence_host(void);
extern void s0r20_lost_fence_ordered(void);
extern void s0r20_lost_fence_done(void);
extern void s0r20_lost_fence_plain(void);
extern void s0r20_lost_fence_fence(void);
extern void s0r20_lost_fence_return(void);
extern void s0r20_wrong_cond(void);
extern void s0r20_wrong_cond_add(void);
extern void s0r20_wrong_cond_eor(void);
extern void s0r20_wrong_cond_test(void);
extern void s0r20_wrong_cond_host(void);
extern void s0r20_wrong_cond_ordered(void);
extern void s0r20_wrong_cond_done(void);
extern void s0r20_wrong_cond_plain(void);
extern void s0r20_wrong_cond_fence(void);
extern void s0r20_wrong_cond_return(void);
extern void s0r20_lost_sign(void);
extern void s0r20_lost_sign_add(void);
extern void s0r20_lost_sign_eor(void);
extern void s0r20_lost_sign_test(void);
extern void s0r20_lost_sign_host(void);
extern void s0r20_lost_sign_ordered(void);
extern void s0r20_lost_sign_done(void);
extern void s0r20_lost_sign_plain(void);
extern void s0r20_lost_sign_fence(void);
extern void s0r20_lost_sign_return(void);
extern void s0r20_lost_route(void);
extern void s0r20_lost_route_add(void);
extern void s0r20_lost_route_eor(void);
extern void s0r20_lost_route_test(void);
extern void s0r20_lost_route_host(void);
extern void s0r20_lost_route_ordered(void);
extern void s0r20_lost_route_done(void);
extern void s0r20_lost_route_plain(void);
extern void s0r20_lost_route_fence(void);
extern void s0r20_lost_route_return(void);
extern void s0r20_wrong_island(void);
extern void s0r20_wrong_island_add(void);
extern void s0r20_wrong_island_eor(void);
extern void s0r20_wrong_island_test(void);
extern void s0r20_wrong_island_host(void);
extern void s0r20_wrong_island_ordered(void);
extern void s0r20_wrong_island_done(void);
extern void s0r20_wrong_island_plain(void);
extern void s0r20_wrong_island_fence(void);
extern void s0r20_wrong_island_return(void);
extern void s1r14_old(void);
extern void s1r14_old_add(void);
extern void s1r14_old_eor(void);
extern void s1r14_old_test(void);
extern void s1r14_old_plain(void);
extern void s1r14_old_fence(void);
extern void s1r14_old_return(void);
extern void s1r14_old_host(void);
extern void s1r14_old_ordered(void);
extern void s1r14_old_sign(void);
extern void s1r14_old_done(void);
extern void s1r14_new(void);
extern void s1r14_new_add(void);
extern void s1r14_new_eor(void);
extern void s1r14_new_test(void);
extern void s1r14_new_host(void);
extern void s1r14_new_ordered(void);
extern void s1r14_new_sign(void);
extern void s1r14_new_done(void);
extern void s1r14_new_plain(void);
extern void s1r14_new_fence(void);
extern void s1r14_new_return(void);
extern void s1r14_island(void);
extern void s1r14_island_add(void);
extern void s1r14_island_eor(void);
extern void s1r14_island_test(void);
extern void s1r14_island_host(void);
extern void s1r14_island_ordered(void);
extern void s1r14_island_sign(void);
extern void s1r14_island_done(void);
extern void s1r14_island_plain(void);
extern void s1r14_island_fence(void);
extern void s1r14_island_return(void);
extern void s1r14_lost_fence(void);
extern void s1r14_lost_fence_add(void);
extern void s1r14_lost_fence_eor(void);
extern void s1r14_lost_fence_test(void);
extern void s1r14_lost_fence_host(void);
extern void s1r14_lost_fence_ordered(void);
extern void s1r14_lost_fence_sign(void);
extern void s1r14_lost_fence_done(void);
extern void s1r14_lost_fence_plain(void);
extern void s1r14_lost_fence_fence(void);
extern void s1r14_lost_fence_return(void);
extern void s1r14_wrong_cond(void);
extern void s1r14_wrong_cond_add(void);
extern void s1r14_wrong_cond_eor(void);
extern void s1r14_wrong_cond_test(void);
extern void s1r14_wrong_cond_host(void);
extern void s1r14_wrong_cond_ordered(void);
extern void s1r14_wrong_cond_sign(void);
extern void s1r14_wrong_cond_done(void);
extern void s1r14_wrong_cond_plain(void);
extern void s1r14_wrong_cond_fence(void);
extern void s1r14_wrong_cond_return(void);
extern void s1r14_lost_sign(void);
extern void s1r14_lost_sign_add(void);
extern void s1r14_lost_sign_eor(void);
extern void s1r14_lost_sign_test(void);
extern void s1r14_lost_sign_host(void);
extern void s1r14_lost_sign_ordered(void);
extern void s1r14_lost_sign_sign(void);
extern void s1r14_lost_sign_done(void);
extern void s1r14_lost_sign_plain(void);
extern void s1r14_lost_sign_fence(void);
extern void s1r14_lost_sign_return(void);
extern void s1r14_lost_route(void);
extern void s1r14_lost_route_add(void);
extern void s1r14_lost_route_eor(void);
extern void s1r14_lost_route_test(void);
extern void s1r14_lost_route_host(void);
extern void s1r14_lost_route_ordered(void);
extern void s1r14_lost_route_sign(void);
extern void s1r14_lost_route_done(void);
extern void s1r14_lost_route_plain(void);
extern void s1r14_lost_route_fence(void);
extern void s1r14_lost_route_return(void);
extern void s1r14_wrong_island(void);
extern void s1r14_wrong_island_add(void);
extern void s1r14_wrong_island_eor(void);
extern void s1r14_wrong_island_test(void);
extern void s1r14_wrong_island_host(void);
extern void s1r14_wrong_island_ordered(void);
extern void s1r14_wrong_island_sign(void);
extern void s1r14_wrong_island_done(void);
extern void s1r14_wrong_island_plain(void);
extern void s1r14_wrong_island_fence(void);
extern void s1r14_wrong_island_return(void);
extern void s1r16_old(void);
extern void s1r16_old_add(void);
extern void s1r16_old_eor(void);
extern void s1r16_old_test(void);
extern void s1r16_old_plain(void);
extern void s1r16_old_fence(void);
extern void s1r16_old_return(void);
extern void s1r16_old_host(void);
extern void s1r16_old_ordered(void);
extern void s1r16_old_sign(void);
extern void s1r16_old_done(void);
extern void s1r16_new(void);
extern void s1r16_new_add(void);
extern void s1r16_new_eor(void);
extern void s1r16_new_test(void);
extern void s1r16_new_host(void);
extern void s1r16_new_ordered(void);
extern void s1r16_new_sign(void);
extern void s1r16_new_done(void);
extern void s1r16_new_plain(void);
extern void s1r16_new_fence(void);
extern void s1r16_new_return(void);
extern void s1r16_island(void);
extern void s1r16_island_add(void);
extern void s1r16_island_eor(void);
extern void s1r16_island_test(void);
extern void s1r16_island_host(void);
extern void s1r16_island_ordered(void);
extern void s1r16_island_sign(void);
extern void s1r16_island_done(void);
extern void s1r16_island_plain(void);
extern void s1r16_island_fence(void);
extern void s1r16_island_return(void);
extern void s1r16_lost_fence(void);
extern void s1r16_lost_fence_add(void);
extern void s1r16_lost_fence_eor(void);
extern void s1r16_lost_fence_test(void);
extern void s1r16_lost_fence_host(void);
extern void s1r16_lost_fence_ordered(void);
extern void s1r16_lost_fence_sign(void);
extern void s1r16_lost_fence_done(void);
extern void s1r16_lost_fence_plain(void);
extern void s1r16_lost_fence_fence(void);
extern void s1r16_lost_fence_return(void);
extern void s1r16_wrong_cond(void);
extern void s1r16_wrong_cond_add(void);
extern void s1r16_wrong_cond_eor(void);
extern void s1r16_wrong_cond_test(void);
extern void s1r16_wrong_cond_host(void);
extern void s1r16_wrong_cond_ordered(void);
extern void s1r16_wrong_cond_sign(void);
extern void s1r16_wrong_cond_done(void);
extern void s1r16_wrong_cond_plain(void);
extern void s1r16_wrong_cond_fence(void);
extern void s1r16_wrong_cond_return(void);
extern void s1r16_lost_sign(void);
extern void s1r16_lost_sign_add(void);
extern void s1r16_lost_sign_eor(void);
extern void s1r16_lost_sign_test(void);
extern void s1r16_lost_sign_host(void);
extern void s1r16_lost_sign_ordered(void);
extern void s1r16_lost_sign_sign(void);
extern void s1r16_lost_sign_done(void);
extern void s1r16_lost_sign_plain(void);
extern void s1r16_lost_sign_fence(void);
extern void s1r16_lost_sign_return(void);
extern void s1r16_lost_route(void);
extern void s1r16_lost_route_add(void);
extern void s1r16_lost_route_eor(void);
extern void s1r16_lost_route_test(void);
extern void s1r16_lost_route_host(void);
extern void s1r16_lost_route_ordered(void);
extern void s1r16_lost_route_sign(void);
extern void s1r16_lost_route_done(void);
extern void s1r16_lost_route_plain(void);
extern void s1r16_lost_route_fence(void);
extern void s1r16_lost_route_return(void);
extern void s1r16_wrong_island(void);
extern void s1r16_wrong_island_add(void);
extern void s1r16_wrong_island_eor(void);
extern void s1r16_wrong_island_test(void);
extern void s1r16_wrong_island_host(void);
extern void s1r16_wrong_island_ordered(void);
extern void s1r16_wrong_island_sign(void);
extern void s1r16_wrong_island_done(void);
extern void s1r16_wrong_island_plain(void);
extern void s1r16_wrong_island_fence(void);
extern void s1r16_wrong_island_return(void);
extern void s1r17_old(void);
extern void s1r17_old_add(void);
extern void s1r17_old_eor(void);
extern void s1r17_old_test(void);
extern void s1r17_old_plain(void);
extern void s1r17_old_fence(void);
extern void s1r17_old_return(void);
extern void s1r17_old_host(void);
extern void s1r17_old_ordered(void);
extern void s1r17_old_sign(void);
extern void s1r17_old_done(void);
extern void s1r17_new(void);
extern void s1r17_new_add(void);
extern void s1r17_new_eor(void);
extern void s1r17_new_test(void);
extern void s1r17_new_host(void);
extern void s1r17_new_ordered(void);
extern void s1r17_new_sign(void);
extern void s1r17_new_done(void);
extern void s1r17_new_plain(void);
extern void s1r17_new_fence(void);
extern void s1r17_new_return(void);
extern void s1r17_island(void);
extern void s1r17_island_add(void);
extern void s1r17_island_eor(void);
extern void s1r17_island_test(void);
extern void s1r17_island_host(void);
extern void s1r17_island_ordered(void);
extern void s1r17_island_sign(void);
extern void s1r17_island_done(void);
extern void s1r17_island_plain(void);
extern void s1r17_island_fence(void);
extern void s1r17_island_return(void);
extern void s1r17_lost_fence(void);
extern void s1r17_lost_fence_add(void);
extern void s1r17_lost_fence_eor(void);
extern void s1r17_lost_fence_test(void);
extern void s1r17_lost_fence_host(void);
extern void s1r17_lost_fence_ordered(void);
extern void s1r17_lost_fence_sign(void);
extern void s1r17_lost_fence_done(void);
extern void s1r17_lost_fence_plain(void);
extern void s1r17_lost_fence_fence(void);
extern void s1r17_lost_fence_return(void);
extern void s1r17_wrong_cond(void);
extern void s1r17_wrong_cond_add(void);
extern void s1r17_wrong_cond_eor(void);
extern void s1r17_wrong_cond_test(void);
extern void s1r17_wrong_cond_host(void);
extern void s1r17_wrong_cond_ordered(void);
extern void s1r17_wrong_cond_sign(void);
extern void s1r17_wrong_cond_done(void);
extern void s1r17_wrong_cond_plain(void);
extern void s1r17_wrong_cond_fence(void);
extern void s1r17_wrong_cond_return(void);
extern void s1r17_lost_sign(void);
extern void s1r17_lost_sign_add(void);
extern void s1r17_lost_sign_eor(void);
extern void s1r17_lost_sign_test(void);
extern void s1r17_lost_sign_host(void);
extern void s1r17_lost_sign_ordered(void);
extern void s1r17_lost_sign_sign(void);
extern void s1r17_lost_sign_done(void);
extern void s1r17_lost_sign_plain(void);
extern void s1r17_lost_sign_fence(void);
extern void s1r17_lost_sign_return(void);
extern void s1r17_lost_route(void);
extern void s1r17_lost_route_add(void);
extern void s1r17_lost_route_eor(void);
extern void s1r17_lost_route_test(void);
extern void s1r17_lost_route_host(void);
extern void s1r17_lost_route_ordered(void);
extern void s1r17_lost_route_sign(void);
extern void s1r17_lost_route_done(void);
extern void s1r17_lost_route_plain(void);
extern void s1r17_lost_route_fence(void);
extern void s1r17_lost_route_return(void);
extern void s1r17_wrong_island(void);
extern void s1r17_wrong_island_add(void);
extern void s1r17_wrong_island_eor(void);
extern void s1r17_wrong_island_test(void);
extern void s1r17_wrong_island_host(void);
extern void s1r17_wrong_island_ordered(void);
extern void s1r17_wrong_island_sign(void);
extern void s1r17_wrong_island_done(void);
extern void s1r17_wrong_island_plain(void);
extern void s1r17_wrong_island_fence(void);
extern void s1r17_wrong_island_return(void);
extern void s1r20_old(void);
extern void s1r20_old_add(void);
extern void s1r20_old_eor(void);
extern void s1r20_old_test(void);
extern void s1r20_old_plain(void);
extern void s1r20_old_fence(void);
extern void s1r20_old_return(void);
extern void s1r20_old_host(void);
extern void s1r20_old_ordered(void);
extern void s1r20_old_sign(void);
extern void s1r20_old_done(void);
extern void s1r20_new(void);
extern void s1r20_new_add(void);
extern void s1r20_new_eor(void);
extern void s1r20_new_test(void);
extern void s1r20_new_host(void);
extern void s1r20_new_ordered(void);
extern void s1r20_new_sign(void);
extern void s1r20_new_done(void);
extern void s1r20_new_plain(void);
extern void s1r20_new_fence(void);
extern void s1r20_new_return(void);
extern void s1r20_island(void);
extern void s1r20_island_add(void);
extern void s1r20_island_eor(void);
extern void s1r20_island_test(void);
extern void s1r20_island_host(void);
extern void s1r20_island_ordered(void);
extern void s1r20_island_sign(void);
extern void s1r20_island_done(void);
extern void s1r20_island_plain(void);
extern void s1r20_island_fence(void);
extern void s1r20_island_return(void);
extern void s1r20_lost_fence(void);
extern void s1r20_lost_fence_add(void);
extern void s1r20_lost_fence_eor(void);
extern void s1r20_lost_fence_test(void);
extern void s1r20_lost_fence_host(void);
extern void s1r20_lost_fence_ordered(void);
extern void s1r20_lost_fence_sign(void);
extern void s1r20_lost_fence_done(void);
extern void s1r20_lost_fence_plain(void);
extern void s1r20_lost_fence_fence(void);
extern void s1r20_lost_fence_return(void);
extern void s1r20_wrong_cond(void);
extern void s1r20_wrong_cond_add(void);
extern void s1r20_wrong_cond_eor(void);
extern void s1r20_wrong_cond_test(void);
extern void s1r20_wrong_cond_host(void);
extern void s1r20_wrong_cond_ordered(void);
extern void s1r20_wrong_cond_sign(void);
extern void s1r20_wrong_cond_done(void);
extern void s1r20_wrong_cond_plain(void);
extern void s1r20_wrong_cond_fence(void);
extern void s1r20_wrong_cond_return(void);
extern void s1r20_lost_sign(void);
extern void s1r20_lost_sign_add(void);
extern void s1r20_lost_sign_eor(void);
extern void s1r20_lost_sign_test(void);
extern void s1r20_lost_sign_host(void);
extern void s1r20_lost_sign_ordered(void);
extern void s1r20_lost_sign_sign(void);
extern void s1r20_lost_sign_done(void);
extern void s1r20_lost_sign_plain(void);
extern void s1r20_lost_sign_fence(void);
extern void s1r20_lost_sign_return(void);
extern void s1r20_lost_route(void);
extern void s1r20_lost_route_add(void);
extern void s1r20_lost_route_eor(void);
extern void s1r20_lost_route_test(void);
extern void s1r20_lost_route_host(void);
extern void s1r20_lost_route_ordered(void);
extern void s1r20_lost_route_sign(void);
extern void s1r20_lost_route_done(void);
extern void s1r20_lost_route_plain(void);
extern void s1r20_lost_route_fence(void);
extern void s1r20_lost_route_return(void);
extern void s1r20_wrong_island(void);
extern void s1r20_wrong_island_add(void);
extern void s1r20_wrong_island_eor(void);
extern void s1r20_wrong_island_test(void);
extern void s1r20_wrong_island_host(void);
extern void s1r20_wrong_island_ordered(void);
extern void s1r20_wrong_island_sign(void);
extern void s1r20_wrong_island_done(void);
extern void s1r20_wrong_island_plain(void);
extern void s1r20_wrong_island_fence(void);
extern void s1r20_wrong_island_return(void);
extern void s2r14_old(void);
extern void s2r14_old_add(void);
extern void s2r14_old_eor(void);
extern void s2r14_old_test(void);
extern void s2r14_old_plain(void);
extern void s2r14_old_fence(void);
extern void s2r14_old_return(void);
extern void s2r14_old_host(void);
extern void s2r14_old_ordered(void);
extern void s2r14_old_sign(void);
extern void s2r14_old_done(void);
extern void s2r14_new(void);
extern void s2r14_new_add(void);
extern void s2r14_new_eor(void);
extern void s2r14_new_test(void);
extern void s2r14_new_host(void);
extern void s2r14_new_ordered(void);
extern void s2r14_new_sign(void);
extern void s2r14_new_done(void);
extern void s2r14_new_plain(void);
extern void s2r14_new_fence(void);
extern void s2r14_new_return(void);
extern void s2r14_island(void);
extern void s2r14_island_add(void);
extern void s2r14_island_eor(void);
extern void s2r14_island_test(void);
extern void s2r14_island_host(void);
extern void s2r14_island_ordered(void);
extern void s2r14_island_sign(void);
extern void s2r14_island_done(void);
extern void s2r14_island_plain(void);
extern void s2r14_island_fence(void);
extern void s2r14_island_return(void);
extern void s2r14_lost_fence(void);
extern void s2r14_lost_fence_add(void);
extern void s2r14_lost_fence_eor(void);
extern void s2r14_lost_fence_test(void);
extern void s2r14_lost_fence_host(void);
extern void s2r14_lost_fence_ordered(void);
extern void s2r14_lost_fence_sign(void);
extern void s2r14_lost_fence_done(void);
extern void s2r14_lost_fence_plain(void);
extern void s2r14_lost_fence_fence(void);
extern void s2r14_lost_fence_return(void);
extern void s2r14_wrong_cond(void);
extern void s2r14_wrong_cond_add(void);
extern void s2r14_wrong_cond_eor(void);
extern void s2r14_wrong_cond_test(void);
extern void s2r14_wrong_cond_host(void);
extern void s2r14_wrong_cond_ordered(void);
extern void s2r14_wrong_cond_sign(void);
extern void s2r14_wrong_cond_done(void);
extern void s2r14_wrong_cond_plain(void);
extern void s2r14_wrong_cond_fence(void);
extern void s2r14_wrong_cond_return(void);
extern void s2r14_lost_sign(void);
extern void s2r14_lost_sign_add(void);
extern void s2r14_lost_sign_eor(void);
extern void s2r14_lost_sign_test(void);
extern void s2r14_lost_sign_host(void);
extern void s2r14_lost_sign_ordered(void);
extern void s2r14_lost_sign_sign(void);
extern void s2r14_lost_sign_done(void);
extern void s2r14_lost_sign_plain(void);
extern void s2r14_lost_sign_fence(void);
extern void s2r14_lost_sign_return(void);
extern void s2r14_lost_route(void);
extern void s2r14_lost_route_add(void);
extern void s2r14_lost_route_eor(void);
extern void s2r14_lost_route_test(void);
extern void s2r14_lost_route_host(void);
extern void s2r14_lost_route_ordered(void);
extern void s2r14_lost_route_sign(void);
extern void s2r14_lost_route_done(void);
extern void s2r14_lost_route_plain(void);
extern void s2r14_lost_route_fence(void);
extern void s2r14_lost_route_return(void);
extern void s2r14_wrong_island(void);
extern void s2r14_wrong_island_add(void);
extern void s2r14_wrong_island_eor(void);
extern void s2r14_wrong_island_test(void);
extern void s2r14_wrong_island_host(void);
extern void s2r14_wrong_island_ordered(void);
extern void s2r14_wrong_island_sign(void);
extern void s2r14_wrong_island_done(void);
extern void s2r14_wrong_island_plain(void);
extern void s2r14_wrong_island_fence(void);
extern void s2r14_wrong_island_return(void);
extern void s2r16_old(void);
extern void s2r16_old_add(void);
extern void s2r16_old_eor(void);
extern void s2r16_old_test(void);
extern void s2r16_old_plain(void);
extern void s2r16_old_fence(void);
extern void s2r16_old_return(void);
extern void s2r16_old_host(void);
extern void s2r16_old_ordered(void);
extern void s2r16_old_sign(void);
extern void s2r16_old_done(void);
extern void s2r16_new(void);
extern void s2r16_new_add(void);
extern void s2r16_new_eor(void);
extern void s2r16_new_test(void);
extern void s2r16_new_host(void);
extern void s2r16_new_ordered(void);
extern void s2r16_new_sign(void);
extern void s2r16_new_done(void);
extern void s2r16_new_plain(void);
extern void s2r16_new_fence(void);
extern void s2r16_new_return(void);
extern void s2r16_island(void);
extern void s2r16_island_add(void);
extern void s2r16_island_eor(void);
extern void s2r16_island_test(void);
extern void s2r16_island_host(void);
extern void s2r16_island_ordered(void);
extern void s2r16_island_sign(void);
extern void s2r16_island_done(void);
extern void s2r16_island_plain(void);
extern void s2r16_island_fence(void);
extern void s2r16_island_return(void);
extern void s2r16_lost_fence(void);
extern void s2r16_lost_fence_add(void);
extern void s2r16_lost_fence_eor(void);
extern void s2r16_lost_fence_test(void);
extern void s2r16_lost_fence_host(void);
extern void s2r16_lost_fence_ordered(void);
extern void s2r16_lost_fence_sign(void);
extern void s2r16_lost_fence_done(void);
extern void s2r16_lost_fence_plain(void);
extern void s2r16_lost_fence_fence(void);
extern void s2r16_lost_fence_return(void);
extern void s2r16_wrong_cond(void);
extern void s2r16_wrong_cond_add(void);
extern void s2r16_wrong_cond_eor(void);
extern void s2r16_wrong_cond_test(void);
extern void s2r16_wrong_cond_host(void);
extern void s2r16_wrong_cond_ordered(void);
extern void s2r16_wrong_cond_sign(void);
extern void s2r16_wrong_cond_done(void);
extern void s2r16_wrong_cond_plain(void);
extern void s2r16_wrong_cond_fence(void);
extern void s2r16_wrong_cond_return(void);
extern void s2r16_lost_sign(void);
extern void s2r16_lost_sign_add(void);
extern void s2r16_lost_sign_eor(void);
extern void s2r16_lost_sign_test(void);
extern void s2r16_lost_sign_host(void);
extern void s2r16_lost_sign_ordered(void);
extern void s2r16_lost_sign_sign(void);
extern void s2r16_lost_sign_done(void);
extern void s2r16_lost_sign_plain(void);
extern void s2r16_lost_sign_fence(void);
extern void s2r16_lost_sign_return(void);
extern void s2r16_lost_route(void);
extern void s2r16_lost_route_add(void);
extern void s2r16_lost_route_eor(void);
extern void s2r16_lost_route_test(void);
extern void s2r16_lost_route_host(void);
extern void s2r16_lost_route_ordered(void);
extern void s2r16_lost_route_sign(void);
extern void s2r16_lost_route_done(void);
extern void s2r16_lost_route_plain(void);
extern void s2r16_lost_route_fence(void);
extern void s2r16_lost_route_return(void);
extern void s2r16_wrong_island(void);
extern void s2r16_wrong_island_add(void);
extern void s2r16_wrong_island_eor(void);
extern void s2r16_wrong_island_test(void);
extern void s2r16_wrong_island_host(void);
extern void s2r16_wrong_island_ordered(void);
extern void s2r16_wrong_island_sign(void);
extern void s2r16_wrong_island_done(void);
extern void s2r16_wrong_island_plain(void);
extern void s2r16_wrong_island_fence(void);
extern void s2r16_wrong_island_return(void);
extern void s2r17_old(void);
extern void s2r17_old_add(void);
extern void s2r17_old_eor(void);
extern void s2r17_old_test(void);
extern void s2r17_old_plain(void);
extern void s2r17_old_fence(void);
extern void s2r17_old_return(void);
extern void s2r17_old_host(void);
extern void s2r17_old_ordered(void);
extern void s2r17_old_sign(void);
extern void s2r17_old_done(void);
extern void s2r17_new(void);
extern void s2r17_new_add(void);
extern void s2r17_new_eor(void);
extern void s2r17_new_test(void);
extern void s2r17_new_host(void);
extern void s2r17_new_ordered(void);
extern void s2r17_new_sign(void);
extern void s2r17_new_done(void);
extern void s2r17_new_plain(void);
extern void s2r17_new_fence(void);
extern void s2r17_new_return(void);
extern void s2r17_island(void);
extern void s2r17_island_add(void);
extern void s2r17_island_eor(void);
extern void s2r17_island_test(void);
extern void s2r17_island_host(void);
extern void s2r17_island_ordered(void);
extern void s2r17_island_sign(void);
extern void s2r17_island_done(void);
extern void s2r17_island_plain(void);
extern void s2r17_island_fence(void);
extern void s2r17_island_return(void);
extern void s2r17_lost_fence(void);
extern void s2r17_lost_fence_add(void);
extern void s2r17_lost_fence_eor(void);
extern void s2r17_lost_fence_test(void);
extern void s2r17_lost_fence_host(void);
extern void s2r17_lost_fence_ordered(void);
extern void s2r17_lost_fence_sign(void);
extern void s2r17_lost_fence_done(void);
extern void s2r17_lost_fence_plain(void);
extern void s2r17_lost_fence_fence(void);
extern void s2r17_lost_fence_return(void);
extern void s2r17_wrong_cond(void);
extern void s2r17_wrong_cond_add(void);
extern void s2r17_wrong_cond_eor(void);
extern void s2r17_wrong_cond_test(void);
extern void s2r17_wrong_cond_host(void);
extern void s2r17_wrong_cond_ordered(void);
extern void s2r17_wrong_cond_sign(void);
extern void s2r17_wrong_cond_done(void);
extern void s2r17_wrong_cond_plain(void);
extern void s2r17_wrong_cond_fence(void);
extern void s2r17_wrong_cond_return(void);
extern void s2r17_lost_sign(void);
extern void s2r17_lost_sign_add(void);
extern void s2r17_lost_sign_eor(void);
extern void s2r17_lost_sign_test(void);
extern void s2r17_lost_sign_host(void);
extern void s2r17_lost_sign_ordered(void);
extern void s2r17_lost_sign_sign(void);
extern void s2r17_lost_sign_done(void);
extern void s2r17_lost_sign_plain(void);
extern void s2r17_lost_sign_fence(void);
extern void s2r17_lost_sign_return(void);
extern void s2r17_lost_route(void);
extern void s2r17_lost_route_add(void);
extern void s2r17_lost_route_eor(void);
extern void s2r17_lost_route_test(void);
extern void s2r17_lost_route_host(void);
extern void s2r17_lost_route_ordered(void);
extern void s2r17_lost_route_sign(void);
extern void s2r17_lost_route_done(void);
extern void s2r17_lost_route_plain(void);
extern void s2r17_lost_route_fence(void);
extern void s2r17_lost_route_return(void);
extern void s2r17_wrong_island(void);
extern void s2r17_wrong_island_add(void);
extern void s2r17_wrong_island_eor(void);
extern void s2r17_wrong_island_test(void);
extern void s2r17_wrong_island_host(void);
extern void s2r17_wrong_island_ordered(void);
extern void s2r17_wrong_island_sign(void);
extern void s2r17_wrong_island_done(void);
extern void s2r17_wrong_island_plain(void);
extern void s2r17_wrong_island_fence(void);
extern void s2r17_wrong_island_return(void);
extern void s2r20_old(void);
extern void s2r20_old_add(void);
extern void s2r20_old_eor(void);
extern void s2r20_old_test(void);
extern void s2r20_old_plain(void);
extern void s2r20_old_fence(void);
extern void s2r20_old_return(void);
extern void s2r20_old_host(void);
extern void s2r20_old_ordered(void);
extern void s2r20_old_sign(void);
extern void s2r20_old_done(void);
extern void s2r20_new(void);
extern void s2r20_new_add(void);
extern void s2r20_new_eor(void);
extern void s2r20_new_test(void);
extern void s2r20_new_host(void);
extern void s2r20_new_ordered(void);
extern void s2r20_new_sign(void);
extern void s2r20_new_done(void);
extern void s2r20_new_plain(void);
extern void s2r20_new_fence(void);
extern void s2r20_new_return(void);
extern void s2r20_island(void);
extern void s2r20_island_add(void);
extern void s2r20_island_eor(void);
extern void s2r20_island_test(void);
extern void s2r20_island_host(void);
extern void s2r20_island_ordered(void);
extern void s2r20_island_sign(void);
extern void s2r20_island_done(void);
extern void s2r20_island_plain(void);
extern void s2r20_island_fence(void);
extern void s2r20_island_return(void);
extern void s2r20_lost_fence(void);
extern void s2r20_lost_fence_add(void);
extern void s2r20_lost_fence_eor(void);
extern void s2r20_lost_fence_test(void);
extern void s2r20_lost_fence_host(void);
extern void s2r20_lost_fence_ordered(void);
extern void s2r20_lost_fence_sign(void);
extern void s2r20_lost_fence_done(void);
extern void s2r20_lost_fence_plain(void);
extern void s2r20_lost_fence_fence(void);
extern void s2r20_lost_fence_return(void);
extern void s2r20_wrong_cond(void);
extern void s2r20_wrong_cond_add(void);
extern void s2r20_wrong_cond_eor(void);
extern void s2r20_wrong_cond_test(void);
extern void s2r20_wrong_cond_host(void);
extern void s2r20_wrong_cond_ordered(void);
extern void s2r20_wrong_cond_sign(void);
extern void s2r20_wrong_cond_done(void);
extern void s2r20_wrong_cond_plain(void);
extern void s2r20_wrong_cond_fence(void);
extern void s2r20_wrong_cond_return(void);
extern void s2r20_lost_sign(void);
extern void s2r20_lost_sign_add(void);
extern void s2r20_lost_sign_eor(void);
extern void s2r20_lost_sign_test(void);
extern void s2r20_lost_sign_host(void);
extern void s2r20_lost_sign_ordered(void);
extern void s2r20_lost_sign_sign(void);
extern void s2r20_lost_sign_done(void);
extern void s2r20_lost_sign_plain(void);
extern void s2r20_lost_sign_fence(void);
extern void s2r20_lost_sign_return(void);
extern void s2r20_lost_route(void);
extern void s2r20_lost_route_add(void);
extern void s2r20_lost_route_eor(void);
extern void s2r20_lost_route_test(void);
extern void s2r20_lost_route_host(void);
extern void s2r20_lost_route_ordered(void);
extern void s2r20_lost_route_sign(void);
extern void s2r20_lost_route_done(void);
extern void s2r20_lost_route_plain(void);
extern void s2r20_lost_route_fence(void);
extern void s2r20_lost_route_return(void);
extern void s2r20_wrong_island(void);
extern void s2r20_wrong_island_add(void);
extern void s2r20_wrong_island_eor(void);
extern void s2r20_wrong_island_test(void);
extern void s2r20_wrong_island_host(void);
extern void s2r20_wrong_island_ordered(void);
extern void s2r20_wrong_island_sign(void);
extern void s2r20_wrong_island_done(void);
extern void s2r20_wrong_island_plain(void);
extern void s2r20_wrong_island_fence(void);
extern void s2r20_wrong_island_return(void);
extern void s3r14_old(void);
extern void s3r14_old_add(void);
extern void s3r14_old_eor(void);
extern void s3r14_old_test(void);
extern void s3r14_old_plain(void);
extern void s3r14_old_fence(void);
extern void s3r14_old_return(void);
extern void s3r14_old_host(void);
extern void s3r14_old_ordered(void);
extern void s3r14_old_done(void);
extern void s3r14_new(void);
extern void s3r14_new_add(void);
extern void s3r14_new_eor(void);
extern void s3r14_new_test(void);
extern void s3r14_new_host(void);
extern void s3r14_new_ordered(void);
extern void s3r14_new_done(void);
extern void s3r14_new_plain(void);
extern void s3r14_new_fence(void);
extern void s3r14_new_return(void);
extern void s3r14_island(void);
extern void s3r14_island_add(void);
extern void s3r14_island_eor(void);
extern void s3r14_island_test(void);
extern void s3r14_island_host(void);
extern void s3r14_island_ordered(void);
extern void s3r14_island_done(void);
extern void s3r14_island_plain(void);
extern void s3r14_island_fence(void);
extern void s3r14_island_return(void);
extern void s3r14_lost_fence(void);
extern void s3r14_lost_fence_add(void);
extern void s3r14_lost_fence_eor(void);
extern void s3r14_lost_fence_test(void);
extern void s3r14_lost_fence_host(void);
extern void s3r14_lost_fence_ordered(void);
extern void s3r14_lost_fence_done(void);
extern void s3r14_lost_fence_plain(void);
extern void s3r14_lost_fence_fence(void);
extern void s3r14_lost_fence_return(void);
extern void s3r14_wrong_cond(void);
extern void s3r14_wrong_cond_add(void);
extern void s3r14_wrong_cond_eor(void);
extern void s3r14_wrong_cond_test(void);
extern void s3r14_wrong_cond_host(void);
extern void s3r14_wrong_cond_ordered(void);
extern void s3r14_wrong_cond_done(void);
extern void s3r14_wrong_cond_plain(void);
extern void s3r14_wrong_cond_fence(void);
extern void s3r14_wrong_cond_return(void);
extern void s3r14_lost_sign(void);
extern void s3r14_lost_sign_add(void);
extern void s3r14_lost_sign_eor(void);
extern void s3r14_lost_sign_test(void);
extern void s3r14_lost_sign_host(void);
extern void s3r14_lost_sign_ordered(void);
extern void s3r14_lost_sign_done(void);
extern void s3r14_lost_sign_plain(void);
extern void s3r14_lost_sign_fence(void);
extern void s3r14_lost_sign_return(void);
extern void s3r14_lost_route(void);
extern void s3r14_lost_route_add(void);
extern void s3r14_lost_route_eor(void);
extern void s3r14_lost_route_test(void);
extern void s3r14_lost_route_host(void);
extern void s3r14_lost_route_ordered(void);
extern void s3r14_lost_route_done(void);
extern void s3r14_lost_route_plain(void);
extern void s3r14_lost_route_fence(void);
extern void s3r14_lost_route_return(void);
extern void s3r14_wrong_island(void);
extern void s3r14_wrong_island_add(void);
extern void s3r14_wrong_island_eor(void);
extern void s3r14_wrong_island_test(void);
extern void s3r14_wrong_island_host(void);
extern void s3r14_wrong_island_ordered(void);
extern void s3r14_wrong_island_done(void);
extern void s3r14_wrong_island_plain(void);
extern void s3r14_wrong_island_fence(void);
extern void s3r14_wrong_island_return(void);
extern void s3r16_old(void);
extern void s3r16_old_add(void);
extern void s3r16_old_eor(void);
extern void s3r16_old_test(void);
extern void s3r16_old_plain(void);
extern void s3r16_old_fence(void);
extern void s3r16_old_return(void);
extern void s3r16_old_host(void);
extern void s3r16_old_ordered(void);
extern void s3r16_old_done(void);
extern void s3r16_new(void);
extern void s3r16_new_add(void);
extern void s3r16_new_eor(void);
extern void s3r16_new_test(void);
extern void s3r16_new_host(void);
extern void s3r16_new_ordered(void);
extern void s3r16_new_done(void);
extern void s3r16_new_plain(void);
extern void s3r16_new_fence(void);
extern void s3r16_new_return(void);
extern void s3r16_island(void);
extern void s3r16_island_add(void);
extern void s3r16_island_eor(void);
extern void s3r16_island_test(void);
extern void s3r16_island_host(void);
extern void s3r16_island_ordered(void);
extern void s3r16_island_done(void);
extern void s3r16_island_plain(void);
extern void s3r16_island_fence(void);
extern void s3r16_island_return(void);
extern void s3r16_lost_fence(void);
extern void s3r16_lost_fence_add(void);
extern void s3r16_lost_fence_eor(void);
extern void s3r16_lost_fence_test(void);
extern void s3r16_lost_fence_host(void);
extern void s3r16_lost_fence_ordered(void);
extern void s3r16_lost_fence_done(void);
extern void s3r16_lost_fence_plain(void);
extern void s3r16_lost_fence_fence(void);
extern void s3r16_lost_fence_return(void);
extern void s3r16_wrong_cond(void);
extern void s3r16_wrong_cond_add(void);
extern void s3r16_wrong_cond_eor(void);
extern void s3r16_wrong_cond_test(void);
extern void s3r16_wrong_cond_host(void);
extern void s3r16_wrong_cond_ordered(void);
extern void s3r16_wrong_cond_done(void);
extern void s3r16_wrong_cond_plain(void);
extern void s3r16_wrong_cond_fence(void);
extern void s3r16_wrong_cond_return(void);
extern void s3r16_lost_sign(void);
extern void s3r16_lost_sign_add(void);
extern void s3r16_lost_sign_eor(void);
extern void s3r16_lost_sign_test(void);
extern void s3r16_lost_sign_host(void);
extern void s3r16_lost_sign_ordered(void);
extern void s3r16_lost_sign_done(void);
extern void s3r16_lost_sign_plain(void);
extern void s3r16_lost_sign_fence(void);
extern void s3r16_lost_sign_return(void);
extern void s3r16_lost_route(void);
extern void s3r16_lost_route_add(void);
extern void s3r16_lost_route_eor(void);
extern void s3r16_lost_route_test(void);
extern void s3r16_lost_route_host(void);
extern void s3r16_lost_route_ordered(void);
extern void s3r16_lost_route_done(void);
extern void s3r16_lost_route_plain(void);
extern void s3r16_lost_route_fence(void);
extern void s3r16_lost_route_return(void);
extern void s3r16_wrong_island(void);
extern void s3r16_wrong_island_add(void);
extern void s3r16_wrong_island_eor(void);
extern void s3r16_wrong_island_test(void);
extern void s3r16_wrong_island_host(void);
extern void s3r16_wrong_island_ordered(void);
extern void s3r16_wrong_island_done(void);
extern void s3r16_wrong_island_plain(void);
extern void s3r16_wrong_island_fence(void);
extern void s3r16_wrong_island_return(void);
extern void s3r17_old(void);
extern void s3r17_old_add(void);
extern void s3r17_old_eor(void);
extern void s3r17_old_test(void);
extern void s3r17_old_plain(void);
extern void s3r17_old_fence(void);
extern void s3r17_old_return(void);
extern void s3r17_old_host(void);
extern void s3r17_old_ordered(void);
extern void s3r17_old_done(void);
extern void s3r17_new(void);
extern void s3r17_new_add(void);
extern void s3r17_new_eor(void);
extern void s3r17_new_test(void);
extern void s3r17_new_host(void);
extern void s3r17_new_ordered(void);
extern void s3r17_new_done(void);
extern void s3r17_new_plain(void);
extern void s3r17_new_fence(void);
extern void s3r17_new_return(void);
extern void s3r17_island(void);
extern void s3r17_island_add(void);
extern void s3r17_island_eor(void);
extern void s3r17_island_test(void);
extern void s3r17_island_host(void);
extern void s3r17_island_ordered(void);
extern void s3r17_island_done(void);
extern void s3r17_island_plain(void);
extern void s3r17_island_fence(void);
extern void s3r17_island_return(void);
extern void s3r17_lost_fence(void);
extern void s3r17_lost_fence_add(void);
extern void s3r17_lost_fence_eor(void);
extern void s3r17_lost_fence_test(void);
extern void s3r17_lost_fence_host(void);
extern void s3r17_lost_fence_ordered(void);
extern void s3r17_lost_fence_done(void);
extern void s3r17_lost_fence_plain(void);
extern void s3r17_lost_fence_fence(void);
extern void s3r17_lost_fence_return(void);
extern void s3r17_wrong_cond(void);
extern void s3r17_wrong_cond_add(void);
extern void s3r17_wrong_cond_eor(void);
extern void s3r17_wrong_cond_test(void);
extern void s3r17_wrong_cond_host(void);
extern void s3r17_wrong_cond_ordered(void);
extern void s3r17_wrong_cond_done(void);
extern void s3r17_wrong_cond_plain(void);
extern void s3r17_wrong_cond_fence(void);
extern void s3r17_wrong_cond_return(void);
extern void s3r17_lost_sign(void);
extern void s3r17_lost_sign_add(void);
extern void s3r17_lost_sign_eor(void);
extern void s3r17_lost_sign_test(void);
extern void s3r17_lost_sign_host(void);
extern void s3r17_lost_sign_ordered(void);
extern void s3r17_lost_sign_done(void);
extern void s3r17_lost_sign_plain(void);
extern void s3r17_lost_sign_fence(void);
extern void s3r17_lost_sign_return(void);
extern void s3r17_lost_route(void);
extern void s3r17_lost_route_add(void);
extern void s3r17_lost_route_eor(void);
extern void s3r17_lost_route_test(void);
extern void s3r17_lost_route_host(void);
extern void s3r17_lost_route_ordered(void);
extern void s3r17_lost_route_done(void);
extern void s3r17_lost_route_plain(void);
extern void s3r17_lost_route_fence(void);
extern void s3r17_lost_route_return(void);
extern void s3r17_wrong_island(void);
extern void s3r17_wrong_island_add(void);
extern void s3r17_wrong_island_eor(void);
extern void s3r17_wrong_island_test(void);
extern void s3r17_wrong_island_host(void);
extern void s3r17_wrong_island_ordered(void);
extern void s3r17_wrong_island_done(void);
extern void s3r17_wrong_island_plain(void);
extern void s3r17_wrong_island_fence(void);
extern void s3r17_wrong_island_return(void);
extern void s3r20_old(void);
extern void s3r20_old_add(void);
extern void s3r20_old_eor(void);
extern void s3r20_old_test(void);
extern void s3r20_old_plain(void);
extern void s3r20_old_fence(void);
extern void s3r20_old_return(void);
extern void s3r20_old_host(void);
extern void s3r20_old_ordered(void);
extern void s3r20_old_done(void);
extern void s3r20_new(void);
extern void s3r20_new_add(void);
extern void s3r20_new_eor(void);
extern void s3r20_new_test(void);
extern void s3r20_new_host(void);
extern void s3r20_new_ordered(void);
extern void s3r20_new_done(void);
extern void s3r20_new_plain(void);
extern void s3r20_new_fence(void);
extern void s3r20_new_return(void);
extern void s3r20_island(void);
extern void s3r20_island_add(void);
extern void s3r20_island_eor(void);
extern void s3r20_island_test(void);
extern void s3r20_island_host(void);
extern void s3r20_island_ordered(void);
extern void s3r20_island_done(void);
extern void s3r20_island_plain(void);
extern void s3r20_island_fence(void);
extern void s3r20_island_return(void);
extern void s3r20_lost_fence(void);
extern void s3r20_lost_fence_add(void);
extern void s3r20_lost_fence_eor(void);
extern void s3r20_lost_fence_test(void);
extern void s3r20_lost_fence_host(void);
extern void s3r20_lost_fence_ordered(void);
extern void s3r20_lost_fence_done(void);
extern void s3r20_lost_fence_plain(void);
extern void s3r20_lost_fence_fence(void);
extern void s3r20_lost_fence_return(void);
extern void s3r20_wrong_cond(void);
extern void s3r20_wrong_cond_add(void);
extern void s3r20_wrong_cond_eor(void);
extern void s3r20_wrong_cond_test(void);
extern void s3r20_wrong_cond_host(void);
extern void s3r20_wrong_cond_ordered(void);
extern void s3r20_wrong_cond_done(void);
extern void s3r20_wrong_cond_plain(void);
extern void s3r20_wrong_cond_fence(void);
extern void s3r20_wrong_cond_return(void);
extern void s3r20_lost_sign(void);
extern void s3r20_lost_sign_add(void);
extern void s3r20_lost_sign_eor(void);
extern void s3r20_lost_sign_test(void);
extern void s3r20_lost_sign_host(void);
extern void s3r20_lost_sign_ordered(void);
extern void s3r20_lost_sign_done(void);
extern void s3r20_lost_sign_plain(void);
extern void s3r20_lost_sign_fence(void);
extern void s3r20_lost_sign_return(void);
extern void s3r20_lost_route(void);
extern void s3r20_lost_route_add(void);
extern void s3r20_lost_route_eor(void);
extern void s3r20_lost_route_test(void);
extern void s3r20_lost_route_host(void);
extern void s3r20_lost_route_ordered(void);
extern void s3r20_lost_route_done(void);
extern void s3r20_lost_route_plain(void);
extern void s3r20_lost_route_fence(void);
extern void s3r20_lost_route_return(void);
extern void s3r20_wrong_island(void);
extern void s3r20_wrong_island_add(void);
extern void s3r20_wrong_island_eor(void);
extern void s3r20_wrong_island_test(void);
extern void s3r20_wrong_island_host(void);
extern void s3r20_wrong_island_ordered(void);
extern void s3r20_wrong_island_done(void);
extern void s3r20_wrong_island_plain(void);
extern void s3r20_wrong_island_fence(void);
extern void s3r20_wrong_island_return(void);
extern void s4r14_old(void);
extern void s4r14_old_add(void);
extern void s4r14_old_eor(void);
extern void s4r14_old_test(void);
extern void s4r14_old_plain(void);
extern void s4r14_old_fence(void);
extern void s4r14_old_return(void);
extern void s4r14_old_host(void);
extern void s4r14_old_ordered(void);
extern void s4r14_old_sign(void);
extern void s4r14_old_done(void);
extern void s4r14_new(void);
extern void s4r14_new_add(void);
extern void s4r14_new_eor(void);
extern void s4r14_new_test(void);
extern void s4r14_new_host(void);
extern void s4r14_new_ordered(void);
extern void s4r14_new_sign(void);
extern void s4r14_new_done(void);
extern void s4r14_new_plain(void);
extern void s4r14_new_fence(void);
extern void s4r14_new_return(void);
extern void s4r14_island(void);
extern void s4r14_island_add(void);
extern void s4r14_island_eor(void);
extern void s4r14_island_test(void);
extern void s4r14_island_host(void);
extern void s4r14_island_ordered(void);
extern void s4r14_island_sign(void);
extern void s4r14_island_done(void);
extern void s4r14_island_plain(void);
extern void s4r14_island_fence(void);
extern void s4r14_island_return(void);
extern void s4r14_lost_fence(void);
extern void s4r14_lost_fence_add(void);
extern void s4r14_lost_fence_eor(void);
extern void s4r14_lost_fence_test(void);
extern void s4r14_lost_fence_host(void);
extern void s4r14_lost_fence_ordered(void);
extern void s4r14_lost_fence_sign(void);
extern void s4r14_lost_fence_done(void);
extern void s4r14_lost_fence_plain(void);
extern void s4r14_lost_fence_fence(void);
extern void s4r14_lost_fence_return(void);
extern void s4r14_wrong_cond(void);
extern void s4r14_wrong_cond_add(void);
extern void s4r14_wrong_cond_eor(void);
extern void s4r14_wrong_cond_test(void);
extern void s4r14_wrong_cond_host(void);
extern void s4r14_wrong_cond_ordered(void);
extern void s4r14_wrong_cond_sign(void);
extern void s4r14_wrong_cond_done(void);
extern void s4r14_wrong_cond_plain(void);
extern void s4r14_wrong_cond_fence(void);
extern void s4r14_wrong_cond_return(void);
extern void s4r14_lost_sign(void);
extern void s4r14_lost_sign_add(void);
extern void s4r14_lost_sign_eor(void);
extern void s4r14_lost_sign_test(void);
extern void s4r14_lost_sign_host(void);
extern void s4r14_lost_sign_ordered(void);
extern void s4r14_lost_sign_sign(void);
extern void s4r14_lost_sign_done(void);
extern void s4r14_lost_sign_plain(void);
extern void s4r14_lost_sign_fence(void);
extern void s4r14_lost_sign_return(void);
extern void s4r14_lost_route(void);
extern void s4r14_lost_route_add(void);
extern void s4r14_lost_route_eor(void);
extern void s4r14_lost_route_test(void);
extern void s4r14_lost_route_host(void);
extern void s4r14_lost_route_ordered(void);
extern void s4r14_lost_route_sign(void);
extern void s4r14_lost_route_done(void);
extern void s4r14_lost_route_plain(void);
extern void s4r14_lost_route_fence(void);
extern void s4r14_lost_route_return(void);
extern void s4r14_wrong_island(void);
extern void s4r14_wrong_island_add(void);
extern void s4r14_wrong_island_eor(void);
extern void s4r14_wrong_island_test(void);
extern void s4r14_wrong_island_host(void);
extern void s4r14_wrong_island_ordered(void);
extern void s4r14_wrong_island_sign(void);
extern void s4r14_wrong_island_done(void);
extern void s4r14_wrong_island_plain(void);
extern void s4r14_wrong_island_fence(void);
extern void s4r14_wrong_island_return(void);
extern void s4r16_old(void);
extern void s4r16_old_add(void);
extern void s4r16_old_eor(void);
extern void s4r16_old_test(void);
extern void s4r16_old_plain(void);
extern void s4r16_old_fence(void);
extern void s4r16_old_return(void);
extern void s4r16_old_host(void);
extern void s4r16_old_ordered(void);
extern void s4r16_old_sign(void);
extern void s4r16_old_done(void);
extern void s4r16_new(void);
extern void s4r16_new_add(void);
extern void s4r16_new_eor(void);
extern void s4r16_new_test(void);
extern void s4r16_new_host(void);
extern void s4r16_new_ordered(void);
extern void s4r16_new_sign(void);
extern void s4r16_new_done(void);
extern void s4r16_new_plain(void);
extern void s4r16_new_fence(void);
extern void s4r16_new_return(void);
extern void s4r16_island(void);
extern void s4r16_island_add(void);
extern void s4r16_island_eor(void);
extern void s4r16_island_test(void);
extern void s4r16_island_host(void);
extern void s4r16_island_ordered(void);
extern void s4r16_island_sign(void);
extern void s4r16_island_done(void);
extern void s4r16_island_plain(void);
extern void s4r16_island_fence(void);
extern void s4r16_island_return(void);
extern void s4r16_lost_fence(void);
extern void s4r16_lost_fence_add(void);
extern void s4r16_lost_fence_eor(void);
extern void s4r16_lost_fence_test(void);
extern void s4r16_lost_fence_host(void);
extern void s4r16_lost_fence_ordered(void);
extern void s4r16_lost_fence_sign(void);
extern void s4r16_lost_fence_done(void);
extern void s4r16_lost_fence_plain(void);
extern void s4r16_lost_fence_fence(void);
extern void s4r16_lost_fence_return(void);
extern void s4r16_wrong_cond(void);
extern void s4r16_wrong_cond_add(void);
extern void s4r16_wrong_cond_eor(void);
extern void s4r16_wrong_cond_test(void);
extern void s4r16_wrong_cond_host(void);
extern void s4r16_wrong_cond_ordered(void);
extern void s4r16_wrong_cond_sign(void);
extern void s4r16_wrong_cond_done(void);
extern void s4r16_wrong_cond_plain(void);
extern void s4r16_wrong_cond_fence(void);
extern void s4r16_wrong_cond_return(void);
extern void s4r16_lost_sign(void);
extern void s4r16_lost_sign_add(void);
extern void s4r16_lost_sign_eor(void);
extern void s4r16_lost_sign_test(void);
extern void s4r16_lost_sign_host(void);
extern void s4r16_lost_sign_ordered(void);
extern void s4r16_lost_sign_sign(void);
extern void s4r16_lost_sign_done(void);
extern void s4r16_lost_sign_plain(void);
extern void s4r16_lost_sign_fence(void);
extern void s4r16_lost_sign_return(void);
extern void s4r16_lost_route(void);
extern void s4r16_lost_route_add(void);
extern void s4r16_lost_route_eor(void);
extern void s4r16_lost_route_test(void);
extern void s4r16_lost_route_host(void);
extern void s4r16_lost_route_ordered(void);
extern void s4r16_lost_route_sign(void);
extern void s4r16_lost_route_done(void);
extern void s4r16_lost_route_plain(void);
extern void s4r16_lost_route_fence(void);
extern void s4r16_lost_route_return(void);
extern void s4r16_wrong_island(void);
extern void s4r16_wrong_island_add(void);
extern void s4r16_wrong_island_eor(void);
extern void s4r16_wrong_island_test(void);
extern void s4r16_wrong_island_host(void);
extern void s4r16_wrong_island_ordered(void);
extern void s4r16_wrong_island_sign(void);
extern void s4r16_wrong_island_done(void);
extern void s4r16_wrong_island_plain(void);
extern void s4r16_wrong_island_fence(void);
extern void s4r16_wrong_island_return(void);
extern void s4r17_old(void);
extern void s4r17_old_add(void);
extern void s4r17_old_eor(void);
extern void s4r17_old_test(void);
extern void s4r17_old_plain(void);
extern void s4r17_old_fence(void);
extern void s4r17_old_return(void);
extern void s4r17_old_host(void);
extern void s4r17_old_ordered(void);
extern void s4r17_old_sign(void);
extern void s4r17_old_done(void);
extern void s4r17_new(void);
extern void s4r17_new_add(void);
extern void s4r17_new_eor(void);
extern void s4r17_new_test(void);
extern void s4r17_new_host(void);
extern void s4r17_new_ordered(void);
extern void s4r17_new_sign(void);
extern void s4r17_new_done(void);
extern void s4r17_new_plain(void);
extern void s4r17_new_fence(void);
extern void s4r17_new_return(void);
extern void s4r17_island(void);
extern void s4r17_island_add(void);
extern void s4r17_island_eor(void);
extern void s4r17_island_test(void);
extern void s4r17_island_host(void);
extern void s4r17_island_ordered(void);
extern void s4r17_island_sign(void);
extern void s4r17_island_done(void);
extern void s4r17_island_plain(void);
extern void s4r17_island_fence(void);
extern void s4r17_island_return(void);
extern void s4r17_lost_fence(void);
extern void s4r17_lost_fence_add(void);
extern void s4r17_lost_fence_eor(void);
extern void s4r17_lost_fence_test(void);
extern void s4r17_lost_fence_host(void);
extern void s4r17_lost_fence_ordered(void);
extern void s4r17_lost_fence_sign(void);
extern void s4r17_lost_fence_done(void);
extern void s4r17_lost_fence_plain(void);
extern void s4r17_lost_fence_fence(void);
extern void s4r17_lost_fence_return(void);
extern void s4r17_wrong_cond(void);
extern void s4r17_wrong_cond_add(void);
extern void s4r17_wrong_cond_eor(void);
extern void s4r17_wrong_cond_test(void);
extern void s4r17_wrong_cond_host(void);
extern void s4r17_wrong_cond_ordered(void);
extern void s4r17_wrong_cond_sign(void);
extern void s4r17_wrong_cond_done(void);
extern void s4r17_wrong_cond_plain(void);
extern void s4r17_wrong_cond_fence(void);
extern void s4r17_wrong_cond_return(void);
extern void s4r17_lost_sign(void);
extern void s4r17_lost_sign_add(void);
extern void s4r17_lost_sign_eor(void);
extern void s4r17_lost_sign_test(void);
extern void s4r17_lost_sign_host(void);
extern void s4r17_lost_sign_ordered(void);
extern void s4r17_lost_sign_sign(void);
extern void s4r17_lost_sign_done(void);
extern void s4r17_lost_sign_plain(void);
extern void s4r17_lost_sign_fence(void);
extern void s4r17_lost_sign_return(void);
extern void s4r17_lost_route(void);
extern void s4r17_lost_route_add(void);
extern void s4r17_lost_route_eor(void);
extern void s4r17_lost_route_test(void);
extern void s4r17_lost_route_host(void);
extern void s4r17_lost_route_ordered(void);
extern void s4r17_lost_route_sign(void);
extern void s4r17_lost_route_done(void);
extern void s4r17_lost_route_plain(void);
extern void s4r17_lost_route_fence(void);
extern void s4r17_lost_route_return(void);
extern void s4r17_wrong_island(void);
extern void s4r17_wrong_island_add(void);
extern void s4r17_wrong_island_eor(void);
extern void s4r17_wrong_island_test(void);
extern void s4r17_wrong_island_host(void);
extern void s4r17_wrong_island_ordered(void);
extern void s4r17_wrong_island_sign(void);
extern void s4r17_wrong_island_done(void);
extern void s4r17_wrong_island_plain(void);
extern void s4r17_wrong_island_fence(void);
extern void s4r17_wrong_island_return(void);
extern void s4r20_old(void);
extern void s4r20_old_add(void);
extern void s4r20_old_eor(void);
extern void s4r20_old_test(void);
extern void s4r20_old_plain(void);
extern void s4r20_old_fence(void);
extern void s4r20_old_return(void);
extern void s4r20_old_host(void);
extern void s4r20_old_ordered(void);
extern void s4r20_old_sign(void);
extern void s4r20_old_done(void);
extern void s4r20_new(void);
extern void s4r20_new_add(void);
extern void s4r20_new_eor(void);
extern void s4r20_new_test(void);
extern void s4r20_new_host(void);
extern void s4r20_new_ordered(void);
extern void s4r20_new_sign(void);
extern void s4r20_new_done(void);
extern void s4r20_new_plain(void);
extern void s4r20_new_fence(void);
extern void s4r20_new_return(void);
extern void s4r20_island(void);
extern void s4r20_island_add(void);
extern void s4r20_island_eor(void);
extern void s4r20_island_test(void);
extern void s4r20_island_host(void);
extern void s4r20_island_ordered(void);
extern void s4r20_island_sign(void);
extern void s4r20_island_done(void);
extern void s4r20_island_plain(void);
extern void s4r20_island_fence(void);
extern void s4r20_island_return(void);
extern void s4r20_lost_fence(void);
extern void s4r20_lost_fence_add(void);
extern void s4r20_lost_fence_eor(void);
extern void s4r20_lost_fence_test(void);
extern void s4r20_lost_fence_host(void);
extern void s4r20_lost_fence_ordered(void);
extern void s4r20_lost_fence_sign(void);
extern void s4r20_lost_fence_done(void);
extern void s4r20_lost_fence_plain(void);
extern void s4r20_lost_fence_fence(void);
extern void s4r20_lost_fence_return(void);
extern void s4r20_wrong_cond(void);
extern void s4r20_wrong_cond_add(void);
extern void s4r20_wrong_cond_eor(void);
extern void s4r20_wrong_cond_test(void);
extern void s4r20_wrong_cond_host(void);
extern void s4r20_wrong_cond_ordered(void);
extern void s4r20_wrong_cond_sign(void);
extern void s4r20_wrong_cond_done(void);
extern void s4r20_wrong_cond_plain(void);
extern void s4r20_wrong_cond_fence(void);
extern void s4r20_wrong_cond_return(void);
extern void s4r20_lost_sign(void);
extern void s4r20_lost_sign_add(void);
extern void s4r20_lost_sign_eor(void);
extern void s4r20_lost_sign_test(void);
extern void s4r20_lost_sign_host(void);
extern void s4r20_lost_sign_ordered(void);
extern void s4r20_lost_sign_sign(void);
extern void s4r20_lost_sign_done(void);
extern void s4r20_lost_sign_plain(void);
extern void s4r20_lost_sign_fence(void);
extern void s4r20_lost_sign_return(void);
extern void s4r20_lost_route(void);
extern void s4r20_lost_route_add(void);
extern void s4r20_lost_route_eor(void);
extern void s4r20_lost_route_test(void);
extern void s4r20_lost_route_host(void);
extern void s4r20_lost_route_ordered(void);
extern void s4r20_lost_route_sign(void);
extern void s4r20_lost_route_done(void);
extern void s4r20_lost_route_plain(void);
extern void s4r20_lost_route_fence(void);
extern void s4r20_lost_route_return(void);
extern void s4r20_wrong_island(void);
extern void s4r20_wrong_island_add(void);
extern void s4r20_wrong_island_eor(void);
extern void s4r20_wrong_island_test(void);
extern void s4r20_wrong_island_host(void);
extern void s4r20_wrong_island_ordered(void);
extern void s4r20_wrong_island_sign(void);
extern void s4r20_wrong_island_done(void);
extern void s4r20_wrong_island_plain(void);
extern void s4r20_wrong_island_fence(void);
extern void s4r20_wrong_island_return(void);
extern void s5r14_old(void);
extern void s5r14_old_add(void);
extern void s5r14_old_eor(void);
extern void s5r14_old_test(void);
extern void s5r14_old_plain(void);
extern void s5r14_old_fence(void);
extern void s5r14_old_return(void);
extern void s5r14_old_host(void);
extern void s5r14_old_ordered(void);
extern void s5r14_old_done(void);
extern void s5r14_new(void);
extern void s5r14_new_add(void);
extern void s5r14_new_eor(void);
extern void s5r14_new_test(void);
extern void s5r14_new_host(void);
extern void s5r14_new_ordered(void);
extern void s5r14_new_done(void);
extern void s5r14_new_plain(void);
extern void s5r14_new_fence(void);
extern void s5r14_new_return(void);
extern void s5r14_island(void);
extern void s5r14_island_add(void);
extern void s5r14_island_eor(void);
extern void s5r14_island_test(void);
extern void s5r14_island_host(void);
extern void s5r14_island_ordered(void);
extern void s5r14_island_done(void);
extern void s5r14_island_plain(void);
extern void s5r14_island_fence(void);
extern void s5r14_island_return(void);
extern void s5r14_lost_fence(void);
extern void s5r14_lost_fence_add(void);
extern void s5r14_lost_fence_eor(void);
extern void s5r14_lost_fence_test(void);
extern void s5r14_lost_fence_host(void);
extern void s5r14_lost_fence_ordered(void);
extern void s5r14_lost_fence_done(void);
extern void s5r14_lost_fence_plain(void);
extern void s5r14_lost_fence_fence(void);
extern void s5r14_lost_fence_return(void);
extern void s5r14_wrong_cond(void);
extern void s5r14_wrong_cond_add(void);
extern void s5r14_wrong_cond_eor(void);
extern void s5r14_wrong_cond_test(void);
extern void s5r14_wrong_cond_host(void);
extern void s5r14_wrong_cond_ordered(void);
extern void s5r14_wrong_cond_done(void);
extern void s5r14_wrong_cond_plain(void);
extern void s5r14_wrong_cond_fence(void);
extern void s5r14_wrong_cond_return(void);
extern void s5r14_lost_sign(void);
extern void s5r14_lost_sign_add(void);
extern void s5r14_lost_sign_eor(void);
extern void s5r14_lost_sign_test(void);
extern void s5r14_lost_sign_host(void);
extern void s5r14_lost_sign_ordered(void);
extern void s5r14_lost_sign_done(void);
extern void s5r14_lost_sign_plain(void);
extern void s5r14_lost_sign_fence(void);
extern void s5r14_lost_sign_return(void);
extern void s5r14_lost_route(void);
extern void s5r14_lost_route_add(void);
extern void s5r14_lost_route_eor(void);
extern void s5r14_lost_route_test(void);
extern void s5r14_lost_route_host(void);
extern void s5r14_lost_route_ordered(void);
extern void s5r14_lost_route_done(void);
extern void s5r14_lost_route_plain(void);
extern void s5r14_lost_route_fence(void);
extern void s5r14_lost_route_return(void);
extern void s5r14_wrong_island(void);
extern void s5r14_wrong_island_add(void);
extern void s5r14_wrong_island_eor(void);
extern void s5r14_wrong_island_test(void);
extern void s5r14_wrong_island_host(void);
extern void s5r14_wrong_island_ordered(void);
extern void s5r14_wrong_island_done(void);
extern void s5r14_wrong_island_plain(void);
extern void s5r14_wrong_island_fence(void);
extern void s5r14_wrong_island_return(void);
extern void s5r16_old(void);
extern void s5r16_old_add(void);
extern void s5r16_old_eor(void);
extern void s5r16_old_test(void);
extern void s5r16_old_plain(void);
extern void s5r16_old_fence(void);
extern void s5r16_old_return(void);
extern void s5r16_old_host(void);
extern void s5r16_old_ordered(void);
extern void s5r16_old_done(void);
extern void s5r16_new(void);
extern void s5r16_new_add(void);
extern void s5r16_new_eor(void);
extern void s5r16_new_test(void);
extern void s5r16_new_host(void);
extern void s5r16_new_ordered(void);
extern void s5r16_new_done(void);
extern void s5r16_new_plain(void);
extern void s5r16_new_fence(void);
extern void s5r16_new_return(void);
extern void s5r16_island(void);
extern void s5r16_island_add(void);
extern void s5r16_island_eor(void);
extern void s5r16_island_test(void);
extern void s5r16_island_host(void);
extern void s5r16_island_ordered(void);
extern void s5r16_island_done(void);
extern void s5r16_island_plain(void);
extern void s5r16_island_fence(void);
extern void s5r16_island_return(void);
extern void s5r16_lost_fence(void);
extern void s5r16_lost_fence_add(void);
extern void s5r16_lost_fence_eor(void);
extern void s5r16_lost_fence_test(void);
extern void s5r16_lost_fence_host(void);
extern void s5r16_lost_fence_ordered(void);
extern void s5r16_lost_fence_done(void);
extern void s5r16_lost_fence_plain(void);
extern void s5r16_lost_fence_fence(void);
extern void s5r16_lost_fence_return(void);
extern void s5r16_wrong_cond(void);
extern void s5r16_wrong_cond_add(void);
extern void s5r16_wrong_cond_eor(void);
extern void s5r16_wrong_cond_test(void);
extern void s5r16_wrong_cond_host(void);
extern void s5r16_wrong_cond_ordered(void);
extern void s5r16_wrong_cond_done(void);
extern void s5r16_wrong_cond_plain(void);
extern void s5r16_wrong_cond_fence(void);
extern void s5r16_wrong_cond_return(void);
extern void s5r16_lost_sign(void);
extern void s5r16_lost_sign_add(void);
extern void s5r16_lost_sign_eor(void);
extern void s5r16_lost_sign_test(void);
extern void s5r16_lost_sign_host(void);
extern void s5r16_lost_sign_ordered(void);
extern void s5r16_lost_sign_done(void);
extern void s5r16_lost_sign_plain(void);
extern void s5r16_lost_sign_fence(void);
extern void s5r16_lost_sign_return(void);
extern void s5r16_lost_route(void);
extern void s5r16_lost_route_add(void);
extern void s5r16_lost_route_eor(void);
extern void s5r16_lost_route_test(void);
extern void s5r16_lost_route_host(void);
extern void s5r16_lost_route_ordered(void);
extern void s5r16_lost_route_done(void);
extern void s5r16_lost_route_plain(void);
extern void s5r16_lost_route_fence(void);
extern void s5r16_lost_route_return(void);
extern void s5r16_wrong_island(void);
extern void s5r16_wrong_island_add(void);
extern void s5r16_wrong_island_eor(void);
extern void s5r16_wrong_island_test(void);
extern void s5r16_wrong_island_host(void);
extern void s5r16_wrong_island_ordered(void);
extern void s5r16_wrong_island_done(void);
extern void s5r16_wrong_island_plain(void);
extern void s5r16_wrong_island_fence(void);
extern void s5r16_wrong_island_return(void);
extern void s5r17_old(void);
extern void s5r17_old_add(void);
extern void s5r17_old_eor(void);
extern void s5r17_old_test(void);
extern void s5r17_old_plain(void);
extern void s5r17_old_fence(void);
extern void s5r17_old_return(void);
extern void s5r17_old_host(void);
extern void s5r17_old_ordered(void);
extern void s5r17_old_done(void);
extern void s5r17_new(void);
extern void s5r17_new_add(void);
extern void s5r17_new_eor(void);
extern void s5r17_new_test(void);
extern void s5r17_new_host(void);
extern void s5r17_new_ordered(void);
extern void s5r17_new_done(void);
extern void s5r17_new_plain(void);
extern void s5r17_new_fence(void);
extern void s5r17_new_return(void);
extern void s5r17_island(void);
extern void s5r17_island_add(void);
extern void s5r17_island_eor(void);
extern void s5r17_island_test(void);
extern void s5r17_island_host(void);
extern void s5r17_island_ordered(void);
extern void s5r17_island_done(void);
extern void s5r17_island_plain(void);
extern void s5r17_island_fence(void);
extern void s5r17_island_return(void);
extern void s5r17_lost_fence(void);
extern void s5r17_lost_fence_add(void);
extern void s5r17_lost_fence_eor(void);
extern void s5r17_lost_fence_test(void);
extern void s5r17_lost_fence_host(void);
extern void s5r17_lost_fence_ordered(void);
extern void s5r17_lost_fence_done(void);
extern void s5r17_lost_fence_plain(void);
extern void s5r17_lost_fence_fence(void);
extern void s5r17_lost_fence_return(void);
extern void s5r17_wrong_cond(void);
extern void s5r17_wrong_cond_add(void);
extern void s5r17_wrong_cond_eor(void);
extern void s5r17_wrong_cond_test(void);
extern void s5r17_wrong_cond_host(void);
extern void s5r17_wrong_cond_ordered(void);
extern void s5r17_wrong_cond_done(void);
extern void s5r17_wrong_cond_plain(void);
extern void s5r17_wrong_cond_fence(void);
extern void s5r17_wrong_cond_return(void);
extern void s5r17_lost_sign(void);
extern void s5r17_lost_sign_add(void);
extern void s5r17_lost_sign_eor(void);
extern void s5r17_lost_sign_test(void);
extern void s5r17_lost_sign_host(void);
extern void s5r17_lost_sign_ordered(void);
extern void s5r17_lost_sign_done(void);
extern void s5r17_lost_sign_plain(void);
extern void s5r17_lost_sign_fence(void);
extern void s5r17_lost_sign_return(void);
extern void s5r17_lost_route(void);
extern void s5r17_lost_route_add(void);
extern void s5r17_lost_route_eor(void);
extern void s5r17_lost_route_test(void);
extern void s5r17_lost_route_host(void);
extern void s5r17_lost_route_ordered(void);
extern void s5r17_lost_route_done(void);
extern void s5r17_lost_route_plain(void);
extern void s5r17_lost_route_fence(void);
extern void s5r17_lost_route_return(void);
extern void s5r17_wrong_island(void);
extern void s5r17_wrong_island_add(void);
extern void s5r17_wrong_island_eor(void);
extern void s5r17_wrong_island_test(void);
extern void s5r17_wrong_island_host(void);
extern void s5r17_wrong_island_ordered(void);
extern void s5r17_wrong_island_done(void);
extern void s5r17_wrong_island_plain(void);
extern void s5r17_wrong_island_fence(void);
extern void s5r17_wrong_island_return(void);
extern void s5r20_old(void);
extern void s5r20_old_add(void);
extern void s5r20_old_eor(void);
extern void s5r20_old_test(void);
extern void s5r20_old_plain(void);
extern void s5r20_old_fence(void);
extern void s5r20_old_return(void);
extern void s5r20_old_host(void);
extern void s5r20_old_ordered(void);
extern void s5r20_old_done(void);
extern void s5r20_new(void);
extern void s5r20_new_add(void);
extern void s5r20_new_eor(void);
extern void s5r20_new_test(void);
extern void s5r20_new_host(void);
extern void s5r20_new_ordered(void);
extern void s5r20_new_done(void);
extern void s5r20_new_plain(void);
extern void s5r20_new_fence(void);
extern void s5r20_new_return(void);
extern void s5r20_island(void);
extern void s5r20_island_add(void);
extern void s5r20_island_eor(void);
extern void s5r20_island_test(void);
extern void s5r20_island_host(void);
extern void s5r20_island_ordered(void);
extern void s5r20_island_done(void);
extern void s5r20_island_plain(void);
extern void s5r20_island_fence(void);
extern void s5r20_island_return(void);
extern void s5r20_lost_fence(void);
extern void s5r20_lost_fence_add(void);
extern void s5r20_lost_fence_eor(void);
extern void s5r20_lost_fence_test(void);
extern void s5r20_lost_fence_host(void);
extern void s5r20_lost_fence_ordered(void);
extern void s5r20_lost_fence_done(void);
extern void s5r20_lost_fence_plain(void);
extern void s5r20_lost_fence_fence(void);
extern void s5r20_lost_fence_return(void);
extern void s5r20_wrong_cond(void);
extern void s5r20_wrong_cond_add(void);
extern void s5r20_wrong_cond_eor(void);
extern void s5r20_wrong_cond_test(void);
extern void s5r20_wrong_cond_host(void);
extern void s5r20_wrong_cond_ordered(void);
extern void s5r20_wrong_cond_done(void);
extern void s5r20_wrong_cond_plain(void);
extern void s5r20_wrong_cond_fence(void);
extern void s5r20_wrong_cond_return(void);
extern void s5r20_lost_sign(void);
extern void s5r20_lost_sign_add(void);
extern void s5r20_lost_sign_eor(void);
extern void s5r20_lost_sign_test(void);
extern void s5r20_lost_sign_host(void);
extern void s5r20_lost_sign_ordered(void);
extern void s5r20_lost_sign_done(void);
extern void s5r20_lost_sign_plain(void);
extern void s5r20_lost_sign_fence(void);
extern void s5r20_lost_sign_return(void);
extern void s5r20_lost_route(void);
extern void s5r20_lost_route_add(void);
extern void s5r20_lost_route_eor(void);
extern void s5r20_lost_route_test(void);
extern void s5r20_lost_route_host(void);
extern void s5r20_lost_route_ordered(void);
extern void s5r20_lost_route_done(void);
extern void s5r20_lost_route_plain(void);
extern void s5r20_lost_route_fence(void);
extern void s5r20_lost_route_return(void);
extern void s5r20_wrong_island(void);
extern void s5r20_wrong_island_add(void);
extern void s5r20_wrong_island_eor(void);
extern void s5r20_wrong_island_test(void);
extern void s5r20_wrong_island_host(void);
extern void s5r20_wrong_island_ordered(void);
extern void s5r20_wrong_island_done(void);
extern void s5r20_wrong_island_plain(void);
extern void s5r20_wrong_island_fence(void);
extern void s5r20_wrong_island_return(void);
extern void s6r14_old(void);
extern void s6r14_old_add(void);
extern void s6r14_old_eor(void);
extern void s6r14_old_test(void);
extern void s6r14_old_fence(void);
extern void s6r14_old_plain(void);
extern void s6r14_old_return(void);
extern void s6r14_old_host(void);
extern void s6r14_old_ordered(void);
extern void s6r14_old_done(void);
extern void s6r14_new(void);
extern void s6r14_new_add(void);
extern void s6r14_new_eor(void);
extern void s6r14_new_test(void);
extern void s6r14_new_host(void);
extern void s6r14_new_ordered(void);
extern void s6r14_new_done(void);
extern void s6r14_new_fence(void);
extern void s6r14_new_plain(void);
extern void s6r14_new_return(void);
extern void s6r14_island(void);
extern void s6r14_island_add(void);
extern void s6r14_island_eor(void);
extern void s6r14_island_test(void);
extern void s6r14_island_host(void);
extern void s6r14_island_ordered(void);
extern void s6r14_island_done(void);
extern void s6r14_island_fence(void);
extern void s6r14_island_plain(void);
extern void s6r14_island_return(void);
extern void s6r14_lost_fence(void);
extern void s6r14_lost_fence_add(void);
extern void s6r14_lost_fence_eor(void);
extern void s6r14_lost_fence_test(void);
extern void s6r14_lost_fence_host(void);
extern void s6r14_lost_fence_ordered(void);
extern void s6r14_lost_fence_done(void);
extern void s6r14_lost_fence_fence(void);
extern void s6r14_lost_fence_plain(void);
extern void s6r14_lost_fence_return(void);
extern void s6r14_wrong_cond(void);
extern void s6r14_wrong_cond_add(void);
extern void s6r14_wrong_cond_eor(void);
extern void s6r14_wrong_cond_test(void);
extern void s6r14_wrong_cond_host(void);
extern void s6r14_wrong_cond_ordered(void);
extern void s6r14_wrong_cond_done(void);
extern void s6r14_wrong_cond_fence(void);
extern void s6r14_wrong_cond_plain(void);
extern void s6r14_wrong_cond_return(void);
extern void s6r14_lost_sign(void);
extern void s6r14_lost_sign_add(void);
extern void s6r14_lost_sign_eor(void);
extern void s6r14_lost_sign_test(void);
extern void s6r14_lost_sign_host(void);
extern void s6r14_lost_sign_ordered(void);
extern void s6r14_lost_sign_done(void);
extern void s6r14_lost_sign_fence(void);
extern void s6r14_lost_sign_plain(void);
extern void s6r14_lost_sign_return(void);
extern void s6r14_lost_route(void);
extern void s6r14_lost_route_add(void);
extern void s6r14_lost_route_eor(void);
extern void s6r14_lost_route_test(void);
extern void s6r14_lost_route_host(void);
extern void s6r14_lost_route_ordered(void);
extern void s6r14_lost_route_done(void);
extern void s6r14_lost_route_fence(void);
extern void s6r14_lost_route_plain(void);
extern void s6r14_lost_route_return(void);
extern void s6r14_wrong_island(void);
extern void s6r14_wrong_island_add(void);
extern void s6r14_wrong_island_eor(void);
extern void s6r14_wrong_island_test(void);
extern void s6r14_wrong_island_host(void);
extern void s6r14_wrong_island_ordered(void);
extern void s6r14_wrong_island_done(void);
extern void s6r14_wrong_island_fence(void);
extern void s6r14_wrong_island_plain(void);
extern void s6r14_wrong_island_return(void);
extern void s6r16_old(void);
extern void s6r16_old_add(void);
extern void s6r16_old_eor(void);
extern void s6r16_old_test(void);
extern void s6r16_old_fence(void);
extern void s6r16_old_plain(void);
extern void s6r16_old_return(void);
extern void s6r16_old_host(void);
extern void s6r16_old_ordered(void);
extern void s6r16_old_done(void);
extern void s6r16_new(void);
extern void s6r16_new_add(void);
extern void s6r16_new_eor(void);
extern void s6r16_new_test(void);
extern void s6r16_new_host(void);
extern void s6r16_new_ordered(void);
extern void s6r16_new_done(void);
extern void s6r16_new_fence(void);
extern void s6r16_new_plain(void);
extern void s6r16_new_return(void);
extern void s6r16_island(void);
extern void s6r16_island_add(void);
extern void s6r16_island_eor(void);
extern void s6r16_island_test(void);
extern void s6r16_island_host(void);
extern void s6r16_island_ordered(void);
extern void s6r16_island_done(void);
extern void s6r16_island_fence(void);
extern void s6r16_island_plain(void);
extern void s6r16_island_return(void);
extern void s6r16_lost_fence(void);
extern void s6r16_lost_fence_add(void);
extern void s6r16_lost_fence_eor(void);
extern void s6r16_lost_fence_test(void);
extern void s6r16_lost_fence_host(void);
extern void s6r16_lost_fence_ordered(void);
extern void s6r16_lost_fence_done(void);
extern void s6r16_lost_fence_fence(void);
extern void s6r16_lost_fence_plain(void);
extern void s6r16_lost_fence_return(void);
extern void s6r16_wrong_cond(void);
extern void s6r16_wrong_cond_add(void);
extern void s6r16_wrong_cond_eor(void);
extern void s6r16_wrong_cond_test(void);
extern void s6r16_wrong_cond_host(void);
extern void s6r16_wrong_cond_ordered(void);
extern void s6r16_wrong_cond_done(void);
extern void s6r16_wrong_cond_fence(void);
extern void s6r16_wrong_cond_plain(void);
extern void s6r16_wrong_cond_return(void);
extern void s6r16_lost_sign(void);
extern void s6r16_lost_sign_add(void);
extern void s6r16_lost_sign_eor(void);
extern void s6r16_lost_sign_test(void);
extern void s6r16_lost_sign_host(void);
extern void s6r16_lost_sign_ordered(void);
extern void s6r16_lost_sign_done(void);
extern void s6r16_lost_sign_fence(void);
extern void s6r16_lost_sign_plain(void);
extern void s6r16_lost_sign_return(void);
extern void s6r16_lost_route(void);
extern void s6r16_lost_route_add(void);
extern void s6r16_lost_route_eor(void);
extern void s6r16_lost_route_test(void);
extern void s6r16_lost_route_host(void);
extern void s6r16_lost_route_ordered(void);
extern void s6r16_lost_route_done(void);
extern void s6r16_lost_route_fence(void);
extern void s6r16_lost_route_plain(void);
extern void s6r16_lost_route_return(void);
extern void s6r16_wrong_island(void);
extern void s6r16_wrong_island_add(void);
extern void s6r16_wrong_island_eor(void);
extern void s6r16_wrong_island_test(void);
extern void s6r16_wrong_island_host(void);
extern void s6r16_wrong_island_ordered(void);
extern void s6r16_wrong_island_done(void);
extern void s6r16_wrong_island_fence(void);
extern void s6r16_wrong_island_plain(void);
extern void s6r16_wrong_island_return(void);
extern void s6r17_old(void);
extern void s6r17_old_add(void);
extern void s6r17_old_eor(void);
extern void s6r17_old_test(void);
extern void s6r17_old_fence(void);
extern void s6r17_old_plain(void);
extern void s6r17_old_return(void);
extern void s6r17_old_host(void);
extern void s6r17_old_ordered(void);
extern void s6r17_old_done(void);
extern void s6r17_new(void);
extern void s6r17_new_add(void);
extern void s6r17_new_eor(void);
extern void s6r17_new_test(void);
extern void s6r17_new_host(void);
extern void s6r17_new_ordered(void);
extern void s6r17_new_done(void);
extern void s6r17_new_fence(void);
extern void s6r17_new_plain(void);
extern void s6r17_new_return(void);
extern void s6r17_island(void);
extern void s6r17_island_add(void);
extern void s6r17_island_eor(void);
extern void s6r17_island_test(void);
extern void s6r17_island_host(void);
extern void s6r17_island_ordered(void);
extern void s6r17_island_done(void);
extern void s6r17_island_fence(void);
extern void s6r17_island_plain(void);
extern void s6r17_island_return(void);
extern void s6r17_lost_fence(void);
extern void s6r17_lost_fence_add(void);
extern void s6r17_lost_fence_eor(void);
extern void s6r17_lost_fence_test(void);
extern void s6r17_lost_fence_host(void);
extern void s6r17_lost_fence_ordered(void);
extern void s6r17_lost_fence_done(void);
extern void s6r17_lost_fence_fence(void);
extern void s6r17_lost_fence_plain(void);
extern void s6r17_lost_fence_return(void);
extern void s6r17_wrong_cond(void);
extern void s6r17_wrong_cond_add(void);
extern void s6r17_wrong_cond_eor(void);
extern void s6r17_wrong_cond_test(void);
extern void s6r17_wrong_cond_host(void);
extern void s6r17_wrong_cond_ordered(void);
extern void s6r17_wrong_cond_done(void);
extern void s6r17_wrong_cond_fence(void);
extern void s6r17_wrong_cond_plain(void);
extern void s6r17_wrong_cond_return(void);
extern void s6r17_lost_sign(void);
extern void s6r17_lost_sign_add(void);
extern void s6r17_lost_sign_eor(void);
extern void s6r17_lost_sign_test(void);
extern void s6r17_lost_sign_host(void);
extern void s6r17_lost_sign_ordered(void);
extern void s6r17_lost_sign_done(void);
extern void s6r17_lost_sign_fence(void);
extern void s6r17_lost_sign_plain(void);
extern void s6r17_lost_sign_return(void);
extern void s6r17_lost_route(void);
extern void s6r17_lost_route_add(void);
extern void s6r17_lost_route_eor(void);
extern void s6r17_lost_route_test(void);
extern void s6r17_lost_route_host(void);
extern void s6r17_lost_route_ordered(void);
extern void s6r17_lost_route_done(void);
extern void s6r17_lost_route_fence(void);
extern void s6r17_lost_route_plain(void);
extern void s6r17_lost_route_return(void);
extern void s6r17_wrong_island(void);
extern void s6r17_wrong_island_add(void);
extern void s6r17_wrong_island_eor(void);
extern void s6r17_wrong_island_test(void);
extern void s6r17_wrong_island_host(void);
extern void s6r17_wrong_island_ordered(void);
extern void s6r17_wrong_island_done(void);
extern void s6r17_wrong_island_fence(void);
extern void s6r17_wrong_island_plain(void);
extern void s6r17_wrong_island_return(void);
extern void s6r20_old(void);
extern void s6r20_old_add(void);
extern void s6r20_old_eor(void);
extern void s6r20_old_test(void);
extern void s6r20_old_fence(void);
extern void s6r20_old_plain(void);
extern void s6r20_old_return(void);
extern void s6r20_old_host(void);
extern void s6r20_old_ordered(void);
extern void s6r20_old_done(void);
extern void s6r20_new(void);
extern void s6r20_new_add(void);
extern void s6r20_new_eor(void);
extern void s6r20_new_test(void);
extern void s6r20_new_host(void);
extern void s6r20_new_ordered(void);
extern void s6r20_new_done(void);
extern void s6r20_new_fence(void);
extern void s6r20_new_plain(void);
extern void s6r20_new_return(void);
extern void s6r20_island(void);
extern void s6r20_island_add(void);
extern void s6r20_island_eor(void);
extern void s6r20_island_test(void);
extern void s6r20_island_host(void);
extern void s6r20_island_ordered(void);
extern void s6r20_island_done(void);
extern void s6r20_island_fence(void);
extern void s6r20_island_plain(void);
extern void s6r20_island_return(void);
extern void s6r20_lost_fence(void);
extern void s6r20_lost_fence_add(void);
extern void s6r20_lost_fence_eor(void);
extern void s6r20_lost_fence_test(void);
extern void s6r20_lost_fence_host(void);
extern void s6r20_lost_fence_ordered(void);
extern void s6r20_lost_fence_done(void);
extern void s6r20_lost_fence_fence(void);
extern void s6r20_lost_fence_plain(void);
extern void s6r20_lost_fence_return(void);
extern void s6r20_wrong_cond(void);
extern void s6r20_wrong_cond_add(void);
extern void s6r20_wrong_cond_eor(void);
extern void s6r20_wrong_cond_test(void);
extern void s6r20_wrong_cond_host(void);
extern void s6r20_wrong_cond_ordered(void);
extern void s6r20_wrong_cond_done(void);
extern void s6r20_wrong_cond_fence(void);
extern void s6r20_wrong_cond_plain(void);
extern void s6r20_wrong_cond_return(void);
extern void s6r20_lost_sign(void);
extern void s6r20_lost_sign_add(void);
extern void s6r20_lost_sign_eor(void);
extern void s6r20_lost_sign_test(void);
extern void s6r20_lost_sign_host(void);
extern void s6r20_lost_sign_ordered(void);
extern void s6r20_lost_sign_done(void);
extern void s6r20_lost_sign_fence(void);
extern void s6r20_lost_sign_plain(void);
extern void s6r20_lost_sign_return(void);
extern void s6r20_lost_route(void);
extern void s6r20_lost_route_add(void);
extern void s6r20_lost_route_eor(void);
extern void s6r20_lost_route_test(void);
extern void s6r20_lost_route_host(void);
extern void s6r20_lost_route_ordered(void);
extern void s6r20_lost_route_done(void);
extern void s6r20_lost_route_fence(void);
extern void s6r20_lost_route_plain(void);
extern void s6r20_lost_route_return(void);
extern void s6r20_wrong_island(void);
extern void s6r20_wrong_island_add(void);
extern void s6r20_wrong_island_eor(void);
extern void s6r20_wrong_island_test(void);
extern void s6r20_wrong_island_host(void);
extern void s6r20_wrong_island_ordered(void);
extern void s6r20_wrong_island_done(void);
extern void s6r20_wrong_island_fence(void);
extern void s6r20_wrong_island_plain(void);
extern void s6r20_wrong_island_return(void);
extern void s7r14_old(void);
extern void s7r14_old_add(void);
extern void s7r14_old_eor(void);
extern void s7r14_old_test(void);
extern void s7r14_old_fence(void);
extern void s7r14_old_plain(void);
extern void s7r14_old_return(void);
extern void s7r14_old_host(void);
extern void s7r14_old_ordered(void);
extern void s7r14_old_done(void);
extern void s7r14_new(void);
extern void s7r14_new_add(void);
extern void s7r14_new_eor(void);
extern void s7r14_new_test(void);
extern void s7r14_new_host(void);
extern void s7r14_new_ordered(void);
extern void s7r14_new_done(void);
extern void s7r14_new_fence(void);
extern void s7r14_new_plain(void);
extern void s7r14_new_return(void);
extern void s7r14_island(void);
extern void s7r14_island_add(void);
extern void s7r14_island_eor(void);
extern void s7r14_island_test(void);
extern void s7r14_island_host(void);
extern void s7r14_island_ordered(void);
extern void s7r14_island_done(void);
extern void s7r14_island_fence(void);
extern void s7r14_island_plain(void);
extern void s7r14_island_return(void);
extern void s7r14_lost_fence(void);
extern void s7r14_lost_fence_add(void);
extern void s7r14_lost_fence_eor(void);
extern void s7r14_lost_fence_test(void);
extern void s7r14_lost_fence_host(void);
extern void s7r14_lost_fence_ordered(void);
extern void s7r14_lost_fence_done(void);
extern void s7r14_lost_fence_fence(void);
extern void s7r14_lost_fence_plain(void);
extern void s7r14_lost_fence_return(void);
extern void s7r14_wrong_cond(void);
extern void s7r14_wrong_cond_add(void);
extern void s7r14_wrong_cond_eor(void);
extern void s7r14_wrong_cond_test(void);
extern void s7r14_wrong_cond_host(void);
extern void s7r14_wrong_cond_ordered(void);
extern void s7r14_wrong_cond_done(void);
extern void s7r14_wrong_cond_fence(void);
extern void s7r14_wrong_cond_plain(void);
extern void s7r14_wrong_cond_return(void);
extern void s7r14_lost_sign(void);
extern void s7r14_lost_sign_add(void);
extern void s7r14_lost_sign_eor(void);
extern void s7r14_lost_sign_test(void);
extern void s7r14_lost_sign_host(void);
extern void s7r14_lost_sign_ordered(void);
extern void s7r14_lost_sign_done(void);
extern void s7r14_lost_sign_fence(void);
extern void s7r14_lost_sign_plain(void);
extern void s7r14_lost_sign_return(void);
extern void s7r14_lost_route(void);
extern void s7r14_lost_route_add(void);
extern void s7r14_lost_route_eor(void);
extern void s7r14_lost_route_test(void);
extern void s7r14_lost_route_host(void);
extern void s7r14_lost_route_ordered(void);
extern void s7r14_lost_route_done(void);
extern void s7r14_lost_route_fence(void);
extern void s7r14_lost_route_plain(void);
extern void s7r14_lost_route_return(void);
extern void s7r14_wrong_island(void);
extern void s7r14_wrong_island_add(void);
extern void s7r14_wrong_island_eor(void);
extern void s7r14_wrong_island_test(void);
extern void s7r14_wrong_island_host(void);
extern void s7r14_wrong_island_ordered(void);
extern void s7r14_wrong_island_done(void);
extern void s7r14_wrong_island_fence(void);
extern void s7r14_wrong_island_plain(void);
extern void s7r14_wrong_island_return(void);
extern void s7r16_old(void);
extern void s7r16_old_add(void);
extern void s7r16_old_eor(void);
extern void s7r16_old_test(void);
extern void s7r16_old_fence(void);
extern void s7r16_old_plain(void);
extern void s7r16_old_return(void);
extern void s7r16_old_host(void);
extern void s7r16_old_ordered(void);
extern void s7r16_old_done(void);
extern void s7r16_new(void);
extern void s7r16_new_add(void);
extern void s7r16_new_eor(void);
extern void s7r16_new_test(void);
extern void s7r16_new_host(void);
extern void s7r16_new_ordered(void);
extern void s7r16_new_done(void);
extern void s7r16_new_fence(void);
extern void s7r16_new_plain(void);
extern void s7r16_new_return(void);
extern void s7r16_island(void);
extern void s7r16_island_add(void);
extern void s7r16_island_eor(void);
extern void s7r16_island_test(void);
extern void s7r16_island_host(void);
extern void s7r16_island_ordered(void);
extern void s7r16_island_done(void);
extern void s7r16_island_fence(void);
extern void s7r16_island_plain(void);
extern void s7r16_island_return(void);
extern void s7r16_lost_fence(void);
extern void s7r16_lost_fence_add(void);
extern void s7r16_lost_fence_eor(void);
extern void s7r16_lost_fence_test(void);
extern void s7r16_lost_fence_host(void);
extern void s7r16_lost_fence_ordered(void);
extern void s7r16_lost_fence_done(void);
extern void s7r16_lost_fence_fence(void);
extern void s7r16_lost_fence_plain(void);
extern void s7r16_lost_fence_return(void);
extern void s7r16_wrong_cond(void);
extern void s7r16_wrong_cond_add(void);
extern void s7r16_wrong_cond_eor(void);
extern void s7r16_wrong_cond_test(void);
extern void s7r16_wrong_cond_host(void);
extern void s7r16_wrong_cond_ordered(void);
extern void s7r16_wrong_cond_done(void);
extern void s7r16_wrong_cond_fence(void);
extern void s7r16_wrong_cond_plain(void);
extern void s7r16_wrong_cond_return(void);
extern void s7r16_lost_sign(void);
extern void s7r16_lost_sign_add(void);
extern void s7r16_lost_sign_eor(void);
extern void s7r16_lost_sign_test(void);
extern void s7r16_lost_sign_host(void);
extern void s7r16_lost_sign_ordered(void);
extern void s7r16_lost_sign_done(void);
extern void s7r16_lost_sign_fence(void);
extern void s7r16_lost_sign_plain(void);
extern void s7r16_lost_sign_return(void);
extern void s7r16_lost_route(void);
extern void s7r16_lost_route_add(void);
extern void s7r16_lost_route_eor(void);
extern void s7r16_lost_route_test(void);
extern void s7r16_lost_route_host(void);
extern void s7r16_lost_route_ordered(void);
extern void s7r16_lost_route_done(void);
extern void s7r16_lost_route_fence(void);
extern void s7r16_lost_route_plain(void);
extern void s7r16_lost_route_return(void);
extern void s7r16_wrong_island(void);
extern void s7r16_wrong_island_add(void);
extern void s7r16_wrong_island_eor(void);
extern void s7r16_wrong_island_test(void);
extern void s7r16_wrong_island_host(void);
extern void s7r16_wrong_island_ordered(void);
extern void s7r16_wrong_island_done(void);
extern void s7r16_wrong_island_fence(void);
extern void s7r16_wrong_island_plain(void);
extern void s7r16_wrong_island_return(void);
extern void s7r17_old(void);
extern void s7r17_old_add(void);
extern void s7r17_old_eor(void);
extern void s7r17_old_test(void);
extern void s7r17_old_fence(void);
extern void s7r17_old_plain(void);
extern void s7r17_old_return(void);
extern void s7r17_old_host(void);
extern void s7r17_old_ordered(void);
extern void s7r17_old_done(void);
extern void s7r17_new(void);
extern void s7r17_new_add(void);
extern void s7r17_new_eor(void);
extern void s7r17_new_test(void);
extern void s7r17_new_host(void);
extern void s7r17_new_ordered(void);
extern void s7r17_new_done(void);
extern void s7r17_new_fence(void);
extern void s7r17_new_plain(void);
extern void s7r17_new_return(void);
extern void s7r17_island(void);
extern void s7r17_island_add(void);
extern void s7r17_island_eor(void);
extern void s7r17_island_test(void);
extern void s7r17_island_host(void);
extern void s7r17_island_ordered(void);
extern void s7r17_island_done(void);
extern void s7r17_island_fence(void);
extern void s7r17_island_plain(void);
extern void s7r17_island_return(void);
extern void s7r17_lost_fence(void);
extern void s7r17_lost_fence_add(void);
extern void s7r17_lost_fence_eor(void);
extern void s7r17_lost_fence_test(void);
extern void s7r17_lost_fence_host(void);
extern void s7r17_lost_fence_ordered(void);
extern void s7r17_lost_fence_done(void);
extern void s7r17_lost_fence_fence(void);
extern void s7r17_lost_fence_plain(void);
extern void s7r17_lost_fence_return(void);
extern void s7r17_wrong_cond(void);
extern void s7r17_wrong_cond_add(void);
extern void s7r17_wrong_cond_eor(void);
extern void s7r17_wrong_cond_test(void);
extern void s7r17_wrong_cond_host(void);
extern void s7r17_wrong_cond_ordered(void);
extern void s7r17_wrong_cond_done(void);
extern void s7r17_wrong_cond_fence(void);
extern void s7r17_wrong_cond_plain(void);
extern void s7r17_wrong_cond_return(void);
extern void s7r17_lost_sign(void);
extern void s7r17_lost_sign_add(void);
extern void s7r17_lost_sign_eor(void);
extern void s7r17_lost_sign_test(void);
extern void s7r17_lost_sign_host(void);
extern void s7r17_lost_sign_ordered(void);
extern void s7r17_lost_sign_done(void);
extern void s7r17_lost_sign_fence(void);
extern void s7r17_lost_sign_plain(void);
extern void s7r17_lost_sign_return(void);
extern void s7r17_lost_route(void);
extern void s7r17_lost_route_add(void);
extern void s7r17_lost_route_eor(void);
extern void s7r17_lost_route_test(void);
extern void s7r17_lost_route_host(void);
extern void s7r17_lost_route_ordered(void);
extern void s7r17_lost_route_done(void);
extern void s7r17_lost_route_fence(void);
extern void s7r17_lost_route_plain(void);
extern void s7r17_lost_route_return(void);
extern void s7r17_wrong_island(void);
extern void s7r17_wrong_island_add(void);
extern void s7r17_wrong_island_eor(void);
extern void s7r17_wrong_island_test(void);
extern void s7r17_wrong_island_host(void);
extern void s7r17_wrong_island_ordered(void);
extern void s7r17_wrong_island_done(void);
extern void s7r17_wrong_island_fence(void);
extern void s7r17_wrong_island_plain(void);
extern void s7r17_wrong_island_return(void);
extern void s7r20_old(void);
extern void s7r20_old_add(void);
extern void s7r20_old_eor(void);
extern void s7r20_old_test(void);
extern void s7r20_old_fence(void);
extern void s7r20_old_plain(void);
extern void s7r20_old_return(void);
extern void s7r20_old_host(void);
extern void s7r20_old_ordered(void);
extern void s7r20_old_done(void);
extern void s7r20_new(void);
extern void s7r20_new_add(void);
extern void s7r20_new_eor(void);
extern void s7r20_new_test(void);
extern void s7r20_new_host(void);
extern void s7r20_new_ordered(void);
extern void s7r20_new_done(void);
extern void s7r20_new_fence(void);
extern void s7r20_new_plain(void);
extern void s7r20_new_return(void);
extern void s7r20_island(void);
extern void s7r20_island_add(void);
extern void s7r20_island_eor(void);
extern void s7r20_island_test(void);
extern void s7r20_island_host(void);
extern void s7r20_island_ordered(void);
extern void s7r20_island_done(void);
extern void s7r20_island_fence(void);
extern void s7r20_island_plain(void);
extern void s7r20_island_return(void);
extern void s7r20_lost_fence(void);
extern void s7r20_lost_fence_add(void);
extern void s7r20_lost_fence_eor(void);
extern void s7r20_lost_fence_test(void);
extern void s7r20_lost_fence_host(void);
extern void s7r20_lost_fence_ordered(void);
extern void s7r20_lost_fence_done(void);
extern void s7r20_lost_fence_fence(void);
extern void s7r20_lost_fence_plain(void);
extern void s7r20_lost_fence_return(void);
extern void s7r20_wrong_cond(void);
extern void s7r20_wrong_cond_add(void);
extern void s7r20_wrong_cond_eor(void);
extern void s7r20_wrong_cond_test(void);
extern void s7r20_wrong_cond_host(void);
extern void s7r20_wrong_cond_ordered(void);
extern void s7r20_wrong_cond_done(void);
extern void s7r20_wrong_cond_fence(void);
extern void s7r20_wrong_cond_plain(void);
extern void s7r20_wrong_cond_return(void);
extern void s7r20_lost_sign(void);
extern void s7r20_lost_sign_add(void);
extern void s7r20_lost_sign_eor(void);
extern void s7r20_lost_sign_test(void);
extern void s7r20_lost_sign_host(void);
extern void s7r20_lost_sign_ordered(void);
extern void s7r20_lost_sign_done(void);
extern void s7r20_lost_sign_fence(void);
extern void s7r20_lost_sign_plain(void);
extern void s7r20_lost_sign_return(void);
extern void s7r20_lost_route(void);
extern void s7r20_lost_route_add(void);
extern void s7r20_lost_route_eor(void);
extern void s7r20_lost_route_test(void);
extern void s7r20_lost_route_host(void);
extern void s7r20_lost_route_ordered(void);
extern void s7r20_lost_route_done(void);
extern void s7r20_lost_route_fence(void);
extern void s7r20_lost_route_plain(void);
extern void s7r20_lost_route_return(void);
extern void s7r20_wrong_island(void);
extern void s7r20_wrong_island_add(void);
extern void s7r20_wrong_island_eor(void);
extern void s7r20_wrong_island_test(void);
extern void s7r20_wrong_island_host(void);
extern void s7r20_wrong_island_ordered(void);
extern void s7r20_wrong_island_done(void);
extern void s7r20_wrong_island_fence(void);
extern void s7r20_wrong_island_plain(void);
extern void s7r20_wrong_island_return(void);
extern void s8r14_old(void);
extern void s8r14_old_add(void);
extern void s8r14_old_eor(void);
extern void s8r14_old_test(void);
extern void s8r14_old_fence(void);
extern void s8r14_old_plain(void);
extern void s8r14_old_return(void);
extern void s8r14_old_host(void);
extern void s8r14_old_ordered(void);
extern void s8r14_old_done(void);
extern void s8r14_new(void);
extern void s8r14_new_add(void);
extern void s8r14_new_eor(void);
extern void s8r14_new_test(void);
extern void s8r14_new_host(void);
extern void s8r14_new_ordered(void);
extern void s8r14_new_done(void);
extern void s8r14_new_fence(void);
extern void s8r14_new_plain(void);
extern void s8r14_new_return(void);
extern void s8r14_island(void);
extern void s8r14_island_add(void);
extern void s8r14_island_eor(void);
extern void s8r14_island_test(void);
extern void s8r14_island_host(void);
extern void s8r14_island_ordered(void);
extern void s8r14_island_done(void);
extern void s8r14_island_fence(void);
extern void s8r14_island_plain(void);
extern void s8r14_island_return(void);
extern void s8r14_lost_fence(void);
extern void s8r14_lost_fence_add(void);
extern void s8r14_lost_fence_eor(void);
extern void s8r14_lost_fence_test(void);
extern void s8r14_lost_fence_host(void);
extern void s8r14_lost_fence_ordered(void);
extern void s8r14_lost_fence_done(void);
extern void s8r14_lost_fence_fence(void);
extern void s8r14_lost_fence_plain(void);
extern void s8r14_lost_fence_return(void);
extern void s8r14_wrong_cond(void);
extern void s8r14_wrong_cond_add(void);
extern void s8r14_wrong_cond_eor(void);
extern void s8r14_wrong_cond_test(void);
extern void s8r14_wrong_cond_host(void);
extern void s8r14_wrong_cond_ordered(void);
extern void s8r14_wrong_cond_done(void);
extern void s8r14_wrong_cond_fence(void);
extern void s8r14_wrong_cond_plain(void);
extern void s8r14_wrong_cond_return(void);
extern void s8r14_lost_sign(void);
extern void s8r14_lost_sign_add(void);
extern void s8r14_lost_sign_eor(void);
extern void s8r14_lost_sign_test(void);
extern void s8r14_lost_sign_host(void);
extern void s8r14_lost_sign_ordered(void);
extern void s8r14_lost_sign_done(void);
extern void s8r14_lost_sign_fence(void);
extern void s8r14_lost_sign_plain(void);
extern void s8r14_lost_sign_return(void);
extern void s8r14_lost_route(void);
extern void s8r14_lost_route_add(void);
extern void s8r14_lost_route_eor(void);
extern void s8r14_lost_route_test(void);
extern void s8r14_lost_route_host(void);
extern void s8r14_lost_route_ordered(void);
extern void s8r14_lost_route_done(void);
extern void s8r14_lost_route_fence(void);
extern void s8r14_lost_route_plain(void);
extern void s8r14_lost_route_return(void);
extern void s8r14_wrong_island(void);
extern void s8r14_wrong_island_add(void);
extern void s8r14_wrong_island_eor(void);
extern void s8r14_wrong_island_test(void);
extern void s8r14_wrong_island_host(void);
extern void s8r14_wrong_island_ordered(void);
extern void s8r14_wrong_island_done(void);
extern void s8r14_wrong_island_fence(void);
extern void s8r14_wrong_island_plain(void);
extern void s8r14_wrong_island_return(void);
extern void s8r16_old(void);
extern void s8r16_old_add(void);
extern void s8r16_old_eor(void);
extern void s8r16_old_test(void);
extern void s8r16_old_fence(void);
extern void s8r16_old_plain(void);
extern void s8r16_old_return(void);
extern void s8r16_old_host(void);
extern void s8r16_old_ordered(void);
extern void s8r16_old_done(void);
extern void s8r16_new(void);
extern void s8r16_new_add(void);
extern void s8r16_new_eor(void);
extern void s8r16_new_test(void);
extern void s8r16_new_host(void);
extern void s8r16_new_ordered(void);
extern void s8r16_new_done(void);
extern void s8r16_new_fence(void);
extern void s8r16_new_plain(void);
extern void s8r16_new_return(void);
extern void s8r16_island(void);
extern void s8r16_island_add(void);
extern void s8r16_island_eor(void);
extern void s8r16_island_test(void);
extern void s8r16_island_host(void);
extern void s8r16_island_ordered(void);
extern void s8r16_island_done(void);
extern void s8r16_island_fence(void);
extern void s8r16_island_plain(void);
extern void s8r16_island_return(void);
extern void s8r16_lost_fence(void);
extern void s8r16_lost_fence_add(void);
extern void s8r16_lost_fence_eor(void);
extern void s8r16_lost_fence_test(void);
extern void s8r16_lost_fence_host(void);
extern void s8r16_lost_fence_ordered(void);
extern void s8r16_lost_fence_done(void);
extern void s8r16_lost_fence_fence(void);
extern void s8r16_lost_fence_plain(void);
extern void s8r16_lost_fence_return(void);
extern void s8r16_wrong_cond(void);
extern void s8r16_wrong_cond_add(void);
extern void s8r16_wrong_cond_eor(void);
extern void s8r16_wrong_cond_test(void);
extern void s8r16_wrong_cond_host(void);
extern void s8r16_wrong_cond_ordered(void);
extern void s8r16_wrong_cond_done(void);
extern void s8r16_wrong_cond_fence(void);
extern void s8r16_wrong_cond_plain(void);
extern void s8r16_wrong_cond_return(void);
extern void s8r16_lost_sign(void);
extern void s8r16_lost_sign_add(void);
extern void s8r16_lost_sign_eor(void);
extern void s8r16_lost_sign_test(void);
extern void s8r16_lost_sign_host(void);
extern void s8r16_lost_sign_ordered(void);
extern void s8r16_lost_sign_done(void);
extern void s8r16_lost_sign_fence(void);
extern void s8r16_lost_sign_plain(void);
extern void s8r16_lost_sign_return(void);
extern void s8r16_lost_route(void);
extern void s8r16_lost_route_add(void);
extern void s8r16_lost_route_eor(void);
extern void s8r16_lost_route_test(void);
extern void s8r16_lost_route_host(void);
extern void s8r16_lost_route_ordered(void);
extern void s8r16_lost_route_done(void);
extern void s8r16_lost_route_fence(void);
extern void s8r16_lost_route_plain(void);
extern void s8r16_lost_route_return(void);
extern void s8r16_wrong_island(void);
extern void s8r16_wrong_island_add(void);
extern void s8r16_wrong_island_eor(void);
extern void s8r16_wrong_island_test(void);
extern void s8r16_wrong_island_host(void);
extern void s8r16_wrong_island_ordered(void);
extern void s8r16_wrong_island_done(void);
extern void s8r16_wrong_island_fence(void);
extern void s8r16_wrong_island_plain(void);
extern void s8r16_wrong_island_return(void);
extern void s8r17_old(void);
extern void s8r17_old_add(void);
extern void s8r17_old_eor(void);
extern void s8r17_old_test(void);
extern void s8r17_old_fence(void);
extern void s8r17_old_plain(void);
extern void s8r17_old_return(void);
extern void s8r17_old_host(void);
extern void s8r17_old_ordered(void);
extern void s8r17_old_done(void);
extern void s8r17_new(void);
extern void s8r17_new_add(void);
extern void s8r17_new_eor(void);
extern void s8r17_new_test(void);
extern void s8r17_new_host(void);
extern void s8r17_new_ordered(void);
extern void s8r17_new_done(void);
extern void s8r17_new_fence(void);
extern void s8r17_new_plain(void);
extern void s8r17_new_return(void);
extern void s8r17_island(void);
extern void s8r17_island_add(void);
extern void s8r17_island_eor(void);
extern void s8r17_island_test(void);
extern void s8r17_island_host(void);
extern void s8r17_island_ordered(void);
extern void s8r17_island_done(void);
extern void s8r17_island_fence(void);
extern void s8r17_island_plain(void);
extern void s8r17_island_return(void);
extern void s8r17_lost_fence(void);
extern void s8r17_lost_fence_add(void);
extern void s8r17_lost_fence_eor(void);
extern void s8r17_lost_fence_test(void);
extern void s8r17_lost_fence_host(void);
extern void s8r17_lost_fence_ordered(void);
extern void s8r17_lost_fence_done(void);
extern void s8r17_lost_fence_fence(void);
extern void s8r17_lost_fence_plain(void);
extern void s8r17_lost_fence_return(void);
extern void s8r17_wrong_cond(void);
extern void s8r17_wrong_cond_add(void);
extern void s8r17_wrong_cond_eor(void);
extern void s8r17_wrong_cond_test(void);
extern void s8r17_wrong_cond_host(void);
extern void s8r17_wrong_cond_ordered(void);
extern void s8r17_wrong_cond_done(void);
extern void s8r17_wrong_cond_fence(void);
extern void s8r17_wrong_cond_plain(void);
extern void s8r17_wrong_cond_return(void);
extern void s8r17_lost_sign(void);
extern void s8r17_lost_sign_add(void);
extern void s8r17_lost_sign_eor(void);
extern void s8r17_lost_sign_test(void);
extern void s8r17_lost_sign_host(void);
extern void s8r17_lost_sign_ordered(void);
extern void s8r17_lost_sign_done(void);
extern void s8r17_lost_sign_fence(void);
extern void s8r17_lost_sign_plain(void);
extern void s8r17_lost_sign_return(void);
extern void s8r17_lost_route(void);
extern void s8r17_lost_route_add(void);
extern void s8r17_lost_route_eor(void);
extern void s8r17_lost_route_test(void);
extern void s8r17_lost_route_host(void);
extern void s8r17_lost_route_ordered(void);
extern void s8r17_lost_route_done(void);
extern void s8r17_lost_route_fence(void);
extern void s8r17_lost_route_plain(void);
extern void s8r17_lost_route_return(void);
extern void s8r17_wrong_island(void);
extern void s8r17_wrong_island_add(void);
extern void s8r17_wrong_island_eor(void);
extern void s8r17_wrong_island_test(void);
extern void s8r17_wrong_island_host(void);
extern void s8r17_wrong_island_ordered(void);
extern void s8r17_wrong_island_done(void);
extern void s8r17_wrong_island_fence(void);
extern void s8r17_wrong_island_plain(void);
extern void s8r17_wrong_island_return(void);
extern void s8r20_old(void);
extern void s8r20_old_add(void);
extern void s8r20_old_eor(void);
extern void s8r20_old_test(void);
extern void s8r20_old_fence(void);
extern void s8r20_old_plain(void);
extern void s8r20_old_return(void);
extern void s8r20_old_host(void);
extern void s8r20_old_ordered(void);
extern void s8r20_old_done(void);
extern void s8r20_new(void);
extern void s8r20_new_add(void);
extern void s8r20_new_eor(void);
extern void s8r20_new_test(void);
extern void s8r20_new_host(void);
extern void s8r20_new_ordered(void);
extern void s8r20_new_done(void);
extern void s8r20_new_fence(void);
extern void s8r20_new_plain(void);
extern void s8r20_new_return(void);
extern void s8r20_island(void);
extern void s8r20_island_add(void);
extern void s8r20_island_eor(void);
extern void s8r20_island_test(void);
extern void s8r20_island_host(void);
extern void s8r20_island_ordered(void);
extern void s8r20_island_done(void);
extern void s8r20_island_fence(void);
extern void s8r20_island_plain(void);
extern void s8r20_island_return(void);
extern void s8r20_lost_fence(void);
extern void s8r20_lost_fence_add(void);
extern void s8r20_lost_fence_eor(void);
extern void s8r20_lost_fence_test(void);
extern void s8r20_lost_fence_host(void);
extern void s8r20_lost_fence_ordered(void);
extern void s8r20_lost_fence_done(void);
extern void s8r20_lost_fence_fence(void);
extern void s8r20_lost_fence_plain(void);
extern void s8r20_lost_fence_return(void);
extern void s8r20_wrong_cond(void);
extern void s8r20_wrong_cond_add(void);
extern void s8r20_wrong_cond_eor(void);
extern void s8r20_wrong_cond_test(void);
extern void s8r20_wrong_cond_host(void);
extern void s8r20_wrong_cond_ordered(void);
extern void s8r20_wrong_cond_done(void);
extern void s8r20_wrong_cond_fence(void);
extern void s8r20_wrong_cond_plain(void);
extern void s8r20_wrong_cond_return(void);
extern void s8r20_lost_sign(void);
extern void s8r20_lost_sign_add(void);
extern void s8r20_lost_sign_eor(void);
extern void s8r20_lost_sign_test(void);
extern void s8r20_lost_sign_host(void);
extern void s8r20_lost_sign_ordered(void);
extern void s8r20_lost_sign_done(void);
extern void s8r20_lost_sign_fence(void);
extern void s8r20_lost_sign_plain(void);
extern void s8r20_lost_sign_return(void);
extern void s8r20_lost_route(void);
extern void s8r20_lost_route_add(void);
extern void s8r20_lost_route_eor(void);
extern void s8r20_lost_route_test(void);
extern void s8r20_lost_route_host(void);
extern void s8r20_lost_route_ordered(void);
extern void s8r20_lost_route_done(void);
extern void s8r20_lost_route_fence(void);
extern void s8r20_lost_route_plain(void);
extern void s8r20_lost_route_return(void);
extern void s8r20_wrong_island(void);
extern void s8r20_wrong_island_add(void);
extern void s8r20_wrong_island_eor(void);
extern void s8r20_wrong_island_test(void);
extern void s8r20_wrong_island_host(void);
extern void s8r20_wrong_island_ordered(void);
extern void s8r20_wrong_island_done(void);
extern void s8r20_wrong_island_fence(void);
extern void s8r20_wrong_island_plain(void);
extern void s8r20_wrong_island_return(void);
static struct Row rows[]={
{1,2,0,32,14,{s0r14_old,s0r14_new,s0r14_island,s0r14_lost_fence,s0r14_wrong_cond,s0r14_lost_sign,s0r14_lost_route,s0r14_wrong_island},{{s0r14_old_add,s0r14_old_eor,s0r14_old_test,s0r14_old_host,s0r14_old_ordered,0,s0r14_old_plain,s0r14_old_fence,s0r14_old_return,s0r14_old_done},{s0r14_new_add,s0r14_new_eor,s0r14_new_test,s0r14_new_host,s0r14_new_ordered,0,s0r14_new_plain,s0r14_new_fence,s0r14_new_return,s0r14_new_done},{s0r14_island_add,s0r14_island_eor,s0r14_island_test,s0r14_island_host,s0r14_island_ordered,0,s0r14_island_plain,s0r14_island_fence,s0r14_island_return,s0r14_island_done}}},
{1,2,0,32,16,{s0r16_old,s0r16_new,s0r16_island,s0r16_lost_fence,s0r16_wrong_cond,s0r16_lost_sign,s0r16_lost_route,s0r16_wrong_island},{{s0r16_old_add,s0r16_old_eor,s0r16_old_test,s0r16_old_host,s0r16_old_ordered,0,s0r16_old_plain,s0r16_old_fence,s0r16_old_return,s0r16_old_done},{s0r16_new_add,s0r16_new_eor,s0r16_new_test,s0r16_new_host,s0r16_new_ordered,0,s0r16_new_plain,s0r16_new_fence,s0r16_new_return,s0r16_new_done},{s0r16_island_add,s0r16_island_eor,s0r16_island_test,s0r16_island_host,s0r16_island_ordered,0,s0r16_island_plain,s0r16_island_fence,s0r16_island_return,s0r16_island_done}}},
{1,2,0,32,17,{s0r17_old,s0r17_new,s0r17_island,s0r17_lost_fence,s0r17_wrong_cond,s0r17_lost_sign,s0r17_lost_route,s0r17_wrong_island},{{s0r17_old_add,s0r17_old_eor,s0r17_old_test,s0r17_old_host,s0r17_old_ordered,0,s0r17_old_plain,s0r17_old_fence,s0r17_old_return,s0r17_old_done},{s0r17_new_add,s0r17_new_eor,s0r17_new_test,s0r17_new_host,s0r17_new_ordered,0,s0r17_new_plain,s0r17_new_fence,s0r17_new_return,s0r17_new_done},{s0r17_island_add,s0r17_island_eor,s0r17_island_test,s0r17_island_host,s0r17_island_ordered,0,s0r17_island_plain,s0r17_island_fence,s0r17_island_return,s0r17_island_done}}},
{1,2,0,32,20,{s0r20_old,s0r20_new,s0r20_island,s0r20_lost_fence,s0r20_wrong_cond,s0r20_lost_sign,s0r20_lost_route,s0r20_wrong_island},{{s0r20_old_add,s0r20_old_eor,s0r20_old_test,s0r20_old_host,s0r20_old_ordered,0,s0r20_old_plain,s0r20_old_fence,s0r20_old_return,s0r20_old_done},{s0r20_new_add,s0r20_new_eor,s0r20_new_test,s0r20_new_host,s0r20_new_ordered,0,s0r20_new_plain,s0r20_new_fence,s0r20_new_return,s0r20_new_done},{s0r20_island_add,s0r20_island_eor,s0r20_island_test,s0r20_island_host,s0r20_island_ordered,0,s0r20_island_plain,s0r20_island_fence,s0r20_island_return,s0r20_island_done}}},
{1,2,1,32,14,{s1r14_old,s1r14_new,s1r14_island,s1r14_lost_fence,s1r14_wrong_cond,s1r14_lost_sign,s1r14_lost_route,s1r14_wrong_island},{{s1r14_old_add,s1r14_old_eor,s1r14_old_test,s1r14_old_host,s1r14_old_ordered,s1r14_old_sign,s1r14_old_plain,s1r14_old_fence,s1r14_old_return,s1r14_old_done},{s1r14_new_add,s1r14_new_eor,s1r14_new_test,s1r14_new_host,s1r14_new_ordered,s1r14_new_sign,s1r14_new_plain,s1r14_new_fence,s1r14_new_return,s1r14_new_done},{s1r14_island_add,s1r14_island_eor,s1r14_island_test,s1r14_island_host,s1r14_island_ordered,s1r14_island_sign,s1r14_island_plain,s1r14_island_fence,s1r14_island_return,s1r14_island_done}}},
{1,2,1,32,16,{s1r16_old,s1r16_new,s1r16_island,s1r16_lost_fence,s1r16_wrong_cond,s1r16_lost_sign,s1r16_lost_route,s1r16_wrong_island},{{s1r16_old_add,s1r16_old_eor,s1r16_old_test,s1r16_old_host,s1r16_old_ordered,s1r16_old_sign,s1r16_old_plain,s1r16_old_fence,s1r16_old_return,s1r16_old_done},{s1r16_new_add,s1r16_new_eor,s1r16_new_test,s1r16_new_host,s1r16_new_ordered,s1r16_new_sign,s1r16_new_plain,s1r16_new_fence,s1r16_new_return,s1r16_new_done},{s1r16_island_add,s1r16_island_eor,s1r16_island_test,s1r16_island_host,s1r16_island_ordered,s1r16_island_sign,s1r16_island_plain,s1r16_island_fence,s1r16_island_return,s1r16_island_done}}},
{1,2,1,32,17,{s1r17_old,s1r17_new,s1r17_island,s1r17_lost_fence,s1r17_wrong_cond,s1r17_lost_sign,s1r17_lost_route,s1r17_wrong_island},{{s1r17_old_add,s1r17_old_eor,s1r17_old_test,s1r17_old_host,s1r17_old_ordered,s1r17_old_sign,s1r17_old_plain,s1r17_old_fence,s1r17_old_return,s1r17_old_done},{s1r17_new_add,s1r17_new_eor,s1r17_new_test,s1r17_new_host,s1r17_new_ordered,s1r17_new_sign,s1r17_new_plain,s1r17_new_fence,s1r17_new_return,s1r17_new_done},{s1r17_island_add,s1r17_island_eor,s1r17_island_test,s1r17_island_host,s1r17_island_ordered,s1r17_island_sign,s1r17_island_plain,s1r17_island_fence,s1r17_island_return,s1r17_island_done}}},
{1,2,1,32,20,{s1r20_old,s1r20_new,s1r20_island,s1r20_lost_fence,s1r20_wrong_cond,s1r20_lost_sign,s1r20_lost_route,s1r20_wrong_island},{{s1r20_old_add,s1r20_old_eor,s1r20_old_test,s1r20_old_host,s1r20_old_ordered,s1r20_old_sign,s1r20_old_plain,s1r20_old_fence,s1r20_old_return,s1r20_old_done},{s1r20_new_add,s1r20_new_eor,s1r20_new_test,s1r20_new_host,s1r20_new_ordered,s1r20_new_sign,s1r20_new_plain,s1r20_new_fence,s1r20_new_return,s1r20_new_done},{s1r20_island_add,s1r20_island_eor,s1r20_island_test,s1r20_island_host,s1r20_island_ordered,s1r20_island_sign,s1r20_island_plain,s1r20_island_fence,s1r20_island_return,s1r20_island_done}}},
{1,2,1,64,14,{s2r14_old,s2r14_new,s2r14_island,s2r14_lost_fence,s2r14_wrong_cond,s2r14_lost_sign,s2r14_lost_route,s2r14_wrong_island},{{s2r14_old_add,s2r14_old_eor,s2r14_old_test,s2r14_old_host,s2r14_old_ordered,s2r14_old_sign,s2r14_old_plain,s2r14_old_fence,s2r14_old_return,s2r14_old_done},{s2r14_new_add,s2r14_new_eor,s2r14_new_test,s2r14_new_host,s2r14_new_ordered,s2r14_new_sign,s2r14_new_plain,s2r14_new_fence,s2r14_new_return,s2r14_new_done},{s2r14_island_add,s2r14_island_eor,s2r14_island_test,s2r14_island_host,s2r14_island_ordered,s2r14_island_sign,s2r14_island_plain,s2r14_island_fence,s2r14_island_return,s2r14_island_done}}},
{1,2,1,64,16,{s2r16_old,s2r16_new,s2r16_island,s2r16_lost_fence,s2r16_wrong_cond,s2r16_lost_sign,s2r16_lost_route,s2r16_wrong_island},{{s2r16_old_add,s2r16_old_eor,s2r16_old_test,s2r16_old_host,s2r16_old_ordered,s2r16_old_sign,s2r16_old_plain,s2r16_old_fence,s2r16_old_return,s2r16_old_done},{s2r16_new_add,s2r16_new_eor,s2r16_new_test,s2r16_new_host,s2r16_new_ordered,s2r16_new_sign,s2r16_new_plain,s2r16_new_fence,s2r16_new_return,s2r16_new_done},{s2r16_island_add,s2r16_island_eor,s2r16_island_test,s2r16_island_host,s2r16_island_ordered,s2r16_island_sign,s2r16_island_plain,s2r16_island_fence,s2r16_island_return,s2r16_island_done}}},
{1,2,1,64,17,{s2r17_old,s2r17_new,s2r17_island,s2r17_lost_fence,s2r17_wrong_cond,s2r17_lost_sign,s2r17_lost_route,s2r17_wrong_island},{{s2r17_old_add,s2r17_old_eor,s2r17_old_test,s2r17_old_host,s2r17_old_ordered,s2r17_old_sign,s2r17_old_plain,s2r17_old_fence,s2r17_old_return,s2r17_old_done},{s2r17_new_add,s2r17_new_eor,s2r17_new_test,s2r17_new_host,s2r17_new_ordered,s2r17_new_sign,s2r17_new_plain,s2r17_new_fence,s2r17_new_return,s2r17_new_done},{s2r17_island_add,s2r17_island_eor,s2r17_island_test,s2r17_island_host,s2r17_island_ordered,s2r17_island_sign,s2r17_island_plain,s2r17_island_fence,s2r17_island_return,s2r17_island_done}}},
{1,2,1,64,20,{s2r20_old,s2r20_new,s2r20_island,s2r20_lost_fence,s2r20_wrong_cond,s2r20_lost_sign,s2r20_lost_route,s2r20_wrong_island},{{s2r20_old_add,s2r20_old_eor,s2r20_old_test,s2r20_old_host,s2r20_old_ordered,s2r20_old_sign,s2r20_old_plain,s2r20_old_fence,s2r20_old_return,s2r20_old_done},{s2r20_new_add,s2r20_new_eor,s2r20_new_test,s2r20_new_host,s2r20_new_ordered,s2r20_new_sign,s2r20_new_plain,s2r20_new_fence,s2r20_new_return,s2r20_new_done},{s2r20_island_add,s2r20_island_eor,s2r20_island_test,s2r20_island_host,s2r20_island_ordered,s2r20_island_sign,s2r20_island_plain,s2r20_island_fence,s2r20_island_return,s2r20_island_done}}},
{1,4,0,32,14,{s3r14_old,s3r14_new,s3r14_island,s3r14_lost_fence,s3r14_wrong_cond,s3r14_lost_sign,s3r14_lost_route,s3r14_wrong_island},{{s3r14_old_add,s3r14_old_eor,s3r14_old_test,s3r14_old_host,s3r14_old_ordered,0,s3r14_old_plain,s3r14_old_fence,s3r14_old_return,s3r14_old_done},{s3r14_new_add,s3r14_new_eor,s3r14_new_test,s3r14_new_host,s3r14_new_ordered,0,s3r14_new_plain,s3r14_new_fence,s3r14_new_return,s3r14_new_done},{s3r14_island_add,s3r14_island_eor,s3r14_island_test,s3r14_island_host,s3r14_island_ordered,0,s3r14_island_plain,s3r14_island_fence,s3r14_island_return,s3r14_island_done}}},
{1,4,0,32,16,{s3r16_old,s3r16_new,s3r16_island,s3r16_lost_fence,s3r16_wrong_cond,s3r16_lost_sign,s3r16_lost_route,s3r16_wrong_island},{{s3r16_old_add,s3r16_old_eor,s3r16_old_test,s3r16_old_host,s3r16_old_ordered,0,s3r16_old_plain,s3r16_old_fence,s3r16_old_return,s3r16_old_done},{s3r16_new_add,s3r16_new_eor,s3r16_new_test,s3r16_new_host,s3r16_new_ordered,0,s3r16_new_plain,s3r16_new_fence,s3r16_new_return,s3r16_new_done},{s3r16_island_add,s3r16_island_eor,s3r16_island_test,s3r16_island_host,s3r16_island_ordered,0,s3r16_island_plain,s3r16_island_fence,s3r16_island_return,s3r16_island_done}}},
{1,4,0,32,17,{s3r17_old,s3r17_new,s3r17_island,s3r17_lost_fence,s3r17_wrong_cond,s3r17_lost_sign,s3r17_lost_route,s3r17_wrong_island},{{s3r17_old_add,s3r17_old_eor,s3r17_old_test,s3r17_old_host,s3r17_old_ordered,0,s3r17_old_plain,s3r17_old_fence,s3r17_old_return,s3r17_old_done},{s3r17_new_add,s3r17_new_eor,s3r17_new_test,s3r17_new_host,s3r17_new_ordered,0,s3r17_new_plain,s3r17_new_fence,s3r17_new_return,s3r17_new_done},{s3r17_island_add,s3r17_island_eor,s3r17_island_test,s3r17_island_host,s3r17_island_ordered,0,s3r17_island_plain,s3r17_island_fence,s3r17_island_return,s3r17_island_done}}},
{1,4,0,32,20,{s3r20_old,s3r20_new,s3r20_island,s3r20_lost_fence,s3r20_wrong_cond,s3r20_lost_sign,s3r20_lost_route,s3r20_wrong_island},{{s3r20_old_add,s3r20_old_eor,s3r20_old_test,s3r20_old_host,s3r20_old_ordered,0,s3r20_old_plain,s3r20_old_fence,s3r20_old_return,s3r20_old_done},{s3r20_new_add,s3r20_new_eor,s3r20_new_test,s3r20_new_host,s3r20_new_ordered,0,s3r20_new_plain,s3r20_new_fence,s3r20_new_return,s3r20_new_done},{s3r20_island_add,s3r20_island_eor,s3r20_island_test,s3r20_island_host,s3r20_island_ordered,0,s3r20_island_plain,s3r20_island_fence,s3r20_island_return,s3r20_island_done}}},
{1,4,1,64,14,{s4r14_old,s4r14_new,s4r14_island,s4r14_lost_fence,s4r14_wrong_cond,s4r14_lost_sign,s4r14_lost_route,s4r14_wrong_island},{{s4r14_old_add,s4r14_old_eor,s4r14_old_test,s4r14_old_host,s4r14_old_ordered,s4r14_old_sign,s4r14_old_plain,s4r14_old_fence,s4r14_old_return,s4r14_old_done},{s4r14_new_add,s4r14_new_eor,s4r14_new_test,s4r14_new_host,s4r14_new_ordered,s4r14_new_sign,s4r14_new_plain,s4r14_new_fence,s4r14_new_return,s4r14_new_done},{s4r14_island_add,s4r14_island_eor,s4r14_island_test,s4r14_island_host,s4r14_island_ordered,s4r14_island_sign,s4r14_island_plain,s4r14_island_fence,s4r14_island_return,s4r14_island_done}}},
{1,4,1,64,16,{s4r16_old,s4r16_new,s4r16_island,s4r16_lost_fence,s4r16_wrong_cond,s4r16_lost_sign,s4r16_lost_route,s4r16_wrong_island},{{s4r16_old_add,s4r16_old_eor,s4r16_old_test,s4r16_old_host,s4r16_old_ordered,s4r16_old_sign,s4r16_old_plain,s4r16_old_fence,s4r16_old_return,s4r16_old_done},{s4r16_new_add,s4r16_new_eor,s4r16_new_test,s4r16_new_host,s4r16_new_ordered,s4r16_new_sign,s4r16_new_plain,s4r16_new_fence,s4r16_new_return,s4r16_new_done},{s4r16_island_add,s4r16_island_eor,s4r16_island_test,s4r16_island_host,s4r16_island_ordered,s4r16_island_sign,s4r16_island_plain,s4r16_island_fence,s4r16_island_return,s4r16_island_done}}},
{1,4,1,64,17,{s4r17_old,s4r17_new,s4r17_island,s4r17_lost_fence,s4r17_wrong_cond,s4r17_lost_sign,s4r17_lost_route,s4r17_wrong_island},{{s4r17_old_add,s4r17_old_eor,s4r17_old_test,s4r17_old_host,s4r17_old_ordered,s4r17_old_sign,s4r17_old_plain,s4r17_old_fence,s4r17_old_return,s4r17_old_done},{s4r17_new_add,s4r17_new_eor,s4r17_new_test,s4r17_new_host,s4r17_new_ordered,s4r17_new_sign,s4r17_new_plain,s4r17_new_fence,s4r17_new_return,s4r17_new_done},{s4r17_island_add,s4r17_island_eor,s4r17_island_test,s4r17_island_host,s4r17_island_ordered,s4r17_island_sign,s4r17_island_plain,s4r17_island_fence,s4r17_island_return,s4r17_island_done}}},
{1,4,1,64,20,{s4r20_old,s4r20_new,s4r20_island,s4r20_lost_fence,s4r20_wrong_cond,s4r20_lost_sign,s4r20_lost_route,s4r20_wrong_island},{{s4r20_old_add,s4r20_old_eor,s4r20_old_test,s4r20_old_host,s4r20_old_ordered,s4r20_old_sign,s4r20_old_plain,s4r20_old_fence,s4r20_old_return,s4r20_old_done},{s4r20_new_add,s4r20_new_eor,s4r20_new_test,s4r20_new_host,s4r20_new_ordered,s4r20_new_sign,s4r20_new_plain,s4r20_new_fence,s4r20_new_return,s4r20_new_done},{s4r20_island_add,s4r20_island_eor,s4r20_island_test,s4r20_island_host,s4r20_island_ordered,s4r20_island_sign,s4r20_island_plain,s4r20_island_fence,s4r20_island_return,s4r20_island_done}}},
{1,8,0,64,14,{s5r14_old,s5r14_new,s5r14_island,s5r14_lost_fence,s5r14_wrong_cond,s5r14_lost_sign,s5r14_lost_route,s5r14_wrong_island},{{s5r14_old_add,s5r14_old_eor,s5r14_old_test,s5r14_old_host,s5r14_old_ordered,0,s5r14_old_plain,s5r14_old_fence,s5r14_old_return,s5r14_old_done},{s5r14_new_add,s5r14_new_eor,s5r14_new_test,s5r14_new_host,s5r14_new_ordered,0,s5r14_new_plain,s5r14_new_fence,s5r14_new_return,s5r14_new_done},{s5r14_island_add,s5r14_island_eor,s5r14_island_test,s5r14_island_host,s5r14_island_ordered,0,s5r14_island_plain,s5r14_island_fence,s5r14_island_return,s5r14_island_done}}},
{1,8,0,64,16,{s5r16_old,s5r16_new,s5r16_island,s5r16_lost_fence,s5r16_wrong_cond,s5r16_lost_sign,s5r16_lost_route,s5r16_wrong_island},{{s5r16_old_add,s5r16_old_eor,s5r16_old_test,s5r16_old_host,s5r16_old_ordered,0,s5r16_old_plain,s5r16_old_fence,s5r16_old_return,s5r16_old_done},{s5r16_new_add,s5r16_new_eor,s5r16_new_test,s5r16_new_host,s5r16_new_ordered,0,s5r16_new_plain,s5r16_new_fence,s5r16_new_return,s5r16_new_done},{s5r16_island_add,s5r16_island_eor,s5r16_island_test,s5r16_island_host,s5r16_island_ordered,0,s5r16_island_plain,s5r16_island_fence,s5r16_island_return,s5r16_island_done}}},
{1,8,0,64,17,{s5r17_old,s5r17_new,s5r17_island,s5r17_lost_fence,s5r17_wrong_cond,s5r17_lost_sign,s5r17_lost_route,s5r17_wrong_island},{{s5r17_old_add,s5r17_old_eor,s5r17_old_test,s5r17_old_host,s5r17_old_ordered,0,s5r17_old_plain,s5r17_old_fence,s5r17_old_return,s5r17_old_done},{s5r17_new_add,s5r17_new_eor,s5r17_new_test,s5r17_new_host,s5r17_new_ordered,0,s5r17_new_plain,s5r17_new_fence,s5r17_new_return,s5r17_new_done},{s5r17_island_add,s5r17_island_eor,s5r17_island_test,s5r17_island_host,s5r17_island_ordered,0,s5r17_island_plain,s5r17_island_fence,s5r17_island_return,s5r17_island_done}}},
{1,8,0,64,20,{s5r20_old,s5r20_new,s5r20_island,s5r20_lost_fence,s5r20_wrong_cond,s5r20_lost_sign,s5r20_lost_route,s5r20_wrong_island},{{s5r20_old_add,s5r20_old_eor,s5r20_old_test,s5r20_old_host,s5r20_old_ordered,0,s5r20_old_plain,s5r20_old_fence,s5r20_old_return,s5r20_old_done},{s5r20_new_add,s5r20_new_eor,s5r20_new_test,s5r20_new_host,s5r20_new_ordered,0,s5r20_new_plain,s5r20_new_fence,s5r20_new_return,s5r20_new_done},{s5r20_island_add,s5r20_island_eor,s5r20_island_test,s5r20_island_host,s5r20_island_ordered,0,s5r20_island_plain,s5r20_island_fence,s5r20_island_return,s5r20_island_done}}},
{0,2,0,32,14,{s6r14_old,s6r14_new,s6r14_island,s6r14_lost_fence,s6r14_wrong_cond,s6r14_lost_sign,s6r14_lost_route,s6r14_wrong_island},{{s6r14_old_add,s6r14_old_eor,s6r14_old_test,s6r14_old_host,s6r14_old_ordered,0,s6r14_old_plain,s6r14_old_fence,s6r14_old_return,s6r14_old_done},{s6r14_new_add,s6r14_new_eor,s6r14_new_test,s6r14_new_host,s6r14_new_ordered,0,s6r14_new_plain,s6r14_new_fence,s6r14_new_return,s6r14_new_done},{s6r14_island_add,s6r14_island_eor,s6r14_island_test,s6r14_island_host,s6r14_island_ordered,0,s6r14_island_plain,s6r14_island_fence,s6r14_island_return,s6r14_island_done}}},
{0,2,0,32,16,{s6r16_old,s6r16_new,s6r16_island,s6r16_lost_fence,s6r16_wrong_cond,s6r16_lost_sign,s6r16_lost_route,s6r16_wrong_island},{{s6r16_old_add,s6r16_old_eor,s6r16_old_test,s6r16_old_host,s6r16_old_ordered,0,s6r16_old_plain,s6r16_old_fence,s6r16_old_return,s6r16_old_done},{s6r16_new_add,s6r16_new_eor,s6r16_new_test,s6r16_new_host,s6r16_new_ordered,0,s6r16_new_plain,s6r16_new_fence,s6r16_new_return,s6r16_new_done},{s6r16_island_add,s6r16_island_eor,s6r16_island_test,s6r16_island_host,s6r16_island_ordered,0,s6r16_island_plain,s6r16_island_fence,s6r16_island_return,s6r16_island_done}}},
{0,2,0,32,17,{s6r17_old,s6r17_new,s6r17_island,s6r17_lost_fence,s6r17_wrong_cond,s6r17_lost_sign,s6r17_lost_route,s6r17_wrong_island},{{s6r17_old_add,s6r17_old_eor,s6r17_old_test,s6r17_old_host,s6r17_old_ordered,0,s6r17_old_plain,s6r17_old_fence,s6r17_old_return,s6r17_old_done},{s6r17_new_add,s6r17_new_eor,s6r17_new_test,s6r17_new_host,s6r17_new_ordered,0,s6r17_new_plain,s6r17_new_fence,s6r17_new_return,s6r17_new_done},{s6r17_island_add,s6r17_island_eor,s6r17_island_test,s6r17_island_host,s6r17_island_ordered,0,s6r17_island_plain,s6r17_island_fence,s6r17_island_return,s6r17_island_done}}},
{0,2,0,32,20,{s6r20_old,s6r20_new,s6r20_island,s6r20_lost_fence,s6r20_wrong_cond,s6r20_lost_sign,s6r20_lost_route,s6r20_wrong_island},{{s6r20_old_add,s6r20_old_eor,s6r20_old_test,s6r20_old_host,s6r20_old_ordered,0,s6r20_old_plain,s6r20_old_fence,s6r20_old_return,s6r20_old_done},{s6r20_new_add,s6r20_new_eor,s6r20_new_test,s6r20_new_host,s6r20_new_ordered,0,s6r20_new_plain,s6r20_new_fence,s6r20_new_return,s6r20_new_done},{s6r20_island_add,s6r20_island_eor,s6r20_island_test,s6r20_island_host,s6r20_island_ordered,0,s6r20_island_plain,s6r20_island_fence,s6r20_island_return,s6r20_island_done}}},
{0,4,0,32,14,{s7r14_old,s7r14_new,s7r14_island,s7r14_lost_fence,s7r14_wrong_cond,s7r14_lost_sign,s7r14_lost_route,s7r14_wrong_island},{{s7r14_old_add,s7r14_old_eor,s7r14_old_test,s7r14_old_host,s7r14_old_ordered,0,s7r14_old_plain,s7r14_old_fence,s7r14_old_return,s7r14_old_done},{s7r14_new_add,s7r14_new_eor,s7r14_new_test,s7r14_new_host,s7r14_new_ordered,0,s7r14_new_plain,s7r14_new_fence,s7r14_new_return,s7r14_new_done},{s7r14_island_add,s7r14_island_eor,s7r14_island_test,s7r14_island_host,s7r14_island_ordered,0,s7r14_island_plain,s7r14_island_fence,s7r14_island_return,s7r14_island_done}}},
{0,4,0,32,16,{s7r16_old,s7r16_new,s7r16_island,s7r16_lost_fence,s7r16_wrong_cond,s7r16_lost_sign,s7r16_lost_route,s7r16_wrong_island},{{s7r16_old_add,s7r16_old_eor,s7r16_old_test,s7r16_old_host,s7r16_old_ordered,0,s7r16_old_plain,s7r16_old_fence,s7r16_old_return,s7r16_old_done},{s7r16_new_add,s7r16_new_eor,s7r16_new_test,s7r16_new_host,s7r16_new_ordered,0,s7r16_new_plain,s7r16_new_fence,s7r16_new_return,s7r16_new_done},{s7r16_island_add,s7r16_island_eor,s7r16_island_test,s7r16_island_host,s7r16_island_ordered,0,s7r16_island_plain,s7r16_island_fence,s7r16_island_return,s7r16_island_done}}},
{0,4,0,32,17,{s7r17_old,s7r17_new,s7r17_island,s7r17_lost_fence,s7r17_wrong_cond,s7r17_lost_sign,s7r17_lost_route,s7r17_wrong_island},{{s7r17_old_add,s7r17_old_eor,s7r17_old_test,s7r17_old_host,s7r17_old_ordered,0,s7r17_old_plain,s7r17_old_fence,s7r17_old_return,s7r17_old_done},{s7r17_new_add,s7r17_new_eor,s7r17_new_test,s7r17_new_host,s7r17_new_ordered,0,s7r17_new_plain,s7r17_new_fence,s7r17_new_return,s7r17_new_done},{s7r17_island_add,s7r17_island_eor,s7r17_island_test,s7r17_island_host,s7r17_island_ordered,0,s7r17_island_plain,s7r17_island_fence,s7r17_island_return,s7r17_island_done}}},
{0,4,0,32,20,{s7r20_old,s7r20_new,s7r20_island,s7r20_lost_fence,s7r20_wrong_cond,s7r20_lost_sign,s7r20_lost_route,s7r20_wrong_island},{{s7r20_old_add,s7r20_old_eor,s7r20_old_test,s7r20_old_host,s7r20_old_ordered,0,s7r20_old_plain,s7r20_old_fence,s7r20_old_return,s7r20_old_done},{s7r20_new_add,s7r20_new_eor,s7r20_new_test,s7r20_new_host,s7r20_new_ordered,0,s7r20_new_plain,s7r20_new_fence,s7r20_new_return,s7r20_new_done},{s7r20_island_add,s7r20_island_eor,s7r20_island_test,s7r20_island_host,s7r20_island_ordered,0,s7r20_island_plain,s7r20_island_fence,s7r20_island_return,s7r20_island_done}}},
{0,8,0,64,14,{s8r14_old,s8r14_new,s8r14_island,s8r14_lost_fence,s8r14_wrong_cond,s8r14_lost_sign,s8r14_lost_route,s8r14_wrong_island},{{s8r14_old_add,s8r14_old_eor,s8r14_old_test,s8r14_old_host,s8r14_old_ordered,0,s8r14_old_plain,s8r14_old_fence,s8r14_old_return,s8r14_old_done},{s8r14_new_add,s8r14_new_eor,s8r14_new_test,s8r14_new_host,s8r14_new_ordered,0,s8r14_new_plain,s8r14_new_fence,s8r14_new_return,s8r14_new_done},{s8r14_island_add,s8r14_island_eor,s8r14_island_test,s8r14_island_host,s8r14_island_ordered,0,s8r14_island_plain,s8r14_island_fence,s8r14_island_return,s8r14_island_done}}},
{0,8,0,64,16,{s8r16_old,s8r16_new,s8r16_island,s8r16_lost_fence,s8r16_wrong_cond,s8r16_lost_sign,s8r16_lost_route,s8r16_wrong_island},{{s8r16_old_add,s8r16_old_eor,s8r16_old_test,s8r16_old_host,s8r16_old_ordered,0,s8r16_old_plain,s8r16_old_fence,s8r16_old_return,s8r16_old_done},{s8r16_new_add,s8r16_new_eor,s8r16_new_test,s8r16_new_host,s8r16_new_ordered,0,s8r16_new_plain,s8r16_new_fence,s8r16_new_return,s8r16_new_done},{s8r16_island_add,s8r16_island_eor,s8r16_island_test,s8r16_island_host,s8r16_island_ordered,0,s8r16_island_plain,s8r16_island_fence,s8r16_island_return,s8r16_island_done}}},
{0,8,0,64,17,{s8r17_old,s8r17_new,s8r17_island,s8r17_lost_fence,s8r17_wrong_cond,s8r17_lost_sign,s8r17_lost_route,s8r17_wrong_island},{{s8r17_old_add,s8r17_old_eor,s8r17_old_test,s8r17_old_host,s8r17_old_ordered,0,s8r17_old_plain,s8r17_old_fence,s8r17_old_return,s8r17_old_done},{s8r17_new_add,s8r17_new_eor,s8r17_new_test,s8r17_new_host,s8r17_new_ordered,0,s8r17_new_plain,s8r17_new_fence,s8r17_new_return,s8r17_new_done},{s8r17_island_add,s8r17_island_eor,s8r17_island_test,s8r17_island_host,s8r17_island_ordered,0,s8r17_island_plain,s8r17_island_fence,s8r17_island_return,s8r17_island_done}}},
{0,8,0,64,20,{s8r20_old,s8r20_new,s8r20_island,s8r20_lost_fence,s8r20_wrong_cond,s8r20_lost_sign,s8r20_lost_route,s8r20_wrong_island},{{s8r20_old_add,s8r20_old_eor,s8r20_old_test,s8r20_old_host,s8r20_old_ordered,0,s8r20_old_plain,s8r20_old_fence,s8r20_old_return,s8r20_old_done},{s8r20_new_add,s8r20_new_eor,s8r20_new_test,s8r20_new_host,s8r20_new_ordered,0,s8r20_new_plain,s8r20_new_fence,s8r20_new_return,s8r20_new_done},{s8r20_island_add,s8r20_island_eor,s8r20_island_test,s8r20_island_host,s8r20_island_ordered,0,s8r20_island_plain,s8r20_island_fence,s8r20_island_return,s8r20_island_done}}},
};
static struct PC pcs[]={
{(uintptr_t)s0r14_old_plain,1,0,0},
{(uintptr_t)s0r14_old_ordered,2,0,0},
{(uintptr_t)s0r14_new_ordered,2,1,0},
{(uintptr_t)s0r14_new_plain,1,1,0},
{(uintptr_t)s0r14_island_ordered,2,2,0},
{(uintptr_t)s0r14_island_plain,1,2,0},
{(uintptr_t)s0r14_lost_fence_ordered,2,3,0},
{(uintptr_t)s0r14_lost_fence_plain,1,3,0},
{(uintptr_t)s0r14_wrong_cond_ordered,2,4,0},
{(uintptr_t)s0r14_wrong_cond_plain,1,4,0},
{(uintptr_t)s0r14_lost_sign_ordered,2,5,0},
{(uintptr_t)s0r14_lost_sign_plain,1,5,0},
{(uintptr_t)s0r14_lost_route_ordered,2,6,0},
{(uintptr_t)s0r14_lost_route_plain,1,6,0},
{(uintptr_t)s0r14_wrong_island_ordered,2,7,0},
{(uintptr_t)s0r14_wrong_island_plain,1,7,0},
{(uintptr_t)s0r16_old_plain,1,0,1},
{(uintptr_t)s0r16_old_ordered,2,0,1},
{(uintptr_t)s0r16_new_ordered,2,1,1},
{(uintptr_t)s0r16_new_plain,1,1,1},
{(uintptr_t)s0r16_island_ordered,2,2,1},
{(uintptr_t)s0r16_island_plain,1,2,1},
{(uintptr_t)s0r16_lost_fence_ordered,2,3,1},
{(uintptr_t)s0r16_lost_fence_plain,1,3,1},
{(uintptr_t)s0r16_wrong_cond_ordered,2,4,1},
{(uintptr_t)s0r16_wrong_cond_plain,1,4,1},
{(uintptr_t)s0r16_lost_sign_ordered,2,5,1},
{(uintptr_t)s0r16_lost_sign_plain,1,5,1},
{(uintptr_t)s0r16_lost_route_ordered,2,6,1},
{(uintptr_t)s0r16_lost_route_plain,1,6,1},
{(uintptr_t)s0r16_wrong_island_ordered,2,7,1},
{(uintptr_t)s0r16_wrong_island_plain,1,7,1},
{(uintptr_t)s0r17_old_plain,1,0,2},
{(uintptr_t)s0r17_old_ordered,2,0,2},
{(uintptr_t)s0r17_new_ordered,2,1,2},
{(uintptr_t)s0r17_new_plain,1,1,2},
{(uintptr_t)s0r17_island_ordered,2,2,2},
{(uintptr_t)s0r17_island_plain,1,2,2},
{(uintptr_t)s0r17_lost_fence_ordered,2,3,2},
{(uintptr_t)s0r17_lost_fence_plain,1,3,2},
{(uintptr_t)s0r17_wrong_cond_ordered,2,4,2},
{(uintptr_t)s0r17_wrong_cond_plain,1,4,2},
{(uintptr_t)s0r17_lost_sign_ordered,2,5,2},
{(uintptr_t)s0r17_lost_sign_plain,1,5,2},
{(uintptr_t)s0r17_lost_route_ordered,2,6,2},
{(uintptr_t)s0r17_lost_route_plain,1,6,2},
{(uintptr_t)s0r17_wrong_island_ordered,2,7,2},
{(uintptr_t)s0r17_wrong_island_plain,1,7,2},
{(uintptr_t)s0r20_old_plain,1,0,3},
{(uintptr_t)s0r20_old_ordered,2,0,3},
{(uintptr_t)s0r20_new_ordered,2,1,3},
{(uintptr_t)s0r20_new_plain,1,1,3},
{(uintptr_t)s0r20_island_ordered,2,2,3},
{(uintptr_t)s0r20_island_plain,1,2,3},
{(uintptr_t)s0r20_lost_fence_ordered,2,3,3},
{(uintptr_t)s0r20_lost_fence_plain,1,3,3},
{(uintptr_t)s0r20_wrong_cond_ordered,2,4,3},
{(uintptr_t)s0r20_wrong_cond_plain,1,4,3},
{(uintptr_t)s0r20_lost_sign_ordered,2,5,3},
{(uintptr_t)s0r20_lost_sign_plain,1,5,3},
{(uintptr_t)s0r20_lost_route_ordered,2,6,3},
{(uintptr_t)s0r20_lost_route_plain,1,6,3},
{(uintptr_t)s0r20_wrong_island_ordered,2,7,3},
{(uintptr_t)s0r20_wrong_island_plain,1,7,3},
{(uintptr_t)s1r14_old_plain,1,0,4},
{(uintptr_t)s1r14_old_ordered,2,0,4},
{(uintptr_t)s1r14_new_ordered,2,1,4},
{(uintptr_t)s1r14_new_plain,1,1,4},
{(uintptr_t)s1r14_island_ordered,2,2,4},
{(uintptr_t)s1r14_island_plain,1,2,4},
{(uintptr_t)s1r14_lost_fence_ordered,2,3,4},
{(uintptr_t)s1r14_lost_fence_plain,1,3,4},
{(uintptr_t)s1r14_wrong_cond_ordered,2,4,4},
{(uintptr_t)s1r14_wrong_cond_plain,1,4,4},
{(uintptr_t)s1r14_lost_sign_ordered,2,5,4},
{(uintptr_t)s1r14_lost_sign_plain,1,5,4},
{(uintptr_t)s1r14_lost_route_ordered,2,6,4},
{(uintptr_t)s1r14_lost_route_plain,1,6,4},
{(uintptr_t)s1r14_wrong_island_ordered,2,7,4},
{(uintptr_t)s1r14_wrong_island_plain,1,7,4},
{(uintptr_t)s1r16_old_plain,1,0,5},
{(uintptr_t)s1r16_old_ordered,2,0,5},
{(uintptr_t)s1r16_new_ordered,2,1,5},
{(uintptr_t)s1r16_new_plain,1,1,5},
{(uintptr_t)s1r16_island_ordered,2,2,5},
{(uintptr_t)s1r16_island_plain,1,2,5},
{(uintptr_t)s1r16_lost_fence_ordered,2,3,5},
{(uintptr_t)s1r16_lost_fence_plain,1,3,5},
{(uintptr_t)s1r16_wrong_cond_ordered,2,4,5},
{(uintptr_t)s1r16_wrong_cond_plain,1,4,5},
{(uintptr_t)s1r16_lost_sign_ordered,2,5,5},
{(uintptr_t)s1r16_lost_sign_plain,1,5,5},
{(uintptr_t)s1r16_lost_route_ordered,2,6,5},
{(uintptr_t)s1r16_lost_route_plain,1,6,5},
{(uintptr_t)s1r16_wrong_island_ordered,2,7,5},
{(uintptr_t)s1r16_wrong_island_plain,1,7,5},
{(uintptr_t)s1r17_old_plain,1,0,6},
{(uintptr_t)s1r17_old_ordered,2,0,6},
{(uintptr_t)s1r17_new_ordered,2,1,6},
{(uintptr_t)s1r17_new_plain,1,1,6},
{(uintptr_t)s1r17_island_ordered,2,2,6},
{(uintptr_t)s1r17_island_plain,1,2,6},
{(uintptr_t)s1r17_lost_fence_ordered,2,3,6},
{(uintptr_t)s1r17_lost_fence_plain,1,3,6},
{(uintptr_t)s1r17_wrong_cond_ordered,2,4,6},
{(uintptr_t)s1r17_wrong_cond_plain,1,4,6},
{(uintptr_t)s1r17_lost_sign_ordered,2,5,6},
{(uintptr_t)s1r17_lost_sign_plain,1,5,6},
{(uintptr_t)s1r17_lost_route_ordered,2,6,6},
{(uintptr_t)s1r17_lost_route_plain,1,6,6},
{(uintptr_t)s1r17_wrong_island_ordered,2,7,6},
{(uintptr_t)s1r17_wrong_island_plain,1,7,6},
{(uintptr_t)s1r20_old_plain,1,0,7},
{(uintptr_t)s1r20_old_ordered,2,0,7},
{(uintptr_t)s1r20_new_ordered,2,1,7},
{(uintptr_t)s1r20_new_plain,1,1,7},
{(uintptr_t)s1r20_island_ordered,2,2,7},
{(uintptr_t)s1r20_island_plain,1,2,7},
{(uintptr_t)s1r20_lost_fence_ordered,2,3,7},
{(uintptr_t)s1r20_lost_fence_plain,1,3,7},
{(uintptr_t)s1r20_wrong_cond_ordered,2,4,7},
{(uintptr_t)s1r20_wrong_cond_plain,1,4,7},
{(uintptr_t)s1r20_lost_sign_ordered,2,5,7},
{(uintptr_t)s1r20_lost_sign_plain,1,5,7},
{(uintptr_t)s1r20_lost_route_ordered,2,6,7},
{(uintptr_t)s1r20_lost_route_plain,1,6,7},
{(uintptr_t)s1r20_wrong_island_ordered,2,7,7},
{(uintptr_t)s1r20_wrong_island_plain,1,7,7},
{(uintptr_t)s2r14_old_plain,1,0,8},
{(uintptr_t)s2r14_old_ordered,2,0,8},
{(uintptr_t)s2r14_new_ordered,2,1,8},
{(uintptr_t)s2r14_new_plain,1,1,8},
{(uintptr_t)s2r14_island_ordered,2,2,8},
{(uintptr_t)s2r14_island_plain,1,2,8},
{(uintptr_t)s2r14_lost_fence_ordered,2,3,8},
{(uintptr_t)s2r14_lost_fence_plain,1,3,8},
{(uintptr_t)s2r14_wrong_cond_ordered,2,4,8},
{(uintptr_t)s2r14_wrong_cond_plain,1,4,8},
{(uintptr_t)s2r14_lost_sign_ordered,2,5,8},
{(uintptr_t)s2r14_lost_sign_plain,1,5,8},
{(uintptr_t)s2r14_lost_route_ordered,2,6,8},
{(uintptr_t)s2r14_lost_route_plain,1,6,8},
{(uintptr_t)s2r14_wrong_island_ordered,2,7,8},
{(uintptr_t)s2r14_wrong_island_plain,1,7,8},
{(uintptr_t)s2r16_old_plain,1,0,9},
{(uintptr_t)s2r16_old_ordered,2,0,9},
{(uintptr_t)s2r16_new_ordered,2,1,9},
{(uintptr_t)s2r16_new_plain,1,1,9},
{(uintptr_t)s2r16_island_ordered,2,2,9},
{(uintptr_t)s2r16_island_plain,1,2,9},
{(uintptr_t)s2r16_lost_fence_ordered,2,3,9},
{(uintptr_t)s2r16_lost_fence_plain,1,3,9},
{(uintptr_t)s2r16_wrong_cond_ordered,2,4,9},
{(uintptr_t)s2r16_wrong_cond_plain,1,4,9},
{(uintptr_t)s2r16_lost_sign_ordered,2,5,9},
{(uintptr_t)s2r16_lost_sign_plain,1,5,9},
{(uintptr_t)s2r16_lost_route_ordered,2,6,9},
{(uintptr_t)s2r16_lost_route_plain,1,6,9},
{(uintptr_t)s2r16_wrong_island_ordered,2,7,9},
{(uintptr_t)s2r16_wrong_island_plain,1,7,9},
{(uintptr_t)s2r17_old_plain,1,0,10},
{(uintptr_t)s2r17_old_ordered,2,0,10},
{(uintptr_t)s2r17_new_ordered,2,1,10},
{(uintptr_t)s2r17_new_plain,1,1,10},
{(uintptr_t)s2r17_island_ordered,2,2,10},
{(uintptr_t)s2r17_island_plain,1,2,10},
{(uintptr_t)s2r17_lost_fence_ordered,2,3,10},
{(uintptr_t)s2r17_lost_fence_plain,1,3,10},
{(uintptr_t)s2r17_wrong_cond_ordered,2,4,10},
{(uintptr_t)s2r17_wrong_cond_plain,1,4,10},
{(uintptr_t)s2r17_lost_sign_ordered,2,5,10},
{(uintptr_t)s2r17_lost_sign_plain,1,5,10},
{(uintptr_t)s2r17_lost_route_ordered,2,6,10},
{(uintptr_t)s2r17_lost_route_plain,1,6,10},
{(uintptr_t)s2r17_wrong_island_ordered,2,7,10},
{(uintptr_t)s2r17_wrong_island_plain,1,7,10},
{(uintptr_t)s2r20_old_plain,1,0,11},
{(uintptr_t)s2r20_old_ordered,2,0,11},
{(uintptr_t)s2r20_new_ordered,2,1,11},
{(uintptr_t)s2r20_new_plain,1,1,11},
{(uintptr_t)s2r20_island_ordered,2,2,11},
{(uintptr_t)s2r20_island_plain,1,2,11},
{(uintptr_t)s2r20_lost_fence_ordered,2,3,11},
{(uintptr_t)s2r20_lost_fence_plain,1,3,11},
{(uintptr_t)s2r20_wrong_cond_ordered,2,4,11},
{(uintptr_t)s2r20_wrong_cond_plain,1,4,11},
{(uintptr_t)s2r20_lost_sign_ordered,2,5,11},
{(uintptr_t)s2r20_lost_sign_plain,1,5,11},
{(uintptr_t)s2r20_lost_route_ordered,2,6,11},
{(uintptr_t)s2r20_lost_route_plain,1,6,11},
{(uintptr_t)s2r20_wrong_island_ordered,2,7,11},
{(uintptr_t)s2r20_wrong_island_plain,1,7,11},
{(uintptr_t)s3r14_old_plain,1,0,12},
{(uintptr_t)s3r14_old_ordered,2,0,12},
{(uintptr_t)s3r14_new_ordered,2,1,12},
{(uintptr_t)s3r14_new_plain,1,1,12},
{(uintptr_t)s3r14_island_ordered,2,2,12},
{(uintptr_t)s3r14_island_plain,1,2,12},
{(uintptr_t)s3r14_lost_fence_ordered,2,3,12},
{(uintptr_t)s3r14_lost_fence_plain,1,3,12},
{(uintptr_t)s3r14_wrong_cond_ordered,2,4,12},
{(uintptr_t)s3r14_wrong_cond_plain,1,4,12},
{(uintptr_t)s3r14_lost_sign_ordered,2,5,12},
{(uintptr_t)s3r14_lost_sign_plain,1,5,12},
{(uintptr_t)s3r14_lost_route_ordered,2,6,12},
{(uintptr_t)s3r14_lost_route_plain,1,6,12},
{(uintptr_t)s3r14_wrong_island_ordered,2,7,12},
{(uintptr_t)s3r14_wrong_island_plain,1,7,12},
{(uintptr_t)s3r16_old_plain,1,0,13},
{(uintptr_t)s3r16_old_ordered,2,0,13},
{(uintptr_t)s3r16_new_ordered,2,1,13},
{(uintptr_t)s3r16_new_plain,1,1,13},
{(uintptr_t)s3r16_island_ordered,2,2,13},
{(uintptr_t)s3r16_island_plain,1,2,13},
{(uintptr_t)s3r16_lost_fence_ordered,2,3,13},
{(uintptr_t)s3r16_lost_fence_plain,1,3,13},
{(uintptr_t)s3r16_wrong_cond_ordered,2,4,13},
{(uintptr_t)s3r16_wrong_cond_plain,1,4,13},
{(uintptr_t)s3r16_lost_sign_ordered,2,5,13},
{(uintptr_t)s3r16_lost_sign_plain,1,5,13},
{(uintptr_t)s3r16_lost_route_ordered,2,6,13},
{(uintptr_t)s3r16_lost_route_plain,1,6,13},
{(uintptr_t)s3r16_wrong_island_ordered,2,7,13},
{(uintptr_t)s3r16_wrong_island_plain,1,7,13},
{(uintptr_t)s3r17_old_plain,1,0,14},
{(uintptr_t)s3r17_old_ordered,2,0,14},
{(uintptr_t)s3r17_new_ordered,2,1,14},
{(uintptr_t)s3r17_new_plain,1,1,14},
{(uintptr_t)s3r17_island_ordered,2,2,14},
{(uintptr_t)s3r17_island_plain,1,2,14},
{(uintptr_t)s3r17_lost_fence_ordered,2,3,14},
{(uintptr_t)s3r17_lost_fence_plain,1,3,14},
{(uintptr_t)s3r17_wrong_cond_ordered,2,4,14},
{(uintptr_t)s3r17_wrong_cond_plain,1,4,14},
{(uintptr_t)s3r17_lost_sign_ordered,2,5,14},
{(uintptr_t)s3r17_lost_sign_plain,1,5,14},
{(uintptr_t)s3r17_lost_route_ordered,2,6,14},
{(uintptr_t)s3r17_lost_route_plain,1,6,14},
{(uintptr_t)s3r17_wrong_island_ordered,2,7,14},
{(uintptr_t)s3r17_wrong_island_plain,1,7,14},
{(uintptr_t)s3r20_old_plain,1,0,15},
{(uintptr_t)s3r20_old_ordered,2,0,15},
{(uintptr_t)s3r20_new_ordered,2,1,15},
{(uintptr_t)s3r20_new_plain,1,1,15},
{(uintptr_t)s3r20_island_ordered,2,2,15},
{(uintptr_t)s3r20_island_plain,1,2,15},
{(uintptr_t)s3r20_lost_fence_ordered,2,3,15},
{(uintptr_t)s3r20_lost_fence_plain,1,3,15},
{(uintptr_t)s3r20_wrong_cond_ordered,2,4,15},
{(uintptr_t)s3r20_wrong_cond_plain,1,4,15},
{(uintptr_t)s3r20_lost_sign_ordered,2,5,15},
{(uintptr_t)s3r20_lost_sign_plain,1,5,15},
{(uintptr_t)s3r20_lost_route_ordered,2,6,15},
{(uintptr_t)s3r20_lost_route_plain,1,6,15},
{(uintptr_t)s3r20_wrong_island_ordered,2,7,15},
{(uintptr_t)s3r20_wrong_island_plain,1,7,15},
{(uintptr_t)s4r14_old_plain,1,0,16},
{(uintptr_t)s4r14_old_ordered,2,0,16},
{(uintptr_t)s4r14_new_ordered,2,1,16},
{(uintptr_t)s4r14_new_plain,1,1,16},
{(uintptr_t)s4r14_island_ordered,2,2,16},
{(uintptr_t)s4r14_island_plain,1,2,16},
{(uintptr_t)s4r14_lost_fence_ordered,2,3,16},
{(uintptr_t)s4r14_lost_fence_plain,1,3,16},
{(uintptr_t)s4r14_wrong_cond_ordered,2,4,16},
{(uintptr_t)s4r14_wrong_cond_plain,1,4,16},
{(uintptr_t)s4r14_lost_sign_ordered,2,5,16},
{(uintptr_t)s4r14_lost_sign_plain,1,5,16},
{(uintptr_t)s4r14_lost_route_ordered,2,6,16},
{(uintptr_t)s4r14_lost_route_plain,1,6,16},
{(uintptr_t)s4r14_wrong_island_ordered,2,7,16},
{(uintptr_t)s4r14_wrong_island_plain,1,7,16},
{(uintptr_t)s4r16_old_plain,1,0,17},
{(uintptr_t)s4r16_old_ordered,2,0,17},
{(uintptr_t)s4r16_new_ordered,2,1,17},
{(uintptr_t)s4r16_new_plain,1,1,17},
{(uintptr_t)s4r16_island_ordered,2,2,17},
{(uintptr_t)s4r16_island_plain,1,2,17},
{(uintptr_t)s4r16_lost_fence_ordered,2,3,17},
{(uintptr_t)s4r16_lost_fence_plain,1,3,17},
{(uintptr_t)s4r16_wrong_cond_ordered,2,4,17},
{(uintptr_t)s4r16_wrong_cond_plain,1,4,17},
{(uintptr_t)s4r16_lost_sign_ordered,2,5,17},
{(uintptr_t)s4r16_lost_sign_plain,1,5,17},
{(uintptr_t)s4r16_lost_route_ordered,2,6,17},
{(uintptr_t)s4r16_lost_route_plain,1,6,17},
{(uintptr_t)s4r16_wrong_island_ordered,2,7,17},
{(uintptr_t)s4r16_wrong_island_plain,1,7,17},
{(uintptr_t)s4r17_old_plain,1,0,18},
{(uintptr_t)s4r17_old_ordered,2,0,18},
{(uintptr_t)s4r17_new_ordered,2,1,18},
{(uintptr_t)s4r17_new_plain,1,1,18},
{(uintptr_t)s4r17_island_ordered,2,2,18},
{(uintptr_t)s4r17_island_plain,1,2,18},
{(uintptr_t)s4r17_lost_fence_ordered,2,3,18},
{(uintptr_t)s4r17_lost_fence_plain,1,3,18},
{(uintptr_t)s4r17_wrong_cond_ordered,2,4,18},
{(uintptr_t)s4r17_wrong_cond_plain,1,4,18},
{(uintptr_t)s4r17_lost_sign_ordered,2,5,18},
{(uintptr_t)s4r17_lost_sign_plain,1,5,18},
{(uintptr_t)s4r17_lost_route_ordered,2,6,18},
{(uintptr_t)s4r17_lost_route_plain,1,6,18},
{(uintptr_t)s4r17_wrong_island_ordered,2,7,18},
{(uintptr_t)s4r17_wrong_island_plain,1,7,18},
{(uintptr_t)s4r20_old_plain,1,0,19},
{(uintptr_t)s4r20_old_ordered,2,0,19},
{(uintptr_t)s4r20_new_ordered,2,1,19},
{(uintptr_t)s4r20_new_plain,1,1,19},
{(uintptr_t)s4r20_island_ordered,2,2,19},
{(uintptr_t)s4r20_island_plain,1,2,19},
{(uintptr_t)s4r20_lost_fence_ordered,2,3,19},
{(uintptr_t)s4r20_lost_fence_plain,1,3,19},
{(uintptr_t)s4r20_wrong_cond_ordered,2,4,19},
{(uintptr_t)s4r20_wrong_cond_plain,1,4,19},
{(uintptr_t)s4r20_lost_sign_ordered,2,5,19},
{(uintptr_t)s4r20_lost_sign_plain,1,5,19},
{(uintptr_t)s4r20_lost_route_ordered,2,6,19},
{(uintptr_t)s4r20_lost_route_plain,1,6,19},
{(uintptr_t)s4r20_wrong_island_ordered,2,7,19},
{(uintptr_t)s4r20_wrong_island_plain,1,7,19},
{(uintptr_t)s5r14_old_plain,1,0,20},
{(uintptr_t)s5r14_old_ordered,2,0,20},
{(uintptr_t)s5r14_new_ordered,2,1,20},
{(uintptr_t)s5r14_new_plain,1,1,20},
{(uintptr_t)s5r14_island_ordered,2,2,20},
{(uintptr_t)s5r14_island_plain,1,2,20},
{(uintptr_t)s5r14_lost_fence_ordered,2,3,20},
{(uintptr_t)s5r14_lost_fence_plain,1,3,20},
{(uintptr_t)s5r14_wrong_cond_ordered,2,4,20},
{(uintptr_t)s5r14_wrong_cond_plain,1,4,20},
{(uintptr_t)s5r14_lost_sign_ordered,2,5,20},
{(uintptr_t)s5r14_lost_sign_plain,1,5,20},
{(uintptr_t)s5r14_lost_route_ordered,2,6,20},
{(uintptr_t)s5r14_lost_route_plain,1,6,20},
{(uintptr_t)s5r14_wrong_island_ordered,2,7,20},
{(uintptr_t)s5r14_wrong_island_plain,1,7,20},
{(uintptr_t)s5r16_old_plain,1,0,21},
{(uintptr_t)s5r16_old_ordered,2,0,21},
{(uintptr_t)s5r16_new_ordered,2,1,21},
{(uintptr_t)s5r16_new_plain,1,1,21},
{(uintptr_t)s5r16_island_ordered,2,2,21},
{(uintptr_t)s5r16_island_plain,1,2,21},
{(uintptr_t)s5r16_lost_fence_ordered,2,3,21},
{(uintptr_t)s5r16_lost_fence_plain,1,3,21},
{(uintptr_t)s5r16_wrong_cond_ordered,2,4,21},
{(uintptr_t)s5r16_wrong_cond_plain,1,4,21},
{(uintptr_t)s5r16_lost_sign_ordered,2,5,21},
{(uintptr_t)s5r16_lost_sign_plain,1,5,21},
{(uintptr_t)s5r16_lost_route_ordered,2,6,21},
{(uintptr_t)s5r16_lost_route_plain,1,6,21},
{(uintptr_t)s5r16_wrong_island_ordered,2,7,21},
{(uintptr_t)s5r16_wrong_island_plain,1,7,21},
{(uintptr_t)s5r17_old_plain,1,0,22},
{(uintptr_t)s5r17_old_ordered,2,0,22},
{(uintptr_t)s5r17_new_ordered,2,1,22},
{(uintptr_t)s5r17_new_plain,1,1,22},
{(uintptr_t)s5r17_island_ordered,2,2,22},
{(uintptr_t)s5r17_island_plain,1,2,22},
{(uintptr_t)s5r17_lost_fence_ordered,2,3,22},
{(uintptr_t)s5r17_lost_fence_plain,1,3,22},
{(uintptr_t)s5r17_wrong_cond_ordered,2,4,22},
{(uintptr_t)s5r17_wrong_cond_plain,1,4,22},
{(uintptr_t)s5r17_lost_sign_ordered,2,5,22},
{(uintptr_t)s5r17_lost_sign_plain,1,5,22},
{(uintptr_t)s5r17_lost_route_ordered,2,6,22},
{(uintptr_t)s5r17_lost_route_plain,1,6,22},
{(uintptr_t)s5r17_wrong_island_ordered,2,7,22},
{(uintptr_t)s5r17_wrong_island_plain,1,7,22},
{(uintptr_t)s5r20_old_plain,1,0,23},
{(uintptr_t)s5r20_old_ordered,2,0,23},
{(uintptr_t)s5r20_new_ordered,2,1,23},
{(uintptr_t)s5r20_new_plain,1,1,23},
{(uintptr_t)s5r20_island_ordered,2,2,23},
{(uintptr_t)s5r20_island_plain,1,2,23},
{(uintptr_t)s5r20_lost_fence_ordered,2,3,23},
{(uintptr_t)s5r20_lost_fence_plain,1,3,23},
{(uintptr_t)s5r20_wrong_cond_ordered,2,4,23},
{(uintptr_t)s5r20_wrong_cond_plain,1,4,23},
{(uintptr_t)s5r20_lost_sign_ordered,2,5,23},
{(uintptr_t)s5r20_lost_sign_plain,1,5,23},
{(uintptr_t)s5r20_lost_route_ordered,2,6,23},
{(uintptr_t)s5r20_lost_route_plain,1,6,23},
{(uintptr_t)s5r20_wrong_island_ordered,2,7,23},
{(uintptr_t)s5r20_wrong_island_plain,1,7,23},
{(uintptr_t)s6r14_old_plain,1,0,24},
{(uintptr_t)s6r14_old_ordered,2,0,24},
{(uintptr_t)s6r14_new_ordered,2,1,24},
{(uintptr_t)s6r14_new_plain,1,1,24},
{(uintptr_t)s6r14_island_ordered,2,2,24},
{(uintptr_t)s6r14_island_plain,1,2,24},
{(uintptr_t)s6r14_lost_fence_ordered,2,3,24},
{(uintptr_t)s6r14_lost_fence_plain,1,3,24},
{(uintptr_t)s6r14_wrong_cond_ordered,2,4,24},
{(uintptr_t)s6r14_wrong_cond_plain,1,4,24},
{(uintptr_t)s6r14_lost_sign_ordered,2,5,24},
{(uintptr_t)s6r14_lost_sign_plain,1,5,24},
{(uintptr_t)s6r14_lost_route_ordered,2,6,24},
{(uintptr_t)s6r14_lost_route_plain,1,6,24},
{(uintptr_t)s6r14_wrong_island_ordered,2,7,24},
{(uintptr_t)s6r14_wrong_island_plain,1,7,24},
{(uintptr_t)s6r16_old_plain,1,0,25},
{(uintptr_t)s6r16_old_ordered,2,0,25},
{(uintptr_t)s6r16_new_ordered,2,1,25},
{(uintptr_t)s6r16_new_plain,1,1,25},
{(uintptr_t)s6r16_island_ordered,2,2,25},
{(uintptr_t)s6r16_island_plain,1,2,25},
{(uintptr_t)s6r16_lost_fence_ordered,2,3,25},
{(uintptr_t)s6r16_lost_fence_plain,1,3,25},
{(uintptr_t)s6r16_wrong_cond_ordered,2,4,25},
{(uintptr_t)s6r16_wrong_cond_plain,1,4,25},
{(uintptr_t)s6r16_lost_sign_ordered,2,5,25},
{(uintptr_t)s6r16_lost_sign_plain,1,5,25},
{(uintptr_t)s6r16_lost_route_ordered,2,6,25},
{(uintptr_t)s6r16_lost_route_plain,1,6,25},
{(uintptr_t)s6r16_wrong_island_ordered,2,7,25},
{(uintptr_t)s6r16_wrong_island_plain,1,7,25},
{(uintptr_t)s6r17_old_plain,1,0,26},
{(uintptr_t)s6r17_old_ordered,2,0,26},
{(uintptr_t)s6r17_new_ordered,2,1,26},
{(uintptr_t)s6r17_new_plain,1,1,26},
{(uintptr_t)s6r17_island_ordered,2,2,26},
{(uintptr_t)s6r17_island_plain,1,2,26},
{(uintptr_t)s6r17_lost_fence_ordered,2,3,26},
{(uintptr_t)s6r17_lost_fence_plain,1,3,26},
{(uintptr_t)s6r17_wrong_cond_ordered,2,4,26},
{(uintptr_t)s6r17_wrong_cond_plain,1,4,26},
{(uintptr_t)s6r17_lost_sign_ordered,2,5,26},
{(uintptr_t)s6r17_lost_sign_plain,1,5,26},
{(uintptr_t)s6r17_lost_route_ordered,2,6,26},
{(uintptr_t)s6r17_lost_route_plain,1,6,26},
{(uintptr_t)s6r17_wrong_island_ordered,2,7,26},
{(uintptr_t)s6r17_wrong_island_plain,1,7,26},
{(uintptr_t)s6r20_old_plain,1,0,27},
{(uintptr_t)s6r20_old_ordered,2,0,27},
{(uintptr_t)s6r20_new_ordered,2,1,27},
{(uintptr_t)s6r20_new_plain,1,1,27},
{(uintptr_t)s6r20_island_ordered,2,2,27},
{(uintptr_t)s6r20_island_plain,1,2,27},
{(uintptr_t)s6r20_lost_fence_ordered,2,3,27},
{(uintptr_t)s6r20_lost_fence_plain,1,3,27},
{(uintptr_t)s6r20_wrong_cond_ordered,2,4,27},
{(uintptr_t)s6r20_wrong_cond_plain,1,4,27},
{(uintptr_t)s6r20_lost_sign_ordered,2,5,27},
{(uintptr_t)s6r20_lost_sign_plain,1,5,27},
{(uintptr_t)s6r20_lost_route_ordered,2,6,27},
{(uintptr_t)s6r20_lost_route_plain,1,6,27},
{(uintptr_t)s6r20_wrong_island_ordered,2,7,27},
{(uintptr_t)s6r20_wrong_island_plain,1,7,27},
{(uintptr_t)s7r14_old_plain,1,0,28},
{(uintptr_t)s7r14_old_ordered,2,0,28},
{(uintptr_t)s7r14_new_ordered,2,1,28},
{(uintptr_t)s7r14_new_plain,1,1,28},
{(uintptr_t)s7r14_island_ordered,2,2,28},
{(uintptr_t)s7r14_island_plain,1,2,28},
{(uintptr_t)s7r14_lost_fence_ordered,2,3,28},
{(uintptr_t)s7r14_lost_fence_plain,1,3,28},
{(uintptr_t)s7r14_wrong_cond_ordered,2,4,28},
{(uintptr_t)s7r14_wrong_cond_plain,1,4,28},
{(uintptr_t)s7r14_lost_sign_ordered,2,5,28},
{(uintptr_t)s7r14_lost_sign_plain,1,5,28},
{(uintptr_t)s7r14_lost_route_ordered,2,6,28},
{(uintptr_t)s7r14_lost_route_plain,1,6,28},
{(uintptr_t)s7r14_wrong_island_ordered,2,7,28},
{(uintptr_t)s7r14_wrong_island_plain,1,7,28},
{(uintptr_t)s7r16_old_plain,1,0,29},
{(uintptr_t)s7r16_old_ordered,2,0,29},
{(uintptr_t)s7r16_new_ordered,2,1,29},
{(uintptr_t)s7r16_new_plain,1,1,29},
{(uintptr_t)s7r16_island_ordered,2,2,29},
{(uintptr_t)s7r16_island_plain,1,2,29},
{(uintptr_t)s7r16_lost_fence_ordered,2,3,29},
{(uintptr_t)s7r16_lost_fence_plain,1,3,29},
{(uintptr_t)s7r16_wrong_cond_ordered,2,4,29},
{(uintptr_t)s7r16_wrong_cond_plain,1,4,29},
{(uintptr_t)s7r16_lost_sign_ordered,2,5,29},
{(uintptr_t)s7r16_lost_sign_plain,1,5,29},
{(uintptr_t)s7r16_lost_route_ordered,2,6,29},
{(uintptr_t)s7r16_lost_route_plain,1,6,29},
{(uintptr_t)s7r16_wrong_island_ordered,2,7,29},
{(uintptr_t)s7r16_wrong_island_plain,1,7,29},
{(uintptr_t)s7r17_old_plain,1,0,30},
{(uintptr_t)s7r17_old_ordered,2,0,30},
{(uintptr_t)s7r17_new_ordered,2,1,30},
{(uintptr_t)s7r17_new_plain,1,1,30},
{(uintptr_t)s7r17_island_ordered,2,2,30},
{(uintptr_t)s7r17_island_plain,1,2,30},
{(uintptr_t)s7r17_lost_fence_ordered,2,3,30},
{(uintptr_t)s7r17_lost_fence_plain,1,3,30},
{(uintptr_t)s7r17_wrong_cond_ordered,2,4,30},
{(uintptr_t)s7r17_wrong_cond_plain,1,4,30},
{(uintptr_t)s7r17_lost_sign_ordered,2,5,30},
{(uintptr_t)s7r17_lost_sign_plain,1,5,30},
{(uintptr_t)s7r17_lost_route_ordered,2,6,30},
{(uintptr_t)s7r17_lost_route_plain,1,6,30},
{(uintptr_t)s7r17_wrong_island_ordered,2,7,30},
{(uintptr_t)s7r17_wrong_island_plain,1,7,30},
{(uintptr_t)s7r20_old_plain,1,0,31},
{(uintptr_t)s7r20_old_ordered,2,0,31},
{(uintptr_t)s7r20_new_ordered,2,1,31},
{(uintptr_t)s7r20_new_plain,1,1,31},
{(uintptr_t)s7r20_island_ordered,2,2,31},
{(uintptr_t)s7r20_island_plain,1,2,31},
{(uintptr_t)s7r20_lost_fence_ordered,2,3,31},
{(uintptr_t)s7r20_lost_fence_plain,1,3,31},
{(uintptr_t)s7r20_wrong_cond_ordered,2,4,31},
{(uintptr_t)s7r20_wrong_cond_plain,1,4,31},
{(uintptr_t)s7r20_lost_sign_ordered,2,5,31},
{(uintptr_t)s7r20_lost_sign_plain,1,5,31},
{(uintptr_t)s7r20_lost_route_ordered,2,6,31},
{(uintptr_t)s7r20_lost_route_plain,1,6,31},
{(uintptr_t)s7r20_wrong_island_ordered,2,7,31},
{(uintptr_t)s7r20_wrong_island_plain,1,7,31},
{(uintptr_t)s8r14_old_plain,1,0,32},
{(uintptr_t)s8r14_old_ordered,2,0,32},
{(uintptr_t)s8r14_new_ordered,2,1,32},
{(uintptr_t)s8r14_new_plain,1,1,32},
{(uintptr_t)s8r14_island_ordered,2,2,32},
{(uintptr_t)s8r14_island_plain,1,2,32},
{(uintptr_t)s8r14_lost_fence_ordered,2,3,32},
{(uintptr_t)s8r14_lost_fence_plain,1,3,32},
{(uintptr_t)s8r14_wrong_cond_ordered,2,4,32},
{(uintptr_t)s8r14_wrong_cond_plain,1,4,32},
{(uintptr_t)s8r14_lost_sign_ordered,2,5,32},
{(uintptr_t)s8r14_lost_sign_plain,1,5,32},
{(uintptr_t)s8r14_lost_route_ordered,2,6,32},
{(uintptr_t)s8r14_lost_route_plain,1,6,32},
{(uintptr_t)s8r14_wrong_island_ordered,2,7,32},
{(uintptr_t)s8r14_wrong_island_plain,1,7,32},
{(uintptr_t)s8r16_old_plain,1,0,33},
{(uintptr_t)s8r16_old_ordered,2,0,33},
{(uintptr_t)s8r16_new_ordered,2,1,33},
{(uintptr_t)s8r16_new_plain,1,1,33},
{(uintptr_t)s8r16_island_ordered,2,2,33},
{(uintptr_t)s8r16_island_plain,1,2,33},
{(uintptr_t)s8r16_lost_fence_ordered,2,3,33},
{(uintptr_t)s8r16_lost_fence_plain,1,3,33},
{(uintptr_t)s8r16_wrong_cond_ordered,2,4,33},
{(uintptr_t)s8r16_wrong_cond_plain,1,4,33},
{(uintptr_t)s8r16_lost_sign_ordered,2,5,33},
{(uintptr_t)s8r16_lost_sign_plain,1,5,33},
{(uintptr_t)s8r16_lost_route_ordered,2,6,33},
{(uintptr_t)s8r16_lost_route_plain,1,6,33},
{(uintptr_t)s8r16_wrong_island_ordered,2,7,33},
{(uintptr_t)s8r16_wrong_island_plain,1,7,33},
{(uintptr_t)s8r17_old_plain,1,0,34},
{(uintptr_t)s8r17_old_ordered,2,0,34},
{(uintptr_t)s8r17_new_ordered,2,1,34},
{(uintptr_t)s8r17_new_plain,1,1,34},
{(uintptr_t)s8r17_island_ordered,2,2,34},
{(uintptr_t)s8r17_island_plain,1,2,34},
{(uintptr_t)s8r17_lost_fence_ordered,2,3,34},
{(uintptr_t)s8r17_lost_fence_plain,1,3,34},
{(uintptr_t)s8r17_wrong_cond_ordered,2,4,34},
{(uintptr_t)s8r17_wrong_cond_plain,1,4,34},
{(uintptr_t)s8r17_lost_sign_ordered,2,5,34},
{(uintptr_t)s8r17_lost_sign_plain,1,5,34},
{(uintptr_t)s8r17_lost_route_ordered,2,6,34},
{(uintptr_t)s8r17_lost_route_plain,1,6,34},
{(uintptr_t)s8r17_wrong_island_ordered,2,7,34},
{(uintptr_t)s8r17_wrong_island_plain,1,7,34},
{(uintptr_t)s8r20_old_plain,1,0,35},
{(uintptr_t)s8r20_old_ordered,2,0,35},
{(uintptr_t)s8r20_new_ordered,2,1,35},
{(uintptr_t)s8r20_new_plain,1,1,35},
{(uintptr_t)s8r20_island_ordered,2,2,35},
{(uintptr_t)s8r20_island_plain,1,2,35},
{(uintptr_t)s8r20_lost_fence_ordered,2,3,35},
{(uintptr_t)s8r20_lost_fence_plain,1,3,35},
{(uintptr_t)s8r20_wrong_cond_ordered,2,4,35},
{(uintptr_t)s8r20_wrong_cond_plain,1,4,35},
{(uintptr_t)s8r20_lost_sign_ordered,2,5,35},
{(uintptr_t)s8r20_lost_sign_plain,1,5,35},
{(uintptr_t)s8r20_lost_route_ordered,2,6,35},
{(uintptr_t)s8r20_lost_route_plain,1,6,35},
{(uintptr_t)s8r20_wrong_island_ordered,2,7,35},
{(uintptr_t)s8r20_wrong_island_plain,1,7,35},
};
