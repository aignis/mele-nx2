.arch armv8.5-a+rcpc
.text
.global s0r14_old
.type s0r14_old,%function
s0r14_old:
.global s0r14_old_add
s0r14_old_add:
 add x7,x16,#1
.global s0r14_old_eor
s0r14_old_eor:
 eor x7,x7,x16
.global s0r14_old_test
s0r14_old_test:
 tbz w7,#4,s0r14_old_host
.global s0r14_old_slow
s0r14_old_slow:
.global s0r14_old_plain
s0r14_old_plain:
 ldrh w14, [x28,x16]
.global s0r14_old_fence
s0r14_old_fence:
 dmb ishld
.global s0r14_old_return
s0r14_old_return:
 b s0r14_old_done
.global s0r14_old_host
s0r14_old_host:
 add x7,x28,x16
.global s0r14_old_ordered
s0r14_old_ordered:
 ldaprh w14, [x7]
.global s0r14_old_done
s0r14_old_done:
 ret
.size s0r14_old,.-s0r14_old
.global s0r14_new
.type s0r14_new,%function
s0r14_new:
.global s0r14_new_add
s0r14_new_add:
 add x7,x16,#1
.global s0r14_new_eor
s0r14_new_eor:
 eor x7,x7,x16
.global s0r14_new_test
s0r14_new_test:
 tbnz w7,#4,s0r14_new_slow
.global s0r14_new_host
s0r14_new_host:
 add x7,x28,x16
.global s0r14_new_ordered
s0r14_new_ordered:
 ldaprh w14, [x7]
.global s0r14_new_done
s0r14_new_done:
 ret
.size s0r14_new,.-s0r14_new
.global s0r14_island
.type s0r14_island,%function
s0r14_island:
.global s0r14_island_add
s0r14_island_add:
 add x7,x16,#1
.global s0r14_island_eor
s0r14_island_eor:
 eor x7,x7,x16
.global s0r14_island_test
s0r14_island_test:
 tbnz w7,#4,s0r14_island_I
.global s0r14_island_host
s0r14_island_host:
 add x7,x28,x16
.global s0r14_island_ordered
s0r14_island_ordered:
 ldaprh w14, [x7]
.global s0r14_island_done
s0r14_island_done:
 ret
.size s0r14_island,.-s0r14_island
.global s0r14_lost_fence
.type s0r14_lost_fence,%function
s0r14_lost_fence:
.global s0r14_lost_fence_add
s0r14_lost_fence_add:
 add x7,x16,#1
.global s0r14_lost_fence_eor
s0r14_lost_fence_eor:
 eor x7,x7,x16
.global s0r14_lost_fence_test
s0r14_lost_fence_test:
 tbnz w7,#4,s0r14_lost_fence_slow
.global s0r14_lost_fence_host
s0r14_lost_fence_host:
 add x7,x28,x16
.global s0r14_lost_fence_ordered
s0r14_lost_fence_ordered:
 ldaprh w14, [x7]
.global s0r14_lost_fence_done
s0r14_lost_fence_done:
 ret
.size s0r14_lost_fence,.-s0r14_lost_fence
.global s0r14_wrong_cond
.type s0r14_wrong_cond,%function
s0r14_wrong_cond:
.global s0r14_wrong_cond_add
s0r14_wrong_cond_add:
 add x7,x16,#1
.global s0r14_wrong_cond_eor
s0r14_wrong_cond_eor:
 eor x7,x7,x16
.global s0r14_wrong_cond_test
s0r14_wrong_cond_test:
 tbz w7,#4,s0r14_wrong_cond_slow
.global s0r14_wrong_cond_host
s0r14_wrong_cond_host:
 add x7,x28,x16
.global s0r14_wrong_cond_ordered
s0r14_wrong_cond_ordered:
 ldaprh w14, [x7]
.global s0r14_wrong_cond_done
s0r14_wrong_cond_done:
 ret
.size s0r14_wrong_cond,.-s0r14_wrong_cond
.global s0r14_lost_sign
.type s0r14_lost_sign,%function
s0r14_lost_sign:
.global s0r14_lost_sign_add
s0r14_lost_sign_add:
 add x7,x16,#1
.global s0r14_lost_sign_eor
s0r14_lost_sign_eor:
 eor x7,x7,x16
.global s0r14_lost_sign_test
s0r14_lost_sign_test:
 tbnz w7,#4,s0r14_lost_sign_slow
.global s0r14_lost_sign_host
s0r14_lost_sign_host:
 add x7,x28,x16
.global s0r14_lost_sign_ordered
s0r14_lost_sign_ordered:
 ldaprh w14, [x7]
.global s0r14_lost_sign_done
s0r14_lost_sign_done:
 ret
.size s0r14_lost_sign,.-s0r14_lost_sign
.global s0r14_lost_route
.type s0r14_lost_route,%function
s0r14_lost_route:
.global s0r14_lost_route_add
s0r14_lost_route_add:
 add x7,x16,#1
.global s0r14_lost_route_eor
s0r14_lost_route_eor:
 eor x7,x7,x16
.global s0r14_lost_route_test
s0r14_lost_route_test:
 tbnz w7,#4,s0r14_lost_route_host
.global s0r14_lost_route_host
s0r14_lost_route_host:
 add x7,x28,x16
.global s0r14_lost_route_ordered
s0r14_lost_route_ordered:
 ldaprh w14, [x7]
.global s0r14_lost_route_done
s0r14_lost_route_done:
 ret
.size s0r14_lost_route,.-s0r14_lost_route
.global s0r14_wrong_island
.type s0r14_wrong_island,%function
s0r14_wrong_island:
.global s0r14_wrong_island_add
s0r14_wrong_island_add:
 add x7,x16,#1
.global s0r14_wrong_island_eor
s0r14_wrong_island_eor:
 eor x7,x7,x16
.global s0r14_wrong_island_test
s0r14_wrong_island_test:
 tbnz w7,#4,s0r14_wrong_island_I
.global s0r14_wrong_island_host
s0r14_wrong_island_host:
 add x7,x28,x16
.global s0r14_wrong_island_ordered
s0r14_wrong_island_ordered:
 ldaprh w14, [x7]
.global s0r14_wrong_island_done
s0r14_wrong_island_done:
 ret
.size s0r14_wrong_island,.-s0r14_wrong_island
.global s0r16_old
.type s0r16_old,%function
s0r16_old:
.global s0r16_old_add
s0r16_old_add:
 add x7,x16,#1
.global s0r16_old_eor
s0r16_old_eor:
 eor x7,x7,x16
.global s0r16_old_test
s0r16_old_test:
 tbz w7,#4,s0r16_old_host
.global s0r16_old_slow
s0r16_old_slow:
.global s0r16_old_plain
s0r16_old_plain:
 ldrh w16, [x28,x16]
.global s0r16_old_fence
s0r16_old_fence:
 dmb ishld
.global s0r16_old_return
s0r16_old_return:
 b s0r16_old_done
.global s0r16_old_host
s0r16_old_host:
 add x7,x28,x16
.global s0r16_old_ordered
s0r16_old_ordered:
 ldaprh w16, [x7]
.global s0r16_old_done
s0r16_old_done:
 ret
.size s0r16_old,.-s0r16_old
.global s0r16_new
.type s0r16_new,%function
s0r16_new:
.global s0r16_new_add
s0r16_new_add:
 add x7,x16,#1
.global s0r16_new_eor
s0r16_new_eor:
 eor x7,x7,x16
.global s0r16_new_test
s0r16_new_test:
 tbnz w7,#4,s0r16_new_slow
.global s0r16_new_host
s0r16_new_host:
 add x7,x28,x16
.global s0r16_new_ordered
s0r16_new_ordered:
 ldaprh w16, [x7]
.global s0r16_new_done
s0r16_new_done:
 ret
.size s0r16_new,.-s0r16_new
.global s0r16_island
.type s0r16_island,%function
s0r16_island:
.global s0r16_island_add
s0r16_island_add:
 add x7,x16,#1
.global s0r16_island_eor
s0r16_island_eor:
 eor x7,x7,x16
.global s0r16_island_test
s0r16_island_test:
 tbnz w7,#4,s0r16_island_I
.global s0r16_island_host
s0r16_island_host:
 add x7,x28,x16
.global s0r16_island_ordered
s0r16_island_ordered:
 ldaprh w16, [x7]
.global s0r16_island_done
s0r16_island_done:
 ret
.size s0r16_island,.-s0r16_island
.global s0r16_lost_fence
.type s0r16_lost_fence,%function
s0r16_lost_fence:
.global s0r16_lost_fence_add
s0r16_lost_fence_add:
 add x7,x16,#1
.global s0r16_lost_fence_eor
s0r16_lost_fence_eor:
 eor x7,x7,x16
.global s0r16_lost_fence_test
s0r16_lost_fence_test:
 tbnz w7,#4,s0r16_lost_fence_slow
.global s0r16_lost_fence_host
s0r16_lost_fence_host:
 add x7,x28,x16
.global s0r16_lost_fence_ordered
s0r16_lost_fence_ordered:
 ldaprh w16, [x7]
.global s0r16_lost_fence_done
s0r16_lost_fence_done:
 ret
.size s0r16_lost_fence,.-s0r16_lost_fence
.global s0r16_wrong_cond
.type s0r16_wrong_cond,%function
s0r16_wrong_cond:
.global s0r16_wrong_cond_add
s0r16_wrong_cond_add:
 add x7,x16,#1
.global s0r16_wrong_cond_eor
s0r16_wrong_cond_eor:
 eor x7,x7,x16
.global s0r16_wrong_cond_test
s0r16_wrong_cond_test:
 tbz w7,#4,s0r16_wrong_cond_slow
.global s0r16_wrong_cond_host
s0r16_wrong_cond_host:
 add x7,x28,x16
.global s0r16_wrong_cond_ordered
s0r16_wrong_cond_ordered:
 ldaprh w16, [x7]
.global s0r16_wrong_cond_done
s0r16_wrong_cond_done:
 ret
.size s0r16_wrong_cond,.-s0r16_wrong_cond
.global s0r16_lost_sign
.type s0r16_lost_sign,%function
s0r16_lost_sign:
.global s0r16_lost_sign_add
s0r16_lost_sign_add:
 add x7,x16,#1
.global s0r16_lost_sign_eor
s0r16_lost_sign_eor:
 eor x7,x7,x16
.global s0r16_lost_sign_test
s0r16_lost_sign_test:
 tbnz w7,#4,s0r16_lost_sign_slow
.global s0r16_lost_sign_host
s0r16_lost_sign_host:
 add x7,x28,x16
.global s0r16_lost_sign_ordered
s0r16_lost_sign_ordered:
 ldaprh w16, [x7]
.global s0r16_lost_sign_done
s0r16_lost_sign_done:
 ret
.size s0r16_lost_sign,.-s0r16_lost_sign
.global s0r16_lost_route
.type s0r16_lost_route,%function
s0r16_lost_route:
.global s0r16_lost_route_add
s0r16_lost_route_add:
 add x7,x16,#1
.global s0r16_lost_route_eor
s0r16_lost_route_eor:
 eor x7,x7,x16
.global s0r16_lost_route_test
s0r16_lost_route_test:
 tbnz w7,#4,s0r16_lost_route_host
.global s0r16_lost_route_host
s0r16_lost_route_host:
 add x7,x28,x16
.global s0r16_lost_route_ordered
s0r16_lost_route_ordered:
 ldaprh w16, [x7]
.global s0r16_lost_route_done
s0r16_lost_route_done:
 ret
.size s0r16_lost_route,.-s0r16_lost_route
.global s0r16_wrong_island
.type s0r16_wrong_island,%function
s0r16_wrong_island:
.global s0r16_wrong_island_add
s0r16_wrong_island_add:
 add x7,x16,#1
.global s0r16_wrong_island_eor
s0r16_wrong_island_eor:
 eor x7,x7,x16
.global s0r16_wrong_island_test
s0r16_wrong_island_test:
 tbnz w7,#4,s0r16_wrong_island_I
.global s0r16_wrong_island_host
s0r16_wrong_island_host:
 add x7,x28,x16
.global s0r16_wrong_island_ordered
s0r16_wrong_island_ordered:
 ldaprh w16, [x7]
.global s0r16_wrong_island_done
s0r16_wrong_island_done:
 ret
.size s0r16_wrong_island,.-s0r16_wrong_island
.global s0r17_old
.type s0r17_old,%function
s0r17_old:
.global s0r17_old_add
s0r17_old_add:
 add x7,x16,#1
.global s0r17_old_eor
s0r17_old_eor:
 eor x7,x7,x16
.global s0r17_old_test
s0r17_old_test:
 tbz w7,#4,s0r17_old_host
.global s0r17_old_slow
s0r17_old_slow:
.global s0r17_old_plain
s0r17_old_plain:
 ldrh w17, [x28,x16]
.global s0r17_old_fence
s0r17_old_fence:
 dmb ishld
.global s0r17_old_return
s0r17_old_return:
 b s0r17_old_done
.global s0r17_old_host
s0r17_old_host:
 add x7,x28,x16
.global s0r17_old_ordered
s0r17_old_ordered:
 ldaprh w17, [x7]
.global s0r17_old_done
s0r17_old_done:
 ret
.size s0r17_old,.-s0r17_old
.global s0r17_new
.type s0r17_new,%function
s0r17_new:
.global s0r17_new_add
s0r17_new_add:
 add x7,x16,#1
.global s0r17_new_eor
s0r17_new_eor:
 eor x7,x7,x16
.global s0r17_new_test
s0r17_new_test:
 tbnz w7,#4,s0r17_new_slow
.global s0r17_new_host
s0r17_new_host:
 add x7,x28,x16
.global s0r17_new_ordered
s0r17_new_ordered:
 ldaprh w17, [x7]
.global s0r17_new_done
s0r17_new_done:
 ret
.size s0r17_new,.-s0r17_new
.global s0r17_island
.type s0r17_island,%function
s0r17_island:
.global s0r17_island_add
s0r17_island_add:
 add x7,x16,#1
.global s0r17_island_eor
s0r17_island_eor:
 eor x7,x7,x16
.global s0r17_island_test
s0r17_island_test:
 tbnz w7,#4,s0r17_island_I
.global s0r17_island_host
s0r17_island_host:
 add x7,x28,x16
.global s0r17_island_ordered
s0r17_island_ordered:
 ldaprh w17, [x7]
.global s0r17_island_done
s0r17_island_done:
 ret
.size s0r17_island,.-s0r17_island
.global s0r17_lost_fence
.type s0r17_lost_fence,%function
s0r17_lost_fence:
.global s0r17_lost_fence_add
s0r17_lost_fence_add:
 add x7,x16,#1
.global s0r17_lost_fence_eor
s0r17_lost_fence_eor:
 eor x7,x7,x16
.global s0r17_lost_fence_test
s0r17_lost_fence_test:
 tbnz w7,#4,s0r17_lost_fence_slow
.global s0r17_lost_fence_host
s0r17_lost_fence_host:
 add x7,x28,x16
.global s0r17_lost_fence_ordered
s0r17_lost_fence_ordered:
 ldaprh w17, [x7]
.global s0r17_lost_fence_done
s0r17_lost_fence_done:
 ret
.size s0r17_lost_fence,.-s0r17_lost_fence
.global s0r17_wrong_cond
.type s0r17_wrong_cond,%function
s0r17_wrong_cond:
.global s0r17_wrong_cond_add
s0r17_wrong_cond_add:
 add x7,x16,#1
.global s0r17_wrong_cond_eor
s0r17_wrong_cond_eor:
 eor x7,x7,x16
.global s0r17_wrong_cond_test
s0r17_wrong_cond_test:
 tbz w7,#4,s0r17_wrong_cond_slow
.global s0r17_wrong_cond_host
s0r17_wrong_cond_host:
 add x7,x28,x16
.global s0r17_wrong_cond_ordered
s0r17_wrong_cond_ordered:
 ldaprh w17, [x7]
.global s0r17_wrong_cond_done
s0r17_wrong_cond_done:
 ret
.size s0r17_wrong_cond,.-s0r17_wrong_cond
.global s0r17_lost_sign
.type s0r17_lost_sign,%function
s0r17_lost_sign:
.global s0r17_lost_sign_add
s0r17_lost_sign_add:
 add x7,x16,#1
.global s0r17_lost_sign_eor
s0r17_lost_sign_eor:
 eor x7,x7,x16
.global s0r17_lost_sign_test
s0r17_lost_sign_test:
 tbnz w7,#4,s0r17_lost_sign_slow
.global s0r17_lost_sign_host
s0r17_lost_sign_host:
 add x7,x28,x16
.global s0r17_lost_sign_ordered
s0r17_lost_sign_ordered:
 ldaprh w17, [x7]
.global s0r17_lost_sign_done
s0r17_lost_sign_done:
 ret
.size s0r17_lost_sign,.-s0r17_lost_sign
.global s0r17_lost_route
.type s0r17_lost_route,%function
s0r17_lost_route:
.global s0r17_lost_route_add
s0r17_lost_route_add:
 add x7,x16,#1
.global s0r17_lost_route_eor
s0r17_lost_route_eor:
 eor x7,x7,x16
.global s0r17_lost_route_test
s0r17_lost_route_test:
 tbnz w7,#4,s0r17_lost_route_host
.global s0r17_lost_route_host
s0r17_lost_route_host:
 add x7,x28,x16
.global s0r17_lost_route_ordered
s0r17_lost_route_ordered:
 ldaprh w17, [x7]
.global s0r17_lost_route_done
s0r17_lost_route_done:
 ret
.size s0r17_lost_route,.-s0r17_lost_route
.global s0r17_wrong_island
.type s0r17_wrong_island,%function
s0r17_wrong_island:
.global s0r17_wrong_island_add
s0r17_wrong_island_add:
 add x7,x16,#1
.global s0r17_wrong_island_eor
s0r17_wrong_island_eor:
 eor x7,x7,x16
.global s0r17_wrong_island_test
s0r17_wrong_island_test:
 tbnz w7,#4,s0r17_wrong_island_I
.global s0r17_wrong_island_host
s0r17_wrong_island_host:
 add x7,x28,x16
.global s0r17_wrong_island_ordered
s0r17_wrong_island_ordered:
 ldaprh w17, [x7]
.global s0r17_wrong_island_done
s0r17_wrong_island_done:
 ret
.size s0r17_wrong_island,.-s0r17_wrong_island
.global s0r20_old
.type s0r20_old,%function
s0r20_old:
.global s0r20_old_add
s0r20_old_add:
 add x7,x16,#1
.global s0r20_old_eor
s0r20_old_eor:
 eor x7,x7,x16
.global s0r20_old_test
s0r20_old_test:
 tbz w7,#4,s0r20_old_host
.global s0r20_old_slow
s0r20_old_slow:
.global s0r20_old_plain
s0r20_old_plain:
 ldrh w20, [x28,x16]
.global s0r20_old_fence
s0r20_old_fence:
 dmb ishld
.global s0r20_old_return
s0r20_old_return:
 b s0r20_old_done
.global s0r20_old_host
s0r20_old_host:
 add x7,x28,x16
.global s0r20_old_ordered
s0r20_old_ordered:
 ldaprh w20, [x7]
.global s0r20_old_done
s0r20_old_done:
 ret
.size s0r20_old,.-s0r20_old
.global s0r20_new
.type s0r20_new,%function
s0r20_new:
.global s0r20_new_add
s0r20_new_add:
 add x7,x16,#1
.global s0r20_new_eor
s0r20_new_eor:
 eor x7,x7,x16
.global s0r20_new_test
s0r20_new_test:
 tbnz w7,#4,s0r20_new_slow
.global s0r20_new_host
s0r20_new_host:
 add x7,x28,x16
.global s0r20_new_ordered
s0r20_new_ordered:
 ldaprh w20, [x7]
.global s0r20_new_done
s0r20_new_done:
 ret
.size s0r20_new,.-s0r20_new
.global s0r20_island
.type s0r20_island,%function
s0r20_island:
.global s0r20_island_add
s0r20_island_add:
 add x7,x16,#1
.global s0r20_island_eor
s0r20_island_eor:
 eor x7,x7,x16
.global s0r20_island_test
s0r20_island_test:
 tbnz w7,#4,s0r20_island_I
.global s0r20_island_host
s0r20_island_host:
 add x7,x28,x16
.global s0r20_island_ordered
s0r20_island_ordered:
 ldaprh w20, [x7]
.global s0r20_island_done
s0r20_island_done:
 ret
.size s0r20_island,.-s0r20_island
.global s0r20_lost_fence
.type s0r20_lost_fence,%function
s0r20_lost_fence:
.global s0r20_lost_fence_add
s0r20_lost_fence_add:
 add x7,x16,#1
.global s0r20_lost_fence_eor
s0r20_lost_fence_eor:
 eor x7,x7,x16
.global s0r20_lost_fence_test
s0r20_lost_fence_test:
 tbnz w7,#4,s0r20_lost_fence_slow
.global s0r20_lost_fence_host
s0r20_lost_fence_host:
 add x7,x28,x16
.global s0r20_lost_fence_ordered
s0r20_lost_fence_ordered:
 ldaprh w20, [x7]
.global s0r20_lost_fence_done
s0r20_lost_fence_done:
 ret
.size s0r20_lost_fence,.-s0r20_lost_fence
.global s0r20_wrong_cond
.type s0r20_wrong_cond,%function
s0r20_wrong_cond:
.global s0r20_wrong_cond_add
s0r20_wrong_cond_add:
 add x7,x16,#1
.global s0r20_wrong_cond_eor
s0r20_wrong_cond_eor:
 eor x7,x7,x16
.global s0r20_wrong_cond_test
s0r20_wrong_cond_test:
 tbz w7,#4,s0r20_wrong_cond_slow
.global s0r20_wrong_cond_host
s0r20_wrong_cond_host:
 add x7,x28,x16
.global s0r20_wrong_cond_ordered
s0r20_wrong_cond_ordered:
 ldaprh w20, [x7]
.global s0r20_wrong_cond_done
s0r20_wrong_cond_done:
 ret
.size s0r20_wrong_cond,.-s0r20_wrong_cond
.global s0r20_lost_sign
.type s0r20_lost_sign,%function
s0r20_lost_sign:
.global s0r20_lost_sign_add
s0r20_lost_sign_add:
 add x7,x16,#1
.global s0r20_lost_sign_eor
s0r20_lost_sign_eor:
 eor x7,x7,x16
.global s0r20_lost_sign_test
s0r20_lost_sign_test:
 tbnz w7,#4,s0r20_lost_sign_slow
.global s0r20_lost_sign_host
s0r20_lost_sign_host:
 add x7,x28,x16
.global s0r20_lost_sign_ordered
s0r20_lost_sign_ordered:
 ldaprh w20, [x7]
.global s0r20_lost_sign_done
s0r20_lost_sign_done:
 ret
.size s0r20_lost_sign,.-s0r20_lost_sign
.global s0r20_lost_route
.type s0r20_lost_route,%function
s0r20_lost_route:
.global s0r20_lost_route_add
s0r20_lost_route_add:
 add x7,x16,#1
.global s0r20_lost_route_eor
s0r20_lost_route_eor:
 eor x7,x7,x16
.global s0r20_lost_route_test
s0r20_lost_route_test:
 tbnz w7,#4,s0r20_lost_route_host
.global s0r20_lost_route_host
s0r20_lost_route_host:
 add x7,x28,x16
.global s0r20_lost_route_ordered
s0r20_lost_route_ordered:
 ldaprh w20, [x7]
.global s0r20_lost_route_done
s0r20_lost_route_done:
 ret
.size s0r20_lost_route,.-s0r20_lost_route
.global s0r20_wrong_island
.type s0r20_wrong_island,%function
s0r20_wrong_island:
.global s0r20_wrong_island_add
s0r20_wrong_island_add:
 add x7,x16,#1
.global s0r20_wrong_island_eor
s0r20_wrong_island_eor:
 eor x7,x7,x16
.global s0r20_wrong_island_test
s0r20_wrong_island_test:
 tbnz w7,#4,s0r20_wrong_island_I
.global s0r20_wrong_island_host
s0r20_wrong_island_host:
 add x7,x28,x16
.global s0r20_wrong_island_ordered
s0r20_wrong_island_ordered:
 ldaprh w20, [x7]
.global s0r20_wrong_island_done
s0r20_wrong_island_done:
 ret
.size s0r20_wrong_island,.-s0r20_wrong_island
.global s1r14_old
.type s1r14_old,%function
s1r14_old:
.global s1r14_old_add
s1r14_old_add:
 add x7,x16,#1
.global s1r14_old_eor
s1r14_old_eor:
 eor x7,x7,x16
.global s1r14_old_test
s1r14_old_test:
 tbz w7,#4,s1r14_old_host
.global s1r14_old_slow
s1r14_old_slow:
.global s1r14_old_plain
s1r14_old_plain:
 ldrsh w14, [x28,x16]
.global s1r14_old_fence
s1r14_old_fence:
 dmb ishld
.global s1r14_old_return
s1r14_old_return:
 b s1r14_old_done
.global s1r14_old_host
s1r14_old_host:
 add x7,x28,x16
.global s1r14_old_ordered
s1r14_old_ordered:
 ldaprh w14, [x7]
.global s1r14_old_sign
s1r14_old_sign:
 sxth w14, w14
.global s1r14_old_done
s1r14_old_done:
 ret
.size s1r14_old,.-s1r14_old
.global s1r14_new
.type s1r14_new,%function
s1r14_new:
.global s1r14_new_add
s1r14_new_add:
 add x7,x16,#1
.global s1r14_new_eor
s1r14_new_eor:
 eor x7,x7,x16
.global s1r14_new_test
s1r14_new_test:
 tbnz w7,#4,s1r14_new_slow
.global s1r14_new_host
s1r14_new_host:
 add x7,x28,x16
.global s1r14_new_ordered
s1r14_new_ordered:
 ldaprh w14, [x7]
.global s1r14_new_sign
s1r14_new_sign:
 sxth w14, w14
.global s1r14_new_done
s1r14_new_done:
 ret
.size s1r14_new,.-s1r14_new
.global s1r14_island
.type s1r14_island,%function
s1r14_island:
.global s1r14_island_add
s1r14_island_add:
 add x7,x16,#1
.global s1r14_island_eor
s1r14_island_eor:
 eor x7,x7,x16
.global s1r14_island_test
s1r14_island_test:
 tbnz w7,#4,s1r14_island_I
.global s1r14_island_host
s1r14_island_host:
 add x7,x28,x16
.global s1r14_island_ordered
s1r14_island_ordered:
 ldaprh w14, [x7]
.global s1r14_island_sign
s1r14_island_sign:
 sxth w14, w14
.global s1r14_island_done
s1r14_island_done:
 ret
.size s1r14_island,.-s1r14_island
.global s1r14_lost_fence
.type s1r14_lost_fence,%function
s1r14_lost_fence:
.global s1r14_lost_fence_add
s1r14_lost_fence_add:
 add x7,x16,#1
.global s1r14_lost_fence_eor
s1r14_lost_fence_eor:
 eor x7,x7,x16
.global s1r14_lost_fence_test
s1r14_lost_fence_test:
 tbnz w7,#4,s1r14_lost_fence_slow
.global s1r14_lost_fence_host
s1r14_lost_fence_host:
 add x7,x28,x16
.global s1r14_lost_fence_ordered
s1r14_lost_fence_ordered:
 ldaprh w14, [x7]
.global s1r14_lost_fence_sign
s1r14_lost_fence_sign:
 sxth w14, w14
.global s1r14_lost_fence_done
s1r14_lost_fence_done:
 ret
.size s1r14_lost_fence,.-s1r14_lost_fence
.global s1r14_wrong_cond
.type s1r14_wrong_cond,%function
s1r14_wrong_cond:
.global s1r14_wrong_cond_add
s1r14_wrong_cond_add:
 add x7,x16,#1
.global s1r14_wrong_cond_eor
s1r14_wrong_cond_eor:
 eor x7,x7,x16
.global s1r14_wrong_cond_test
s1r14_wrong_cond_test:
 tbz w7,#4,s1r14_wrong_cond_slow
.global s1r14_wrong_cond_host
s1r14_wrong_cond_host:
 add x7,x28,x16
.global s1r14_wrong_cond_ordered
s1r14_wrong_cond_ordered:
 ldaprh w14, [x7]
.global s1r14_wrong_cond_sign
s1r14_wrong_cond_sign:
 sxth w14, w14
.global s1r14_wrong_cond_done
s1r14_wrong_cond_done:
 ret
.size s1r14_wrong_cond,.-s1r14_wrong_cond
.global s1r14_lost_sign
.type s1r14_lost_sign,%function
s1r14_lost_sign:
.global s1r14_lost_sign_add
s1r14_lost_sign_add:
 add x7,x16,#1
.global s1r14_lost_sign_eor
s1r14_lost_sign_eor:
 eor x7,x7,x16
.global s1r14_lost_sign_test
s1r14_lost_sign_test:
 tbnz w7,#4,s1r14_lost_sign_slow
.global s1r14_lost_sign_host
s1r14_lost_sign_host:
 add x7,x28,x16
.global s1r14_lost_sign_ordered
s1r14_lost_sign_ordered:
 ldaprh w14, [x7]
.global s1r14_lost_sign_sign
s1r14_lost_sign_sign:
 nop
.global s1r14_lost_sign_done
s1r14_lost_sign_done:
 ret
.size s1r14_lost_sign,.-s1r14_lost_sign
.global s1r14_lost_route
.type s1r14_lost_route,%function
s1r14_lost_route:
.global s1r14_lost_route_add
s1r14_lost_route_add:
 add x7,x16,#1
.global s1r14_lost_route_eor
s1r14_lost_route_eor:
 eor x7,x7,x16
.global s1r14_lost_route_test
s1r14_lost_route_test:
 tbnz w7,#4,s1r14_lost_route_host
.global s1r14_lost_route_host
s1r14_lost_route_host:
 add x7,x28,x16
.global s1r14_lost_route_ordered
s1r14_lost_route_ordered:
 ldaprh w14, [x7]
.global s1r14_lost_route_sign
s1r14_lost_route_sign:
 sxth w14, w14
.global s1r14_lost_route_done
s1r14_lost_route_done:
 ret
.size s1r14_lost_route,.-s1r14_lost_route
.global s1r14_wrong_island
.type s1r14_wrong_island,%function
s1r14_wrong_island:
.global s1r14_wrong_island_add
s1r14_wrong_island_add:
 add x7,x16,#1
.global s1r14_wrong_island_eor
s1r14_wrong_island_eor:
 eor x7,x7,x16
.global s1r14_wrong_island_test
s1r14_wrong_island_test:
 tbnz w7,#4,s1r14_wrong_island_I
.global s1r14_wrong_island_host
s1r14_wrong_island_host:
 add x7,x28,x16
.global s1r14_wrong_island_ordered
s1r14_wrong_island_ordered:
 ldaprh w14, [x7]
.global s1r14_wrong_island_sign
s1r14_wrong_island_sign:
 sxth w14, w14
.global s1r14_wrong_island_done
s1r14_wrong_island_done:
 ret
.size s1r14_wrong_island,.-s1r14_wrong_island
.global s1r16_old
.type s1r16_old,%function
s1r16_old:
.global s1r16_old_add
s1r16_old_add:
 add x7,x16,#1
.global s1r16_old_eor
s1r16_old_eor:
 eor x7,x7,x16
.global s1r16_old_test
s1r16_old_test:
 tbz w7,#4,s1r16_old_host
.global s1r16_old_slow
s1r16_old_slow:
.global s1r16_old_plain
s1r16_old_plain:
 ldrsh w16, [x28,x16]
.global s1r16_old_fence
s1r16_old_fence:
 dmb ishld
.global s1r16_old_return
s1r16_old_return:
 b s1r16_old_done
.global s1r16_old_host
s1r16_old_host:
 add x7,x28,x16
.global s1r16_old_ordered
s1r16_old_ordered:
 ldaprh w16, [x7]
.global s1r16_old_sign
s1r16_old_sign:
 sxth w16, w16
.global s1r16_old_done
s1r16_old_done:
 ret
.size s1r16_old,.-s1r16_old
.global s1r16_new
.type s1r16_new,%function
s1r16_new:
.global s1r16_new_add
s1r16_new_add:
 add x7,x16,#1
.global s1r16_new_eor
s1r16_new_eor:
 eor x7,x7,x16
.global s1r16_new_test
s1r16_new_test:
 tbnz w7,#4,s1r16_new_slow
.global s1r16_new_host
s1r16_new_host:
 add x7,x28,x16
.global s1r16_new_ordered
s1r16_new_ordered:
 ldaprh w16, [x7]
.global s1r16_new_sign
s1r16_new_sign:
 sxth w16, w16
.global s1r16_new_done
s1r16_new_done:
 ret
.size s1r16_new,.-s1r16_new
.global s1r16_island
.type s1r16_island,%function
s1r16_island:
.global s1r16_island_add
s1r16_island_add:
 add x7,x16,#1
.global s1r16_island_eor
s1r16_island_eor:
 eor x7,x7,x16
.global s1r16_island_test
s1r16_island_test:
 tbnz w7,#4,s1r16_island_I
.global s1r16_island_host
s1r16_island_host:
 add x7,x28,x16
.global s1r16_island_ordered
s1r16_island_ordered:
 ldaprh w16, [x7]
.global s1r16_island_sign
s1r16_island_sign:
 sxth w16, w16
.global s1r16_island_done
s1r16_island_done:
 ret
.size s1r16_island,.-s1r16_island
.global s1r16_lost_fence
.type s1r16_lost_fence,%function
s1r16_lost_fence:
.global s1r16_lost_fence_add
s1r16_lost_fence_add:
 add x7,x16,#1
.global s1r16_lost_fence_eor
s1r16_lost_fence_eor:
 eor x7,x7,x16
.global s1r16_lost_fence_test
s1r16_lost_fence_test:
 tbnz w7,#4,s1r16_lost_fence_slow
.global s1r16_lost_fence_host
s1r16_lost_fence_host:
 add x7,x28,x16
.global s1r16_lost_fence_ordered
s1r16_lost_fence_ordered:
 ldaprh w16, [x7]
.global s1r16_lost_fence_sign
s1r16_lost_fence_sign:
 sxth w16, w16
.global s1r16_lost_fence_done
s1r16_lost_fence_done:
 ret
.size s1r16_lost_fence,.-s1r16_lost_fence
.global s1r16_wrong_cond
.type s1r16_wrong_cond,%function
s1r16_wrong_cond:
.global s1r16_wrong_cond_add
s1r16_wrong_cond_add:
 add x7,x16,#1
.global s1r16_wrong_cond_eor
s1r16_wrong_cond_eor:
 eor x7,x7,x16
.global s1r16_wrong_cond_test
s1r16_wrong_cond_test:
 tbz w7,#4,s1r16_wrong_cond_slow
.global s1r16_wrong_cond_host
s1r16_wrong_cond_host:
 add x7,x28,x16
.global s1r16_wrong_cond_ordered
s1r16_wrong_cond_ordered:
 ldaprh w16, [x7]
.global s1r16_wrong_cond_sign
s1r16_wrong_cond_sign:
 sxth w16, w16
.global s1r16_wrong_cond_done
s1r16_wrong_cond_done:
 ret
.size s1r16_wrong_cond,.-s1r16_wrong_cond
.global s1r16_lost_sign
.type s1r16_lost_sign,%function
s1r16_lost_sign:
.global s1r16_lost_sign_add
s1r16_lost_sign_add:
 add x7,x16,#1
.global s1r16_lost_sign_eor
s1r16_lost_sign_eor:
 eor x7,x7,x16
.global s1r16_lost_sign_test
s1r16_lost_sign_test:
 tbnz w7,#4,s1r16_lost_sign_slow
.global s1r16_lost_sign_host
s1r16_lost_sign_host:
 add x7,x28,x16
.global s1r16_lost_sign_ordered
s1r16_lost_sign_ordered:
 ldaprh w16, [x7]
.global s1r16_lost_sign_sign
s1r16_lost_sign_sign:
 nop
.global s1r16_lost_sign_done
s1r16_lost_sign_done:
 ret
.size s1r16_lost_sign,.-s1r16_lost_sign
.global s1r16_lost_route
.type s1r16_lost_route,%function
s1r16_lost_route:
.global s1r16_lost_route_add
s1r16_lost_route_add:
 add x7,x16,#1
.global s1r16_lost_route_eor
s1r16_lost_route_eor:
 eor x7,x7,x16
.global s1r16_lost_route_test
s1r16_lost_route_test:
 tbnz w7,#4,s1r16_lost_route_host
.global s1r16_lost_route_host
s1r16_lost_route_host:
 add x7,x28,x16
.global s1r16_lost_route_ordered
s1r16_lost_route_ordered:
 ldaprh w16, [x7]
.global s1r16_lost_route_sign
s1r16_lost_route_sign:
 sxth w16, w16
.global s1r16_lost_route_done
s1r16_lost_route_done:
 ret
.size s1r16_lost_route,.-s1r16_lost_route
.global s1r16_wrong_island
.type s1r16_wrong_island,%function
s1r16_wrong_island:
.global s1r16_wrong_island_add
s1r16_wrong_island_add:
 add x7,x16,#1
.global s1r16_wrong_island_eor
s1r16_wrong_island_eor:
 eor x7,x7,x16
.global s1r16_wrong_island_test
s1r16_wrong_island_test:
 tbnz w7,#4,s1r16_wrong_island_I
.global s1r16_wrong_island_host
s1r16_wrong_island_host:
 add x7,x28,x16
.global s1r16_wrong_island_ordered
s1r16_wrong_island_ordered:
 ldaprh w16, [x7]
.global s1r16_wrong_island_sign
s1r16_wrong_island_sign:
 sxth w16, w16
.global s1r16_wrong_island_done
s1r16_wrong_island_done:
 ret
.size s1r16_wrong_island,.-s1r16_wrong_island
.global s1r17_old
.type s1r17_old,%function
s1r17_old:
.global s1r17_old_add
s1r17_old_add:
 add x7,x16,#1
.global s1r17_old_eor
s1r17_old_eor:
 eor x7,x7,x16
.global s1r17_old_test
s1r17_old_test:
 tbz w7,#4,s1r17_old_host
.global s1r17_old_slow
s1r17_old_slow:
.global s1r17_old_plain
s1r17_old_plain:
 ldrsh w17, [x28,x16]
.global s1r17_old_fence
s1r17_old_fence:
 dmb ishld
.global s1r17_old_return
s1r17_old_return:
 b s1r17_old_done
.global s1r17_old_host
s1r17_old_host:
 add x7,x28,x16
.global s1r17_old_ordered
s1r17_old_ordered:
 ldaprh w17, [x7]
.global s1r17_old_sign
s1r17_old_sign:
 sxth w17, w17
.global s1r17_old_done
s1r17_old_done:
 ret
.size s1r17_old,.-s1r17_old
.global s1r17_new
.type s1r17_new,%function
s1r17_new:
.global s1r17_new_add
s1r17_new_add:
 add x7,x16,#1
.global s1r17_new_eor
s1r17_new_eor:
 eor x7,x7,x16
.global s1r17_new_test
s1r17_new_test:
 tbnz w7,#4,s1r17_new_slow
.global s1r17_new_host
s1r17_new_host:
 add x7,x28,x16
.global s1r17_new_ordered
s1r17_new_ordered:
 ldaprh w17, [x7]
.global s1r17_new_sign
s1r17_new_sign:
 sxth w17, w17
.global s1r17_new_done
s1r17_new_done:
 ret
.size s1r17_new,.-s1r17_new
.global s1r17_island
.type s1r17_island,%function
s1r17_island:
.global s1r17_island_add
s1r17_island_add:
 add x7,x16,#1
.global s1r17_island_eor
s1r17_island_eor:
 eor x7,x7,x16
.global s1r17_island_test
s1r17_island_test:
 tbnz w7,#4,s1r17_island_I
.global s1r17_island_host
s1r17_island_host:
 add x7,x28,x16
.global s1r17_island_ordered
s1r17_island_ordered:
 ldaprh w17, [x7]
.global s1r17_island_sign
s1r17_island_sign:
 sxth w17, w17
.global s1r17_island_done
s1r17_island_done:
 ret
.size s1r17_island,.-s1r17_island
.global s1r17_lost_fence
.type s1r17_lost_fence,%function
s1r17_lost_fence:
.global s1r17_lost_fence_add
s1r17_lost_fence_add:
 add x7,x16,#1
.global s1r17_lost_fence_eor
s1r17_lost_fence_eor:
 eor x7,x7,x16
.global s1r17_lost_fence_test
s1r17_lost_fence_test:
 tbnz w7,#4,s1r17_lost_fence_slow
.global s1r17_lost_fence_host
s1r17_lost_fence_host:
 add x7,x28,x16
.global s1r17_lost_fence_ordered
s1r17_lost_fence_ordered:
 ldaprh w17, [x7]
.global s1r17_lost_fence_sign
s1r17_lost_fence_sign:
 sxth w17, w17
.global s1r17_lost_fence_done
s1r17_lost_fence_done:
 ret
.size s1r17_lost_fence,.-s1r17_lost_fence
.global s1r17_wrong_cond
.type s1r17_wrong_cond,%function
s1r17_wrong_cond:
.global s1r17_wrong_cond_add
s1r17_wrong_cond_add:
 add x7,x16,#1
.global s1r17_wrong_cond_eor
s1r17_wrong_cond_eor:
 eor x7,x7,x16
.global s1r17_wrong_cond_test
s1r17_wrong_cond_test:
 tbz w7,#4,s1r17_wrong_cond_slow
.global s1r17_wrong_cond_host
s1r17_wrong_cond_host:
 add x7,x28,x16
.global s1r17_wrong_cond_ordered
s1r17_wrong_cond_ordered:
 ldaprh w17, [x7]
.global s1r17_wrong_cond_sign
s1r17_wrong_cond_sign:
 sxth w17, w17
.global s1r17_wrong_cond_done
s1r17_wrong_cond_done:
 ret
.size s1r17_wrong_cond,.-s1r17_wrong_cond
.global s1r17_lost_sign
.type s1r17_lost_sign,%function
s1r17_lost_sign:
.global s1r17_lost_sign_add
s1r17_lost_sign_add:
 add x7,x16,#1
.global s1r17_lost_sign_eor
s1r17_lost_sign_eor:
 eor x7,x7,x16
.global s1r17_lost_sign_test
s1r17_lost_sign_test:
 tbnz w7,#4,s1r17_lost_sign_slow
.global s1r17_lost_sign_host
s1r17_lost_sign_host:
 add x7,x28,x16
.global s1r17_lost_sign_ordered
s1r17_lost_sign_ordered:
 ldaprh w17, [x7]
.global s1r17_lost_sign_sign
s1r17_lost_sign_sign:
 nop
.global s1r17_lost_sign_done
s1r17_lost_sign_done:
 ret
.size s1r17_lost_sign,.-s1r17_lost_sign
.global s1r17_lost_route
.type s1r17_lost_route,%function
s1r17_lost_route:
.global s1r17_lost_route_add
s1r17_lost_route_add:
 add x7,x16,#1
.global s1r17_lost_route_eor
s1r17_lost_route_eor:
 eor x7,x7,x16
.global s1r17_lost_route_test
s1r17_lost_route_test:
 tbnz w7,#4,s1r17_lost_route_host
.global s1r17_lost_route_host
s1r17_lost_route_host:
 add x7,x28,x16
.global s1r17_lost_route_ordered
s1r17_lost_route_ordered:
 ldaprh w17, [x7]
.global s1r17_lost_route_sign
s1r17_lost_route_sign:
 sxth w17, w17
.global s1r17_lost_route_done
s1r17_lost_route_done:
 ret
.size s1r17_lost_route,.-s1r17_lost_route
.global s1r17_wrong_island
.type s1r17_wrong_island,%function
s1r17_wrong_island:
.global s1r17_wrong_island_add
s1r17_wrong_island_add:
 add x7,x16,#1
.global s1r17_wrong_island_eor
s1r17_wrong_island_eor:
 eor x7,x7,x16
.global s1r17_wrong_island_test
s1r17_wrong_island_test:
 tbnz w7,#4,s1r17_wrong_island_I
.global s1r17_wrong_island_host
s1r17_wrong_island_host:
 add x7,x28,x16
.global s1r17_wrong_island_ordered
s1r17_wrong_island_ordered:
 ldaprh w17, [x7]
.global s1r17_wrong_island_sign
s1r17_wrong_island_sign:
 sxth w17, w17
.global s1r17_wrong_island_done
s1r17_wrong_island_done:
 ret
.size s1r17_wrong_island,.-s1r17_wrong_island
.global s1r20_old
.type s1r20_old,%function
s1r20_old:
.global s1r20_old_add
s1r20_old_add:
 add x7,x16,#1
.global s1r20_old_eor
s1r20_old_eor:
 eor x7,x7,x16
.global s1r20_old_test
s1r20_old_test:
 tbz w7,#4,s1r20_old_host
.global s1r20_old_slow
s1r20_old_slow:
.global s1r20_old_plain
s1r20_old_plain:
 ldrsh w20, [x28,x16]
.global s1r20_old_fence
s1r20_old_fence:
 dmb ishld
.global s1r20_old_return
s1r20_old_return:
 b s1r20_old_done
.global s1r20_old_host
s1r20_old_host:
 add x7,x28,x16
.global s1r20_old_ordered
s1r20_old_ordered:
 ldaprh w20, [x7]
.global s1r20_old_sign
s1r20_old_sign:
 sxth w20, w20
.global s1r20_old_done
s1r20_old_done:
 ret
.size s1r20_old,.-s1r20_old
.global s1r20_new
.type s1r20_new,%function
s1r20_new:
.global s1r20_new_add
s1r20_new_add:
 add x7,x16,#1
.global s1r20_new_eor
s1r20_new_eor:
 eor x7,x7,x16
.global s1r20_new_test
s1r20_new_test:
 tbnz w7,#4,s1r20_new_slow
.global s1r20_new_host
s1r20_new_host:
 add x7,x28,x16
.global s1r20_new_ordered
s1r20_new_ordered:
 ldaprh w20, [x7]
.global s1r20_new_sign
s1r20_new_sign:
 sxth w20, w20
.global s1r20_new_done
s1r20_new_done:
 ret
.size s1r20_new,.-s1r20_new
.global s1r20_island
.type s1r20_island,%function
s1r20_island:
.global s1r20_island_add
s1r20_island_add:
 add x7,x16,#1
.global s1r20_island_eor
s1r20_island_eor:
 eor x7,x7,x16
.global s1r20_island_test
s1r20_island_test:
 tbnz w7,#4,s1r20_island_I
.global s1r20_island_host
s1r20_island_host:
 add x7,x28,x16
.global s1r20_island_ordered
s1r20_island_ordered:
 ldaprh w20, [x7]
.global s1r20_island_sign
s1r20_island_sign:
 sxth w20, w20
.global s1r20_island_done
s1r20_island_done:
 ret
.size s1r20_island,.-s1r20_island
.global s1r20_lost_fence
.type s1r20_lost_fence,%function
s1r20_lost_fence:
.global s1r20_lost_fence_add
s1r20_lost_fence_add:
 add x7,x16,#1
.global s1r20_lost_fence_eor
s1r20_lost_fence_eor:
 eor x7,x7,x16
.global s1r20_lost_fence_test
s1r20_lost_fence_test:
 tbnz w7,#4,s1r20_lost_fence_slow
.global s1r20_lost_fence_host
s1r20_lost_fence_host:
 add x7,x28,x16
.global s1r20_lost_fence_ordered
s1r20_lost_fence_ordered:
 ldaprh w20, [x7]
.global s1r20_lost_fence_sign
s1r20_lost_fence_sign:
 sxth w20, w20
.global s1r20_lost_fence_done
s1r20_lost_fence_done:
 ret
.size s1r20_lost_fence,.-s1r20_lost_fence
.global s1r20_wrong_cond
.type s1r20_wrong_cond,%function
s1r20_wrong_cond:
.global s1r20_wrong_cond_add
s1r20_wrong_cond_add:
 add x7,x16,#1
.global s1r20_wrong_cond_eor
s1r20_wrong_cond_eor:
 eor x7,x7,x16
.global s1r20_wrong_cond_test
s1r20_wrong_cond_test:
 tbz w7,#4,s1r20_wrong_cond_slow
.global s1r20_wrong_cond_host
s1r20_wrong_cond_host:
 add x7,x28,x16
.global s1r20_wrong_cond_ordered
s1r20_wrong_cond_ordered:
 ldaprh w20, [x7]
.global s1r20_wrong_cond_sign
s1r20_wrong_cond_sign:
 sxth w20, w20
.global s1r20_wrong_cond_done
s1r20_wrong_cond_done:
 ret
.size s1r20_wrong_cond,.-s1r20_wrong_cond
.global s1r20_lost_sign
.type s1r20_lost_sign,%function
s1r20_lost_sign:
.global s1r20_lost_sign_add
s1r20_lost_sign_add:
 add x7,x16,#1
.global s1r20_lost_sign_eor
s1r20_lost_sign_eor:
 eor x7,x7,x16
.global s1r20_lost_sign_test
s1r20_lost_sign_test:
 tbnz w7,#4,s1r20_lost_sign_slow
.global s1r20_lost_sign_host
s1r20_lost_sign_host:
 add x7,x28,x16
.global s1r20_lost_sign_ordered
s1r20_lost_sign_ordered:
 ldaprh w20, [x7]
.global s1r20_lost_sign_sign
s1r20_lost_sign_sign:
 nop
.global s1r20_lost_sign_done
s1r20_lost_sign_done:
 ret
.size s1r20_lost_sign,.-s1r20_lost_sign
.global s1r20_lost_route
.type s1r20_lost_route,%function
s1r20_lost_route:
.global s1r20_lost_route_add
s1r20_lost_route_add:
 add x7,x16,#1
.global s1r20_lost_route_eor
s1r20_lost_route_eor:
 eor x7,x7,x16
.global s1r20_lost_route_test
s1r20_lost_route_test:
 tbnz w7,#4,s1r20_lost_route_host
.global s1r20_lost_route_host
s1r20_lost_route_host:
 add x7,x28,x16
.global s1r20_lost_route_ordered
s1r20_lost_route_ordered:
 ldaprh w20, [x7]
.global s1r20_lost_route_sign
s1r20_lost_route_sign:
 sxth w20, w20
.global s1r20_lost_route_done
s1r20_lost_route_done:
 ret
.size s1r20_lost_route,.-s1r20_lost_route
.global s1r20_wrong_island
.type s1r20_wrong_island,%function
s1r20_wrong_island:
.global s1r20_wrong_island_add
s1r20_wrong_island_add:
 add x7,x16,#1
.global s1r20_wrong_island_eor
s1r20_wrong_island_eor:
 eor x7,x7,x16
.global s1r20_wrong_island_test
s1r20_wrong_island_test:
 tbnz w7,#4,s1r20_wrong_island_I
.global s1r20_wrong_island_host
s1r20_wrong_island_host:
 add x7,x28,x16
.global s1r20_wrong_island_ordered
s1r20_wrong_island_ordered:
 ldaprh w20, [x7]
.global s1r20_wrong_island_sign
s1r20_wrong_island_sign:
 sxth w20, w20
.global s1r20_wrong_island_done
s1r20_wrong_island_done:
 ret
.size s1r20_wrong_island,.-s1r20_wrong_island
.global s2r14_old
.type s2r14_old,%function
s2r14_old:
.global s2r14_old_add
s2r14_old_add:
 add x7,x16,#1
.global s2r14_old_eor
s2r14_old_eor:
 eor x7,x7,x16
.global s2r14_old_test
s2r14_old_test:
 tbz w7,#4,s2r14_old_host
.global s2r14_old_slow
s2r14_old_slow:
.global s2r14_old_plain
s2r14_old_plain:
 ldrsh x14, [x28,x16]
.global s2r14_old_fence
s2r14_old_fence:
 dmb ishld
.global s2r14_old_return
s2r14_old_return:
 b s2r14_old_done
.global s2r14_old_host
s2r14_old_host:
 add x7,x28,x16
.global s2r14_old_ordered
s2r14_old_ordered:
 ldaprh w14, [x7]
.global s2r14_old_sign
s2r14_old_sign:
 sxth x14, w14
.global s2r14_old_done
s2r14_old_done:
 ret
.size s2r14_old,.-s2r14_old
.global s2r14_new
.type s2r14_new,%function
s2r14_new:
.global s2r14_new_add
s2r14_new_add:
 add x7,x16,#1
.global s2r14_new_eor
s2r14_new_eor:
 eor x7,x7,x16
.global s2r14_new_test
s2r14_new_test:
 tbnz w7,#4,s2r14_new_slow
.global s2r14_new_host
s2r14_new_host:
 add x7,x28,x16
.global s2r14_new_ordered
s2r14_new_ordered:
 ldaprh w14, [x7]
.global s2r14_new_sign
s2r14_new_sign:
 sxth x14, w14
.global s2r14_new_done
s2r14_new_done:
 ret
.size s2r14_new,.-s2r14_new
.global s2r14_island
.type s2r14_island,%function
s2r14_island:
.global s2r14_island_add
s2r14_island_add:
 add x7,x16,#1
.global s2r14_island_eor
s2r14_island_eor:
 eor x7,x7,x16
.global s2r14_island_test
s2r14_island_test:
 tbnz w7,#4,s2r14_island_I
.global s2r14_island_host
s2r14_island_host:
 add x7,x28,x16
.global s2r14_island_ordered
s2r14_island_ordered:
 ldaprh w14, [x7]
.global s2r14_island_sign
s2r14_island_sign:
 sxth x14, w14
.global s2r14_island_done
s2r14_island_done:
 ret
.size s2r14_island,.-s2r14_island
.global s2r14_lost_fence
.type s2r14_lost_fence,%function
s2r14_lost_fence:
.global s2r14_lost_fence_add
s2r14_lost_fence_add:
 add x7,x16,#1
.global s2r14_lost_fence_eor
s2r14_lost_fence_eor:
 eor x7,x7,x16
.global s2r14_lost_fence_test
s2r14_lost_fence_test:
 tbnz w7,#4,s2r14_lost_fence_slow
.global s2r14_lost_fence_host
s2r14_lost_fence_host:
 add x7,x28,x16
.global s2r14_lost_fence_ordered
s2r14_lost_fence_ordered:
 ldaprh w14, [x7]
.global s2r14_lost_fence_sign
s2r14_lost_fence_sign:
 sxth x14, w14
.global s2r14_lost_fence_done
s2r14_lost_fence_done:
 ret
.size s2r14_lost_fence,.-s2r14_lost_fence
.global s2r14_wrong_cond
.type s2r14_wrong_cond,%function
s2r14_wrong_cond:
.global s2r14_wrong_cond_add
s2r14_wrong_cond_add:
 add x7,x16,#1
.global s2r14_wrong_cond_eor
s2r14_wrong_cond_eor:
 eor x7,x7,x16
.global s2r14_wrong_cond_test
s2r14_wrong_cond_test:
 tbz w7,#4,s2r14_wrong_cond_slow
.global s2r14_wrong_cond_host
s2r14_wrong_cond_host:
 add x7,x28,x16
.global s2r14_wrong_cond_ordered
s2r14_wrong_cond_ordered:
 ldaprh w14, [x7]
.global s2r14_wrong_cond_sign
s2r14_wrong_cond_sign:
 sxth x14, w14
.global s2r14_wrong_cond_done
s2r14_wrong_cond_done:
 ret
.size s2r14_wrong_cond,.-s2r14_wrong_cond
.global s2r14_lost_sign
.type s2r14_lost_sign,%function
s2r14_lost_sign:
.global s2r14_lost_sign_add
s2r14_lost_sign_add:
 add x7,x16,#1
.global s2r14_lost_sign_eor
s2r14_lost_sign_eor:
 eor x7,x7,x16
.global s2r14_lost_sign_test
s2r14_lost_sign_test:
 tbnz w7,#4,s2r14_lost_sign_slow
.global s2r14_lost_sign_host
s2r14_lost_sign_host:
 add x7,x28,x16
.global s2r14_lost_sign_ordered
s2r14_lost_sign_ordered:
 ldaprh w14, [x7]
.global s2r14_lost_sign_sign
s2r14_lost_sign_sign:
 nop
.global s2r14_lost_sign_done
s2r14_lost_sign_done:
 ret
.size s2r14_lost_sign,.-s2r14_lost_sign
.global s2r14_lost_route
.type s2r14_lost_route,%function
s2r14_lost_route:
.global s2r14_lost_route_add
s2r14_lost_route_add:
 add x7,x16,#1
.global s2r14_lost_route_eor
s2r14_lost_route_eor:
 eor x7,x7,x16
.global s2r14_lost_route_test
s2r14_lost_route_test:
 tbnz w7,#4,s2r14_lost_route_host
.global s2r14_lost_route_host
s2r14_lost_route_host:
 add x7,x28,x16
.global s2r14_lost_route_ordered
s2r14_lost_route_ordered:
 ldaprh w14, [x7]
.global s2r14_lost_route_sign
s2r14_lost_route_sign:
 sxth x14, w14
.global s2r14_lost_route_done
s2r14_lost_route_done:
 ret
.size s2r14_lost_route,.-s2r14_lost_route
.global s2r14_wrong_island
.type s2r14_wrong_island,%function
s2r14_wrong_island:
.global s2r14_wrong_island_add
s2r14_wrong_island_add:
 add x7,x16,#1
.global s2r14_wrong_island_eor
s2r14_wrong_island_eor:
 eor x7,x7,x16
.global s2r14_wrong_island_test
s2r14_wrong_island_test:
 tbnz w7,#4,s2r14_wrong_island_I
.global s2r14_wrong_island_host
s2r14_wrong_island_host:
 add x7,x28,x16
.global s2r14_wrong_island_ordered
s2r14_wrong_island_ordered:
 ldaprh w14, [x7]
.global s2r14_wrong_island_sign
s2r14_wrong_island_sign:
 sxth x14, w14
.global s2r14_wrong_island_done
s2r14_wrong_island_done:
 ret
.size s2r14_wrong_island,.-s2r14_wrong_island
.global s2r16_old
.type s2r16_old,%function
s2r16_old:
.global s2r16_old_add
s2r16_old_add:
 add x7,x16,#1
.global s2r16_old_eor
s2r16_old_eor:
 eor x7,x7,x16
.global s2r16_old_test
s2r16_old_test:
 tbz w7,#4,s2r16_old_host
.global s2r16_old_slow
s2r16_old_slow:
.global s2r16_old_plain
s2r16_old_plain:
 ldrsh x16, [x28,x16]
.global s2r16_old_fence
s2r16_old_fence:
 dmb ishld
.global s2r16_old_return
s2r16_old_return:
 b s2r16_old_done
.global s2r16_old_host
s2r16_old_host:
 add x7,x28,x16
.global s2r16_old_ordered
s2r16_old_ordered:
 ldaprh w16, [x7]
.global s2r16_old_sign
s2r16_old_sign:
 sxth x16, w16
.global s2r16_old_done
s2r16_old_done:
 ret
.size s2r16_old,.-s2r16_old
.global s2r16_new
.type s2r16_new,%function
s2r16_new:
.global s2r16_new_add
s2r16_new_add:
 add x7,x16,#1
.global s2r16_new_eor
s2r16_new_eor:
 eor x7,x7,x16
.global s2r16_new_test
s2r16_new_test:
 tbnz w7,#4,s2r16_new_slow
.global s2r16_new_host
s2r16_new_host:
 add x7,x28,x16
.global s2r16_new_ordered
s2r16_new_ordered:
 ldaprh w16, [x7]
.global s2r16_new_sign
s2r16_new_sign:
 sxth x16, w16
.global s2r16_new_done
s2r16_new_done:
 ret
.size s2r16_new,.-s2r16_new
.global s2r16_island
.type s2r16_island,%function
s2r16_island:
.global s2r16_island_add
s2r16_island_add:
 add x7,x16,#1
.global s2r16_island_eor
s2r16_island_eor:
 eor x7,x7,x16
.global s2r16_island_test
s2r16_island_test:
 tbnz w7,#4,s2r16_island_I
.global s2r16_island_host
s2r16_island_host:
 add x7,x28,x16
.global s2r16_island_ordered
s2r16_island_ordered:
 ldaprh w16, [x7]
.global s2r16_island_sign
s2r16_island_sign:
 sxth x16, w16
.global s2r16_island_done
s2r16_island_done:
 ret
.size s2r16_island,.-s2r16_island
.global s2r16_lost_fence
.type s2r16_lost_fence,%function
s2r16_lost_fence:
.global s2r16_lost_fence_add
s2r16_lost_fence_add:
 add x7,x16,#1
.global s2r16_lost_fence_eor
s2r16_lost_fence_eor:
 eor x7,x7,x16
.global s2r16_lost_fence_test
s2r16_lost_fence_test:
 tbnz w7,#4,s2r16_lost_fence_slow
.global s2r16_lost_fence_host
s2r16_lost_fence_host:
 add x7,x28,x16
.global s2r16_lost_fence_ordered
s2r16_lost_fence_ordered:
 ldaprh w16, [x7]
.global s2r16_lost_fence_sign
s2r16_lost_fence_sign:
 sxth x16, w16
.global s2r16_lost_fence_done
s2r16_lost_fence_done:
 ret
.size s2r16_lost_fence,.-s2r16_lost_fence
.global s2r16_wrong_cond
.type s2r16_wrong_cond,%function
s2r16_wrong_cond:
.global s2r16_wrong_cond_add
s2r16_wrong_cond_add:
 add x7,x16,#1
.global s2r16_wrong_cond_eor
s2r16_wrong_cond_eor:
 eor x7,x7,x16
.global s2r16_wrong_cond_test
s2r16_wrong_cond_test:
 tbz w7,#4,s2r16_wrong_cond_slow
.global s2r16_wrong_cond_host
s2r16_wrong_cond_host:
 add x7,x28,x16
.global s2r16_wrong_cond_ordered
s2r16_wrong_cond_ordered:
 ldaprh w16, [x7]
.global s2r16_wrong_cond_sign
s2r16_wrong_cond_sign:
 sxth x16, w16
.global s2r16_wrong_cond_done
s2r16_wrong_cond_done:
 ret
.size s2r16_wrong_cond,.-s2r16_wrong_cond
.global s2r16_lost_sign
.type s2r16_lost_sign,%function
s2r16_lost_sign:
.global s2r16_lost_sign_add
s2r16_lost_sign_add:
 add x7,x16,#1
.global s2r16_lost_sign_eor
s2r16_lost_sign_eor:
 eor x7,x7,x16
.global s2r16_lost_sign_test
s2r16_lost_sign_test:
 tbnz w7,#4,s2r16_lost_sign_slow
.global s2r16_lost_sign_host
s2r16_lost_sign_host:
 add x7,x28,x16
.global s2r16_lost_sign_ordered
s2r16_lost_sign_ordered:
 ldaprh w16, [x7]
.global s2r16_lost_sign_sign
s2r16_lost_sign_sign:
 nop
.global s2r16_lost_sign_done
s2r16_lost_sign_done:
 ret
.size s2r16_lost_sign,.-s2r16_lost_sign
.global s2r16_lost_route
.type s2r16_lost_route,%function
s2r16_lost_route:
.global s2r16_lost_route_add
s2r16_lost_route_add:
 add x7,x16,#1
.global s2r16_lost_route_eor
s2r16_lost_route_eor:
 eor x7,x7,x16
.global s2r16_lost_route_test
s2r16_lost_route_test:
 tbnz w7,#4,s2r16_lost_route_host
.global s2r16_lost_route_host
s2r16_lost_route_host:
 add x7,x28,x16
.global s2r16_lost_route_ordered
s2r16_lost_route_ordered:
 ldaprh w16, [x7]
.global s2r16_lost_route_sign
s2r16_lost_route_sign:
 sxth x16, w16
.global s2r16_lost_route_done
s2r16_lost_route_done:
 ret
.size s2r16_lost_route,.-s2r16_lost_route
.global s2r16_wrong_island
.type s2r16_wrong_island,%function
s2r16_wrong_island:
.global s2r16_wrong_island_add
s2r16_wrong_island_add:
 add x7,x16,#1
.global s2r16_wrong_island_eor
s2r16_wrong_island_eor:
 eor x7,x7,x16
.global s2r16_wrong_island_test
s2r16_wrong_island_test:
 tbnz w7,#4,s2r16_wrong_island_I
.global s2r16_wrong_island_host
s2r16_wrong_island_host:
 add x7,x28,x16
.global s2r16_wrong_island_ordered
s2r16_wrong_island_ordered:
 ldaprh w16, [x7]
.global s2r16_wrong_island_sign
s2r16_wrong_island_sign:
 sxth x16, w16
.global s2r16_wrong_island_done
s2r16_wrong_island_done:
 ret
.size s2r16_wrong_island,.-s2r16_wrong_island
.global s2r17_old
.type s2r17_old,%function
s2r17_old:
.global s2r17_old_add
s2r17_old_add:
 add x7,x16,#1
.global s2r17_old_eor
s2r17_old_eor:
 eor x7,x7,x16
.global s2r17_old_test
s2r17_old_test:
 tbz w7,#4,s2r17_old_host
.global s2r17_old_slow
s2r17_old_slow:
.global s2r17_old_plain
s2r17_old_plain:
 ldrsh x17, [x28,x16]
.global s2r17_old_fence
s2r17_old_fence:
 dmb ishld
.global s2r17_old_return
s2r17_old_return:
 b s2r17_old_done
.global s2r17_old_host
s2r17_old_host:
 add x7,x28,x16
.global s2r17_old_ordered
s2r17_old_ordered:
 ldaprh w17, [x7]
.global s2r17_old_sign
s2r17_old_sign:
 sxth x17, w17
.global s2r17_old_done
s2r17_old_done:
 ret
.size s2r17_old,.-s2r17_old
.global s2r17_new
.type s2r17_new,%function
s2r17_new:
.global s2r17_new_add
s2r17_new_add:
 add x7,x16,#1
.global s2r17_new_eor
s2r17_new_eor:
 eor x7,x7,x16
.global s2r17_new_test
s2r17_new_test:
 tbnz w7,#4,s2r17_new_slow
.global s2r17_new_host
s2r17_new_host:
 add x7,x28,x16
.global s2r17_new_ordered
s2r17_new_ordered:
 ldaprh w17, [x7]
.global s2r17_new_sign
s2r17_new_sign:
 sxth x17, w17
.global s2r17_new_done
s2r17_new_done:
 ret
.size s2r17_new,.-s2r17_new
.global s2r17_island
.type s2r17_island,%function
s2r17_island:
.global s2r17_island_add
s2r17_island_add:
 add x7,x16,#1
.global s2r17_island_eor
s2r17_island_eor:
 eor x7,x7,x16
.global s2r17_island_test
s2r17_island_test:
 tbnz w7,#4,s2r17_island_I
.global s2r17_island_host
s2r17_island_host:
 add x7,x28,x16
.global s2r17_island_ordered
s2r17_island_ordered:
 ldaprh w17, [x7]
.global s2r17_island_sign
s2r17_island_sign:
 sxth x17, w17
.global s2r17_island_done
s2r17_island_done:
 ret
.size s2r17_island,.-s2r17_island
.global s2r17_lost_fence
.type s2r17_lost_fence,%function
s2r17_lost_fence:
.global s2r17_lost_fence_add
s2r17_lost_fence_add:
 add x7,x16,#1
.global s2r17_lost_fence_eor
s2r17_lost_fence_eor:
 eor x7,x7,x16
.global s2r17_lost_fence_test
s2r17_lost_fence_test:
 tbnz w7,#4,s2r17_lost_fence_slow
.global s2r17_lost_fence_host
s2r17_lost_fence_host:
 add x7,x28,x16
.global s2r17_lost_fence_ordered
s2r17_lost_fence_ordered:
 ldaprh w17, [x7]
.global s2r17_lost_fence_sign
s2r17_lost_fence_sign:
 sxth x17, w17
.global s2r17_lost_fence_done
s2r17_lost_fence_done:
 ret
.size s2r17_lost_fence,.-s2r17_lost_fence
.global s2r17_wrong_cond
.type s2r17_wrong_cond,%function
s2r17_wrong_cond:
.global s2r17_wrong_cond_add
s2r17_wrong_cond_add:
 add x7,x16,#1
.global s2r17_wrong_cond_eor
s2r17_wrong_cond_eor:
 eor x7,x7,x16
.global s2r17_wrong_cond_test
s2r17_wrong_cond_test:
 tbz w7,#4,s2r17_wrong_cond_slow
.global s2r17_wrong_cond_host
s2r17_wrong_cond_host:
 add x7,x28,x16
.global s2r17_wrong_cond_ordered
s2r17_wrong_cond_ordered:
 ldaprh w17, [x7]
.global s2r17_wrong_cond_sign
s2r17_wrong_cond_sign:
 sxth x17, w17
.global s2r17_wrong_cond_done
s2r17_wrong_cond_done:
 ret
.size s2r17_wrong_cond,.-s2r17_wrong_cond
.global s2r17_lost_sign
.type s2r17_lost_sign,%function
s2r17_lost_sign:
.global s2r17_lost_sign_add
s2r17_lost_sign_add:
 add x7,x16,#1
.global s2r17_lost_sign_eor
s2r17_lost_sign_eor:
 eor x7,x7,x16
.global s2r17_lost_sign_test
s2r17_lost_sign_test:
 tbnz w7,#4,s2r17_lost_sign_slow
.global s2r17_lost_sign_host
s2r17_lost_sign_host:
 add x7,x28,x16
.global s2r17_lost_sign_ordered
s2r17_lost_sign_ordered:
 ldaprh w17, [x7]
.global s2r17_lost_sign_sign
s2r17_lost_sign_sign:
 nop
.global s2r17_lost_sign_done
s2r17_lost_sign_done:
 ret
.size s2r17_lost_sign,.-s2r17_lost_sign
.global s2r17_lost_route
.type s2r17_lost_route,%function
s2r17_lost_route:
.global s2r17_lost_route_add
s2r17_lost_route_add:
 add x7,x16,#1
.global s2r17_lost_route_eor
s2r17_lost_route_eor:
 eor x7,x7,x16
.global s2r17_lost_route_test
s2r17_lost_route_test:
 tbnz w7,#4,s2r17_lost_route_host
.global s2r17_lost_route_host
s2r17_lost_route_host:
 add x7,x28,x16
.global s2r17_lost_route_ordered
s2r17_lost_route_ordered:
 ldaprh w17, [x7]
.global s2r17_lost_route_sign
s2r17_lost_route_sign:
 sxth x17, w17
.global s2r17_lost_route_done
s2r17_lost_route_done:
 ret
.size s2r17_lost_route,.-s2r17_lost_route
.global s2r17_wrong_island
.type s2r17_wrong_island,%function
s2r17_wrong_island:
.global s2r17_wrong_island_add
s2r17_wrong_island_add:
 add x7,x16,#1
.global s2r17_wrong_island_eor
s2r17_wrong_island_eor:
 eor x7,x7,x16
.global s2r17_wrong_island_test
s2r17_wrong_island_test:
 tbnz w7,#4,s2r17_wrong_island_I
.global s2r17_wrong_island_host
s2r17_wrong_island_host:
 add x7,x28,x16
.global s2r17_wrong_island_ordered
s2r17_wrong_island_ordered:
 ldaprh w17, [x7]
.global s2r17_wrong_island_sign
s2r17_wrong_island_sign:
 sxth x17, w17
.global s2r17_wrong_island_done
s2r17_wrong_island_done:
 ret
.size s2r17_wrong_island,.-s2r17_wrong_island
.global s2r20_old
.type s2r20_old,%function
s2r20_old:
.global s2r20_old_add
s2r20_old_add:
 add x7,x16,#1
.global s2r20_old_eor
s2r20_old_eor:
 eor x7,x7,x16
.global s2r20_old_test
s2r20_old_test:
 tbz w7,#4,s2r20_old_host
.global s2r20_old_slow
s2r20_old_slow:
.global s2r20_old_plain
s2r20_old_plain:
 ldrsh x20, [x28,x16]
.global s2r20_old_fence
s2r20_old_fence:
 dmb ishld
.global s2r20_old_return
s2r20_old_return:
 b s2r20_old_done
.global s2r20_old_host
s2r20_old_host:
 add x7,x28,x16
.global s2r20_old_ordered
s2r20_old_ordered:
 ldaprh w20, [x7]
.global s2r20_old_sign
s2r20_old_sign:
 sxth x20, w20
.global s2r20_old_done
s2r20_old_done:
 ret
.size s2r20_old,.-s2r20_old
.global s2r20_new
.type s2r20_new,%function
s2r20_new:
.global s2r20_new_add
s2r20_new_add:
 add x7,x16,#1
.global s2r20_new_eor
s2r20_new_eor:
 eor x7,x7,x16
.global s2r20_new_test
s2r20_new_test:
 tbnz w7,#4,s2r20_new_slow
.global s2r20_new_host
s2r20_new_host:
 add x7,x28,x16
.global s2r20_new_ordered
s2r20_new_ordered:
 ldaprh w20, [x7]
.global s2r20_new_sign
s2r20_new_sign:
 sxth x20, w20
.global s2r20_new_done
s2r20_new_done:
 ret
.size s2r20_new,.-s2r20_new
.global s2r20_island
.type s2r20_island,%function
s2r20_island:
.global s2r20_island_add
s2r20_island_add:
 add x7,x16,#1
.global s2r20_island_eor
s2r20_island_eor:
 eor x7,x7,x16
.global s2r20_island_test
s2r20_island_test:
 tbnz w7,#4,s2r20_island_I
.global s2r20_island_host
s2r20_island_host:
 add x7,x28,x16
.global s2r20_island_ordered
s2r20_island_ordered:
 ldaprh w20, [x7]
.global s2r20_island_sign
s2r20_island_sign:
 sxth x20, w20
.global s2r20_island_done
s2r20_island_done:
 ret
.size s2r20_island,.-s2r20_island
.global s2r20_lost_fence
.type s2r20_lost_fence,%function
s2r20_lost_fence:
.global s2r20_lost_fence_add
s2r20_lost_fence_add:
 add x7,x16,#1
.global s2r20_lost_fence_eor
s2r20_lost_fence_eor:
 eor x7,x7,x16
.global s2r20_lost_fence_test
s2r20_lost_fence_test:
 tbnz w7,#4,s2r20_lost_fence_slow
.global s2r20_lost_fence_host
s2r20_lost_fence_host:
 add x7,x28,x16
.global s2r20_lost_fence_ordered
s2r20_lost_fence_ordered:
 ldaprh w20, [x7]
.global s2r20_lost_fence_sign
s2r20_lost_fence_sign:
 sxth x20, w20
.global s2r20_lost_fence_done
s2r20_lost_fence_done:
 ret
.size s2r20_lost_fence,.-s2r20_lost_fence
.global s2r20_wrong_cond
.type s2r20_wrong_cond,%function
s2r20_wrong_cond:
.global s2r20_wrong_cond_add
s2r20_wrong_cond_add:
 add x7,x16,#1
.global s2r20_wrong_cond_eor
s2r20_wrong_cond_eor:
 eor x7,x7,x16
.global s2r20_wrong_cond_test
s2r20_wrong_cond_test:
 tbz w7,#4,s2r20_wrong_cond_slow
.global s2r20_wrong_cond_host
s2r20_wrong_cond_host:
 add x7,x28,x16
.global s2r20_wrong_cond_ordered
s2r20_wrong_cond_ordered:
 ldaprh w20, [x7]
.global s2r20_wrong_cond_sign
s2r20_wrong_cond_sign:
 sxth x20, w20
.global s2r20_wrong_cond_done
s2r20_wrong_cond_done:
 ret
.size s2r20_wrong_cond,.-s2r20_wrong_cond
.global s2r20_lost_sign
.type s2r20_lost_sign,%function
s2r20_lost_sign:
.global s2r20_lost_sign_add
s2r20_lost_sign_add:
 add x7,x16,#1
.global s2r20_lost_sign_eor
s2r20_lost_sign_eor:
 eor x7,x7,x16
.global s2r20_lost_sign_test
s2r20_lost_sign_test:
 tbnz w7,#4,s2r20_lost_sign_slow
.global s2r20_lost_sign_host
s2r20_lost_sign_host:
 add x7,x28,x16
.global s2r20_lost_sign_ordered
s2r20_lost_sign_ordered:
 ldaprh w20, [x7]
.global s2r20_lost_sign_sign
s2r20_lost_sign_sign:
 nop
.global s2r20_lost_sign_done
s2r20_lost_sign_done:
 ret
.size s2r20_lost_sign,.-s2r20_lost_sign
.global s2r20_lost_route
.type s2r20_lost_route,%function
s2r20_lost_route:
.global s2r20_lost_route_add
s2r20_lost_route_add:
 add x7,x16,#1
.global s2r20_lost_route_eor
s2r20_lost_route_eor:
 eor x7,x7,x16
.global s2r20_lost_route_test
s2r20_lost_route_test:
 tbnz w7,#4,s2r20_lost_route_host
.global s2r20_lost_route_host
s2r20_lost_route_host:
 add x7,x28,x16
.global s2r20_lost_route_ordered
s2r20_lost_route_ordered:
 ldaprh w20, [x7]
.global s2r20_lost_route_sign
s2r20_lost_route_sign:
 sxth x20, w20
.global s2r20_lost_route_done
s2r20_lost_route_done:
 ret
.size s2r20_lost_route,.-s2r20_lost_route
.global s2r20_wrong_island
.type s2r20_wrong_island,%function
s2r20_wrong_island:
.global s2r20_wrong_island_add
s2r20_wrong_island_add:
 add x7,x16,#1
.global s2r20_wrong_island_eor
s2r20_wrong_island_eor:
 eor x7,x7,x16
.global s2r20_wrong_island_test
s2r20_wrong_island_test:
 tbnz w7,#4,s2r20_wrong_island_I
.global s2r20_wrong_island_host
s2r20_wrong_island_host:
 add x7,x28,x16
.global s2r20_wrong_island_ordered
s2r20_wrong_island_ordered:
 ldaprh w20, [x7]
.global s2r20_wrong_island_sign
s2r20_wrong_island_sign:
 sxth x20, w20
.global s2r20_wrong_island_done
s2r20_wrong_island_done:
 ret
.size s2r20_wrong_island,.-s2r20_wrong_island
.global s3r14_old
.type s3r14_old,%function
s3r14_old:
.global s3r14_old_add
s3r14_old_add:
 add x7,x16,#3
.global s3r14_old_eor
s3r14_old_eor:
 eor x7,x7,x16
.global s3r14_old_test
s3r14_old_test:
 tbz w7,#4,s3r14_old_host
.global s3r14_old_slow
s3r14_old_slow:
.global s3r14_old_plain
s3r14_old_plain:
 ldr w14, [x28,x16]
.global s3r14_old_fence
s3r14_old_fence:
 dmb ishld
.global s3r14_old_return
s3r14_old_return:
 b s3r14_old_done
.global s3r14_old_host
s3r14_old_host:
 add x7,x28,x16
.global s3r14_old_ordered
s3r14_old_ordered:
 ldapr w14, [x7]
.global s3r14_old_done
s3r14_old_done:
 ret
.size s3r14_old,.-s3r14_old
.global s3r14_new
.type s3r14_new,%function
s3r14_new:
.global s3r14_new_add
s3r14_new_add:
 add x7,x16,#3
.global s3r14_new_eor
s3r14_new_eor:
 eor x7,x7,x16
.global s3r14_new_test
s3r14_new_test:
 tbnz w7,#4,s3r14_new_slow
.global s3r14_new_host
s3r14_new_host:
 add x7,x28,x16
.global s3r14_new_ordered
s3r14_new_ordered:
 ldapr w14, [x7]
.global s3r14_new_done
s3r14_new_done:
 ret
.size s3r14_new,.-s3r14_new
.global s3r14_island
.type s3r14_island,%function
s3r14_island:
.global s3r14_island_add
s3r14_island_add:
 add x7,x16,#3
.global s3r14_island_eor
s3r14_island_eor:
 eor x7,x7,x16
.global s3r14_island_test
s3r14_island_test:
 tbnz w7,#4,s3r14_island_I
.global s3r14_island_host
s3r14_island_host:
 add x7,x28,x16
.global s3r14_island_ordered
s3r14_island_ordered:
 ldapr w14, [x7]
.global s3r14_island_done
s3r14_island_done:
 ret
.size s3r14_island,.-s3r14_island
.global s3r14_lost_fence
.type s3r14_lost_fence,%function
s3r14_lost_fence:
.global s3r14_lost_fence_add
s3r14_lost_fence_add:
 add x7,x16,#3
.global s3r14_lost_fence_eor
s3r14_lost_fence_eor:
 eor x7,x7,x16
.global s3r14_lost_fence_test
s3r14_lost_fence_test:
 tbnz w7,#4,s3r14_lost_fence_slow
.global s3r14_lost_fence_host
s3r14_lost_fence_host:
 add x7,x28,x16
.global s3r14_lost_fence_ordered
s3r14_lost_fence_ordered:
 ldapr w14, [x7]
.global s3r14_lost_fence_done
s3r14_lost_fence_done:
 ret
.size s3r14_lost_fence,.-s3r14_lost_fence
.global s3r14_wrong_cond
.type s3r14_wrong_cond,%function
s3r14_wrong_cond:
.global s3r14_wrong_cond_add
s3r14_wrong_cond_add:
 add x7,x16,#3
.global s3r14_wrong_cond_eor
s3r14_wrong_cond_eor:
 eor x7,x7,x16
.global s3r14_wrong_cond_test
s3r14_wrong_cond_test:
 tbz w7,#4,s3r14_wrong_cond_slow
.global s3r14_wrong_cond_host
s3r14_wrong_cond_host:
 add x7,x28,x16
.global s3r14_wrong_cond_ordered
s3r14_wrong_cond_ordered:
 ldapr w14, [x7]
.global s3r14_wrong_cond_done
s3r14_wrong_cond_done:
 ret
.size s3r14_wrong_cond,.-s3r14_wrong_cond
.global s3r14_lost_sign
.type s3r14_lost_sign,%function
s3r14_lost_sign:
.global s3r14_lost_sign_add
s3r14_lost_sign_add:
 add x7,x16,#3
.global s3r14_lost_sign_eor
s3r14_lost_sign_eor:
 eor x7,x7,x16
.global s3r14_lost_sign_test
s3r14_lost_sign_test:
 tbnz w7,#4,s3r14_lost_sign_slow
.global s3r14_lost_sign_host
s3r14_lost_sign_host:
 add x7,x28,x16
.global s3r14_lost_sign_ordered
s3r14_lost_sign_ordered:
 ldapr w14, [x7]
.global s3r14_lost_sign_done
s3r14_lost_sign_done:
 ret
.size s3r14_lost_sign,.-s3r14_lost_sign
.global s3r14_lost_route
.type s3r14_lost_route,%function
s3r14_lost_route:
.global s3r14_lost_route_add
s3r14_lost_route_add:
 add x7,x16,#3
.global s3r14_lost_route_eor
s3r14_lost_route_eor:
 eor x7,x7,x16
.global s3r14_lost_route_test
s3r14_lost_route_test:
 tbnz w7,#4,s3r14_lost_route_host
.global s3r14_lost_route_host
s3r14_lost_route_host:
 add x7,x28,x16
.global s3r14_lost_route_ordered
s3r14_lost_route_ordered:
 ldapr w14, [x7]
.global s3r14_lost_route_done
s3r14_lost_route_done:
 ret
.size s3r14_lost_route,.-s3r14_lost_route
.global s3r14_wrong_island
.type s3r14_wrong_island,%function
s3r14_wrong_island:
.global s3r14_wrong_island_add
s3r14_wrong_island_add:
 add x7,x16,#3
.global s3r14_wrong_island_eor
s3r14_wrong_island_eor:
 eor x7,x7,x16
.global s3r14_wrong_island_test
s3r14_wrong_island_test:
 tbnz w7,#4,s3r14_wrong_island_I
.global s3r14_wrong_island_host
s3r14_wrong_island_host:
 add x7,x28,x16
.global s3r14_wrong_island_ordered
s3r14_wrong_island_ordered:
 ldapr w14, [x7]
.global s3r14_wrong_island_done
s3r14_wrong_island_done:
 ret
.size s3r14_wrong_island,.-s3r14_wrong_island
.global s3r16_old
.type s3r16_old,%function
s3r16_old:
.global s3r16_old_add
s3r16_old_add:
 add x7,x16,#3
.global s3r16_old_eor
s3r16_old_eor:
 eor x7,x7,x16
.global s3r16_old_test
s3r16_old_test:
 tbz w7,#4,s3r16_old_host
.global s3r16_old_slow
s3r16_old_slow:
.global s3r16_old_plain
s3r16_old_plain:
 ldr w16, [x28,x16]
.global s3r16_old_fence
s3r16_old_fence:
 dmb ishld
.global s3r16_old_return
s3r16_old_return:
 b s3r16_old_done
.global s3r16_old_host
s3r16_old_host:
 add x7,x28,x16
.global s3r16_old_ordered
s3r16_old_ordered:
 ldapr w16, [x7]
.global s3r16_old_done
s3r16_old_done:
 ret
.size s3r16_old,.-s3r16_old
.global s3r16_new
.type s3r16_new,%function
s3r16_new:
.global s3r16_new_add
s3r16_new_add:
 add x7,x16,#3
.global s3r16_new_eor
s3r16_new_eor:
 eor x7,x7,x16
.global s3r16_new_test
s3r16_new_test:
 tbnz w7,#4,s3r16_new_slow
.global s3r16_new_host
s3r16_new_host:
 add x7,x28,x16
.global s3r16_new_ordered
s3r16_new_ordered:
 ldapr w16, [x7]
.global s3r16_new_done
s3r16_new_done:
 ret
.size s3r16_new,.-s3r16_new
.global s3r16_island
.type s3r16_island,%function
s3r16_island:
.global s3r16_island_add
s3r16_island_add:
 add x7,x16,#3
.global s3r16_island_eor
s3r16_island_eor:
 eor x7,x7,x16
.global s3r16_island_test
s3r16_island_test:
 tbnz w7,#4,s3r16_island_I
.global s3r16_island_host
s3r16_island_host:
 add x7,x28,x16
.global s3r16_island_ordered
s3r16_island_ordered:
 ldapr w16, [x7]
.global s3r16_island_done
s3r16_island_done:
 ret
.size s3r16_island,.-s3r16_island
.global s3r16_lost_fence
.type s3r16_lost_fence,%function
s3r16_lost_fence:
.global s3r16_lost_fence_add
s3r16_lost_fence_add:
 add x7,x16,#3
.global s3r16_lost_fence_eor
s3r16_lost_fence_eor:
 eor x7,x7,x16
.global s3r16_lost_fence_test
s3r16_lost_fence_test:
 tbnz w7,#4,s3r16_lost_fence_slow
.global s3r16_lost_fence_host
s3r16_lost_fence_host:
 add x7,x28,x16
.global s3r16_lost_fence_ordered
s3r16_lost_fence_ordered:
 ldapr w16, [x7]
.global s3r16_lost_fence_done
s3r16_lost_fence_done:
 ret
.size s3r16_lost_fence,.-s3r16_lost_fence
.global s3r16_wrong_cond
.type s3r16_wrong_cond,%function
s3r16_wrong_cond:
.global s3r16_wrong_cond_add
s3r16_wrong_cond_add:
 add x7,x16,#3
.global s3r16_wrong_cond_eor
s3r16_wrong_cond_eor:
 eor x7,x7,x16
.global s3r16_wrong_cond_test
s3r16_wrong_cond_test:
 tbz w7,#4,s3r16_wrong_cond_slow
.global s3r16_wrong_cond_host
s3r16_wrong_cond_host:
 add x7,x28,x16
.global s3r16_wrong_cond_ordered
s3r16_wrong_cond_ordered:
 ldapr w16, [x7]
.global s3r16_wrong_cond_done
s3r16_wrong_cond_done:
 ret
.size s3r16_wrong_cond,.-s3r16_wrong_cond
.global s3r16_lost_sign
.type s3r16_lost_sign,%function
s3r16_lost_sign:
.global s3r16_lost_sign_add
s3r16_lost_sign_add:
 add x7,x16,#3
.global s3r16_lost_sign_eor
s3r16_lost_sign_eor:
 eor x7,x7,x16
.global s3r16_lost_sign_test
s3r16_lost_sign_test:
 tbnz w7,#4,s3r16_lost_sign_slow
.global s3r16_lost_sign_host
s3r16_lost_sign_host:
 add x7,x28,x16
.global s3r16_lost_sign_ordered
s3r16_lost_sign_ordered:
 ldapr w16, [x7]
.global s3r16_lost_sign_done
s3r16_lost_sign_done:
 ret
.size s3r16_lost_sign,.-s3r16_lost_sign
.global s3r16_lost_route
.type s3r16_lost_route,%function
s3r16_lost_route:
.global s3r16_lost_route_add
s3r16_lost_route_add:
 add x7,x16,#3
.global s3r16_lost_route_eor
s3r16_lost_route_eor:
 eor x7,x7,x16
.global s3r16_lost_route_test
s3r16_lost_route_test:
 tbnz w7,#4,s3r16_lost_route_host
.global s3r16_lost_route_host
s3r16_lost_route_host:
 add x7,x28,x16
.global s3r16_lost_route_ordered
s3r16_lost_route_ordered:
 ldapr w16, [x7]
.global s3r16_lost_route_done
s3r16_lost_route_done:
 ret
.size s3r16_lost_route,.-s3r16_lost_route
.global s3r16_wrong_island
.type s3r16_wrong_island,%function
s3r16_wrong_island:
.global s3r16_wrong_island_add
s3r16_wrong_island_add:
 add x7,x16,#3
.global s3r16_wrong_island_eor
s3r16_wrong_island_eor:
 eor x7,x7,x16
.global s3r16_wrong_island_test
s3r16_wrong_island_test:
 tbnz w7,#4,s3r16_wrong_island_I
.global s3r16_wrong_island_host
s3r16_wrong_island_host:
 add x7,x28,x16
.global s3r16_wrong_island_ordered
s3r16_wrong_island_ordered:
 ldapr w16, [x7]
.global s3r16_wrong_island_done
s3r16_wrong_island_done:
 ret
.size s3r16_wrong_island,.-s3r16_wrong_island
.global s3r17_old
.type s3r17_old,%function
s3r17_old:
.global s3r17_old_add
s3r17_old_add:
 add x7,x16,#3
.global s3r17_old_eor
s3r17_old_eor:
 eor x7,x7,x16
.global s3r17_old_test
s3r17_old_test:
 tbz w7,#4,s3r17_old_host
.global s3r17_old_slow
s3r17_old_slow:
.global s3r17_old_plain
s3r17_old_plain:
 ldr w17, [x28,x16]
.global s3r17_old_fence
s3r17_old_fence:
 dmb ishld
.global s3r17_old_return
s3r17_old_return:
 b s3r17_old_done
.global s3r17_old_host
s3r17_old_host:
 add x7,x28,x16
.global s3r17_old_ordered
s3r17_old_ordered:
 ldapr w17, [x7]
.global s3r17_old_done
s3r17_old_done:
 ret
.size s3r17_old,.-s3r17_old
.global s3r17_new
.type s3r17_new,%function
s3r17_new:
.global s3r17_new_add
s3r17_new_add:
 add x7,x16,#3
.global s3r17_new_eor
s3r17_new_eor:
 eor x7,x7,x16
.global s3r17_new_test
s3r17_new_test:
 tbnz w7,#4,s3r17_new_slow
.global s3r17_new_host
s3r17_new_host:
 add x7,x28,x16
.global s3r17_new_ordered
s3r17_new_ordered:
 ldapr w17, [x7]
.global s3r17_new_done
s3r17_new_done:
 ret
.size s3r17_new,.-s3r17_new
.global s3r17_island
.type s3r17_island,%function
s3r17_island:
.global s3r17_island_add
s3r17_island_add:
 add x7,x16,#3
.global s3r17_island_eor
s3r17_island_eor:
 eor x7,x7,x16
.global s3r17_island_test
s3r17_island_test:
 tbnz w7,#4,s3r17_island_I
.global s3r17_island_host
s3r17_island_host:
 add x7,x28,x16
.global s3r17_island_ordered
s3r17_island_ordered:
 ldapr w17, [x7]
.global s3r17_island_done
s3r17_island_done:
 ret
.size s3r17_island,.-s3r17_island
.global s3r17_lost_fence
.type s3r17_lost_fence,%function
s3r17_lost_fence:
.global s3r17_lost_fence_add
s3r17_lost_fence_add:
 add x7,x16,#3
.global s3r17_lost_fence_eor
s3r17_lost_fence_eor:
 eor x7,x7,x16
.global s3r17_lost_fence_test
s3r17_lost_fence_test:
 tbnz w7,#4,s3r17_lost_fence_slow
.global s3r17_lost_fence_host
s3r17_lost_fence_host:
 add x7,x28,x16
.global s3r17_lost_fence_ordered
s3r17_lost_fence_ordered:
 ldapr w17, [x7]
.global s3r17_lost_fence_done
s3r17_lost_fence_done:
 ret
.size s3r17_lost_fence,.-s3r17_lost_fence
.global s3r17_wrong_cond
.type s3r17_wrong_cond,%function
s3r17_wrong_cond:
.global s3r17_wrong_cond_add
s3r17_wrong_cond_add:
 add x7,x16,#3
.global s3r17_wrong_cond_eor
s3r17_wrong_cond_eor:
 eor x7,x7,x16
.global s3r17_wrong_cond_test
s3r17_wrong_cond_test:
 tbz w7,#4,s3r17_wrong_cond_slow
.global s3r17_wrong_cond_host
s3r17_wrong_cond_host:
 add x7,x28,x16
.global s3r17_wrong_cond_ordered
s3r17_wrong_cond_ordered:
 ldapr w17, [x7]
.global s3r17_wrong_cond_done
s3r17_wrong_cond_done:
 ret
.size s3r17_wrong_cond,.-s3r17_wrong_cond
.global s3r17_lost_sign
.type s3r17_lost_sign,%function
s3r17_lost_sign:
.global s3r17_lost_sign_add
s3r17_lost_sign_add:
 add x7,x16,#3
.global s3r17_lost_sign_eor
s3r17_lost_sign_eor:
 eor x7,x7,x16
.global s3r17_lost_sign_test
s3r17_lost_sign_test:
 tbnz w7,#4,s3r17_lost_sign_slow
.global s3r17_lost_sign_host
s3r17_lost_sign_host:
 add x7,x28,x16
.global s3r17_lost_sign_ordered
s3r17_lost_sign_ordered:
 ldapr w17, [x7]
.global s3r17_lost_sign_done
s3r17_lost_sign_done:
 ret
.size s3r17_lost_sign,.-s3r17_lost_sign
.global s3r17_lost_route
.type s3r17_lost_route,%function
s3r17_lost_route:
.global s3r17_lost_route_add
s3r17_lost_route_add:
 add x7,x16,#3
.global s3r17_lost_route_eor
s3r17_lost_route_eor:
 eor x7,x7,x16
.global s3r17_lost_route_test
s3r17_lost_route_test:
 tbnz w7,#4,s3r17_lost_route_host
.global s3r17_lost_route_host
s3r17_lost_route_host:
 add x7,x28,x16
.global s3r17_lost_route_ordered
s3r17_lost_route_ordered:
 ldapr w17, [x7]
.global s3r17_lost_route_done
s3r17_lost_route_done:
 ret
.size s3r17_lost_route,.-s3r17_lost_route
.global s3r17_wrong_island
.type s3r17_wrong_island,%function
s3r17_wrong_island:
.global s3r17_wrong_island_add
s3r17_wrong_island_add:
 add x7,x16,#3
.global s3r17_wrong_island_eor
s3r17_wrong_island_eor:
 eor x7,x7,x16
.global s3r17_wrong_island_test
s3r17_wrong_island_test:
 tbnz w7,#4,s3r17_wrong_island_I
.global s3r17_wrong_island_host
s3r17_wrong_island_host:
 add x7,x28,x16
.global s3r17_wrong_island_ordered
s3r17_wrong_island_ordered:
 ldapr w17, [x7]
.global s3r17_wrong_island_done
s3r17_wrong_island_done:
 ret
.size s3r17_wrong_island,.-s3r17_wrong_island
.global s3r20_old
.type s3r20_old,%function
s3r20_old:
.global s3r20_old_add
s3r20_old_add:
 add x7,x16,#3
.global s3r20_old_eor
s3r20_old_eor:
 eor x7,x7,x16
.global s3r20_old_test
s3r20_old_test:
 tbz w7,#4,s3r20_old_host
.global s3r20_old_slow
s3r20_old_slow:
.global s3r20_old_plain
s3r20_old_plain:
 ldr w20, [x28,x16]
.global s3r20_old_fence
s3r20_old_fence:
 dmb ishld
.global s3r20_old_return
s3r20_old_return:
 b s3r20_old_done
.global s3r20_old_host
s3r20_old_host:
 add x7,x28,x16
.global s3r20_old_ordered
s3r20_old_ordered:
 ldapr w20, [x7]
.global s3r20_old_done
s3r20_old_done:
 ret
.size s3r20_old,.-s3r20_old
.global s3r20_new
.type s3r20_new,%function
s3r20_new:
.global s3r20_new_add
s3r20_new_add:
 add x7,x16,#3
.global s3r20_new_eor
s3r20_new_eor:
 eor x7,x7,x16
.global s3r20_new_test
s3r20_new_test:
 tbnz w7,#4,s3r20_new_slow
.global s3r20_new_host
s3r20_new_host:
 add x7,x28,x16
.global s3r20_new_ordered
s3r20_new_ordered:
 ldapr w20, [x7]
.global s3r20_new_done
s3r20_new_done:
 ret
.size s3r20_new,.-s3r20_new
.global s3r20_island
.type s3r20_island,%function
s3r20_island:
.global s3r20_island_add
s3r20_island_add:
 add x7,x16,#3
.global s3r20_island_eor
s3r20_island_eor:
 eor x7,x7,x16
.global s3r20_island_test
s3r20_island_test:
 tbnz w7,#4,s3r20_island_I
.global s3r20_island_host
s3r20_island_host:
 add x7,x28,x16
.global s3r20_island_ordered
s3r20_island_ordered:
 ldapr w20, [x7]
.global s3r20_island_done
s3r20_island_done:
 ret
.size s3r20_island,.-s3r20_island
.global s3r20_lost_fence
.type s3r20_lost_fence,%function
s3r20_lost_fence:
.global s3r20_lost_fence_add
s3r20_lost_fence_add:
 add x7,x16,#3
.global s3r20_lost_fence_eor
s3r20_lost_fence_eor:
 eor x7,x7,x16
.global s3r20_lost_fence_test
s3r20_lost_fence_test:
 tbnz w7,#4,s3r20_lost_fence_slow
.global s3r20_lost_fence_host
s3r20_lost_fence_host:
 add x7,x28,x16
.global s3r20_lost_fence_ordered
s3r20_lost_fence_ordered:
 ldapr w20, [x7]
.global s3r20_lost_fence_done
s3r20_lost_fence_done:
 ret
.size s3r20_lost_fence,.-s3r20_lost_fence
.global s3r20_wrong_cond
.type s3r20_wrong_cond,%function
s3r20_wrong_cond:
.global s3r20_wrong_cond_add
s3r20_wrong_cond_add:
 add x7,x16,#3
.global s3r20_wrong_cond_eor
s3r20_wrong_cond_eor:
 eor x7,x7,x16
.global s3r20_wrong_cond_test
s3r20_wrong_cond_test:
 tbz w7,#4,s3r20_wrong_cond_slow
.global s3r20_wrong_cond_host
s3r20_wrong_cond_host:
 add x7,x28,x16
.global s3r20_wrong_cond_ordered
s3r20_wrong_cond_ordered:
 ldapr w20, [x7]
.global s3r20_wrong_cond_done
s3r20_wrong_cond_done:
 ret
.size s3r20_wrong_cond,.-s3r20_wrong_cond
.global s3r20_lost_sign
.type s3r20_lost_sign,%function
s3r20_lost_sign:
.global s3r20_lost_sign_add
s3r20_lost_sign_add:
 add x7,x16,#3
.global s3r20_lost_sign_eor
s3r20_lost_sign_eor:
 eor x7,x7,x16
.global s3r20_lost_sign_test
s3r20_lost_sign_test:
 tbnz w7,#4,s3r20_lost_sign_slow
.global s3r20_lost_sign_host
s3r20_lost_sign_host:
 add x7,x28,x16
.global s3r20_lost_sign_ordered
s3r20_lost_sign_ordered:
 ldapr w20, [x7]
.global s3r20_lost_sign_done
s3r20_lost_sign_done:
 ret
.size s3r20_lost_sign,.-s3r20_lost_sign
.global s3r20_lost_route
.type s3r20_lost_route,%function
s3r20_lost_route:
.global s3r20_lost_route_add
s3r20_lost_route_add:
 add x7,x16,#3
.global s3r20_lost_route_eor
s3r20_lost_route_eor:
 eor x7,x7,x16
.global s3r20_lost_route_test
s3r20_lost_route_test:
 tbnz w7,#4,s3r20_lost_route_host
.global s3r20_lost_route_host
s3r20_lost_route_host:
 add x7,x28,x16
.global s3r20_lost_route_ordered
s3r20_lost_route_ordered:
 ldapr w20, [x7]
.global s3r20_lost_route_done
s3r20_lost_route_done:
 ret
.size s3r20_lost_route,.-s3r20_lost_route
.global s3r20_wrong_island
.type s3r20_wrong_island,%function
s3r20_wrong_island:
.global s3r20_wrong_island_add
s3r20_wrong_island_add:
 add x7,x16,#3
.global s3r20_wrong_island_eor
s3r20_wrong_island_eor:
 eor x7,x7,x16
.global s3r20_wrong_island_test
s3r20_wrong_island_test:
 tbnz w7,#4,s3r20_wrong_island_I
.global s3r20_wrong_island_host
s3r20_wrong_island_host:
 add x7,x28,x16
.global s3r20_wrong_island_ordered
s3r20_wrong_island_ordered:
 ldapr w20, [x7]
.global s3r20_wrong_island_done
s3r20_wrong_island_done:
 ret
.size s3r20_wrong_island,.-s3r20_wrong_island
.global s4r14_old
.type s4r14_old,%function
s4r14_old:
.global s4r14_old_add
s4r14_old_add:
 add x7,x16,#3
.global s4r14_old_eor
s4r14_old_eor:
 eor x7,x7,x16
.global s4r14_old_test
s4r14_old_test:
 tbz w7,#4,s4r14_old_host
.global s4r14_old_slow
s4r14_old_slow:
.global s4r14_old_plain
s4r14_old_plain:
 ldrsw x14, [x28,x16]
.global s4r14_old_fence
s4r14_old_fence:
 dmb ishld
.global s4r14_old_return
s4r14_old_return:
 b s4r14_old_done
.global s4r14_old_host
s4r14_old_host:
 add x7,x28,x16
.global s4r14_old_ordered
s4r14_old_ordered:
 ldapr x14, [x7]
.global s4r14_old_sign
s4r14_old_sign:
 sxtw x14, w14
.global s4r14_old_done
s4r14_old_done:
 ret
.size s4r14_old,.-s4r14_old
.global s4r14_new
.type s4r14_new,%function
s4r14_new:
.global s4r14_new_add
s4r14_new_add:
 add x7,x16,#3
.global s4r14_new_eor
s4r14_new_eor:
 eor x7,x7,x16
.global s4r14_new_test
s4r14_new_test:
 tbnz w7,#4,s4r14_new_slow
.global s4r14_new_host
s4r14_new_host:
 add x7,x28,x16
.global s4r14_new_ordered
s4r14_new_ordered:
 ldapr x14, [x7]
.global s4r14_new_sign
s4r14_new_sign:
 sxtw x14, w14
.global s4r14_new_done
s4r14_new_done:
 ret
.size s4r14_new,.-s4r14_new
.global s4r14_island
.type s4r14_island,%function
s4r14_island:
.global s4r14_island_add
s4r14_island_add:
 add x7,x16,#3
.global s4r14_island_eor
s4r14_island_eor:
 eor x7,x7,x16
.global s4r14_island_test
s4r14_island_test:
 tbnz w7,#4,s4r14_island_I
.global s4r14_island_host
s4r14_island_host:
 add x7,x28,x16
.global s4r14_island_ordered
s4r14_island_ordered:
 ldapr x14, [x7]
.global s4r14_island_sign
s4r14_island_sign:
 sxtw x14, w14
.global s4r14_island_done
s4r14_island_done:
 ret
.size s4r14_island,.-s4r14_island
.global s4r14_lost_fence
.type s4r14_lost_fence,%function
s4r14_lost_fence:
.global s4r14_lost_fence_add
s4r14_lost_fence_add:
 add x7,x16,#3
.global s4r14_lost_fence_eor
s4r14_lost_fence_eor:
 eor x7,x7,x16
.global s4r14_lost_fence_test
s4r14_lost_fence_test:
 tbnz w7,#4,s4r14_lost_fence_slow
.global s4r14_lost_fence_host
s4r14_lost_fence_host:
 add x7,x28,x16
.global s4r14_lost_fence_ordered
s4r14_lost_fence_ordered:
 ldapr x14, [x7]
.global s4r14_lost_fence_sign
s4r14_lost_fence_sign:
 sxtw x14, w14
.global s4r14_lost_fence_done
s4r14_lost_fence_done:
 ret
.size s4r14_lost_fence,.-s4r14_lost_fence
.global s4r14_wrong_cond
.type s4r14_wrong_cond,%function
s4r14_wrong_cond:
.global s4r14_wrong_cond_add
s4r14_wrong_cond_add:
 add x7,x16,#3
.global s4r14_wrong_cond_eor
s4r14_wrong_cond_eor:
 eor x7,x7,x16
.global s4r14_wrong_cond_test
s4r14_wrong_cond_test:
 tbz w7,#4,s4r14_wrong_cond_slow
.global s4r14_wrong_cond_host
s4r14_wrong_cond_host:
 add x7,x28,x16
.global s4r14_wrong_cond_ordered
s4r14_wrong_cond_ordered:
 ldapr x14, [x7]
.global s4r14_wrong_cond_sign
s4r14_wrong_cond_sign:
 sxtw x14, w14
.global s4r14_wrong_cond_done
s4r14_wrong_cond_done:
 ret
.size s4r14_wrong_cond,.-s4r14_wrong_cond
.global s4r14_lost_sign
.type s4r14_lost_sign,%function
s4r14_lost_sign:
.global s4r14_lost_sign_add
s4r14_lost_sign_add:
 add x7,x16,#3
.global s4r14_lost_sign_eor
s4r14_lost_sign_eor:
 eor x7,x7,x16
.global s4r14_lost_sign_test
s4r14_lost_sign_test:
 tbnz w7,#4,s4r14_lost_sign_slow
.global s4r14_lost_sign_host
s4r14_lost_sign_host:
 add x7,x28,x16
.global s4r14_lost_sign_ordered
s4r14_lost_sign_ordered:
 ldapr x14, [x7]
.global s4r14_lost_sign_sign
s4r14_lost_sign_sign:
 nop
.global s4r14_lost_sign_done
s4r14_lost_sign_done:
 ret
.size s4r14_lost_sign,.-s4r14_lost_sign
.global s4r14_lost_route
.type s4r14_lost_route,%function
s4r14_lost_route:
.global s4r14_lost_route_add
s4r14_lost_route_add:
 add x7,x16,#3
.global s4r14_lost_route_eor
s4r14_lost_route_eor:
 eor x7,x7,x16
.global s4r14_lost_route_test
s4r14_lost_route_test:
 tbnz w7,#4,s4r14_lost_route_host
.global s4r14_lost_route_host
s4r14_lost_route_host:
 add x7,x28,x16
.global s4r14_lost_route_ordered
s4r14_lost_route_ordered:
 ldapr x14, [x7]
.global s4r14_lost_route_sign
s4r14_lost_route_sign:
 sxtw x14, w14
.global s4r14_lost_route_done
s4r14_lost_route_done:
 ret
.size s4r14_lost_route,.-s4r14_lost_route
.global s4r14_wrong_island
.type s4r14_wrong_island,%function
s4r14_wrong_island:
.global s4r14_wrong_island_add
s4r14_wrong_island_add:
 add x7,x16,#3
.global s4r14_wrong_island_eor
s4r14_wrong_island_eor:
 eor x7,x7,x16
.global s4r14_wrong_island_test
s4r14_wrong_island_test:
 tbnz w7,#4,s4r14_wrong_island_I
.global s4r14_wrong_island_host
s4r14_wrong_island_host:
 add x7,x28,x16
.global s4r14_wrong_island_ordered
s4r14_wrong_island_ordered:
 ldapr x14, [x7]
.global s4r14_wrong_island_sign
s4r14_wrong_island_sign:
 sxtw x14, w14
.global s4r14_wrong_island_done
s4r14_wrong_island_done:
 ret
.size s4r14_wrong_island,.-s4r14_wrong_island
.global s4r16_old
.type s4r16_old,%function
s4r16_old:
.global s4r16_old_add
s4r16_old_add:
 add x7,x16,#3
.global s4r16_old_eor
s4r16_old_eor:
 eor x7,x7,x16
.global s4r16_old_test
s4r16_old_test:
 tbz w7,#4,s4r16_old_host
.global s4r16_old_slow
s4r16_old_slow:
.global s4r16_old_plain
s4r16_old_plain:
 ldrsw x16, [x28,x16]
.global s4r16_old_fence
s4r16_old_fence:
 dmb ishld
.global s4r16_old_return
s4r16_old_return:
 b s4r16_old_done
.global s4r16_old_host
s4r16_old_host:
 add x7,x28,x16
.global s4r16_old_ordered
s4r16_old_ordered:
 ldapr x16, [x7]
.global s4r16_old_sign
s4r16_old_sign:
 sxtw x16, w16
.global s4r16_old_done
s4r16_old_done:
 ret
.size s4r16_old,.-s4r16_old
.global s4r16_new
.type s4r16_new,%function
s4r16_new:
.global s4r16_new_add
s4r16_new_add:
 add x7,x16,#3
.global s4r16_new_eor
s4r16_new_eor:
 eor x7,x7,x16
.global s4r16_new_test
s4r16_new_test:
 tbnz w7,#4,s4r16_new_slow
.global s4r16_new_host
s4r16_new_host:
 add x7,x28,x16
.global s4r16_new_ordered
s4r16_new_ordered:
 ldapr x16, [x7]
.global s4r16_new_sign
s4r16_new_sign:
 sxtw x16, w16
.global s4r16_new_done
s4r16_new_done:
 ret
.size s4r16_new,.-s4r16_new
.global s4r16_island
.type s4r16_island,%function
s4r16_island:
.global s4r16_island_add
s4r16_island_add:
 add x7,x16,#3
.global s4r16_island_eor
s4r16_island_eor:
 eor x7,x7,x16
.global s4r16_island_test
s4r16_island_test:
 tbnz w7,#4,s4r16_island_I
.global s4r16_island_host
s4r16_island_host:
 add x7,x28,x16
.global s4r16_island_ordered
s4r16_island_ordered:
 ldapr x16, [x7]
.global s4r16_island_sign
s4r16_island_sign:
 sxtw x16, w16
.global s4r16_island_done
s4r16_island_done:
 ret
.size s4r16_island,.-s4r16_island
.global s4r16_lost_fence
.type s4r16_lost_fence,%function
s4r16_lost_fence:
.global s4r16_lost_fence_add
s4r16_lost_fence_add:
 add x7,x16,#3
.global s4r16_lost_fence_eor
s4r16_lost_fence_eor:
 eor x7,x7,x16
.global s4r16_lost_fence_test
s4r16_lost_fence_test:
 tbnz w7,#4,s4r16_lost_fence_slow
.global s4r16_lost_fence_host
s4r16_lost_fence_host:
 add x7,x28,x16
.global s4r16_lost_fence_ordered
s4r16_lost_fence_ordered:
 ldapr x16, [x7]
.global s4r16_lost_fence_sign
s4r16_lost_fence_sign:
 sxtw x16, w16
.global s4r16_lost_fence_done
s4r16_lost_fence_done:
 ret
.size s4r16_lost_fence,.-s4r16_lost_fence
.global s4r16_wrong_cond
.type s4r16_wrong_cond,%function
s4r16_wrong_cond:
.global s4r16_wrong_cond_add
s4r16_wrong_cond_add:
 add x7,x16,#3
.global s4r16_wrong_cond_eor
s4r16_wrong_cond_eor:
 eor x7,x7,x16
.global s4r16_wrong_cond_test
s4r16_wrong_cond_test:
 tbz w7,#4,s4r16_wrong_cond_slow
.global s4r16_wrong_cond_host
s4r16_wrong_cond_host:
 add x7,x28,x16
.global s4r16_wrong_cond_ordered
s4r16_wrong_cond_ordered:
 ldapr x16, [x7]
.global s4r16_wrong_cond_sign
s4r16_wrong_cond_sign:
 sxtw x16, w16
.global s4r16_wrong_cond_done
s4r16_wrong_cond_done:
 ret
.size s4r16_wrong_cond,.-s4r16_wrong_cond
.global s4r16_lost_sign
.type s4r16_lost_sign,%function
s4r16_lost_sign:
.global s4r16_lost_sign_add
s4r16_lost_sign_add:
 add x7,x16,#3
.global s4r16_lost_sign_eor
s4r16_lost_sign_eor:
 eor x7,x7,x16
.global s4r16_lost_sign_test
s4r16_lost_sign_test:
 tbnz w7,#4,s4r16_lost_sign_slow
.global s4r16_lost_sign_host
s4r16_lost_sign_host:
 add x7,x28,x16
.global s4r16_lost_sign_ordered
s4r16_lost_sign_ordered:
 ldapr x16, [x7]
.global s4r16_lost_sign_sign
s4r16_lost_sign_sign:
 nop
.global s4r16_lost_sign_done
s4r16_lost_sign_done:
 ret
.size s4r16_lost_sign,.-s4r16_lost_sign
.global s4r16_lost_route
.type s4r16_lost_route,%function
s4r16_lost_route:
.global s4r16_lost_route_add
s4r16_lost_route_add:
 add x7,x16,#3
.global s4r16_lost_route_eor
s4r16_lost_route_eor:
 eor x7,x7,x16
.global s4r16_lost_route_test
s4r16_lost_route_test:
 tbnz w7,#4,s4r16_lost_route_host
.global s4r16_lost_route_host
s4r16_lost_route_host:
 add x7,x28,x16
.global s4r16_lost_route_ordered
s4r16_lost_route_ordered:
 ldapr x16, [x7]
.global s4r16_lost_route_sign
s4r16_lost_route_sign:
 sxtw x16, w16
.global s4r16_lost_route_done
s4r16_lost_route_done:
 ret
.size s4r16_lost_route,.-s4r16_lost_route
.global s4r16_wrong_island
.type s4r16_wrong_island,%function
s4r16_wrong_island:
.global s4r16_wrong_island_add
s4r16_wrong_island_add:
 add x7,x16,#3
.global s4r16_wrong_island_eor
s4r16_wrong_island_eor:
 eor x7,x7,x16
.global s4r16_wrong_island_test
s4r16_wrong_island_test:
 tbnz w7,#4,s4r16_wrong_island_I
.global s4r16_wrong_island_host
s4r16_wrong_island_host:
 add x7,x28,x16
.global s4r16_wrong_island_ordered
s4r16_wrong_island_ordered:
 ldapr x16, [x7]
.global s4r16_wrong_island_sign
s4r16_wrong_island_sign:
 sxtw x16, w16
.global s4r16_wrong_island_done
s4r16_wrong_island_done:
 ret
.size s4r16_wrong_island,.-s4r16_wrong_island
.global s4r17_old
.type s4r17_old,%function
s4r17_old:
.global s4r17_old_add
s4r17_old_add:
 add x7,x16,#3
.global s4r17_old_eor
s4r17_old_eor:
 eor x7,x7,x16
.global s4r17_old_test
s4r17_old_test:
 tbz w7,#4,s4r17_old_host
.global s4r17_old_slow
s4r17_old_slow:
.global s4r17_old_plain
s4r17_old_plain:
 ldrsw x17, [x28,x16]
.global s4r17_old_fence
s4r17_old_fence:
 dmb ishld
.global s4r17_old_return
s4r17_old_return:
 b s4r17_old_done
.global s4r17_old_host
s4r17_old_host:
 add x7,x28,x16
.global s4r17_old_ordered
s4r17_old_ordered:
 ldapr x17, [x7]
.global s4r17_old_sign
s4r17_old_sign:
 sxtw x17, w17
.global s4r17_old_done
s4r17_old_done:
 ret
.size s4r17_old,.-s4r17_old
.global s4r17_new
.type s4r17_new,%function
s4r17_new:
.global s4r17_new_add
s4r17_new_add:
 add x7,x16,#3
.global s4r17_new_eor
s4r17_new_eor:
 eor x7,x7,x16
.global s4r17_new_test
s4r17_new_test:
 tbnz w7,#4,s4r17_new_slow
.global s4r17_new_host
s4r17_new_host:
 add x7,x28,x16
.global s4r17_new_ordered
s4r17_new_ordered:
 ldapr x17, [x7]
.global s4r17_new_sign
s4r17_new_sign:
 sxtw x17, w17
.global s4r17_new_done
s4r17_new_done:
 ret
.size s4r17_new,.-s4r17_new
.global s4r17_island
.type s4r17_island,%function
s4r17_island:
.global s4r17_island_add
s4r17_island_add:
 add x7,x16,#3
.global s4r17_island_eor
s4r17_island_eor:
 eor x7,x7,x16
.global s4r17_island_test
s4r17_island_test:
 tbnz w7,#4,s4r17_island_I
.global s4r17_island_host
s4r17_island_host:
 add x7,x28,x16
.global s4r17_island_ordered
s4r17_island_ordered:
 ldapr x17, [x7]
.global s4r17_island_sign
s4r17_island_sign:
 sxtw x17, w17
.global s4r17_island_done
s4r17_island_done:
 ret
.size s4r17_island,.-s4r17_island
.global s4r17_lost_fence
.type s4r17_lost_fence,%function
s4r17_lost_fence:
.global s4r17_lost_fence_add
s4r17_lost_fence_add:
 add x7,x16,#3
.global s4r17_lost_fence_eor
s4r17_lost_fence_eor:
 eor x7,x7,x16
.global s4r17_lost_fence_test
s4r17_lost_fence_test:
 tbnz w7,#4,s4r17_lost_fence_slow
.global s4r17_lost_fence_host
s4r17_lost_fence_host:
 add x7,x28,x16
.global s4r17_lost_fence_ordered
s4r17_lost_fence_ordered:
 ldapr x17, [x7]
.global s4r17_lost_fence_sign
s4r17_lost_fence_sign:
 sxtw x17, w17
.global s4r17_lost_fence_done
s4r17_lost_fence_done:
 ret
.size s4r17_lost_fence,.-s4r17_lost_fence
.global s4r17_wrong_cond
.type s4r17_wrong_cond,%function
s4r17_wrong_cond:
.global s4r17_wrong_cond_add
s4r17_wrong_cond_add:
 add x7,x16,#3
.global s4r17_wrong_cond_eor
s4r17_wrong_cond_eor:
 eor x7,x7,x16
.global s4r17_wrong_cond_test
s4r17_wrong_cond_test:
 tbz w7,#4,s4r17_wrong_cond_slow
.global s4r17_wrong_cond_host
s4r17_wrong_cond_host:
 add x7,x28,x16
.global s4r17_wrong_cond_ordered
s4r17_wrong_cond_ordered:
 ldapr x17, [x7]
.global s4r17_wrong_cond_sign
s4r17_wrong_cond_sign:
 sxtw x17, w17
.global s4r17_wrong_cond_done
s4r17_wrong_cond_done:
 ret
.size s4r17_wrong_cond,.-s4r17_wrong_cond
.global s4r17_lost_sign
.type s4r17_lost_sign,%function
s4r17_lost_sign:
.global s4r17_lost_sign_add
s4r17_lost_sign_add:
 add x7,x16,#3
.global s4r17_lost_sign_eor
s4r17_lost_sign_eor:
 eor x7,x7,x16
.global s4r17_lost_sign_test
s4r17_lost_sign_test:
 tbnz w7,#4,s4r17_lost_sign_slow
.global s4r17_lost_sign_host
s4r17_lost_sign_host:
 add x7,x28,x16
.global s4r17_lost_sign_ordered
s4r17_lost_sign_ordered:
 ldapr x17, [x7]
.global s4r17_lost_sign_sign
s4r17_lost_sign_sign:
 nop
.global s4r17_lost_sign_done
s4r17_lost_sign_done:
 ret
.size s4r17_lost_sign,.-s4r17_lost_sign
.global s4r17_lost_route
.type s4r17_lost_route,%function
s4r17_lost_route:
.global s4r17_lost_route_add
s4r17_lost_route_add:
 add x7,x16,#3
.global s4r17_lost_route_eor
s4r17_lost_route_eor:
 eor x7,x7,x16
.global s4r17_lost_route_test
s4r17_lost_route_test:
 tbnz w7,#4,s4r17_lost_route_host
.global s4r17_lost_route_host
s4r17_lost_route_host:
 add x7,x28,x16
.global s4r17_lost_route_ordered
s4r17_lost_route_ordered:
 ldapr x17, [x7]
.global s4r17_lost_route_sign
s4r17_lost_route_sign:
 sxtw x17, w17
.global s4r17_lost_route_done
s4r17_lost_route_done:
 ret
.size s4r17_lost_route,.-s4r17_lost_route
.global s4r17_wrong_island
.type s4r17_wrong_island,%function
s4r17_wrong_island:
.global s4r17_wrong_island_add
s4r17_wrong_island_add:
 add x7,x16,#3
.global s4r17_wrong_island_eor
s4r17_wrong_island_eor:
 eor x7,x7,x16
.global s4r17_wrong_island_test
s4r17_wrong_island_test:
 tbnz w7,#4,s4r17_wrong_island_I
.global s4r17_wrong_island_host
s4r17_wrong_island_host:
 add x7,x28,x16
.global s4r17_wrong_island_ordered
s4r17_wrong_island_ordered:
 ldapr x17, [x7]
.global s4r17_wrong_island_sign
s4r17_wrong_island_sign:
 sxtw x17, w17
.global s4r17_wrong_island_done
s4r17_wrong_island_done:
 ret
.size s4r17_wrong_island,.-s4r17_wrong_island
.global s4r20_old
.type s4r20_old,%function
s4r20_old:
.global s4r20_old_add
s4r20_old_add:
 add x7,x16,#3
.global s4r20_old_eor
s4r20_old_eor:
 eor x7,x7,x16
.global s4r20_old_test
s4r20_old_test:
 tbz w7,#4,s4r20_old_host
.global s4r20_old_slow
s4r20_old_slow:
.global s4r20_old_plain
s4r20_old_plain:
 ldrsw x20, [x28,x16]
.global s4r20_old_fence
s4r20_old_fence:
 dmb ishld
.global s4r20_old_return
s4r20_old_return:
 b s4r20_old_done
.global s4r20_old_host
s4r20_old_host:
 add x7,x28,x16
.global s4r20_old_ordered
s4r20_old_ordered:
 ldapr x20, [x7]
.global s4r20_old_sign
s4r20_old_sign:
 sxtw x20, w20
.global s4r20_old_done
s4r20_old_done:
 ret
.size s4r20_old,.-s4r20_old
.global s4r20_new
.type s4r20_new,%function
s4r20_new:
.global s4r20_new_add
s4r20_new_add:
 add x7,x16,#3
.global s4r20_new_eor
s4r20_new_eor:
 eor x7,x7,x16
.global s4r20_new_test
s4r20_new_test:
 tbnz w7,#4,s4r20_new_slow
.global s4r20_new_host
s4r20_new_host:
 add x7,x28,x16
.global s4r20_new_ordered
s4r20_new_ordered:
 ldapr x20, [x7]
.global s4r20_new_sign
s4r20_new_sign:
 sxtw x20, w20
.global s4r20_new_done
s4r20_new_done:
 ret
.size s4r20_new,.-s4r20_new
.global s4r20_island
.type s4r20_island,%function
s4r20_island:
.global s4r20_island_add
s4r20_island_add:
 add x7,x16,#3
.global s4r20_island_eor
s4r20_island_eor:
 eor x7,x7,x16
.global s4r20_island_test
s4r20_island_test:
 tbnz w7,#4,s4r20_island_I
.global s4r20_island_host
s4r20_island_host:
 add x7,x28,x16
.global s4r20_island_ordered
s4r20_island_ordered:
 ldapr x20, [x7]
.global s4r20_island_sign
s4r20_island_sign:
 sxtw x20, w20
.global s4r20_island_done
s4r20_island_done:
 ret
.size s4r20_island,.-s4r20_island
.global s4r20_lost_fence
.type s4r20_lost_fence,%function
s4r20_lost_fence:
.global s4r20_lost_fence_add
s4r20_lost_fence_add:
 add x7,x16,#3
.global s4r20_lost_fence_eor
s4r20_lost_fence_eor:
 eor x7,x7,x16
.global s4r20_lost_fence_test
s4r20_lost_fence_test:
 tbnz w7,#4,s4r20_lost_fence_slow
.global s4r20_lost_fence_host
s4r20_lost_fence_host:
 add x7,x28,x16
.global s4r20_lost_fence_ordered
s4r20_lost_fence_ordered:
 ldapr x20, [x7]
.global s4r20_lost_fence_sign
s4r20_lost_fence_sign:
 sxtw x20, w20
.global s4r20_lost_fence_done
s4r20_lost_fence_done:
 ret
.size s4r20_lost_fence,.-s4r20_lost_fence
.global s4r20_wrong_cond
.type s4r20_wrong_cond,%function
s4r20_wrong_cond:
.global s4r20_wrong_cond_add
s4r20_wrong_cond_add:
 add x7,x16,#3
.global s4r20_wrong_cond_eor
s4r20_wrong_cond_eor:
 eor x7,x7,x16
.global s4r20_wrong_cond_test
s4r20_wrong_cond_test:
 tbz w7,#4,s4r20_wrong_cond_slow
.global s4r20_wrong_cond_host
s4r20_wrong_cond_host:
 add x7,x28,x16
.global s4r20_wrong_cond_ordered
s4r20_wrong_cond_ordered:
 ldapr x20, [x7]
.global s4r20_wrong_cond_sign
s4r20_wrong_cond_sign:
 sxtw x20, w20
.global s4r20_wrong_cond_done
s4r20_wrong_cond_done:
 ret
.size s4r20_wrong_cond,.-s4r20_wrong_cond
.global s4r20_lost_sign
.type s4r20_lost_sign,%function
s4r20_lost_sign:
.global s4r20_lost_sign_add
s4r20_lost_sign_add:
 add x7,x16,#3
.global s4r20_lost_sign_eor
s4r20_lost_sign_eor:
 eor x7,x7,x16
.global s4r20_lost_sign_test
s4r20_lost_sign_test:
 tbnz w7,#4,s4r20_lost_sign_slow
.global s4r20_lost_sign_host
s4r20_lost_sign_host:
 add x7,x28,x16
.global s4r20_lost_sign_ordered
s4r20_lost_sign_ordered:
 ldapr x20, [x7]
.global s4r20_lost_sign_sign
s4r20_lost_sign_sign:
 nop
.global s4r20_lost_sign_done
s4r20_lost_sign_done:
 ret
.size s4r20_lost_sign,.-s4r20_lost_sign
.global s4r20_lost_route
.type s4r20_lost_route,%function
s4r20_lost_route:
.global s4r20_lost_route_add
s4r20_lost_route_add:
 add x7,x16,#3
.global s4r20_lost_route_eor
s4r20_lost_route_eor:
 eor x7,x7,x16
.global s4r20_lost_route_test
s4r20_lost_route_test:
 tbnz w7,#4,s4r20_lost_route_host
.global s4r20_lost_route_host
s4r20_lost_route_host:
 add x7,x28,x16
.global s4r20_lost_route_ordered
s4r20_lost_route_ordered:
 ldapr x20, [x7]
.global s4r20_lost_route_sign
s4r20_lost_route_sign:
 sxtw x20, w20
.global s4r20_lost_route_done
s4r20_lost_route_done:
 ret
.size s4r20_lost_route,.-s4r20_lost_route
.global s4r20_wrong_island
.type s4r20_wrong_island,%function
s4r20_wrong_island:
.global s4r20_wrong_island_add
s4r20_wrong_island_add:
 add x7,x16,#3
.global s4r20_wrong_island_eor
s4r20_wrong_island_eor:
 eor x7,x7,x16
.global s4r20_wrong_island_test
s4r20_wrong_island_test:
 tbnz w7,#4,s4r20_wrong_island_I
.global s4r20_wrong_island_host
s4r20_wrong_island_host:
 add x7,x28,x16
.global s4r20_wrong_island_ordered
s4r20_wrong_island_ordered:
 ldapr x20, [x7]
.global s4r20_wrong_island_sign
s4r20_wrong_island_sign:
 sxtw x20, w20
.global s4r20_wrong_island_done
s4r20_wrong_island_done:
 ret
.size s4r20_wrong_island,.-s4r20_wrong_island
.global s5r14_old
.type s5r14_old,%function
s5r14_old:
.global s5r14_old_add
s5r14_old_add:
 add x7,x16,#7
.global s5r14_old_eor
s5r14_old_eor:
 eor x7,x7,x16
.global s5r14_old_test
s5r14_old_test:
 tbz w7,#4,s5r14_old_host
.global s5r14_old_slow
s5r14_old_slow:
.global s5r14_old_plain
s5r14_old_plain:
 ldr x14, [x28,x16]
.global s5r14_old_fence
s5r14_old_fence:
 dmb ishld
.global s5r14_old_return
s5r14_old_return:
 b s5r14_old_done
.global s5r14_old_host
s5r14_old_host:
 add x7,x28,x16
.global s5r14_old_ordered
s5r14_old_ordered:
 ldapr x14, [x7]
.global s5r14_old_done
s5r14_old_done:
 ret
.size s5r14_old,.-s5r14_old
.global s5r14_new
.type s5r14_new,%function
s5r14_new:
.global s5r14_new_add
s5r14_new_add:
 add x7,x16,#7
.global s5r14_new_eor
s5r14_new_eor:
 eor x7,x7,x16
.global s5r14_new_test
s5r14_new_test:
 tbnz w7,#4,s5r14_new_slow
.global s5r14_new_host
s5r14_new_host:
 add x7,x28,x16
.global s5r14_new_ordered
s5r14_new_ordered:
 ldapr x14, [x7]
.global s5r14_new_done
s5r14_new_done:
 ret
.size s5r14_new,.-s5r14_new
.global s5r14_island
.type s5r14_island,%function
s5r14_island:
.global s5r14_island_add
s5r14_island_add:
 add x7,x16,#7
.global s5r14_island_eor
s5r14_island_eor:
 eor x7,x7,x16
.global s5r14_island_test
s5r14_island_test:
 tbnz w7,#4,s5r14_island_I
.global s5r14_island_host
s5r14_island_host:
 add x7,x28,x16
.global s5r14_island_ordered
s5r14_island_ordered:
 ldapr x14, [x7]
.global s5r14_island_done
s5r14_island_done:
 ret
.size s5r14_island,.-s5r14_island
.global s5r14_lost_fence
.type s5r14_lost_fence,%function
s5r14_lost_fence:
.global s5r14_lost_fence_add
s5r14_lost_fence_add:
 add x7,x16,#7
.global s5r14_lost_fence_eor
s5r14_lost_fence_eor:
 eor x7,x7,x16
.global s5r14_lost_fence_test
s5r14_lost_fence_test:
 tbnz w7,#4,s5r14_lost_fence_slow
.global s5r14_lost_fence_host
s5r14_lost_fence_host:
 add x7,x28,x16
.global s5r14_lost_fence_ordered
s5r14_lost_fence_ordered:
 ldapr x14, [x7]
.global s5r14_lost_fence_done
s5r14_lost_fence_done:
 ret
.size s5r14_lost_fence,.-s5r14_lost_fence
.global s5r14_wrong_cond
.type s5r14_wrong_cond,%function
s5r14_wrong_cond:
.global s5r14_wrong_cond_add
s5r14_wrong_cond_add:
 add x7,x16,#7
.global s5r14_wrong_cond_eor
s5r14_wrong_cond_eor:
 eor x7,x7,x16
.global s5r14_wrong_cond_test
s5r14_wrong_cond_test:
 tbz w7,#4,s5r14_wrong_cond_slow
.global s5r14_wrong_cond_host
s5r14_wrong_cond_host:
 add x7,x28,x16
.global s5r14_wrong_cond_ordered
s5r14_wrong_cond_ordered:
 ldapr x14, [x7]
.global s5r14_wrong_cond_done
s5r14_wrong_cond_done:
 ret
.size s5r14_wrong_cond,.-s5r14_wrong_cond
.global s5r14_lost_sign
.type s5r14_lost_sign,%function
s5r14_lost_sign:
.global s5r14_lost_sign_add
s5r14_lost_sign_add:
 add x7,x16,#7
.global s5r14_lost_sign_eor
s5r14_lost_sign_eor:
 eor x7,x7,x16
.global s5r14_lost_sign_test
s5r14_lost_sign_test:
 tbnz w7,#4,s5r14_lost_sign_slow
.global s5r14_lost_sign_host
s5r14_lost_sign_host:
 add x7,x28,x16
.global s5r14_lost_sign_ordered
s5r14_lost_sign_ordered:
 ldapr x14, [x7]
.global s5r14_lost_sign_done
s5r14_lost_sign_done:
 ret
.size s5r14_lost_sign,.-s5r14_lost_sign
.global s5r14_lost_route
.type s5r14_lost_route,%function
s5r14_lost_route:
.global s5r14_lost_route_add
s5r14_lost_route_add:
 add x7,x16,#7
.global s5r14_lost_route_eor
s5r14_lost_route_eor:
 eor x7,x7,x16
.global s5r14_lost_route_test
s5r14_lost_route_test:
 tbnz w7,#4,s5r14_lost_route_host
.global s5r14_lost_route_host
s5r14_lost_route_host:
 add x7,x28,x16
.global s5r14_lost_route_ordered
s5r14_lost_route_ordered:
 ldapr x14, [x7]
.global s5r14_lost_route_done
s5r14_lost_route_done:
 ret
.size s5r14_lost_route,.-s5r14_lost_route
.global s5r14_wrong_island
.type s5r14_wrong_island,%function
s5r14_wrong_island:
.global s5r14_wrong_island_add
s5r14_wrong_island_add:
 add x7,x16,#7
.global s5r14_wrong_island_eor
s5r14_wrong_island_eor:
 eor x7,x7,x16
.global s5r14_wrong_island_test
s5r14_wrong_island_test:
 tbnz w7,#4,s5r14_wrong_island_I
.global s5r14_wrong_island_host
s5r14_wrong_island_host:
 add x7,x28,x16
.global s5r14_wrong_island_ordered
s5r14_wrong_island_ordered:
 ldapr x14, [x7]
.global s5r14_wrong_island_done
s5r14_wrong_island_done:
 ret
.size s5r14_wrong_island,.-s5r14_wrong_island
.global s5r16_old
.type s5r16_old,%function
s5r16_old:
.global s5r16_old_add
s5r16_old_add:
 add x7,x16,#7
.global s5r16_old_eor
s5r16_old_eor:
 eor x7,x7,x16
.global s5r16_old_test
s5r16_old_test:
 tbz w7,#4,s5r16_old_host
.global s5r16_old_slow
s5r16_old_slow:
.global s5r16_old_plain
s5r16_old_plain:
 ldr x16, [x28,x16]
.global s5r16_old_fence
s5r16_old_fence:
 dmb ishld
.global s5r16_old_return
s5r16_old_return:
 b s5r16_old_done
.global s5r16_old_host
s5r16_old_host:
 add x7,x28,x16
.global s5r16_old_ordered
s5r16_old_ordered:
 ldapr x16, [x7]
.global s5r16_old_done
s5r16_old_done:
 ret
.size s5r16_old,.-s5r16_old
.global s5r16_new
.type s5r16_new,%function
s5r16_new:
.global s5r16_new_add
s5r16_new_add:
 add x7,x16,#7
.global s5r16_new_eor
s5r16_new_eor:
 eor x7,x7,x16
.global s5r16_new_test
s5r16_new_test:
 tbnz w7,#4,s5r16_new_slow
.global s5r16_new_host
s5r16_new_host:
 add x7,x28,x16
.global s5r16_new_ordered
s5r16_new_ordered:
 ldapr x16, [x7]
.global s5r16_new_done
s5r16_new_done:
 ret
.size s5r16_new,.-s5r16_new
.global s5r16_island
.type s5r16_island,%function
s5r16_island:
.global s5r16_island_add
s5r16_island_add:
 add x7,x16,#7
.global s5r16_island_eor
s5r16_island_eor:
 eor x7,x7,x16
.global s5r16_island_test
s5r16_island_test:
 tbnz w7,#4,s5r16_island_I
.global s5r16_island_host
s5r16_island_host:
 add x7,x28,x16
.global s5r16_island_ordered
s5r16_island_ordered:
 ldapr x16, [x7]
.global s5r16_island_done
s5r16_island_done:
 ret
.size s5r16_island,.-s5r16_island
.global s5r16_lost_fence
.type s5r16_lost_fence,%function
s5r16_lost_fence:
.global s5r16_lost_fence_add
s5r16_lost_fence_add:
 add x7,x16,#7
.global s5r16_lost_fence_eor
s5r16_lost_fence_eor:
 eor x7,x7,x16
.global s5r16_lost_fence_test
s5r16_lost_fence_test:
 tbnz w7,#4,s5r16_lost_fence_slow
.global s5r16_lost_fence_host
s5r16_lost_fence_host:
 add x7,x28,x16
.global s5r16_lost_fence_ordered
s5r16_lost_fence_ordered:
 ldapr x16, [x7]
.global s5r16_lost_fence_done
s5r16_lost_fence_done:
 ret
.size s5r16_lost_fence,.-s5r16_lost_fence
.global s5r16_wrong_cond
.type s5r16_wrong_cond,%function
s5r16_wrong_cond:
.global s5r16_wrong_cond_add
s5r16_wrong_cond_add:
 add x7,x16,#7
.global s5r16_wrong_cond_eor
s5r16_wrong_cond_eor:
 eor x7,x7,x16
.global s5r16_wrong_cond_test
s5r16_wrong_cond_test:
 tbz w7,#4,s5r16_wrong_cond_slow
.global s5r16_wrong_cond_host
s5r16_wrong_cond_host:
 add x7,x28,x16
.global s5r16_wrong_cond_ordered
s5r16_wrong_cond_ordered:
 ldapr x16, [x7]
.global s5r16_wrong_cond_done
s5r16_wrong_cond_done:
 ret
.size s5r16_wrong_cond,.-s5r16_wrong_cond
.global s5r16_lost_sign
.type s5r16_lost_sign,%function
s5r16_lost_sign:
.global s5r16_lost_sign_add
s5r16_lost_sign_add:
 add x7,x16,#7
.global s5r16_lost_sign_eor
s5r16_lost_sign_eor:
 eor x7,x7,x16
.global s5r16_lost_sign_test
s5r16_lost_sign_test:
 tbnz w7,#4,s5r16_lost_sign_slow
.global s5r16_lost_sign_host
s5r16_lost_sign_host:
 add x7,x28,x16
.global s5r16_lost_sign_ordered
s5r16_lost_sign_ordered:
 ldapr x16, [x7]
.global s5r16_lost_sign_done
s5r16_lost_sign_done:
 ret
.size s5r16_lost_sign,.-s5r16_lost_sign
.global s5r16_lost_route
.type s5r16_lost_route,%function
s5r16_lost_route:
.global s5r16_lost_route_add
s5r16_lost_route_add:
 add x7,x16,#7
.global s5r16_lost_route_eor
s5r16_lost_route_eor:
 eor x7,x7,x16
.global s5r16_lost_route_test
s5r16_lost_route_test:
 tbnz w7,#4,s5r16_lost_route_host
.global s5r16_lost_route_host
s5r16_lost_route_host:
 add x7,x28,x16
.global s5r16_lost_route_ordered
s5r16_lost_route_ordered:
 ldapr x16, [x7]
.global s5r16_lost_route_done
s5r16_lost_route_done:
 ret
.size s5r16_lost_route,.-s5r16_lost_route
.global s5r16_wrong_island
.type s5r16_wrong_island,%function
s5r16_wrong_island:
.global s5r16_wrong_island_add
s5r16_wrong_island_add:
 add x7,x16,#7
.global s5r16_wrong_island_eor
s5r16_wrong_island_eor:
 eor x7,x7,x16
.global s5r16_wrong_island_test
s5r16_wrong_island_test:
 tbnz w7,#4,s5r16_wrong_island_I
.global s5r16_wrong_island_host
s5r16_wrong_island_host:
 add x7,x28,x16
.global s5r16_wrong_island_ordered
s5r16_wrong_island_ordered:
 ldapr x16, [x7]
.global s5r16_wrong_island_done
s5r16_wrong_island_done:
 ret
.size s5r16_wrong_island,.-s5r16_wrong_island
.global s5r17_old
.type s5r17_old,%function
s5r17_old:
.global s5r17_old_add
s5r17_old_add:
 add x7,x16,#7
.global s5r17_old_eor
s5r17_old_eor:
 eor x7,x7,x16
.global s5r17_old_test
s5r17_old_test:
 tbz w7,#4,s5r17_old_host
.global s5r17_old_slow
s5r17_old_slow:
.global s5r17_old_plain
s5r17_old_plain:
 ldr x17, [x28,x16]
.global s5r17_old_fence
s5r17_old_fence:
 dmb ishld
.global s5r17_old_return
s5r17_old_return:
 b s5r17_old_done
.global s5r17_old_host
s5r17_old_host:
 add x7,x28,x16
.global s5r17_old_ordered
s5r17_old_ordered:
 ldapr x17, [x7]
.global s5r17_old_done
s5r17_old_done:
 ret
.size s5r17_old,.-s5r17_old
.global s5r17_new
.type s5r17_new,%function
s5r17_new:
.global s5r17_new_add
s5r17_new_add:
 add x7,x16,#7
.global s5r17_new_eor
s5r17_new_eor:
 eor x7,x7,x16
.global s5r17_new_test
s5r17_new_test:
 tbnz w7,#4,s5r17_new_slow
.global s5r17_new_host
s5r17_new_host:
 add x7,x28,x16
.global s5r17_new_ordered
s5r17_new_ordered:
 ldapr x17, [x7]
.global s5r17_new_done
s5r17_new_done:
 ret
.size s5r17_new,.-s5r17_new
.global s5r17_island
.type s5r17_island,%function
s5r17_island:
.global s5r17_island_add
s5r17_island_add:
 add x7,x16,#7
.global s5r17_island_eor
s5r17_island_eor:
 eor x7,x7,x16
.global s5r17_island_test
s5r17_island_test:
 tbnz w7,#4,s5r17_island_I
.global s5r17_island_host
s5r17_island_host:
 add x7,x28,x16
.global s5r17_island_ordered
s5r17_island_ordered:
 ldapr x17, [x7]
.global s5r17_island_done
s5r17_island_done:
 ret
.size s5r17_island,.-s5r17_island
.global s5r17_lost_fence
.type s5r17_lost_fence,%function
s5r17_lost_fence:
.global s5r17_lost_fence_add
s5r17_lost_fence_add:
 add x7,x16,#7
.global s5r17_lost_fence_eor
s5r17_lost_fence_eor:
 eor x7,x7,x16
.global s5r17_lost_fence_test
s5r17_lost_fence_test:
 tbnz w7,#4,s5r17_lost_fence_slow
.global s5r17_lost_fence_host
s5r17_lost_fence_host:
 add x7,x28,x16
.global s5r17_lost_fence_ordered
s5r17_lost_fence_ordered:
 ldapr x17, [x7]
.global s5r17_lost_fence_done
s5r17_lost_fence_done:
 ret
.size s5r17_lost_fence,.-s5r17_lost_fence
.global s5r17_wrong_cond
.type s5r17_wrong_cond,%function
s5r17_wrong_cond:
.global s5r17_wrong_cond_add
s5r17_wrong_cond_add:
 add x7,x16,#7
.global s5r17_wrong_cond_eor
s5r17_wrong_cond_eor:
 eor x7,x7,x16
.global s5r17_wrong_cond_test
s5r17_wrong_cond_test:
 tbz w7,#4,s5r17_wrong_cond_slow
.global s5r17_wrong_cond_host
s5r17_wrong_cond_host:
 add x7,x28,x16
.global s5r17_wrong_cond_ordered
s5r17_wrong_cond_ordered:
 ldapr x17, [x7]
.global s5r17_wrong_cond_done
s5r17_wrong_cond_done:
 ret
.size s5r17_wrong_cond,.-s5r17_wrong_cond
.global s5r17_lost_sign
.type s5r17_lost_sign,%function
s5r17_lost_sign:
.global s5r17_lost_sign_add
s5r17_lost_sign_add:
 add x7,x16,#7
.global s5r17_lost_sign_eor
s5r17_lost_sign_eor:
 eor x7,x7,x16
.global s5r17_lost_sign_test
s5r17_lost_sign_test:
 tbnz w7,#4,s5r17_lost_sign_slow
.global s5r17_lost_sign_host
s5r17_lost_sign_host:
 add x7,x28,x16
.global s5r17_lost_sign_ordered
s5r17_lost_sign_ordered:
 ldapr x17, [x7]
.global s5r17_lost_sign_done
s5r17_lost_sign_done:
 ret
.size s5r17_lost_sign,.-s5r17_lost_sign
.global s5r17_lost_route
.type s5r17_lost_route,%function
s5r17_lost_route:
.global s5r17_lost_route_add
s5r17_lost_route_add:
 add x7,x16,#7
.global s5r17_lost_route_eor
s5r17_lost_route_eor:
 eor x7,x7,x16
.global s5r17_lost_route_test
s5r17_lost_route_test:
 tbnz w7,#4,s5r17_lost_route_host
.global s5r17_lost_route_host
s5r17_lost_route_host:
 add x7,x28,x16
.global s5r17_lost_route_ordered
s5r17_lost_route_ordered:
 ldapr x17, [x7]
.global s5r17_lost_route_done
s5r17_lost_route_done:
 ret
.size s5r17_lost_route,.-s5r17_lost_route
.global s5r17_wrong_island
.type s5r17_wrong_island,%function
s5r17_wrong_island:
.global s5r17_wrong_island_add
s5r17_wrong_island_add:
 add x7,x16,#7
.global s5r17_wrong_island_eor
s5r17_wrong_island_eor:
 eor x7,x7,x16
.global s5r17_wrong_island_test
s5r17_wrong_island_test:
 tbnz w7,#4,s5r17_wrong_island_I
.global s5r17_wrong_island_host
s5r17_wrong_island_host:
 add x7,x28,x16
.global s5r17_wrong_island_ordered
s5r17_wrong_island_ordered:
 ldapr x17, [x7]
.global s5r17_wrong_island_done
s5r17_wrong_island_done:
 ret
.size s5r17_wrong_island,.-s5r17_wrong_island
.global s5r20_old
.type s5r20_old,%function
s5r20_old:
.global s5r20_old_add
s5r20_old_add:
 add x7,x16,#7
.global s5r20_old_eor
s5r20_old_eor:
 eor x7,x7,x16
.global s5r20_old_test
s5r20_old_test:
 tbz w7,#4,s5r20_old_host
.global s5r20_old_slow
s5r20_old_slow:
.global s5r20_old_plain
s5r20_old_plain:
 ldr x20, [x28,x16]
.global s5r20_old_fence
s5r20_old_fence:
 dmb ishld
.global s5r20_old_return
s5r20_old_return:
 b s5r20_old_done
.global s5r20_old_host
s5r20_old_host:
 add x7,x28,x16
.global s5r20_old_ordered
s5r20_old_ordered:
 ldapr x20, [x7]
.global s5r20_old_done
s5r20_old_done:
 ret
.size s5r20_old,.-s5r20_old
.global s5r20_new
.type s5r20_new,%function
s5r20_new:
.global s5r20_new_add
s5r20_new_add:
 add x7,x16,#7
.global s5r20_new_eor
s5r20_new_eor:
 eor x7,x7,x16
.global s5r20_new_test
s5r20_new_test:
 tbnz w7,#4,s5r20_new_slow
.global s5r20_new_host
s5r20_new_host:
 add x7,x28,x16
.global s5r20_new_ordered
s5r20_new_ordered:
 ldapr x20, [x7]
.global s5r20_new_done
s5r20_new_done:
 ret
.size s5r20_new,.-s5r20_new
.global s5r20_island
.type s5r20_island,%function
s5r20_island:
.global s5r20_island_add
s5r20_island_add:
 add x7,x16,#7
.global s5r20_island_eor
s5r20_island_eor:
 eor x7,x7,x16
.global s5r20_island_test
s5r20_island_test:
 tbnz w7,#4,s5r20_island_I
.global s5r20_island_host
s5r20_island_host:
 add x7,x28,x16
.global s5r20_island_ordered
s5r20_island_ordered:
 ldapr x20, [x7]
.global s5r20_island_done
s5r20_island_done:
 ret
.size s5r20_island,.-s5r20_island
.global s5r20_lost_fence
.type s5r20_lost_fence,%function
s5r20_lost_fence:
.global s5r20_lost_fence_add
s5r20_lost_fence_add:
 add x7,x16,#7
.global s5r20_lost_fence_eor
s5r20_lost_fence_eor:
 eor x7,x7,x16
.global s5r20_lost_fence_test
s5r20_lost_fence_test:
 tbnz w7,#4,s5r20_lost_fence_slow
.global s5r20_lost_fence_host
s5r20_lost_fence_host:
 add x7,x28,x16
.global s5r20_lost_fence_ordered
s5r20_lost_fence_ordered:
 ldapr x20, [x7]
.global s5r20_lost_fence_done
s5r20_lost_fence_done:
 ret
.size s5r20_lost_fence,.-s5r20_lost_fence
.global s5r20_wrong_cond
.type s5r20_wrong_cond,%function
s5r20_wrong_cond:
.global s5r20_wrong_cond_add
s5r20_wrong_cond_add:
 add x7,x16,#7
.global s5r20_wrong_cond_eor
s5r20_wrong_cond_eor:
 eor x7,x7,x16
.global s5r20_wrong_cond_test
s5r20_wrong_cond_test:
 tbz w7,#4,s5r20_wrong_cond_slow
.global s5r20_wrong_cond_host
s5r20_wrong_cond_host:
 add x7,x28,x16
.global s5r20_wrong_cond_ordered
s5r20_wrong_cond_ordered:
 ldapr x20, [x7]
.global s5r20_wrong_cond_done
s5r20_wrong_cond_done:
 ret
.size s5r20_wrong_cond,.-s5r20_wrong_cond
.global s5r20_lost_sign
.type s5r20_lost_sign,%function
s5r20_lost_sign:
.global s5r20_lost_sign_add
s5r20_lost_sign_add:
 add x7,x16,#7
.global s5r20_lost_sign_eor
s5r20_lost_sign_eor:
 eor x7,x7,x16
.global s5r20_lost_sign_test
s5r20_lost_sign_test:
 tbnz w7,#4,s5r20_lost_sign_slow
.global s5r20_lost_sign_host
s5r20_lost_sign_host:
 add x7,x28,x16
.global s5r20_lost_sign_ordered
s5r20_lost_sign_ordered:
 ldapr x20, [x7]
.global s5r20_lost_sign_done
s5r20_lost_sign_done:
 ret
.size s5r20_lost_sign,.-s5r20_lost_sign
.global s5r20_lost_route
.type s5r20_lost_route,%function
s5r20_lost_route:
.global s5r20_lost_route_add
s5r20_lost_route_add:
 add x7,x16,#7
.global s5r20_lost_route_eor
s5r20_lost_route_eor:
 eor x7,x7,x16
.global s5r20_lost_route_test
s5r20_lost_route_test:
 tbnz w7,#4,s5r20_lost_route_host
.global s5r20_lost_route_host
s5r20_lost_route_host:
 add x7,x28,x16
.global s5r20_lost_route_ordered
s5r20_lost_route_ordered:
 ldapr x20, [x7]
.global s5r20_lost_route_done
s5r20_lost_route_done:
 ret
.size s5r20_lost_route,.-s5r20_lost_route
.global s5r20_wrong_island
.type s5r20_wrong_island,%function
s5r20_wrong_island:
.global s5r20_wrong_island_add
s5r20_wrong_island_add:
 add x7,x16,#7
.global s5r20_wrong_island_eor
s5r20_wrong_island_eor:
 eor x7,x7,x16
.global s5r20_wrong_island_test
s5r20_wrong_island_test:
 tbnz w7,#4,s5r20_wrong_island_I
.global s5r20_wrong_island_host
s5r20_wrong_island_host:
 add x7,x28,x16
.global s5r20_wrong_island_ordered
s5r20_wrong_island_ordered:
 ldapr x20, [x7]
.global s5r20_wrong_island_done
s5r20_wrong_island_done:
 ret
.size s5r20_wrong_island,.-s5r20_wrong_island
.global s6r14_old
.type s6r14_old,%function
s6r14_old:
.global s6r14_old_add
s6r14_old_add:
 add x7,x16,#1
.global s6r14_old_eor
s6r14_old_eor:
 eor x7,x7,x16
.global s6r14_old_test
s6r14_old_test:
 tbz w7,#4,s6r14_old_host
.global s6r14_old_slow
s6r14_old_slow:
.global s6r14_old_fence
s6r14_old_fence:
 dmb ish
.global s6r14_old_plain
s6r14_old_plain:
 strh w14, [x28,x16]
.global s6r14_old_return
s6r14_old_return:
 b s6r14_old_done
.global s6r14_old_host
s6r14_old_host:
 add x7,x28,x16
.global s6r14_old_ordered
s6r14_old_ordered:
 stlrh w14, [x7]
.global s6r14_old_done
s6r14_old_done:
 ret
.size s6r14_old,.-s6r14_old
.global s6r14_new
.type s6r14_new,%function
s6r14_new:
.global s6r14_new_add
s6r14_new_add:
 add x7,x16,#1
.global s6r14_new_eor
s6r14_new_eor:
 eor x7,x7,x16
.global s6r14_new_test
s6r14_new_test:
 tbnz w7,#4,s6r14_new_slow
.global s6r14_new_host
s6r14_new_host:
 add x7,x28,x16
.global s6r14_new_ordered
s6r14_new_ordered:
 stlrh w14, [x7]
.global s6r14_new_done
s6r14_new_done:
 ret
.size s6r14_new,.-s6r14_new
.global s6r14_island
.type s6r14_island,%function
s6r14_island:
.global s6r14_island_add
s6r14_island_add:
 add x7,x16,#1
.global s6r14_island_eor
s6r14_island_eor:
 eor x7,x7,x16
.global s6r14_island_test
s6r14_island_test:
 tbnz w7,#4,s6r14_island_I
.global s6r14_island_host
s6r14_island_host:
 add x7,x28,x16
.global s6r14_island_ordered
s6r14_island_ordered:
 stlrh w14, [x7]
.global s6r14_island_done
s6r14_island_done:
 ret
.size s6r14_island,.-s6r14_island
.global s6r14_lost_fence
.type s6r14_lost_fence,%function
s6r14_lost_fence:
.global s6r14_lost_fence_add
s6r14_lost_fence_add:
 add x7,x16,#1
.global s6r14_lost_fence_eor
s6r14_lost_fence_eor:
 eor x7,x7,x16
.global s6r14_lost_fence_test
s6r14_lost_fence_test:
 tbnz w7,#4,s6r14_lost_fence_slow
.global s6r14_lost_fence_host
s6r14_lost_fence_host:
 add x7,x28,x16
.global s6r14_lost_fence_ordered
s6r14_lost_fence_ordered:
 stlrh w14, [x7]
.global s6r14_lost_fence_done
s6r14_lost_fence_done:
 ret
.size s6r14_lost_fence,.-s6r14_lost_fence
.global s6r14_wrong_cond
.type s6r14_wrong_cond,%function
s6r14_wrong_cond:
.global s6r14_wrong_cond_add
s6r14_wrong_cond_add:
 add x7,x16,#1
.global s6r14_wrong_cond_eor
s6r14_wrong_cond_eor:
 eor x7,x7,x16
.global s6r14_wrong_cond_test
s6r14_wrong_cond_test:
 tbz w7,#4,s6r14_wrong_cond_slow
.global s6r14_wrong_cond_host
s6r14_wrong_cond_host:
 add x7,x28,x16
.global s6r14_wrong_cond_ordered
s6r14_wrong_cond_ordered:
 stlrh w14, [x7]
.global s6r14_wrong_cond_done
s6r14_wrong_cond_done:
 ret
.size s6r14_wrong_cond,.-s6r14_wrong_cond
.global s6r14_lost_sign
.type s6r14_lost_sign,%function
s6r14_lost_sign:
.global s6r14_lost_sign_add
s6r14_lost_sign_add:
 add x7,x16,#1
.global s6r14_lost_sign_eor
s6r14_lost_sign_eor:
 eor x7,x7,x16
.global s6r14_lost_sign_test
s6r14_lost_sign_test:
 tbnz w7,#4,s6r14_lost_sign_slow
.global s6r14_lost_sign_host
s6r14_lost_sign_host:
 add x7,x28,x16
.global s6r14_lost_sign_ordered
s6r14_lost_sign_ordered:
 stlrh w14, [x7]
.global s6r14_lost_sign_done
s6r14_lost_sign_done:
 ret
.size s6r14_lost_sign,.-s6r14_lost_sign
.global s6r14_lost_route
.type s6r14_lost_route,%function
s6r14_lost_route:
.global s6r14_lost_route_add
s6r14_lost_route_add:
 add x7,x16,#1
.global s6r14_lost_route_eor
s6r14_lost_route_eor:
 eor x7,x7,x16
.global s6r14_lost_route_test
s6r14_lost_route_test:
 tbnz w7,#4,s6r14_lost_route_host
.global s6r14_lost_route_host
s6r14_lost_route_host:
 add x7,x28,x16
.global s6r14_lost_route_ordered
s6r14_lost_route_ordered:
 stlrh w14, [x7]
.global s6r14_lost_route_done
s6r14_lost_route_done:
 ret
.size s6r14_lost_route,.-s6r14_lost_route
.global s6r14_wrong_island
.type s6r14_wrong_island,%function
s6r14_wrong_island:
.global s6r14_wrong_island_add
s6r14_wrong_island_add:
 add x7,x16,#1
.global s6r14_wrong_island_eor
s6r14_wrong_island_eor:
 eor x7,x7,x16
.global s6r14_wrong_island_test
s6r14_wrong_island_test:
 tbnz w7,#4,s6r14_wrong_island_I
.global s6r14_wrong_island_host
s6r14_wrong_island_host:
 add x7,x28,x16
.global s6r14_wrong_island_ordered
s6r14_wrong_island_ordered:
 stlrh w14, [x7]
.global s6r14_wrong_island_done
s6r14_wrong_island_done:
 ret
.size s6r14_wrong_island,.-s6r14_wrong_island
.global s6r16_old
.type s6r16_old,%function
s6r16_old:
.global s6r16_old_add
s6r16_old_add:
 add x7,x16,#1
.global s6r16_old_eor
s6r16_old_eor:
 eor x7,x7,x16
.global s6r16_old_test
s6r16_old_test:
 tbz w7,#4,s6r16_old_host
.global s6r16_old_slow
s6r16_old_slow:
.global s6r16_old_fence
s6r16_old_fence:
 dmb ish
.global s6r16_old_plain
s6r16_old_plain:
 strh w16, [x28,x16]
.global s6r16_old_return
s6r16_old_return:
 b s6r16_old_done
.global s6r16_old_host
s6r16_old_host:
 add x7,x28,x16
.global s6r16_old_ordered
s6r16_old_ordered:
 stlrh w16, [x7]
.global s6r16_old_done
s6r16_old_done:
 ret
.size s6r16_old,.-s6r16_old
.global s6r16_new
.type s6r16_new,%function
s6r16_new:
.global s6r16_new_add
s6r16_new_add:
 add x7,x16,#1
.global s6r16_new_eor
s6r16_new_eor:
 eor x7,x7,x16
.global s6r16_new_test
s6r16_new_test:
 tbnz w7,#4,s6r16_new_slow
.global s6r16_new_host
s6r16_new_host:
 add x7,x28,x16
.global s6r16_new_ordered
s6r16_new_ordered:
 stlrh w16, [x7]
.global s6r16_new_done
s6r16_new_done:
 ret
.size s6r16_new,.-s6r16_new
.global s6r16_island
.type s6r16_island,%function
s6r16_island:
.global s6r16_island_add
s6r16_island_add:
 add x7,x16,#1
.global s6r16_island_eor
s6r16_island_eor:
 eor x7,x7,x16
.global s6r16_island_test
s6r16_island_test:
 tbnz w7,#4,s6r16_island_I
.global s6r16_island_host
s6r16_island_host:
 add x7,x28,x16
.global s6r16_island_ordered
s6r16_island_ordered:
 stlrh w16, [x7]
.global s6r16_island_done
s6r16_island_done:
 ret
.size s6r16_island,.-s6r16_island
.global s6r16_lost_fence
.type s6r16_lost_fence,%function
s6r16_lost_fence:
.global s6r16_lost_fence_add
s6r16_lost_fence_add:
 add x7,x16,#1
.global s6r16_lost_fence_eor
s6r16_lost_fence_eor:
 eor x7,x7,x16
.global s6r16_lost_fence_test
s6r16_lost_fence_test:
 tbnz w7,#4,s6r16_lost_fence_slow
.global s6r16_lost_fence_host
s6r16_lost_fence_host:
 add x7,x28,x16
.global s6r16_lost_fence_ordered
s6r16_lost_fence_ordered:
 stlrh w16, [x7]
.global s6r16_lost_fence_done
s6r16_lost_fence_done:
 ret
.size s6r16_lost_fence,.-s6r16_lost_fence
.global s6r16_wrong_cond
.type s6r16_wrong_cond,%function
s6r16_wrong_cond:
.global s6r16_wrong_cond_add
s6r16_wrong_cond_add:
 add x7,x16,#1
.global s6r16_wrong_cond_eor
s6r16_wrong_cond_eor:
 eor x7,x7,x16
.global s6r16_wrong_cond_test
s6r16_wrong_cond_test:
 tbz w7,#4,s6r16_wrong_cond_slow
.global s6r16_wrong_cond_host
s6r16_wrong_cond_host:
 add x7,x28,x16
.global s6r16_wrong_cond_ordered
s6r16_wrong_cond_ordered:
 stlrh w16, [x7]
.global s6r16_wrong_cond_done
s6r16_wrong_cond_done:
 ret
.size s6r16_wrong_cond,.-s6r16_wrong_cond
.global s6r16_lost_sign
.type s6r16_lost_sign,%function
s6r16_lost_sign:
.global s6r16_lost_sign_add
s6r16_lost_sign_add:
 add x7,x16,#1
.global s6r16_lost_sign_eor
s6r16_lost_sign_eor:
 eor x7,x7,x16
.global s6r16_lost_sign_test
s6r16_lost_sign_test:
 tbnz w7,#4,s6r16_lost_sign_slow
.global s6r16_lost_sign_host
s6r16_lost_sign_host:
 add x7,x28,x16
.global s6r16_lost_sign_ordered
s6r16_lost_sign_ordered:
 stlrh w16, [x7]
.global s6r16_lost_sign_done
s6r16_lost_sign_done:
 ret
.size s6r16_lost_sign,.-s6r16_lost_sign
.global s6r16_lost_route
.type s6r16_lost_route,%function
s6r16_lost_route:
.global s6r16_lost_route_add
s6r16_lost_route_add:
 add x7,x16,#1
.global s6r16_lost_route_eor
s6r16_lost_route_eor:
 eor x7,x7,x16
.global s6r16_lost_route_test
s6r16_lost_route_test:
 tbnz w7,#4,s6r16_lost_route_host
.global s6r16_lost_route_host
s6r16_lost_route_host:
 add x7,x28,x16
.global s6r16_lost_route_ordered
s6r16_lost_route_ordered:
 stlrh w16, [x7]
.global s6r16_lost_route_done
s6r16_lost_route_done:
 ret
.size s6r16_lost_route,.-s6r16_lost_route
.global s6r16_wrong_island
.type s6r16_wrong_island,%function
s6r16_wrong_island:
.global s6r16_wrong_island_add
s6r16_wrong_island_add:
 add x7,x16,#1
.global s6r16_wrong_island_eor
s6r16_wrong_island_eor:
 eor x7,x7,x16
.global s6r16_wrong_island_test
s6r16_wrong_island_test:
 tbnz w7,#4,s6r16_wrong_island_I
.global s6r16_wrong_island_host
s6r16_wrong_island_host:
 add x7,x28,x16
.global s6r16_wrong_island_ordered
s6r16_wrong_island_ordered:
 stlrh w16, [x7]
.global s6r16_wrong_island_done
s6r16_wrong_island_done:
 ret
.size s6r16_wrong_island,.-s6r16_wrong_island
.global s6r17_old
.type s6r17_old,%function
s6r17_old:
.global s6r17_old_add
s6r17_old_add:
 add x7,x16,#1
.global s6r17_old_eor
s6r17_old_eor:
 eor x7,x7,x16
.global s6r17_old_test
s6r17_old_test:
 tbz w7,#4,s6r17_old_host
.global s6r17_old_slow
s6r17_old_slow:
.global s6r17_old_fence
s6r17_old_fence:
 dmb ish
.global s6r17_old_plain
s6r17_old_plain:
 strh w17, [x28,x16]
.global s6r17_old_return
s6r17_old_return:
 b s6r17_old_done
.global s6r17_old_host
s6r17_old_host:
 add x7,x28,x16
.global s6r17_old_ordered
s6r17_old_ordered:
 stlrh w17, [x7]
.global s6r17_old_done
s6r17_old_done:
 ret
.size s6r17_old,.-s6r17_old
.global s6r17_new
.type s6r17_new,%function
s6r17_new:
.global s6r17_new_add
s6r17_new_add:
 add x7,x16,#1
.global s6r17_new_eor
s6r17_new_eor:
 eor x7,x7,x16
.global s6r17_new_test
s6r17_new_test:
 tbnz w7,#4,s6r17_new_slow
.global s6r17_new_host
s6r17_new_host:
 add x7,x28,x16
.global s6r17_new_ordered
s6r17_new_ordered:
 stlrh w17, [x7]
.global s6r17_new_done
s6r17_new_done:
 ret
.size s6r17_new,.-s6r17_new
.global s6r17_island
.type s6r17_island,%function
s6r17_island:
.global s6r17_island_add
s6r17_island_add:
 add x7,x16,#1
.global s6r17_island_eor
s6r17_island_eor:
 eor x7,x7,x16
.global s6r17_island_test
s6r17_island_test:
 tbnz w7,#4,s6r17_island_I
.global s6r17_island_host
s6r17_island_host:
 add x7,x28,x16
.global s6r17_island_ordered
s6r17_island_ordered:
 stlrh w17, [x7]
.global s6r17_island_done
s6r17_island_done:
 ret
.size s6r17_island,.-s6r17_island
.global s6r17_lost_fence
.type s6r17_lost_fence,%function
s6r17_lost_fence:
.global s6r17_lost_fence_add
s6r17_lost_fence_add:
 add x7,x16,#1
.global s6r17_lost_fence_eor
s6r17_lost_fence_eor:
 eor x7,x7,x16
.global s6r17_lost_fence_test
s6r17_lost_fence_test:
 tbnz w7,#4,s6r17_lost_fence_slow
.global s6r17_lost_fence_host
s6r17_lost_fence_host:
 add x7,x28,x16
.global s6r17_lost_fence_ordered
s6r17_lost_fence_ordered:
 stlrh w17, [x7]
.global s6r17_lost_fence_done
s6r17_lost_fence_done:
 ret
.size s6r17_lost_fence,.-s6r17_lost_fence
.global s6r17_wrong_cond
.type s6r17_wrong_cond,%function
s6r17_wrong_cond:
.global s6r17_wrong_cond_add
s6r17_wrong_cond_add:
 add x7,x16,#1
.global s6r17_wrong_cond_eor
s6r17_wrong_cond_eor:
 eor x7,x7,x16
.global s6r17_wrong_cond_test
s6r17_wrong_cond_test:
 tbz w7,#4,s6r17_wrong_cond_slow
.global s6r17_wrong_cond_host
s6r17_wrong_cond_host:
 add x7,x28,x16
.global s6r17_wrong_cond_ordered
s6r17_wrong_cond_ordered:
 stlrh w17, [x7]
.global s6r17_wrong_cond_done
s6r17_wrong_cond_done:
 ret
.size s6r17_wrong_cond,.-s6r17_wrong_cond
.global s6r17_lost_sign
.type s6r17_lost_sign,%function
s6r17_lost_sign:
.global s6r17_lost_sign_add
s6r17_lost_sign_add:
 add x7,x16,#1
.global s6r17_lost_sign_eor
s6r17_lost_sign_eor:
 eor x7,x7,x16
.global s6r17_lost_sign_test
s6r17_lost_sign_test:
 tbnz w7,#4,s6r17_lost_sign_slow
.global s6r17_lost_sign_host
s6r17_lost_sign_host:
 add x7,x28,x16
.global s6r17_lost_sign_ordered
s6r17_lost_sign_ordered:
 stlrh w17, [x7]
.global s6r17_lost_sign_done
s6r17_lost_sign_done:
 ret
.size s6r17_lost_sign,.-s6r17_lost_sign
.global s6r17_lost_route
.type s6r17_lost_route,%function
s6r17_lost_route:
.global s6r17_lost_route_add
s6r17_lost_route_add:
 add x7,x16,#1
.global s6r17_lost_route_eor
s6r17_lost_route_eor:
 eor x7,x7,x16
.global s6r17_lost_route_test
s6r17_lost_route_test:
 tbnz w7,#4,s6r17_lost_route_host
.global s6r17_lost_route_host
s6r17_lost_route_host:
 add x7,x28,x16
.global s6r17_lost_route_ordered
s6r17_lost_route_ordered:
 stlrh w17, [x7]
.global s6r17_lost_route_done
s6r17_lost_route_done:
 ret
.size s6r17_lost_route,.-s6r17_lost_route
.global s6r17_wrong_island
.type s6r17_wrong_island,%function
s6r17_wrong_island:
.global s6r17_wrong_island_add
s6r17_wrong_island_add:
 add x7,x16,#1
.global s6r17_wrong_island_eor
s6r17_wrong_island_eor:
 eor x7,x7,x16
.global s6r17_wrong_island_test
s6r17_wrong_island_test:
 tbnz w7,#4,s6r17_wrong_island_I
.global s6r17_wrong_island_host
s6r17_wrong_island_host:
 add x7,x28,x16
.global s6r17_wrong_island_ordered
s6r17_wrong_island_ordered:
 stlrh w17, [x7]
.global s6r17_wrong_island_done
s6r17_wrong_island_done:
 ret
.size s6r17_wrong_island,.-s6r17_wrong_island
.global s6r20_old
.type s6r20_old,%function
s6r20_old:
.global s6r20_old_add
s6r20_old_add:
 add x7,x16,#1
.global s6r20_old_eor
s6r20_old_eor:
 eor x7,x7,x16
.global s6r20_old_test
s6r20_old_test:
 tbz w7,#4,s6r20_old_host
.global s6r20_old_slow
s6r20_old_slow:
.global s6r20_old_fence
s6r20_old_fence:
 dmb ish
.global s6r20_old_plain
s6r20_old_plain:
 strh w20, [x28,x16]
.global s6r20_old_return
s6r20_old_return:
 b s6r20_old_done
.global s6r20_old_host
s6r20_old_host:
 add x7,x28,x16
.global s6r20_old_ordered
s6r20_old_ordered:
 stlrh w20, [x7]
.global s6r20_old_done
s6r20_old_done:
 ret
.size s6r20_old,.-s6r20_old
.global s6r20_new
.type s6r20_new,%function
s6r20_new:
.global s6r20_new_add
s6r20_new_add:
 add x7,x16,#1
.global s6r20_new_eor
s6r20_new_eor:
 eor x7,x7,x16
.global s6r20_new_test
s6r20_new_test:
 tbnz w7,#4,s6r20_new_slow
.global s6r20_new_host
s6r20_new_host:
 add x7,x28,x16
.global s6r20_new_ordered
s6r20_new_ordered:
 stlrh w20, [x7]
.global s6r20_new_done
s6r20_new_done:
 ret
.size s6r20_new,.-s6r20_new
.global s6r20_island
.type s6r20_island,%function
s6r20_island:
.global s6r20_island_add
s6r20_island_add:
 add x7,x16,#1
.global s6r20_island_eor
s6r20_island_eor:
 eor x7,x7,x16
.global s6r20_island_test
s6r20_island_test:
 tbnz w7,#4,s6r20_island_I
.global s6r20_island_host
s6r20_island_host:
 add x7,x28,x16
.global s6r20_island_ordered
s6r20_island_ordered:
 stlrh w20, [x7]
.global s6r20_island_done
s6r20_island_done:
 ret
.size s6r20_island,.-s6r20_island
.global s6r20_lost_fence
.type s6r20_lost_fence,%function
s6r20_lost_fence:
.global s6r20_lost_fence_add
s6r20_lost_fence_add:
 add x7,x16,#1
.global s6r20_lost_fence_eor
s6r20_lost_fence_eor:
 eor x7,x7,x16
.global s6r20_lost_fence_test
s6r20_lost_fence_test:
 tbnz w7,#4,s6r20_lost_fence_slow
.global s6r20_lost_fence_host
s6r20_lost_fence_host:
 add x7,x28,x16
.global s6r20_lost_fence_ordered
s6r20_lost_fence_ordered:
 stlrh w20, [x7]
.global s6r20_lost_fence_done
s6r20_lost_fence_done:
 ret
.size s6r20_lost_fence,.-s6r20_lost_fence
.global s6r20_wrong_cond
.type s6r20_wrong_cond,%function
s6r20_wrong_cond:
.global s6r20_wrong_cond_add
s6r20_wrong_cond_add:
 add x7,x16,#1
.global s6r20_wrong_cond_eor
s6r20_wrong_cond_eor:
 eor x7,x7,x16
.global s6r20_wrong_cond_test
s6r20_wrong_cond_test:
 tbz w7,#4,s6r20_wrong_cond_slow
.global s6r20_wrong_cond_host
s6r20_wrong_cond_host:
 add x7,x28,x16
.global s6r20_wrong_cond_ordered
s6r20_wrong_cond_ordered:
 stlrh w20, [x7]
.global s6r20_wrong_cond_done
s6r20_wrong_cond_done:
 ret
.size s6r20_wrong_cond,.-s6r20_wrong_cond
.global s6r20_lost_sign
.type s6r20_lost_sign,%function
s6r20_lost_sign:
.global s6r20_lost_sign_add
s6r20_lost_sign_add:
 add x7,x16,#1
.global s6r20_lost_sign_eor
s6r20_lost_sign_eor:
 eor x7,x7,x16
.global s6r20_lost_sign_test
s6r20_lost_sign_test:
 tbnz w7,#4,s6r20_lost_sign_slow
.global s6r20_lost_sign_host
s6r20_lost_sign_host:
 add x7,x28,x16
.global s6r20_lost_sign_ordered
s6r20_lost_sign_ordered:
 stlrh w20, [x7]
.global s6r20_lost_sign_done
s6r20_lost_sign_done:
 ret
.size s6r20_lost_sign,.-s6r20_lost_sign
.global s6r20_lost_route
.type s6r20_lost_route,%function
s6r20_lost_route:
.global s6r20_lost_route_add
s6r20_lost_route_add:
 add x7,x16,#1
.global s6r20_lost_route_eor
s6r20_lost_route_eor:
 eor x7,x7,x16
.global s6r20_lost_route_test
s6r20_lost_route_test:
 tbnz w7,#4,s6r20_lost_route_host
.global s6r20_lost_route_host
s6r20_lost_route_host:
 add x7,x28,x16
.global s6r20_lost_route_ordered
s6r20_lost_route_ordered:
 stlrh w20, [x7]
.global s6r20_lost_route_done
s6r20_lost_route_done:
 ret
.size s6r20_lost_route,.-s6r20_lost_route
.global s6r20_wrong_island
.type s6r20_wrong_island,%function
s6r20_wrong_island:
.global s6r20_wrong_island_add
s6r20_wrong_island_add:
 add x7,x16,#1
.global s6r20_wrong_island_eor
s6r20_wrong_island_eor:
 eor x7,x7,x16
.global s6r20_wrong_island_test
s6r20_wrong_island_test:
 tbnz w7,#4,s6r20_wrong_island_I
.global s6r20_wrong_island_host
s6r20_wrong_island_host:
 add x7,x28,x16
.global s6r20_wrong_island_ordered
s6r20_wrong_island_ordered:
 stlrh w20, [x7]
.global s6r20_wrong_island_done
s6r20_wrong_island_done:
 ret
.size s6r20_wrong_island,.-s6r20_wrong_island
.global s7r14_old
.type s7r14_old,%function
s7r14_old:
.global s7r14_old_add
s7r14_old_add:
 add x7,x16,#3
.global s7r14_old_eor
s7r14_old_eor:
 eor x7,x7,x16
.global s7r14_old_test
s7r14_old_test:
 tbz w7,#4,s7r14_old_host
.global s7r14_old_slow
s7r14_old_slow:
.global s7r14_old_fence
s7r14_old_fence:
 dmb ish
.global s7r14_old_plain
s7r14_old_plain:
 str w14, [x28,x16]
.global s7r14_old_return
s7r14_old_return:
 b s7r14_old_done
.global s7r14_old_host
s7r14_old_host:
 add x7,x28,x16
.global s7r14_old_ordered
s7r14_old_ordered:
 stlr w14, [x7]
.global s7r14_old_done
s7r14_old_done:
 ret
.size s7r14_old,.-s7r14_old
.global s7r14_new
.type s7r14_new,%function
s7r14_new:
.global s7r14_new_add
s7r14_new_add:
 add x7,x16,#3
.global s7r14_new_eor
s7r14_new_eor:
 eor x7,x7,x16
.global s7r14_new_test
s7r14_new_test:
 tbnz w7,#4,s7r14_new_slow
.global s7r14_new_host
s7r14_new_host:
 add x7,x28,x16
.global s7r14_new_ordered
s7r14_new_ordered:
 stlr w14, [x7]
.global s7r14_new_done
s7r14_new_done:
 ret
.size s7r14_new,.-s7r14_new
.global s7r14_island
.type s7r14_island,%function
s7r14_island:
.global s7r14_island_add
s7r14_island_add:
 add x7,x16,#3
.global s7r14_island_eor
s7r14_island_eor:
 eor x7,x7,x16
.global s7r14_island_test
s7r14_island_test:
 tbnz w7,#4,s7r14_island_I
.global s7r14_island_host
s7r14_island_host:
 add x7,x28,x16
.global s7r14_island_ordered
s7r14_island_ordered:
 stlr w14, [x7]
.global s7r14_island_done
s7r14_island_done:
 ret
.size s7r14_island,.-s7r14_island
.global s7r14_lost_fence
.type s7r14_lost_fence,%function
s7r14_lost_fence:
.global s7r14_lost_fence_add
s7r14_lost_fence_add:
 add x7,x16,#3
.global s7r14_lost_fence_eor
s7r14_lost_fence_eor:
 eor x7,x7,x16
.global s7r14_lost_fence_test
s7r14_lost_fence_test:
 tbnz w7,#4,s7r14_lost_fence_slow
.global s7r14_lost_fence_host
s7r14_lost_fence_host:
 add x7,x28,x16
.global s7r14_lost_fence_ordered
s7r14_lost_fence_ordered:
 stlr w14, [x7]
.global s7r14_lost_fence_done
s7r14_lost_fence_done:
 ret
.size s7r14_lost_fence,.-s7r14_lost_fence
.global s7r14_wrong_cond
.type s7r14_wrong_cond,%function
s7r14_wrong_cond:
.global s7r14_wrong_cond_add
s7r14_wrong_cond_add:
 add x7,x16,#3
.global s7r14_wrong_cond_eor
s7r14_wrong_cond_eor:
 eor x7,x7,x16
.global s7r14_wrong_cond_test
s7r14_wrong_cond_test:
 tbz w7,#4,s7r14_wrong_cond_slow
.global s7r14_wrong_cond_host
s7r14_wrong_cond_host:
 add x7,x28,x16
.global s7r14_wrong_cond_ordered
s7r14_wrong_cond_ordered:
 stlr w14, [x7]
.global s7r14_wrong_cond_done
s7r14_wrong_cond_done:
 ret
.size s7r14_wrong_cond,.-s7r14_wrong_cond
.global s7r14_lost_sign
.type s7r14_lost_sign,%function
s7r14_lost_sign:
.global s7r14_lost_sign_add
s7r14_lost_sign_add:
 add x7,x16,#3
.global s7r14_lost_sign_eor
s7r14_lost_sign_eor:
 eor x7,x7,x16
.global s7r14_lost_sign_test
s7r14_lost_sign_test:
 tbnz w7,#4,s7r14_lost_sign_slow
.global s7r14_lost_sign_host
s7r14_lost_sign_host:
 add x7,x28,x16
.global s7r14_lost_sign_ordered
s7r14_lost_sign_ordered:
 stlr w14, [x7]
.global s7r14_lost_sign_done
s7r14_lost_sign_done:
 ret
.size s7r14_lost_sign,.-s7r14_lost_sign
.global s7r14_lost_route
.type s7r14_lost_route,%function
s7r14_lost_route:
.global s7r14_lost_route_add
s7r14_lost_route_add:
 add x7,x16,#3
.global s7r14_lost_route_eor
s7r14_lost_route_eor:
 eor x7,x7,x16
.global s7r14_lost_route_test
s7r14_lost_route_test:
 tbnz w7,#4,s7r14_lost_route_host
.global s7r14_lost_route_host
s7r14_lost_route_host:
 add x7,x28,x16
.global s7r14_lost_route_ordered
s7r14_lost_route_ordered:
 stlr w14, [x7]
.global s7r14_lost_route_done
s7r14_lost_route_done:
 ret
.size s7r14_lost_route,.-s7r14_lost_route
.global s7r14_wrong_island
.type s7r14_wrong_island,%function
s7r14_wrong_island:
.global s7r14_wrong_island_add
s7r14_wrong_island_add:
 add x7,x16,#3
.global s7r14_wrong_island_eor
s7r14_wrong_island_eor:
 eor x7,x7,x16
.global s7r14_wrong_island_test
s7r14_wrong_island_test:
 tbnz w7,#4,s7r14_wrong_island_I
.global s7r14_wrong_island_host
s7r14_wrong_island_host:
 add x7,x28,x16
.global s7r14_wrong_island_ordered
s7r14_wrong_island_ordered:
 stlr w14, [x7]
.global s7r14_wrong_island_done
s7r14_wrong_island_done:
 ret
.size s7r14_wrong_island,.-s7r14_wrong_island
.global s7r16_old
.type s7r16_old,%function
s7r16_old:
.global s7r16_old_add
s7r16_old_add:
 add x7,x16,#3
.global s7r16_old_eor
s7r16_old_eor:
 eor x7,x7,x16
.global s7r16_old_test
s7r16_old_test:
 tbz w7,#4,s7r16_old_host
.global s7r16_old_slow
s7r16_old_slow:
.global s7r16_old_fence
s7r16_old_fence:
 dmb ish
.global s7r16_old_plain
s7r16_old_plain:
 str w16, [x28,x16]
.global s7r16_old_return
s7r16_old_return:
 b s7r16_old_done
.global s7r16_old_host
s7r16_old_host:
 add x7,x28,x16
.global s7r16_old_ordered
s7r16_old_ordered:
 stlr w16, [x7]
.global s7r16_old_done
s7r16_old_done:
 ret
.size s7r16_old,.-s7r16_old
.global s7r16_new
.type s7r16_new,%function
s7r16_new:
.global s7r16_new_add
s7r16_new_add:
 add x7,x16,#3
.global s7r16_new_eor
s7r16_new_eor:
 eor x7,x7,x16
.global s7r16_new_test
s7r16_new_test:
 tbnz w7,#4,s7r16_new_slow
.global s7r16_new_host
s7r16_new_host:
 add x7,x28,x16
.global s7r16_new_ordered
s7r16_new_ordered:
 stlr w16, [x7]
.global s7r16_new_done
s7r16_new_done:
 ret
.size s7r16_new,.-s7r16_new
.global s7r16_island
.type s7r16_island,%function
s7r16_island:
.global s7r16_island_add
s7r16_island_add:
 add x7,x16,#3
.global s7r16_island_eor
s7r16_island_eor:
 eor x7,x7,x16
.global s7r16_island_test
s7r16_island_test:
 tbnz w7,#4,s7r16_island_I
.global s7r16_island_host
s7r16_island_host:
 add x7,x28,x16
.global s7r16_island_ordered
s7r16_island_ordered:
 stlr w16, [x7]
.global s7r16_island_done
s7r16_island_done:
 ret
.size s7r16_island,.-s7r16_island
.global s7r16_lost_fence
.type s7r16_lost_fence,%function
s7r16_lost_fence:
.global s7r16_lost_fence_add
s7r16_lost_fence_add:
 add x7,x16,#3
.global s7r16_lost_fence_eor
s7r16_lost_fence_eor:
 eor x7,x7,x16
.global s7r16_lost_fence_test
s7r16_lost_fence_test:
 tbnz w7,#4,s7r16_lost_fence_slow
.global s7r16_lost_fence_host
s7r16_lost_fence_host:
 add x7,x28,x16
.global s7r16_lost_fence_ordered
s7r16_lost_fence_ordered:
 stlr w16, [x7]
.global s7r16_lost_fence_done
s7r16_lost_fence_done:
 ret
.size s7r16_lost_fence,.-s7r16_lost_fence
.global s7r16_wrong_cond
.type s7r16_wrong_cond,%function
s7r16_wrong_cond:
.global s7r16_wrong_cond_add
s7r16_wrong_cond_add:
 add x7,x16,#3
.global s7r16_wrong_cond_eor
s7r16_wrong_cond_eor:
 eor x7,x7,x16
.global s7r16_wrong_cond_test
s7r16_wrong_cond_test:
 tbz w7,#4,s7r16_wrong_cond_slow
.global s7r16_wrong_cond_host
s7r16_wrong_cond_host:
 add x7,x28,x16
.global s7r16_wrong_cond_ordered
s7r16_wrong_cond_ordered:
 stlr w16, [x7]
.global s7r16_wrong_cond_done
s7r16_wrong_cond_done:
 ret
.size s7r16_wrong_cond,.-s7r16_wrong_cond
.global s7r16_lost_sign
.type s7r16_lost_sign,%function
s7r16_lost_sign:
.global s7r16_lost_sign_add
s7r16_lost_sign_add:
 add x7,x16,#3
.global s7r16_lost_sign_eor
s7r16_lost_sign_eor:
 eor x7,x7,x16
.global s7r16_lost_sign_test
s7r16_lost_sign_test:
 tbnz w7,#4,s7r16_lost_sign_slow
.global s7r16_lost_sign_host
s7r16_lost_sign_host:
 add x7,x28,x16
.global s7r16_lost_sign_ordered
s7r16_lost_sign_ordered:
 stlr w16, [x7]
.global s7r16_lost_sign_done
s7r16_lost_sign_done:
 ret
.size s7r16_lost_sign,.-s7r16_lost_sign
.global s7r16_lost_route
.type s7r16_lost_route,%function
s7r16_lost_route:
.global s7r16_lost_route_add
s7r16_lost_route_add:
 add x7,x16,#3
.global s7r16_lost_route_eor
s7r16_lost_route_eor:
 eor x7,x7,x16
.global s7r16_lost_route_test
s7r16_lost_route_test:
 tbnz w7,#4,s7r16_lost_route_host
.global s7r16_lost_route_host
s7r16_lost_route_host:
 add x7,x28,x16
.global s7r16_lost_route_ordered
s7r16_lost_route_ordered:
 stlr w16, [x7]
.global s7r16_lost_route_done
s7r16_lost_route_done:
 ret
.size s7r16_lost_route,.-s7r16_lost_route
.global s7r16_wrong_island
.type s7r16_wrong_island,%function
s7r16_wrong_island:
.global s7r16_wrong_island_add
s7r16_wrong_island_add:
 add x7,x16,#3
.global s7r16_wrong_island_eor
s7r16_wrong_island_eor:
 eor x7,x7,x16
.global s7r16_wrong_island_test
s7r16_wrong_island_test:
 tbnz w7,#4,s7r16_wrong_island_I
.global s7r16_wrong_island_host
s7r16_wrong_island_host:
 add x7,x28,x16
.global s7r16_wrong_island_ordered
s7r16_wrong_island_ordered:
 stlr w16, [x7]
.global s7r16_wrong_island_done
s7r16_wrong_island_done:
 ret
.size s7r16_wrong_island,.-s7r16_wrong_island
.global s7r17_old
.type s7r17_old,%function
s7r17_old:
.global s7r17_old_add
s7r17_old_add:
 add x7,x16,#3
.global s7r17_old_eor
s7r17_old_eor:
 eor x7,x7,x16
.global s7r17_old_test
s7r17_old_test:
 tbz w7,#4,s7r17_old_host
.global s7r17_old_slow
s7r17_old_slow:
.global s7r17_old_fence
s7r17_old_fence:
 dmb ish
.global s7r17_old_plain
s7r17_old_plain:
 str w17, [x28,x16]
.global s7r17_old_return
s7r17_old_return:
 b s7r17_old_done
.global s7r17_old_host
s7r17_old_host:
 add x7,x28,x16
.global s7r17_old_ordered
s7r17_old_ordered:
 stlr w17, [x7]
.global s7r17_old_done
s7r17_old_done:
 ret
.size s7r17_old,.-s7r17_old
.global s7r17_new
.type s7r17_new,%function
s7r17_new:
.global s7r17_new_add
s7r17_new_add:
 add x7,x16,#3
.global s7r17_new_eor
s7r17_new_eor:
 eor x7,x7,x16
.global s7r17_new_test
s7r17_new_test:
 tbnz w7,#4,s7r17_new_slow
.global s7r17_new_host
s7r17_new_host:
 add x7,x28,x16
.global s7r17_new_ordered
s7r17_new_ordered:
 stlr w17, [x7]
.global s7r17_new_done
s7r17_new_done:
 ret
.size s7r17_new,.-s7r17_new
.global s7r17_island
.type s7r17_island,%function
s7r17_island:
.global s7r17_island_add
s7r17_island_add:
 add x7,x16,#3
.global s7r17_island_eor
s7r17_island_eor:
 eor x7,x7,x16
.global s7r17_island_test
s7r17_island_test:
 tbnz w7,#4,s7r17_island_I
.global s7r17_island_host
s7r17_island_host:
 add x7,x28,x16
.global s7r17_island_ordered
s7r17_island_ordered:
 stlr w17, [x7]
.global s7r17_island_done
s7r17_island_done:
 ret
.size s7r17_island,.-s7r17_island
.global s7r17_lost_fence
.type s7r17_lost_fence,%function
s7r17_lost_fence:
.global s7r17_lost_fence_add
s7r17_lost_fence_add:
 add x7,x16,#3
.global s7r17_lost_fence_eor
s7r17_lost_fence_eor:
 eor x7,x7,x16
.global s7r17_lost_fence_test
s7r17_lost_fence_test:
 tbnz w7,#4,s7r17_lost_fence_slow
.global s7r17_lost_fence_host
s7r17_lost_fence_host:
 add x7,x28,x16
.global s7r17_lost_fence_ordered
s7r17_lost_fence_ordered:
 stlr w17, [x7]
.global s7r17_lost_fence_done
s7r17_lost_fence_done:
 ret
.size s7r17_lost_fence,.-s7r17_lost_fence
.global s7r17_wrong_cond
.type s7r17_wrong_cond,%function
s7r17_wrong_cond:
.global s7r17_wrong_cond_add
s7r17_wrong_cond_add:
 add x7,x16,#3
.global s7r17_wrong_cond_eor
s7r17_wrong_cond_eor:
 eor x7,x7,x16
.global s7r17_wrong_cond_test
s7r17_wrong_cond_test:
 tbz w7,#4,s7r17_wrong_cond_slow
.global s7r17_wrong_cond_host
s7r17_wrong_cond_host:
 add x7,x28,x16
.global s7r17_wrong_cond_ordered
s7r17_wrong_cond_ordered:
 stlr w17, [x7]
.global s7r17_wrong_cond_done
s7r17_wrong_cond_done:
 ret
.size s7r17_wrong_cond,.-s7r17_wrong_cond
.global s7r17_lost_sign
.type s7r17_lost_sign,%function
s7r17_lost_sign:
.global s7r17_lost_sign_add
s7r17_lost_sign_add:
 add x7,x16,#3
.global s7r17_lost_sign_eor
s7r17_lost_sign_eor:
 eor x7,x7,x16
.global s7r17_lost_sign_test
s7r17_lost_sign_test:
 tbnz w7,#4,s7r17_lost_sign_slow
.global s7r17_lost_sign_host
s7r17_lost_sign_host:
 add x7,x28,x16
.global s7r17_lost_sign_ordered
s7r17_lost_sign_ordered:
 stlr w17, [x7]
.global s7r17_lost_sign_done
s7r17_lost_sign_done:
 ret
.size s7r17_lost_sign,.-s7r17_lost_sign
.global s7r17_lost_route
.type s7r17_lost_route,%function
s7r17_lost_route:
.global s7r17_lost_route_add
s7r17_lost_route_add:
 add x7,x16,#3
.global s7r17_lost_route_eor
s7r17_lost_route_eor:
 eor x7,x7,x16
.global s7r17_lost_route_test
s7r17_lost_route_test:
 tbnz w7,#4,s7r17_lost_route_host
.global s7r17_lost_route_host
s7r17_lost_route_host:
 add x7,x28,x16
.global s7r17_lost_route_ordered
s7r17_lost_route_ordered:
 stlr w17, [x7]
.global s7r17_lost_route_done
s7r17_lost_route_done:
 ret
.size s7r17_lost_route,.-s7r17_lost_route
.global s7r17_wrong_island
.type s7r17_wrong_island,%function
s7r17_wrong_island:
.global s7r17_wrong_island_add
s7r17_wrong_island_add:
 add x7,x16,#3
.global s7r17_wrong_island_eor
s7r17_wrong_island_eor:
 eor x7,x7,x16
.global s7r17_wrong_island_test
s7r17_wrong_island_test:
 tbnz w7,#4,s7r17_wrong_island_I
.global s7r17_wrong_island_host
s7r17_wrong_island_host:
 add x7,x28,x16
.global s7r17_wrong_island_ordered
s7r17_wrong_island_ordered:
 stlr w17, [x7]
.global s7r17_wrong_island_done
s7r17_wrong_island_done:
 ret
.size s7r17_wrong_island,.-s7r17_wrong_island
.global s7r20_old
.type s7r20_old,%function
s7r20_old:
.global s7r20_old_add
s7r20_old_add:
 add x7,x16,#3
.global s7r20_old_eor
s7r20_old_eor:
 eor x7,x7,x16
.global s7r20_old_test
s7r20_old_test:
 tbz w7,#4,s7r20_old_host
.global s7r20_old_slow
s7r20_old_slow:
.global s7r20_old_fence
s7r20_old_fence:
 dmb ish
.global s7r20_old_plain
s7r20_old_plain:
 str w20, [x28,x16]
.global s7r20_old_return
s7r20_old_return:
 b s7r20_old_done
.global s7r20_old_host
s7r20_old_host:
 add x7,x28,x16
.global s7r20_old_ordered
s7r20_old_ordered:
 stlr w20, [x7]
.global s7r20_old_done
s7r20_old_done:
 ret
.size s7r20_old,.-s7r20_old
.global s7r20_new
.type s7r20_new,%function
s7r20_new:
.global s7r20_new_add
s7r20_new_add:
 add x7,x16,#3
.global s7r20_new_eor
s7r20_new_eor:
 eor x7,x7,x16
.global s7r20_new_test
s7r20_new_test:
 tbnz w7,#4,s7r20_new_slow
.global s7r20_new_host
s7r20_new_host:
 add x7,x28,x16
.global s7r20_new_ordered
s7r20_new_ordered:
 stlr w20, [x7]
.global s7r20_new_done
s7r20_new_done:
 ret
.size s7r20_new,.-s7r20_new
.global s7r20_island
.type s7r20_island,%function
s7r20_island:
.global s7r20_island_add
s7r20_island_add:
 add x7,x16,#3
.global s7r20_island_eor
s7r20_island_eor:
 eor x7,x7,x16
.global s7r20_island_test
s7r20_island_test:
 tbnz w7,#4,s7r20_island_I
.global s7r20_island_host
s7r20_island_host:
 add x7,x28,x16
.global s7r20_island_ordered
s7r20_island_ordered:
 stlr w20, [x7]
.global s7r20_island_done
s7r20_island_done:
 ret
.size s7r20_island,.-s7r20_island
.global s7r20_lost_fence
.type s7r20_lost_fence,%function
s7r20_lost_fence:
.global s7r20_lost_fence_add
s7r20_lost_fence_add:
 add x7,x16,#3
.global s7r20_lost_fence_eor
s7r20_lost_fence_eor:
 eor x7,x7,x16
.global s7r20_lost_fence_test
s7r20_lost_fence_test:
 tbnz w7,#4,s7r20_lost_fence_slow
.global s7r20_lost_fence_host
s7r20_lost_fence_host:
 add x7,x28,x16
.global s7r20_lost_fence_ordered
s7r20_lost_fence_ordered:
 stlr w20, [x7]
.global s7r20_lost_fence_done
s7r20_lost_fence_done:
 ret
.size s7r20_lost_fence,.-s7r20_lost_fence
.global s7r20_wrong_cond
.type s7r20_wrong_cond,%function
s7r20_wrong_cond:
.global s7r20_wrong_cond_add
s7r20_wrong_cond_add:
 add x7,x16,#3
.global s7r20_wrong_cond_eor
s7r20_wrong_cond_eor:
 eor x7,x7,x16
.global s7r20_wrong_cond_test
s7r20_wrong_cond_test:
 tbz w7,#4,s7r20_wrong_cond_slow
.global s7r20_wrong_cond_host
s7r20_wrong_cond_host:
 add x7,x28,x16
.global s7r20_wrong_cond_ordered
s7r20_wrong_cond_ordered:
 stlr w20, [x7]
.global s7r20_wrong_cond_done
s7r20_wrong_cond_done:
 ret
.size s7r20_wrong_cond,.-s7r20_wrong_cond
.global s7r20_lost_sign
.type s7r20_lost_sign,%function
s7r20_lost_sign:
.global s7r20_lost_sign_add
s7r20_lost_sign_add:
 add x7,x16,#3
.global s7r20_lost_sign_eor
s7r20_lost_sign_eor:
 eor x7,x7,x16
.global s7r20_lost_sign_test
s7r20_lost_sign_test:
 tbnz w7,#4,s7r20_lost_sign_slow
.global s7r20_lost_sign_host
s7r20_lost_sign_host:
 add x7,x28,x16
.global s7r20_lost_sign_ordered
s7r20_lost_sign_ordered:
 stlr w20, [x7]
.global s7r20_lost_sign_done
s7r20_lost_sign_done:
 ret
.size s7r20_lost_sign,.-s7r20_lost_sign
.global s7r20_lost_route
.type s7r20_lost_route,%function
s7r20_lost_route:
.global s7r20_lost_route_add
s7r20_lost_route_add:
 add x7,x16,#3
.global s7r20_lost_route_eor
s7r20_lost_route_eor:
 eor x7,x7,x16
.global s7r20_lost_route_test
s7r20_lost_route_test:
 tbnz w7,#4,s7r20_lost_route_host
.global s7r20_lost_route_host
s7r20_lost_route_host:
 add x7,x28,x16
.global s7r20_lost_route_ordered
s7r20_lost_route_ordered:
 stlr w20, [x7]
.global s7r20_lost_route_done
s7r20_lost_route_done:
 ret
.size s7r20_lost_route,.-s7r20_lost_route
.global s7r20_wrong_island
.type s7r20_wrong_island,%function
s7r20_wrong_island:
.global s7r20_wrong_island_add
s7r20_wrong_island_add:
 add x7,x16,#3
.global s7r20_wrong_island_eor
s7r20_wrong_island_eor:
 eor x7,x7,x16
.global s7r20_wrong_island_test
s7r20_wrong_island_test:
 tbnz w7,#4,s7r20_wrong_island_I
.global s7r20_wrong_island_host
s7r20_wrong_island_host:
 add x7,x28,x16
.global s7r20_wrong_island_ordered
s7r20_wrong_island_ordered:
 stlr w20, [x7]
.global s7r20_wrong_island_done
s7r20_wrong_island_done:
 ret
.size s7r20_wrong_island,.-s7r20_wrong_island
.global s8r14_old
.type s8r14_old,%function
s8r14_old:
.global s8r14_old_add
s8r14_old_add:
 add x7,x16,#7
.global s8r14_old_eor
s8r14_old_eor:
 eor x7,x7,x16
.global s8r14_old_test
s8r14_old_test:
 tbz w7,#4,s8r14_old_host
.global s8r14_old_slow
s8r14_old_slow:
.global s8r14_old_fence
s8r14_old_fence:
 dmb ish
.global s8r14_old_plain
s8r14_old_plain:
 str x14, [x28,x16]
.global s8r14_old_return
s8r14_old_return:
 b s8r14_old_done
.global s8r14_old_host
s8r14_old_host:
 add x7,x28,x16
.global s8r14_old_ordered
s8r14_old_ordered:
 stlr x14, [x7]
.global s8r14_old_done
s8r14_old_done:
 ret
.size s8r14_old,.-s8r14_old
.global s8r14_new
.type s8r14_new,%function
s8r14_new:
.global s8r14_new_add
s8r14_new_add:
 add x7,x16,#7
.global s8r14_new_eor
s8r14_new_eor:
 eor x7,x7,x16
.global s8r14_new_test
s8r14_new_test:
 tbnz w7,#4,s8r14_new_slow
.global s8r14_new_host
s8r14_new_host:
 add x7,x28,x16
.global s8r14_new_ordered
s8r14_new_ordered:
 stlr x14, [x7]
.global s8r14_new_done
s8r14_new_done:
 ret
.size s8r14_new,.-s8r14_new
.global s8r14_island
.type s8r14_island,%function
s8r14_island:
.global s8r14_island_add
s8r14_island_add:
 add x7,x16,#7
.global s8r14_island_eor
s8r14_island_eor:
 eor x7,x7,x16
.global s8r14_island_test
s8r14_island_test:
 tbnz w7,#4,s8r14_island_I
.global s8r14_island_host
s8r14_island_host:
 add x7,x28,x16
.global s8r14_island_ordered
s8r14_island_ordered:
 stlr x14, [x7]
.global s8r14_island_done
s8r14_island_done:
 ret
.size s8r14_island,.-s8r14_island
.global s8r14_lost_fence
.type s8r14_lost_fence,%function
s8r14_lost_fence:
.global s8r14_lost_fence_add
s8r14_lost_fence_add:
 add x7,x16,#7
.global s8r14_lost_fence_eor
s8r14_lost_fence_eor:
 eor x7,x7,x16
.global s8r14_lost_fence_test
s8r14_lost_fence_test:
 tbnz w7,#4,s8r14_lost_fence_slow
.global s8r14_lost_fence_host
s8r14_lost_fence_host:
 add x7,x28,x16
.global s8r14_lost_fence_ordered
s8r14_lost_fence_ordered:
 stlr x14, [x7]
.global s8r14_lost_fence_done
s8r14_lost_fence_done:
 ret
.size s8r14_lost_fence,.-s8r14_lost_fence
.global s8r14_wrong_cond
.type s8r14_wrong_cond,%function
s8r14_wrong_cond:
.global s8r14_wrong_cond_add
s8r14_wrong_cond_add:
 add x7,x16,#7
.global s8r14_wrong_cond_eor
s8r14_wrong_cond_eor:
 eor x7,x7,x16
.global s8r14_wrong_cond_test
s8r14_wrong_cond_test:
 tbz w7,#4,s8r14_wrong_cond_slow
.global s8r14_wrong_cond_host
s8r14_wrong_cond_host:
 add x7,x28,x16
.global s8r14_wrong_cond_ordered
s8r14_wrong_cond_ordered:
 stlr x14, [x7]
.global s8r14_wrong_cond_done
s8r14_wrong_cond_done:
 ret
.size s8r14_wrong_cond,.-s8r14_wrong_cond
.global s8r14_lost_sign
.type s8r14_lost_sign,%function
s8r14_lost_sign:
.global s8r14_lost_sign_add
s8r14_lost_sign_add:
 add x7,x16,#7
.global s8r14_lost_sign_eor
s8r14_lost_sign_eor:
 eor x7,x7,x16
.global s8r14_lost_sign_test
s8r14_lost_sign_test:
 tbnz w7,#4,s8r14_lost_sign_slow
.global s8r14_lost_sign_host
s8r14_lost_sign_host:
 add x7,x28,x16
.global s8r14_lost_sign_ordered
s8r14_lost_sign_ordered:
 stlr x14, [x7]
.global s8r14_lost_sign_done
s8r14_lost_sign_done:
 ret
.size s8r14_lost_sign,.-s8r14_lost_sign
.global s8r14_lost_route
.type s8r14_lost_route,%function
s8r14_lost_route:
.global s8r14_lost_route_add
s8r14_lost_route_add:
 add x7,x16,#7
.global s8r14_lost_route_eor
s8r14_lost_route_eor:
 eor x7,x7,x16
.global s8r14_lost_route_test
s8r14_lost_route_test:
 tbnz w7,#4,s8r14_lost_route_host
.global s8r14_lost_route_host
s8r14_lost_route_host:
 add x7,x28,x16
.global s8r14_lost_route_ordered
s8r14_lost_route_ordered:
 stlr x14, [x7]
.global s8r14_lost_route_done
s8r14_lost_route_done:
 ret
.size s8r14_lost_route,.-s8r14_lost_route
.global s8r14_wrong_island
.type s8r14_wrong_island,%function
s8r14_wrong_island:
.global s8r14_wrong_island_add
s8r14_wrong_island_add:
 add x7,x16,#7
.global s8r14_wrong_island_eor
s8r14_wrong_island_eor:
 eor x7,x7,x16
.global s8r14_wrong_island_test
s8r14_wrong_island_test:
 tbnz w7,#4,s8r14_wrong_island_I
.global s8r14_wrong_island_host
s8r14_wrong_island_host:
 add x7,x28,x16
.global s8r14_wrong_island_ordered
s8r14_wrong_island_ordered:
 stlr x14, [x7]
.global s8r14_wrong_island_done
s8r14_wrong_island_done:
 ret
.size s8r14_wrong_island,.-s8r14_wrong_island
.global s8r16_old
.type s8r16_old,%function
s8r16_old:
.global s8r16_old_add
s8r16_old_add:
 add x7,x16,#7
.global s8r16_old_eor
s8r16_old_eor:
 eor x7,x7,x16
.global s8r16_old_test
s8r16_old_test:
 tbz w7,#4,s8r16_old_host
.global s8r16_old_slow
s8r16_old_slow:
.global s8r16_old_fence
s8r16_old_fence:
 dmb ish
.global s8r16_old_plain
s8r16_old_plain:
 str x16, [x28,x16]
.global s8r16_old_return
s8r16_old_return:
 b s8r16_old_done
.global s8r16_old_host
s8r16_old_host:
 add x7,x28,x16
.global s8r16_old_ordered
s8r16_old_ordered:
 stlr x16, [x7]
.global s8r16_old_done
s8r16_old_done:
 ret
.size s8r16_old,.-s8r16_old
.global s8r16_new
.type s8r16_new,%function
s8r16_new:
.global s8r16_new_add
s8r16_new_add:
 add x7,x16,#7
.global s8r16_new_eor
s8r16_new_eor:
 eor x7,x7,x16
.global s8r16_new_test
s8r16_new_test:
 tbnz w7,#4,s8r16_new_slow
.global s8r16_new_host
s8r16_new_host:
 add x7,x28,x16
.global s8r16_new_ordered
s8r16_new_ordered:
 stlr x16, [x7]
.global s8r16_new_done
s8r16_new_done:
 ret
.size s8r16_new,.-s8r16_new
.global s8r16_island
.type s8r16_island,%function
s8r16_island:
.global s8r16_island_add
s8r16_island_add:
 add x7,x16,#7
.global s8r16_island_eor
s8r16_island_eor:
 eor x7,x7,x16
.global s8r16_island_test
s8r16_island_test:
 tbnz w7,#4,s8r16_island_I
.global s8r16_island_host
s8r16_island_host:
 add x7,x28,x16
.global s8r16_island_ordered
s8r16_island_ordered:
 stlr x16, [x7]
.global s8r16_island_done
s8r16_island_done:
 ret
.size s8r16_island,.-s8r16_island
.global s8r16_lost_fence
.type s8r16_lost_fence,%function
s8r16_lost_fence:
.global s8r16_lost_fence_add
s8r16_lost_fence_add:
 add x7,x16,#7
.global s8r16_lost_fence_eor
s8r16_lost_fence_eor:
 eor x7,x7,x16
.global s8r16_lost_fence_test
s8r16_lost_fence_test:
 tbnz w7,#4,s8r16_lost_fence_slow
.global s8r16_lost_fence_host
s8r16_lost_fence_host:
 add x7,x28,x16
.global s8r16_lost_fence_ordered
s8r16_lost_fence_ordered:
 stlr x16, [x7]
.global s8r16_lost_fence_done
s8r16_lost_fence_done:
 ret
.size s8r16_lost_fence,.-s8r16_lost_fence
.global s8r16_wrong_cond
.type s8r16_wrong_cond,%function
s8r16_wrong_cond:
.global s8r16_wrong_cond_add
s8r16_wrong_cond_add:
 add x7,x16,#7
.global s8r16_wrong_cond_eor
s8r16_wrong_cond_eor:
 eor x7,x7,x16
.global s8r16_wrong_cond_test
s8r16_wrong_cond_test:
 tbz w7,#4,s8r16_wrong_cond_slow
.global s8r16_wrong_cond_host
s8r16_wrong_cond_host:
 add x7,x28,x16
.global s8r16_wrong_cond_ordered
s8r16_wrong_cond_ordered:
 stlr x16, [x7]
.global s8r16_wrong_cond_done
s8r16_wrong_cond_done:
 ret
.size s8r16_wrong_cond,.-s8r16_wrong_cond
.global s8r16_lost_sign
.type s8r16_lost_sign,%function
s8r16_lost_sign:
.global s8r16_lost_sign_add
s8r16_lost_sign_add:
 add x7,x16,#7
.global s8r16_lost_sign_eor
s8r16_lost_sign_eor:
 eor x7,x7,x16
.global s8r16_lost_sign_test
s8r16_lost_sign_test:
 tbnz w7,#4,s8r16_lost_sign_slow
.global s8r16_lost_sign_host
s8r16_lost_sign_host:
 add x7,x28,x16
.global s8r16_lost_sign_ordered
s8r16_lost_sign_ordered:
 stlr x16, [x7]
.global s8r16_lost_sign_done
s8r16_lost_sign_done:
 ret
.size s8r16_lost_sign,.-s8r16_lost_sign
.global s8r16_lost_route
.type s8r16_lost_route,%function
s8r16_lost_route:
.global s8r16_lost_route_add
s8r16_lost_route_add:
 add x7,x16,#7
.global s8r16_lost_route_eor
s8r16_lost_route_eor:
 eor x7,x7,x16
.global s8r16_lost_route_test
s8r16_lost_route_test:
 tbnz w7,#4,s8r16_lost_route_host
.global s8r16_lost_route_host
s8r16_lost_route_host:
 add x7,x28,x16
.global s8r16_lost_route_ordered
s8r16_lost_route_ordered:
 stlr x16, [x7]
.global s8r16_lost_route_done
s8r16_lost_route_done:
 ret
.size s8r16_lost_route,.-s8r16_lost_route
.global s8r16_wrong_island
.type s8r16_wrong_island,%function
s8r16_wrong_island:
.global s8r16_wrong_island_add
s8r16_wrong_island_add:
 add x7,x16,#7
.global s8r16_wrong_island_eor
s8r16_wrong_island_eor:
 eor x7,x7,x16
.global s8r16_wrong_island_test
s8r16_wrong_island_test:
 tbnz w7,#4,s8r16_wrong_island_I
.global s8r16_wrong_island_host
s8r16_wrong_island_host:
 add x7,x28,x16
.global s8r16_wrong_island_ordered
s8r16_wrong_island_ordered:
 stlr x16, [x7]
.global s8r16_wrong_island_done
s8r16_wrong_island_done:
 ret
.size s8r16_wrong_island,.-s8r16_wrong_island
.global s8r17_old
.type s8r17_old,%function
s8r17_old:
.global s8r17_old_add
s8r17_old_add:
 add x7,x16,#7
.global s8r17_old_eor
s8r17_old_eor:
 eor x7,x7,x16
.global s8r17_old_test
s8r17_old_test:
 tbz w7,#4,s8r17_old_host
.global s8r17_old_slow
s8r17_old_slow:
.global s8r17_old_fence
s8r17_old_fence:
 dmb ish
.global s8r17_old_plain
s8r17_old_plain:
 str x17, [x28,x16]
.global s8r17_old_return
s8r17_old_return:
 b s8r17_old_done
.global s8r17_old_host
s8r17_old_host:
 add x7,x28,x16
.global s8r17_old_ordered
s8r17_old_ordered:
 stlr x17, [x7]
.global s8r17_old_done
s8r17_old_done:
 ret
.size s8r17_old,.-s8r17_old
.global s8r17_new
.type s8r17_new,%function
s8r17_new:
.global s8r17_new_add
s8r17_new_add:
 add x7,x16,#7
.global s8r17_new_eor
s8r17_new_eor:
 eor x7,x7,x16
.global s8r17_new_test
s8r17_new_test:
 tbnz w7,#4,s8r17_new_slow
.global s8r17_new_host
s8r17_new_host:
 add x7,x28,x16
.global s8r17_new_ordered
s8r17_new_ordered:
 stlr x17, [x7]
.global s8r17_new_done
s8r17_new_done:
 ret
.size s8r17_new,.-s8r17_new
.global s8r17_island
.type s8r17_island,%function
s8r17_island:
.global s8r17_island_add
s8r17_island_add:
 add x7,x16,#7
.global s8r17_island_eor
s8r17_island_eor:
 eor x7,x7,x16
.global s8r17_island_test
s8r17_island_test:
 tbnz w7,#4,s8r17_island_I
.global s8r17_island_host
s8r17_island_host:
 add x7,x28,x16
.global s8r17_island_ordered
s8r17_island_ordered:
 stlr x17, [x7]
.global s8r17_island_done
s8r17_island_done:
 ret
.size s8r17_island,.-s8r17_island
.global s8r17_lost_fence
.type s8r17_lost_fence,%function
s8r17_lost_fence:
.global s8r17_lost_fence_add
s8r17_lost_fence_add:
 add x7,x16,#7
.global s8r17_lost_fence_eor
s8r17_lost_fence_eor:
 eor x7,x7,x16
.global s8r17_lost_fence_test
s8r17_lost_fence_test:
 tbnz w7,#4,s8r17_lost_fence_slow
.global s8r17_lost_fence_host
s8r17_lost_fence_host:
 add x7,x28,x16
.global s8r17_lost_fence_ordered
s8r17_lost_fence_ordered:
 stlr x17, [x7]
.global s8r17_lost_fence_done
s8r17_lost_fence_done:
 ret
.size s8r17_lost_fence,.-s8r17_lost_fence
.global s8r17_wrong_cond
.type s8r17_wrong_cond,%function
s8r17_wrong_cond:
.global s8r17_wrong_cond_add
s8r17_wrong_cond_add:
 add x7,x16,#7
.global s8r17_wrong_cond_eor
s8r17_wrong_cond_eor:
 eor x7,x7,x16
.global s8r17_wrong_cond_test
s8r17_wrong_cond_test:
 tbz w7,#4,s8r17_wrong_cond_slow
.global s8r17_wrong_cond_host
s8r17_wrong_cond_host:
 add x7,x28,x16
.global s8r17_wrong_cond_ordered
s8r17_wrong_cond_ordered:
 stlr x17, [x7]
.global s8r17_wrong_cond_done
s8r17_wrong_cond_done:
 ret
.size s8r17_wrong_cond,.-s8r17_wrong_cond
.global s8r17_lost_sign
.type s8r17_lost_sign,%function
s8r17_lost_sign:
.global s8r17_lost_sign_add
s8r17_lost_sign_add:
 add x7,x16,#7
.global s8r17_lost_sign_eor
s8r17_lost_sign_eor:
 eor x7,x7,x16
.global s8r17_lost_sign_test
s8r17_lost_sign_test:
 tbnz w7,#4,s8r17_lost_sign_slow
.global s8r17_lost_sign_host
s8r17_lost_sign_host:
 add x7,x28,x16
.global s8r17_lost_sign_ordered
s8r17_lost_sign_ordered:
 stlr x17, [x7]
.global s8r17_lost_sign_done
s8r17_lost_sign_done:
 ret
.size s8r17_lost_sign,.-s8r17_lost_sign
.global s8r17_lost_route
.type s8r17_lost_route,%function
s8r17_lost_route:
.global s8r17_lost_route_add
s8r17_lost_route_add:
 add x7,x16,#7
.global s8r17_lost_route_eor
s8r17_lost_route_eor:
 eor x7,x7,x16
.global s8r17_lost_route_test
s8r17_lost_route_test:
 tbnz w7,#4,s8r17_lost_route_host
.global s8r17_lost_route_host
s8r17_lost_route_host:
 add x7,x28,x16
.global s8r17_lost_route_ordered
s8r17_lost_route_ordered:
 stlr x17, [x7]
.global s8r17_lost_route_done
s8r17_lost_route_done:
 ret
.size s8r17_lost_route,.-s8r17_lost_route
.global s8r17_wrong_island
.type s8r17_wrong_island,%function
s8r17_wrong_island:
.global s8r17_wrong_island_add
s8r17_wrong_island_add:
 add x7,x16,#7
.global s8r17_wrong_island_eor
s8r17_wrong_island_eor:
 eor x7,x7,x16
.global s8r17_wrong_island_test
s8r17_wrong_island_test:
 tbnz w7,#4,s8r17_wrong_island_I
.global s8r17_wrong_island_host
s8r17_wrong_island_host:
 add x7,x28,x16
.global s8r17_wrong_island_ordered
s8r17_wrong_island_ordered:
 stlr x17, [x7]
.global s8r17_wrong_island_done
s8r17_wrong_island_done:
 ret
.size s8r17_wrong_island,.-s8r17_wrong_island
.global s8r20_old
.type s8r20_old,%function
s8r20_old:
.global s8r20_old_add
s8r20_old_add:
 add x7,x16,#7
.global s8r20_old_eor
s8r20_old_eor:
 eor x7,x7,x16
.global s8r20_old_test
s8r20_old_test:
 tbz w7,#4,s8r20_old_host
.global s8r20_old_slow
s8r20_old_slow:
.global s8r20_old_fence
s8r20_old_fence:
 dmb ish
.global s8r20_old_plain
s8r20_old_plain:
 str x20, [x28,x16]
.global s8r20_old_return
s8r20_old_return:
 b s8r20_old_done
.global s8r20_old_host
s8r20_old_host:
 add x7,x28,x16
.global s8r20_old_ordered
s8r20_old_ordered:
 stlr x20, [x7]
.global s8r20_old_done
s8r20_old_done:
 ret
.size s8r20_old,.-s8r20_old
.global s8r20_new
.type s8r20_new,%function
s8r20_new:
.global s8r20_new_add
s8r20_new_add:
 add x7,x16,#7
.global s8r20_new_eor
s8r20_new_eor:
 eor x7,x7,x16
.global s8r20_new_test
s8r20_new_test:
 tbnz w7,#4,s8r20_new_slow
.global s8r20_new_host
s8r20_new_host:
 add x7,x28,x16
.global s8r20_new_ordered
s8r20_new_ordered:
 stlr x20, [x7]
.global s8r20_new_done
s8r20_new_done:
 ret
.size s8r20_new,.-s8r20_new
.global s8r20_island
.type s8r20_island,%function
s8r20_island:
.global s8r20_island_add
s8r20_island_add:
 add x7,x16,#7
.global s8r20_island_eor
s8r20_island_eor:
 eor x7,x7,x16
.global s8r20_island_test
s8r20_island_test:
 tbnz w7,#4,s8r20_island_I
.global s8r20_island_host
s8r20_island_host:
 add x7,x28,x16
.global s8r20_island_ordered
s8r20_island_ordered:
 stlr x20, [x7]
.global s8r20_island_done
s8r20_island_done:
 ret
.size s8r20_island,.-s8r20_island
.global s8r20_lost_fence
.type s8r20_lost_fence,%function
s8r20_lost_fence:
.global s8r20_lost_fence_add
s8r20_lost_fence_add:
 add x7,x16,#7
.global s8r20_lost_fence_eor
s8r20_lost_fence_eor:
 eor x7,x7,x16
.global s8r20_lost_fence_test
s8r20_lost_fence_test:
 tbnz w7,#4,s8r20_lost_fence_slow
.global s8r20_lost_fence_host
s8r20_lost_fence_host:
 add x7,x28,x16
.global s8r20_lost_fence_ordered
s8r20_lost_fence_ordered:
 stlr x20, [x7]
.global s8r20_lost_fence_done
s8r20_lost_fence_done:
 ret
.size s8r20_lost_fence,.-s8r20_lost_fence
.global s8r20_wrong_cond
.type s8r20_wrong_cond,%function
s8r20_wrong_cond:
.global s8r20_wrong_cond_add
s8r20_wrong_cond_add:
 add x7,x16,#7
.global s8r20_wrong_cond_eor
s8r20_wrong_cond_eor:
 eor x7,x7,x16
.global s8r20_wrong_cond_test
s8r20_wrong_cond_test:
 tbz w7,#4,s8r20_wrong_cond_slow
.global s8r20_wrong_cond_host
s8r20_wrong_cond_host:
 add x7,x28,x16
.global s8r20_wrong_cond_ordered
s8r20_wrong_cond_ordered:
 stlr x20, [x7]
.global s8r20_wrong_cond_done
s8r20_wrong_cond_done:
 ret
.size s8r20_wrong_cond,.-s8r20_wrong_cond
.global s8r20_lost_sign
.type s8r20_lost_sign,%function
s8r20_lost_sign:
.global s8r20_lost_sign_add
s8r20_lost_sign_add:
 add x7,x16,#7
.global s8r20_lost_sign_eor
s8r20_lost_sign_eor:
 eor x7,x7,x16
.global s8r20_lost_sign_test
s8r20_lost_sign_test:
 tbnz w7,#4,s8r20_lost_sign_slow
.global s8r20_lost_sign_host
s8r20_lost_sign_host:
 add x7,x28,x16
.global s8r20_lost_sign_ordered
s8r20_lost_sign_ordered:
 stlr x20, [x7]
.global s8r20_lost_sign_done
s8r20_lost_sign_done:
 ret
.size s8r20_lost_sign,.-s8r20_lost_sign
.global s8r20_lost_route
.type s8r20_lost_route,%function
s8r20_lost_route:
.global s8r20_lost_route_add
s8r20_lost_route_add:
 add x7,x16,#7
.global s8r20_lost_route_eor
s8r20_lost_route_eor:
 eor x7,x7,x16
.global s8r20_lost_route_test
s8r20_lost_route_test:
 tbnz w7,#4,s8r20_lost_route_host
.global s8r20_lost_route_host
s8r20_lost_route_host:
 add x7,x28,x16
.global s8r20_lost_route_ordered
s8r20_lost_route_ordered:
 stlr x20, [x7]
.global s8r20_lost_route_done
s8r20_lost_route_done:
 ret
.size s8r20_lost_route,.-s8r20_lost_route
.global s8r20_wrong_island
.type s8r20_wrong_island,%function
s8r20_wrong_island:
.global s8r20_wrong_island_add
s8r20_wrong_island_add:
 add x7,x16,#7
.global s8r20_wrong_island_eor
s8r20_wrong_island_eor:
 eor x7,x7,x16
.global s8r20_wrong_island_test
s8r20_wrong_island_test:
 tbnz w7,#4,s8r20_wrong_island_I
.global s8r20_wrong_island_host
s8r20_wrong_island_host:
 add x7,x28,x16
.global s8r20_wrong_island_ordered
s8r20_wrong_island_ordered:
 stlr x20, [x7]
.global s8r20_wrong_island_done
s8r20_wrong_island_done:
 ret
.size s8r20_wrong_island,.-s8r20_wrong_island
.section .note.GNU-stack,"",%progbits
