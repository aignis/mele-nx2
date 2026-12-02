.arch armv8.5-a+rcpc
.text
.global s0r14_new_slow
s0r14_new_slow:
.global s0r14_new_plain
s0r14_new_plain:
 ldrh w14, [x28,x16]
.global s0r14_new_fence
s0r14_new_fence:
 dmb ishld
.global s0r14_new_return
s0r14_new_return:
 b s0r14_new_done
.global s0r14_island_slow
s0r14_island_slow:
.global s0r14_island_plain
s0r14_island_plain:
 ldrh w14, [x28,x16]
.global s0r14_island_fence
s0r14_island_fence:
 dmb ishld
.global s0r14_island_return
s0r14_island_return:
 b s0r14_island_done
.global s0r14_island_I
s0r14_island_I:
 b s0r14_island_slow
.global s0r14_lost_fence_slow
s0r14_lost_fence_slow:
.global s0r14_lost_fence_plain
s0r14_lost_fence_plain:
 ldrh w14, [x28,x16]
.global s0r14_lost_fence_fence
s0r14_lost_fence_fence:
 nop
.global s0r14_lost_fence_return
s0r14_lost_fence_return:
 b s0r14_lost_fence_done
.global s0r14_wrong_cond_slow
s0r14_wrong_cond_slow:
.global s0r14_wrong_cond_plain
s0r14_wrong_cond_plain:
 ldrh w14, [x28,x16]
.global s0r14_wrong_cond_fence
s0r14_wrong_cond_fence:
 dmb ishld
.global s0r14_wrong_cond_return
s0r14_wrong_cond_return:
 b s0r14_wrong_cond_done
.global s0r14_lost_sign_slow
s0r14_lost_sign_slow:
.global s0r14_lost_sign_plain
s0r14_lost_sign_plain:
 ldrh w14, [x28,x16]
.global s0r14_lost_sign_fence
s0r14_lost_sign_fence:
 dmb ishld
.global s0r14_lost_sign_return
s0r14_lost_sign_return:
 b s0r14_lost_sign_done
.global s0r14_lost_route_slow
s0r14_lost_route_slow:
.global s0r14_lost_route_plain
s0r14_lost_route_plain:
 ldrh w14, [x28,x16]
.global s0r14_lost_route_fence
s0r14_lost_route_fence:
 dmb ishld
.global s0r14_lost_route_return
s0r14_lost_route_return:
 b s0r14_lost_route_done
.global s0r14_wrong_island_slow
s0r14_wrong_island_slow:
.global s0r14_wrong_island_plain
s0r14_wrong_island_plain:
 ldrh w14, [x28,x16]
.global s0r14_wrong_island_fence
s0r14_wrong_island_fence:
 dmb ishld
.global s0r14_wrong_island_return
s0r14_wrong_island_return:
 b s0r14_wrong_island_done
.global s0r14_wrong_island_I
s0r14_wrong_island_I:
 b s0r14_wrong_island_done
.global s0r16_new_slow
s0r16_new_slow:
.global s0r16_new_plain
s0r16_new_plain:
 ldrh w16, [x28,x16]
.global s0r16_new_fence
s0r16_new_fence:
 dmb ishld
.global s0r16_new_return
s0r16_new_return:
 b s0r16_new_done
.global s0r16_island_slow
s0r16_island_slow:
.global s0r16_island_plain
s0r16_island_plain:
 ldrh w16, [x28,x16]
.global s0r16_island_fence
s0r16_island_fence:
 dmb ishld
.global s0r16_island_return
s0r16_island_return:
 b s0r16_island_done
.global s0r16_island_I
s0r16_island_I:
 b s0r16_island_slow
.global s0r16_lost_fence_slow
s0r16_lost_fence_slow:
.global s0r16_lost_fence_plain
s0r16_lost_fence_plain:
 ldrh w16, [x28,x16]
.global s0r16_lost_fence_fence
s0r16_lost_fence_fence:
 nop
.global s0r16_lost_fence_return
s0r16_lost_fence_return:
 b s0r16_lost_fence_done
.global s0r16_wrong_cond_slow
s0r16_wrong_cond_slow:
.global s0r16_wrong_cond_plain
s0r16_wrong_cond_plain:
 ldrh w16, [x28,x16]
.global s0r16_wrong_cond_fence
s0r16_wrong_cond_fence:
 dmb ishld
.global s0r16_wrong_cond_return
s0r16_wrong_cond_return:
 b s0r16_wrong_cond_done
.global s0r16_lost_sign_slow
s0r16_lost_sign_slow:
.global s0r16_lost_sign_plain
s0r16_lost_sign_plain:
 ldrh w16, [x28,x16]
.global s0r16_lost_sign_fence
s0r16_lost_sign_fence:
 dmb ishld
.global s0r16_lost_sign_return
s0r16_lost_sign_return:
 b s0r16_lost_sign_done
.global s0r16_lost_route_slow
s0r16_lost_route_slow:
.global s0r16_lost_route_plain
s0r16_lost_route_plain:
 ldrh w16, [x28,x16]
.global s0r16_lost_route_fence
s0r16_lost_route_fence:
 dmb ishld
.global s0r16_lost_route_return
s0r16_lost_route_return:
 b s0r16_lost_route_done
.global s0r16_wrong_island_slow
s0r16_wrong_island_slow:
.global s0r16_wrong_island_plain
s0r16_wrong_island_plain:
 ldrh w16, [x28,x16]
.global s0r16_wrong_island_fence
s0r16_wrong_island_fence:
 dmb ishld
.global s0r16_wrong_island_return
s0r16_wrong_island_return:
 b s0r16_wrong_island_done
.global s0r16_wrong_island_I
s0r16_wrong_island_I:
 b s0r16_wrong_island_done
.global s0r17_new_slow
s0r17_new_slow:
.global s0r17_new_plain
s0r17_new_plain:
 ldrh w17, [x28,x16]
.global s0r17_new_fence
s0r17_new_fence:
 dmb ishld
.global s0r17_new_return
s0r17_new_return:
 b s0r17_new_done
.global s0r17_island_slow
s0r17_island_slow:
.global s0r17_island_plain
s0r17_island_plain:
 ldrh w17, [x28,x16]
.global s0r17_island_fence
s0r17_island_fence:
 dmb ishld
.global s0r17_island_return
s0r17_island_return:
 b s0r17_island_done
.global s0r17_island_I
s0r17_island_I:
 b s0r17_island_slow
.global s0r17_lost_fence_slow
s0r17_lost_fence_slow:
.global s0r17_lost_fence_plain
s0r17_lost_fence_plain:
 ldrh w17, [x28,x16]
.global s0r17_lost_fence_fence
s0r17_lost_fence_fence:
 nop
.global s0r17_lost_fence_return
s0r17_lost_fence_return:
 b s0r17_lost_fence_done
.global s0r17_wrong_cond_slow
s0r17_wrong_cond_slow:
.global s0r17_wrong_cond_plain
s0r17_wrong_cond_plain:
 ldrh w17, [x28,x16]
.global s0r17_wrong_cond_fence
s0r17_wrong_cond_fence:
 dmb ishld
.global s0r17_wrong_cond_return
s0r17_wrong_cond_return:
 b s0r17_wrong_cond_done
.global s0r17_lost_sign_slow
s0r17_lost_sign_slow:
.global s0r17_lost_sign_plain
s0r17_lost_sign_plain:
 ldrh w17, [x28,x16]
.global s0r17_lost_sign_fence
s0r17_lost_sign_fence:
 dmb ishld
.global s0r17_lost_sign_return
s0r17_lost_sign_return:
 b s0r17_lost_sign_done
.global s0r17_lost_route_slow
s0r17_lost_route_slow:
.global s0r17_lost_route_plain
s0r17_lost_route_plain:
 ldrh w17, [x28,x16]
.global s0r17_lost_route_fence
s0r17_lost_route_fence:
 dmb ishld
.global s0r17_lost_route_return
s0r17_lost_route_return:
 b s0r17_lost_route_done
.global s0r17_wrong_island_slow
s0r17_wrong_island_slow:
.global s0r17_wrong_island_plain
s0r17_wrong_island_plain:
 ldrh w17, [x28,x16]
.global s0r17_wrong_island_fence
s0r17_wrong_island_fence:
 dmb ishld
.global s0r17_wrong_island_return
s0r17_wrong_island_return:
 b s0r17_wrong_island_done
.global s0r17_wrong_island_I
s0r17_wrong_island_I:
 b s0r17_wrong_island_done
.global s0r20_new_slow
s0r20_new_slow:
.global s0r20_new_plain
s0r20_new_plain:
 ldrh w20, [x28,x16]
.global s0r20_new_fence
s0r20_new_fence:
 dmb ishld
.global s0r20_new_return
s0r20_new_return:
 b s0r20_new_done
.global s0r20_island_slow
s0r20_island_slow:
.global s0r20_island_plain
s0r20_island_plain:
 ldrh w20, [x28,x16]
.global s0r20_island_fence
s0r20_island_fence:
 dmb ishld
.global s0r20_island_return
s0r20_island_return:
 b s0r20_island_done
.global s0r20_island_I
s0r20_island_I:
 b s0r20_island_slow
.global s0r20_lost_fence_slow
s0r20_lost_fence_slow:
.global s0r20_lost_fence_plain
s0r20_lost_fence_plain:
 ldrh w20, [x28,x16]
.global s0r20_lost_fence_fence
s0r20_lost_fence_fence:
 nop
.global s0r20_lost_fence_return
s0r20_lost_fence_return:
 b s0r20_lost_fence_done
.global s0r20_wrong_cond_slow
s0r20_wrong_cond_slow:
.global s0r20_wrong_cond_plain
s0r20_wrong_cond_plain:
 ldrh w20, [x28,x16]
.global s0r20_wrong_cond_fence
s0r20_wrong_cond_fence:
 dmb ishld
.global s0r20_wrong_cond_return
s0r20_wrong_cond_return:
 b s0r20_wrong_cond_done
.global s0r20_lost_sign_slow
s0r20_lost_sign_slow:
.global s0r20_lost_sign_plain
s0r20_lost_sign_plain:
 ldrh w20, [x28,x16]
.global s0r20_lost_sign_fence
s0r20_lost_sign_fence:
 dmb ishld
.global s0r20_lost_sign_return
s0r20_lost_sign_return:
 b s0r20_lost_sign_done
.global s0r20_lost_route_slow
s0r20_lost_route_slow:
.global s0r20_lost_route_plain
s0r20_lost_route_plain:
 ldrh w20, [x28,x16]
.global s0r20_lost_route_fence
s0r20_lost_route_fence:
 dmb ishld
.global s0r20_lost_route_return
s0r20_lost_route_return:
 b s0r20_lost_route_done
.global s0r20_wrong_island_slow
s0r20_wrong_island_slow:
.global s0r20_wrong_island_plain
s0r20_wrong_island_plain:
 ldrh w20, [x28,x16]
.global s0r20_wrong_island_fence
s0r20_wrong_island_fence:
 dmb ishld
.global s0r20_wrong_island_return
s0r20_wrong_island_return:
 b s0r20_wrong_island_done
.global s0r20_wrong_island_I
s0r20_wrong_island_I:
 b s0r20_wrong_island_done
.global s1r14_new_slow
s1r14_new_slow:
.global s1r14_new_plain
s1r14_new_plain:
 ldrsh w14, [x28,x16]
.global s1r14_new_fence
s1r14_new_fence:
 dmb ishld
.global s1r14_new_return
s1r14_new_return:
 b s1r14_new_done
.global s1r14_island_slow
s1r14_island_slow:
.global s1r14_island_plain
s1r14_island_plain:
 ldrsh w14, [x28,x16]
.global s1r14_island_fence
s1r14_island_fence:
 dmb ishld
.global s1r14_island_return
s1r14_island_return:
 b s1r14_island_done
.global s1r14_island_I
s1r14_island_I:
 b s1r14_island_slow
.global s1r14_lost_fence_slow
s1r14_lost_fence_slow:
.global s1r14_lost_fence_plain
s1r14_lost_fence_plain:
 ldrsh w14, [x28,x16]
.global s1r14_lost_fence_fence
s1r14_lost_fence_fence:
 nop
.global s1r14_lost_fence_return
s1r14_lost_fence_return:
 b s1r14_lost_fence_done
.global s1r14_wrong_cond_slow
s1r14_wrong_cond_slow:
.global s1r14_wrong_cond_plain
s1r14_wrong_cond_plain:
 ldrsh w14, [x28,x16]
.global s1r14_wrong_cond_fence
s1r14_wrong_cond_fence:
 dmb ishld
.global s1r14_wrong_cond_return
s1r14_wrong_cond_return:
 b s1r14_wrong_cond_done
.global s1r14_lost_sign_slow
s1r14_lost_sign_slow:
.global s1r14_lost_sign_plain
s1r14_lost_sign_plain:
 ldrsh w14, [x28,x16]
.global s1r14_lost_sign_fence
s1r14_lost_sign_fence:
 dmb ishld
.global s1r14_lost_sign_return
s1r14_lost_sign_return:
 b s1r14_lost_sign_done
.global s1r14_lost_route_slow
s1r14_lost_route_slow:
.global s1r14_lost_route_plain
s1r14_lost_route_plain:
 ldrsh w14, [x28,x16]
.global s1r14_lost_route_fence
s1r14_lost_route_fence:
 dmb ishld
.global s1r14_lost_route_return
s1r14_lost_route_return:
 b s1r14_lost_route_done
.global s1r14_wrong_island_slow
s1r14_wrong_island_slow:
.global s1r14_wrong_island_plain
s1r14_wrong_island_plain:
 ldrsh w14, [x28,x16]
.global s1r14_wrong_island_fence
s1r14_wrong_island_fence:
 dmb ishld
.global s1r14_wrong_island_return
s1r14_wrong_island_return:
 b s1r14_wrong_island_done
.global s1r14_wrong_island_I
s1r14_wrong_island_I:
 b s1r14_wrong_island_done
.global s1r16_new_slow
s1r16_new_slow:
.global s1r16_new_plain
s1r16_new_plain:
 ldrsh w16, [x28,x16]
.global s1r16_new_fence
s1r16_new_fence:
 dmb ishld
.global s1r16_new_return
s1r16_new_return:
 b s1r16_new_done
.global s1r16_island_slow
s1r16_island_slow:
.global s1r16_island_plain
s1r16_island_plain:
 ldrsh w16, [x28,x16]
.global s1r16_island_fence
s1r16_island_fence:
 dmb ishld
.global s1r16_island_return
s1r16_island_return:
 b s1r16_island_done
.global s1r16_island_I
s1r16_island_I:
 b s1r16_island_slow
.global s1r16_lost_fence_slow
s1r16_lost_fence_slow:
.global s1r16_lost_fence_plain
s1r16_lost_fence_plain:
 ldrsh w16, [x28,x16]
.global s1r16_lost_fence_fence
s1r16_lost_fence_fence:
 nop
.global s1r16_lost_fence_return
s1r16_lost_fence_return:
 b s1r16_lost_fence_done
.global s1r16_wrong_cond_slow
s1r16_wrong_cond_slow:
.global s1r16_wrong_cond_plain
s1r16_wrong_cond_plain:
 ldrsh w16, [x28,x16]
.global s1r16_wrong_cond_fence
s1r16_wrong_cond_fence:
 dmb ishld
.global s1r16_wrong_cond_return
s1r16_wrong_cond_return:
 b s1r16_wrong_cond_done
.global s1r16_lost_sign_slow
s1r16_lost_sign_slow:
.global s1r16_lost_sign_plain
s1r16_lost_sign_plain:
 ldrsh w16, [x28,x16]
.global s1r16_lost_sign_fence
s1r16_lost_sign_fence:
 dmb ishld
.global s1r16_lost_sign_return
s1r16_lost_sign_return:
 b s1r16_lost_sign_done
.global s1r16_lost_route_slow
s1r16_lost_route_slow:
.global s1r16_lost_route_plain
s1r16_lost_route_plain:
 ldrsh w16, [x28,x16]
.global s1r16_lost_route_fence
s1r16_lost_route_fence:
 dmb ishld
.global s1r16_lost_route_return
s1r16_lost_route_return:
 b s1r16_lost_route_done
.global s1r16_wrong_island_slow
s1r16_wrong_island_slow:
.global s1r16_wrong_island_plain
s1r16_wrong_island_plain:
 ldrsh w16, [x28,x16]
.global s1r16_wrong_island_fence
s1r16_wrong_island_fence:
 dmb ishld
.global s1r16_wrong_island_return
s1r16_wrong_island_return:
 b s1r16_wrong_island_done
.global s1r16_wrong_island_I
s1r16_wrong_island_I:
 b s1r16_wrong_island_done
.global s1r17_new_slow
s1r17_new_slow:
.global s1r17_new_plain
s1r17_new_plain:
 ldrsh w17, [x28,x16]
.global s1r17_new_fence
s1r17_new_fence:
 dmb ishld
.global s1r17_new_return
s1r17_new_return:
 b s1r17_new_done
.global s1r17_island_slow
s1r17_island_slow:
.global s1r17_island_plain
s1r17_island_plain:
 ldrsh w17, [x28,x16]
.global s1r17_island_fence
s1r17_island_fence:
 dmb ishld
.global s1r17_island_return
s1r17_island_return:
 b s1r17_island_done
.global s1r17_island_I
s1r17_island_I:
 b s1r17_island_slow
.global s1r17_lost_fence_slow
s1r17_lost_fence_slow:
.global s1r17_lost_fence_plain
s1r17_lost_fence_plain:
 ldrsh w17, [x28,x16]
.global s1r17_lost_fence_fence
s1r17_lost_fence_fence:
 nop
.global s1r17_lost_fence_return
s1r17_lost_fence_return:
 b s1r17_lost_fence_done
.global s1r17_wrong_cond_slow
s1r17_wrong_cond_slow:
.global s1r17_wrong_cond_plain
s1r17_wrong_cond_plain:
 ldrsh w17, [x28,x16]
.global s1r17_wrong_cond_fence
s1r17_wrong_cond_fence:
 dmb ishld
.global s1r17_wrong_cond_return
s1r17_wrong_cond_return:
 b s1r17_wrong_cond_done
.global s1r17_lost_sign_slow
s1r17_lost_sign_slow:
.global s1r17_lost_sign_plain
s1r17_lost_sign_plain:
 ldrsh w17, [x28,x16]
.global s1r17_lost_sign_fence
s1r17_lost_sign_fence:
 dmb ishld
.global s1r17_lost_sign_return
s1r17_lost_sign_return:
 b s1r17_lost_sign_done
.global s1r17_lost_route_slow
s1r17_lost_route_slow:
.global s1r17_lost_route_plain
s1r17_lost_route_plain:
 ldrsh w17, [x28,x16]
.global s1r17_lost_route_fence
s1r17_lost_route_fence:
 dmb ishld
.global s1r17_lost_route_return
s1r17_lost_route_return:
 b s1r17_lost_route_done
.global s1r17_wrong_island_slow
s1r17_wrong_island_slow:
.global s1r17_wrong_island_plain
s1r17_wrong_island_plain:
 ldrsh w17, [x28,x16]
.global s1r17_wrong_island_fence
s1r17_wrong_island_fence:
 dmb ishld
.global s1r17_wrong_island_return
s1r17_wrong_island_return:
 b s1r17_wrong_island_done
.global s1r17_wrong_island_I
s1r17_wrong_island_I:
 b s1r17_wrong_island_done
.global s1r20_new_slow
s1r20_new_slow:
.global s1r20_new_plain
s1r20_new_plain:
 ldrsh w20, [x28,x16]
.global s1r20_new_fence
s1r20_new_fence:
 dmb ishld
.global s1r20_new_return
s1r20_new_return:
 b s1r20_new_done
.global s1r20_island_slow
s1r20_island_slow:
.global s1r20_island_plain
s1r20_island_plain:
 ldrsh w20, [x28,x16]
.global s1r20_island_fence
s1r20_island_fence:
 dmb ishld
.global s1r20_island_return
s1r20_island_return:
 b s1r20_island_done
.global s1r20_island_I
s1r20_island_I:
 b s1r20_island_slow
.global s1r20_lost_fence_slow
s1r20_lost_fence_slow:
.global s1r20_lost_fence_plain
s1r20_lost_fence_plain:
 ldrsh w20, [x28,x16]
.global s1r20_lost_fence_fence
s1r20_lost_fence_fence:
 nop
.global s1r20_lost_fence_return
s1r20_lost_fence_return:
 b s1r20_lost_fence_done
.global s1r20_wrong_cond_slow
s1r20_wrong_cond_slow:
.global s1r20_wrong_cond_plain
s1r20_wrong_cond_plain:
 ldrsh w20, [x28,x16]
.global s1r20_wrong_cond_fence
s1r20_wrong_cond_fence:
 dmb ishld
.global s1r20_wrong_cond_return
s1r20_wrong_cond_return:
 b s1r20_wrong_cond_done
.global s1r20_lost_sign_slow
s1r20_lost_sign_slow:
.global s1r20_lost_sign_plain
s1r20_lost_sign_plain:
 ldrsh w20, [x28,x16]
.global s1r20_lost_sign_fence
s1r20_lost_sign_fence:
 dmb ishld
.global s1r20_lost_sign_return
s1r20_lost_sign_return:
 b s1r20_lost_sign_done
.global s1r20_lost_route_slow
s1r20_lost_route_slow:
.global s1r20_lost_route_plain
s1r20_lost_route_plain:
 ldrsh w20, [x28,x16]
.global s1r20_lost_route_fence
s1r20_lost_route_fence:
 dmb ishld
.global s1r20_lost_route_return
s1r20_lost_route_return:
 b s1r20_lost_route_done
.global s1r20_wrong_island_slow
s1r20_wrong_island_slow:
.global s1r20_wrong_island_plain
s1r20_wrong_island_plain:
 ldrsh w20, [x28,x16]
.global s1r20_wrong_island_fence
s1r20_wrong_island_fence:
 dmb ishld
.global s1r20_wrong_island_return
s1r20_wrong_island_return:
 b s1r20_wrong_island_done
.global s1r20_wrong_island_I
s1r20_wrong_island_I:
 b s1r20_wrong_island_done
.global s2r14_new_slow
s2r14_new_slow:
.global s2r14_new_plain
s2r14_new_plain:
 ldrsh x14, [x28,x16]
.global s2r14_new_fence
s2r14_new_fence:
 dmb ishld
.global s2r14_new_return
s2r14_new_return:
 b s2r14_new_done
.global s2r14_island_slow
s2r14_island_slow:
.global s2r14_island_plain
s2r14_island_plain:
 ldrsh x14, [x28,x16]
.global s2r14_island_fence
s2r14_island_fence:
 dmb ishld
.global s2r14_island_return
s2r14_island_return:
 b s2r14_island_done
.global s2r14_island_I
s2r14_island_I:
 b s2r14_island_slow
.global s2r14_lost_fence_slow
s2r14_lost_fence_slow:
.global s2r14_lost_fence_plain
s2r14_lost_fence_plain:
 ldrsh x14, [x28,x16]
.global s2r14_lost_fence_fence
s2r14_lost_fence_fence:
 nop
.global s2r14_lost_fence_return
s2r14_lost_fence_return:
 b s2r14_lost_fence_done
.global s2r14_wrong_cond_slow
s2r14_wrong_cond_slow:
.global s2r14_wrong_cond_plain
s2r14_wrong_cond_plain:
 ldrsh x14, [x28,x16]
.global s2r14_wrong_cond_fence
s2r14_wrong_cond_fence:
 dmb ishld
.global s2r14_wrong_cond_return
s2r14_wrong_cond_return:
 b s2r14_wrong_cond_done
.global s2r14_lost_sign_slow
s2r14_lost_sign_slow:
.global s2r14_lost_sign_plain
s2r14_lost_sign_plain:
 ldrsh x14, [x28,x16]
.global s2r14_lost_sign_fence
s2r14_lost_sign_fence:
 dmb ishld
.global s2r14_lost_sign_return
s2r14_lost_sign_return:
 b s2r14_lost_sign_done
.global s2r14_lost_route_slow
s2r14_lost_route_slow:
.global s2r14_lost_route_plain
s2r14_lost_route_plain:
 ldrsh x14, [x28,x16]
.global s2r14_lost_route_fence
s2r14_lost_route_fence:
 dmb ishld
.global s2r14_lost_route_return
s2r14_lost_route_return:
 b s2r14_lost_route_done
.global s2r14_wrong_island_slow
s2r14_wrong_island_slow:
.global s2r14_wrong_island_plain
s2r14_wrong_island_plain:
 ldrsh x14, [x28,x16]
.global s2r14_wrong_island_fence
s2r14_wrong_island_fence:
 dmb ishld
.global s2r14_wrong_island_return
s2r14_wrong_island_return:
 b s2r14_wrong_island_done
.global s2r14_wrong_island_I
s2r14_wrong_island_I:
 b s2r14_wrong_island_done
.global s2r16_new_slow
s2r16_new_slow:
.global s2r16_new_plain
s2r16_new_plain:
 ldrsh x16, [x28,x16]
.global s2r16_new_fence
s2r16_new_fence:
 dmb ishld
.global s2r16_new_return
s2r16_new_return:
 b s2r16_new_done
.global s2r16_island_slow
s2r16_island_slow:
.global s2r16_island_plain
s2r16_island_plain:
 ldrsh x16, [x28,x16]
.global s2r16_island_fence
s2r16_island_fence:
 dmb ishld
.global s2r16_island_return
s2r16_island_return:
 b s2r16_island_done
.global s2r16_island_I
s2r16_island_I:
 b s2r16_island_slow
.global s2r16_lost_fence_slow
s2r16_lost_fence_slow:
.global s2r16_lost_fence_plain
s2r16_lost_fence_plain:
 ldrsh x16, [x28,x16]
.global s2r16_lost_fence_fence
s2r16_lost_fence_fence:
 nop
.global s2r16_lost_fence_return
s2r16_lost_fence_return:
 b s2r16_lost_fence_done
.global s2r16_wrong_cond_slow
s2r16_wrong_cond_slow:
.global s2r16_wrong_cond_plain
s2r16_wrong_cond_plain:
 ldrsh x16, [x28,x16]
.global s2r16_wrong_cond_fence
s2r16_wrong_cond_fence:
 dmb ishld
.global s2r16_wrong_cond_return
s2r16_wrong_cond_return:
 b s2r16_wrong_cond_done
.global s2r16_lost_sign_slow
s2r16_lost_sign_slow:
.global s2r16_lost_sign_plain
s2r16_lost_sign_plain:
 ldrsh x16, [x28,x16]
.global s2r16_lost_sign_fence
s2r16_lost_sign_fence:
 dmb ishld
.global s2r16_lost_sign_return
s2r16_lost_sign_return:
 b s2r16_lost_sign_done
.global s2r16_lost_route_slow
s2r16_lost_route_slow:
.global s2r16_lost_route_plain
s2r16_lost_route_plain:
 ldrsh x16, [x28,x16]
.global s2r16_lost_route_fence
s2r16_lost_route_fence:
 dmb ishld
.global s2r16_lost_route_return
s2r16_lost_route_return:
 b s2r16_lost_route_done
.global s2r16_wrong_island_slow
s2r16_wrong_island_slow:
.global s2r16_wrong_island_plain
s2r16_wrong_island_plain:
 ldrsh x16, [x28,x16]
.global s2r16_wrong_island_fence
s2r16_wrong_island_fence:
 dmb ishld
.global s2r16_wrong_island_return
s2r16_wrong_island_return:
 b s2r16_wrong_island_done
.global s2r16_wrong_island_I
s2r16_wrong_island_I:
 b s2r16_wrong_island_done
.global s2r17_new_slow
s2r17_new_slow:
.global s2r17_new_plain
s2r17_new_plain:
 ldrsh x17, [x28,x16]
.global s2r17_new_fence
s2r17_new_fence:
 dmb ishld
.global s2r17_new_return
s2r17_new_return:
 b s2r17_new_done
.global s2r17_island_slow
s2r17_island_slow:
.global s2r17_island_plain
s2r17_island_plain:
 ldrsh x17, [x28,x16]
.global s2r17_island_fence
s2r17_island_fence:
 dmb ishld
.global s2r17_island_return
s2r17_island_return:
 b s2r17_island_done
.global s2r17_island_I
s2r17_island_I:
 b s2r17_island_slow
.global s2r17_lost_fence_slow
s2r17_lost_fence_slow:
.global s2r17_lost_fence_plain
s2r17_lost_fence_plain:
 ldrsh x17, [x28,x16]
.global s2r17_lost_fence_fence
s2r17_lost_fence_fence:
 nop
.global s2r17_lost_fence_return
s2r17_lost_fence_return:
 b s2r17_lost_fence_done
.global s2r17_wrong_cond_slow
s2r17_wrong_cond_slow:
.global s2r17_wrong_cond_plain
s2r17_wrong_cond_plain:
 ldrsh x17, [x28,x16]
.global s2r17_wrong_cond_fence
s2r17_wrong_cond_fence:
 dmb ishld
.global s2r17_wrong_cond_return
s2r17_wrong_cond_return:
 b s2r17_wrong_cond_done
.global s2r17_lost_sign_slow
s2r17_lost_sign_slow:
.global s2r17_lost_sign_plain
s2r17_lost_sign_plain:
 ldrsh x17, [x28,x16]
.global s2r17_lost_sign_fence
s2r17_lost_sign_fence:
 dmb ishld
.global s2r17_lost_sign_return
s2r17_lost_sign_return:
 b s2r17_lost_sign_done
.global s2r17_lost_route_slow
s2r17_lost_route_slow:
.global s2r17_lost_route_plain
s2r17_lost_route_plain:
 ldrsh x17, [x28,x16]
.global s2r17_lost_route_fence
s2r17_lost_route_fence:
 dmb ishld
.global s2r17_lost_route_return
s2r17_lost_route_return:
 b s2r17_lost_route_done
.global s2r17_wrong_island_slow
s2r17_wrong_island_slow:
.global s2r17_wrong_island_plain
s2r17_wrong_island_plain:
 ldrsh x17, [x28,x16]
.global s2r17_wrong_island_fence
s2r17_wrong_island_fence:
 dmb ishld
.global s2r17_wrong_island_return
s2r17_wrong_island_return:
 b s2r17_wrong_island_done
.global s2r17_wrong_island_I
s2r17_wrong_island_I:
 b s2r17_wrong_island_done
.global s2r20_new_slow
s2r20_new_slow:
.global s2r20_new_plain
s2r20_new_plain:
 ldrsh x20, [x28,x16]
.global s2r20_new_fence
s2r20_new_fence:
 dmb ishld
.global s2r20_new_return
s2r20_new_return:
 b s2r20_new_done
.global s2r20_island_slow
s2r20_island_slow:
.global s2r20_island_plain
s2r20_island_plain:
 ldrsh x20, [x28,x16]
.global s2r20_island_fence
s2r20_island_fence:
 dmb ishld
.global s2r20_island_return
s2r20_island_return:
 b s2r20_island_done
.global s2r20_island_I
s2r20_island_I:
 b s2r20_island_slow
.global s2r20_lost_fence_slow
s2r20_lost_fence_slow:
.global s2r20_lost_fence_plain
s2r20_lost_fence_plain:
 ldrsh x20, [x28,x16]
.global s2r20_lost_fence_fence
s2r20_lost_fence_fence:
 nop
.global s2r20_lost_fence_return
s2r20_lost_fence_return:
 b s2r20_lost_fence_done
.global s2r20_wrong_cond_slow
s2r20_wrong_cond_slow:
.global s2r20_wrong_cond_plain
s2r20_wrong_cond_plain:
 ldrsh x20, [x28,x16]
.global s2r20_wrong_cond_fence
s2r20_wrong_cond_fence:
 dmb ishld
.global s2r20_wrong_cond_return
s2r20_wrong_cond_return:
 b s2r20_wrong_cond_done
.global s2r20_lost_sign_slow
s2r20_lost_sign_slow:
.global s2r20_lost_sign_plain
s2r20_lost_sign_plain:
 ldrsh x20, [x28,x16]
.global s2r20_lost_sign_fence
s2r20_lost_sign_fence:
 dmb ishld
.global s2r20_lost_sign_return
s2r20_lost_sign_return:
 b s2r20_lost_sign_done
.global s2r20_lost_route_slow
s2r20_lost_route_slow:
.global s2r20_lost_route_plain
s2r20_lost_route_plain:
 ldrsh x20, [x28,x16]
.global s2r20_lost_route_fence
s2r20_lost_route_fence:
 dmb ishld
.global s2r20_lost_route_return
s2r20_lost_route_return:
 b s2r20_lost_route_done
.global s2r20_wrong_island_slow
s2r20_wrong_island_slow:
.global s2r20_wrong_island_plain
s2r20_wrong_island_plain:
 ldrsh x20, [x28,x16]
.global s2r20_wrong_island_fence
s2r20_wrong_island_fence:
 dmb ishld
.global s2r20_wrong_island_return
s2r20_wrong_island_return:
 b s2r20_wrong_island_done
.global s2r20_wrong_island_I
s2r20_wrong_island_I:
 b s2r20_wrong_island_done
.global s3r14_new_slow
s3r14_new_slow:
.global s3r14_new_plain
s3r14_new_plain:
 ldr w14, [x28,x16]
.global s3r14_new_fence
s3r14_new_fence:
 dmb ishld
.global s3r14_new_return
s3r14_new_return:
 b s3r14_new_done
.global s3r14_island_slow
s3r14_island_slow:
.global s3r14_island_plain
s3r14_island_plain:
 ldr w14, [x28,x16]
.global s3r14_island_fence
s3r14_island_fence:
 dmb ishld
.global s3r14_island_return
s3r14_island_return:
 b s3r14_island_done
.global s3r14_island_I
s3r14_island_I:
 b s3r14_island_slow
.global s3r14_lost_fence_slow
s3r14_lost_fence_slow:
.global s3r14_lost_fence_plain
s3r14_lost_fence_plain:
 ldr w14, [x28,x16]
.global s3r14_lost_fence_fence
s3r14_lost_fence_fence:
 nop
.global s3r14_lost_fence_return
s3r14_lost_fence_return:
 b s3r14_lost_fence_done
.global s3r14_wrong_cond_slow
s3r14_wrong_cond_slow:
.global s3r14_wrong_cond_plain
s3r14_wrong_cond_plain:
 ldr w14, [x28,x16]
.global s3r14_wrong_cond_fence
s3r14_wrong_cond_fence:
 dmb ishld
.global s3r14_wrong_cond_return
s3r14_wrong_cond_return:
 b s3r14_wrong_cond_done
.global s3r14_lost_sign_slow
s3r14_lost_sign_slow:
.global s3r14_lost_sign_plain
s3r14_lost_sign_plain:
 ldr w14, [x28,x16]
.global s3r14_lost_sign_fence
s3r14_lost_sign_fence:
 dmb ishld
.global s3r14_lost_sign_return
s3r14_lost_sign_return:
 b s3r14_lost_sign_done
.global s3r14_lost_route_slow
s3r14_lost_route_slow:
.global s3r14_lost_route_plain
s3r14_lost_route_plain:
 ldr w14, [x28,x16]
.global s3r14_lost_route_fence
s3r14_lost_route_fence:
 dmb ishld
.global s3r14_lost_route_return
s3r14_lost_route_return:
 b s3r14_lost_route_done
.global s3r14_wrong_island_slow
s3r14_wrong_island_slow:
.global s3r14_wrong_island_plain
s3r14_wrong_island_plain:
 ldr w14, [x28,x16]
.global s3r14_wrong_island_fence
s3r14_wrong_island_fence:
 dmb ishld
.global s3r14_wrong_island_return
s3r14_wrong_island_return:
 b s3r14_wrong_island_done
.global s3r14_wrong_island_I
s3r14_wrong_island_I:
 b s3r14_wrong_island_done
.global s3r16_new_slow
s3r16_new_slow:
.global s3r16_new_plain
s3r16_new_plain:
 ldr w16, [x28,x16]
.global s3r16_new_fence
s3r16_new_fence:
 dmb ishld
.global s3r16_new_return
s3r16_new_return:
 b s3r16_new_done
.global s3r16_island_slow
s3r16_island_slow:
.global s3r16_island_plain
s3r16_island_plain:
 ldr w16, [x28,x16]
.global s3r16_island_fence
s3r16_island_fence:
 dmb ishld
.global s3r16_island_return
s3r16_island_return:
 b s3r16_island_done
.global s3r16_island_I
s3r16_island_I:
 b s3r16_island_slow
.global s3r16_lost_fence_slow
s3r16_lost_fence_slow:
.global s3r16_lost_fence_plain
s3r16_lost_fence_plain:
 ldr w16, [x28,x16]
.global s3r16_lost_fence_fence
s3r16_lost_fence_fence:
 nop
.global s3r16_lost_fence_return
s3r16_lost_fence_return:
 b s3r16_lost_fence_done
.global s3r16_wrong_cond_slow
s3r16_wrong_cond_slow:
.global s3r16_wrong_cond_plain
s3r16_wrong_cond_plain:
 ldr w16, [x28,x16]
.global s3r16_wrong_cond_fence
s3r16_wrong_cond_fence:
 dmb ishld
.global s3r16_wrong_cond_return
s3r16_wrong_cond_return:
 b s3r16_wrong_cond_done
.global s3r16_lost_sign_slow
s3r16_lost_sign_slow:
.global s3r16_lost_sign_plain
s3r16_lost_sign_plain:
 ldr w16, [x28,x16]
.global s3r16_lost_sign_fence
s3r16_lost_sign_fence:
 dmb ishld
.global s3r16_lost_sign_return
s3r16_lost_sign_return:
 b s3r16_lost_sign_done
.global s3r16_lost_route_slow
s3r16_lost_route_slow:
.global s3r16_lost_route_plain
s3r16_lost_route_plain:
 ldr w16, [x28,x16]
.global s3r16_lost_route_fence
s3r16_lost_route_fence:
 dmb ishld
.global s3r16_lost_route_return
s3r16_lost_route_return:
 b s3r16_lost_route_done
.global s3r16_wrong_island_slow
s3r16_wrong_island_slow:
.global s3r16_wrong_island_plain
s3r16_wrong_island_plain:
 ldr w16, [x28,x16]
.global s3r16_wrong_island_fence
s3r16_wrong_island_fence:
 dmb ishld
.global s3r16_wrong_island_return
s3r16_wrong_island_return:
 b s3r16_wrong_island_done
.global s3r16_wrong_island_I
s3r16_wrong_island_I:
 b s3r16_wrong_island_done
.global s3r17_new_slow
s3r17_new_slow:
.global s3r17_new_plain
s3r17_new_plain:
 ldr w17, [x28,x16]
.global s3r17_new_fence
s3r17_new_fence:
 dmb ishld
.global s3r17_new_return
s3r17_new_return:
 b s3r17_new_done
.global s3r17_island_slow
s3r17_island_slow:
.global s3r17_island_plain
s3r17_island_plain:
 ldr w17, [x28,x16]
.global s3r17_island_fence
s3r17_island_fence:
 dmb ishld
.global s3r17_island_return
s3r17_island_return:
 b s3r17_island_done
.global s3r17_island_I
s3r17_island_I:
 b s3r17_island_slow
.global s3r17_lost_fence_slow
s3r17_lost_fence_slow:
.global s3r17_lost_fence_plain
s3r17_lost_fence_plain:
 ldr w17, [x28,x16]
.global s3r17_lost_fence_fence
s3r17_lost_fence_fence:
 nop
.global s3r17_lost_fence_return
s3r17_lost_fence_return:
 b s3r17_lost_fence_done
.global s3r17_wrong_cond_slow
s3r17_wrong_cond_slow:
.global s3r17_wrong_cond_plain
s3r17_wrong_cond_plain:
 ldr w17, [x28,x16]
.global s3r17_wrong_cond_fence
s3r17_wrong_cond_fence:
 dmb ishld
.global s3r17_wrong_cond_return
s3r17_wrong_cond_return:
 b s3r17_wrong_cond_done
.global s3r17_lost_sign_slow
s3r17_lost_sign_slow:
.global s3r17_lost_sign_plain
s3r17_lost_sign_plain:
 ldr w17, [x28,x16]
.global s3r17_lost_sign_fence
s3r17_lost_sign_fence:
 dmb ishld
.global s3r17_lost_sign_return
s3r17_lost_sign_return:
 b s3r17_lost_sign_done
.global s3r17_lost_route_slow
s3r17_lost_route_slow:
.global s3r17_lost_route_plain
s3r17_lost_route_plain:
 ldr w17, [x28,x16]
.global s3r17_lost_route_fence
s3r17_lost_route_fence:
 dmb ishld
.global s3r17_lost_route_return
s3r17_lost_route_return:
 b s3r17_lost_route_done
.global s3r17_wrong_island_slow
s3r17_wrong_island_slow:
.global s3r17_wrong_island_plain
s3r17_wrong_island_plain:
 ldr w17, [x28,x16]
.global s3r17_wrong_island_fence
s3r17_wrong_island_fence:
 dmb ishld
.global s3r17_wrong_island_return
s3r17_wrong_island_return:
 b s3r17_wrong_island_done
.global s3r17_wrong_island_I
s3r17_wrong_island_I:
 b s3r17_wrong_island_done
.global s3r20_new_slow
s3r20_new_slow:
.global s3r20_new_plain
s3r20_new_plain:
 ldr w20, [x28,x16]
.global s3r20_new_fence
s3r20_new_fence:
 dmb ishld
.global s3r20_new_return
s3r20_new_return:
 b s3r20_new_done
.global s3r20_island_slow
s3r20_island_slow:
.global s3r20_island_plain
s3r20_island_plain:
 ldr w20, [x28,x16]
.global s3r20_island_fence
s3r20_island_fence:
 dmb ishld
.global s3r20_island_return
s3r20_island_return:
 b s3r20_island_done
.global s3r20_island_I
s3r20_island_I:
 b s3r20_island_slow
.global s3r20_lost_fence_slow
s3r20_lost_fence_slow:
.global s3r20_lost_fence_plain
s3r20_lost_fence_plain:
 ldr w20, [x28,x16]
.global s3r20_lost_fence_fence
s3r20_lost_fence_fence:
 nop
.global s3r20_lost_fence_return
s3r20_lost_fence_return:
 b s3r20_lost_fence_done
.global s3r20_wrong_cond_slow
s3r20_wrong_cond_slow:
.global s3r20_wrong_cond_plain
s3r20_wrong_cond_plain:
 ldr w20, [x28,x16]
.global s3r20_wrong_cond_fence
s3r20_wrong_cond_fence:
 dmb ishld
.global s3r20_wrong_cond_return
s3r20_wrong_cond_return:
 b s3r20_wrong_cond_done
.global s3r20_lost_sign_slow
s3r20_lost_sign_slow:
.global s3r20_lost_sign_plain
s3r20_lost_sign_plain:
 ldr w20, [x28,x16]
.global s3r20_lost_sign_fence
s3r20_lost_sign_fence:
 dmb ishld
.global s3r20_lost_sign_return
s3r20_lost_sign_return:
 b s3r20_lost_sign_done
.global s3r20_lost_route_slow
s3r20_lost_route_slow:
.global s3r20_lost_route_plain
s3r20_lost_route_plain:
 ldr w20, [x28,x16]
.global s3r20_lost_route_fence
s3r20_lost_route_fence:
 dmb ishld
.global s3r20_lost_route_return
s3r20_lost_route_return:
 b s3r20_lost_route_done
.global s3r20_wrong_island_slow
s3r20_wrong_island_slow:
.global s3r20_wrong_island_plain
s3r20_wrong_island_plain:
 ldr w20, [x28,x16]
.global s3r20_wrong_island_fence
s3r20_wrong_island_fence:
 dmb ishld
.global s3r20_wrong_island_return
s3r20_wrong_island_return:
 b s3r20_wrong_island_done
.global s3r20_wrong_island_I
s3r20_wrong_island_I:
 b s3r20_wrong_island_done
.global s4r14_new_slow
s4r14_new_slow:
.global s4r14_new_plain
s4r14_new_plain:
 ldrsw x14, [x28,x16]
.global s4r14_new_fence
s4r14_new_fence:
 dmb ishld
.global s4r14_new_return
s4r14_new_return:
 b s4r14_new_done
.global s4r14_island_slow
s4r14_island_slow:
.global s4r14_island_plain
s4r14_island_plain:
 ldrsw x14, [x28,x16]
.global s4r14_island_fence
s4r14_island_fence:
 dmb ishld
.global s4r14_island_return
s4r14_island_return:
 b s4r14_island_done
.global s4r14_island_I
s4r14_island_I:
 b s4r14_island_slow
.global s4r14_lost_fence_slow
s4r14_lost_fence_slow:
.global s4r14_lost_fence_plain
s4r14_lost_fence_plain:
 ldrsw x14, [x28,x16]
.global s4r14_lost_fence_fence
s4r14_lost_fence_fence:
 nop
.global s4r14_lost_fence_return
s4r14_lost_fence_return:
 b s4r14_lost_fence_done
.global s4r14_wrong_cond_slow
s4r14_wrong_cond_slow:
.global s4r14_wrong_cond_plain
s4r14_wrong_cond_plain:
 ldrsw x14, [x28,x16]
.global s4r14_wrong_cond_fence
s4r14_wrong_cond_fence:
 dmb ishld
.global s4r14_wrong_cond_return
s4r14_wrong_cond_return:
 b s4r14_wrong_cond_done
.global s4r14_lost_sign_slow
s4r14_lost_sign_slow:
.global s4r14_lost_sign_plain
s4r14_lost_sign_plain:
 ldrsw x14, [x28,x16]
.global s4r14_lost_sign_fence
s4r14_lost_sign_fence:
 dmb ishld
.global s4r14_lost_sign_return
s4r14_lost_sign_return:
 b s4r14_lost_sign_done
.global s4r14_lost_route_slow
s4r14_lost_route_slow:
.global s4r14_lost_route_plain
s4r14_lost_route_plain:
 ldrsw x14, [x28,x16]
.global s4r14_lost_route_fence
s4r14_lost_route_fence:
 dmb ishld
.global s4r14_lost_route_return
s4r14_lost_route_return:
 b s4r14_lost_route_done
.global s4r14_wrong_island_slow
s4r14_wrong_island_slow:
.global s4r14_wrong_island_plain
s4r14_wrong_island_plain:
 ldrsw x14, [x28,x16]
.global s4r14_wrong_island_fence
s4r14_wrong_island_fence:
 dmb ishld
.global s4r14_wrong_island_return
s4r14_wrong_island_return:
 b s4r14_wrong_island_done
.global s4r14_wrong_island_I
s4r14_wrong_island_I:
 b s4r14_wrong_island_done
.global s4r16_new_slow
s4r16_new_slow:
.global s4r16_new_plain
s4r16_new_plain:
 ldrsw x16, [x28,x16]
.global s4r16_new_fence
s4r16_new_fence:
 dmb ishld
.global s4r16_new_return
s4r16_new_return:
 b s4r16_new_done
.global s4r16_island_slow
s4r16_island_slow:
.global s4r16_island_plain
s4r16_island_plain:
 ldrsw x16, [x28,x16]
.global s4r16_island_fence
s4r16_island_fence:
 dmb ishld
.global s4r16_island_return
s4r16_island_return:
 b s4r16_island_done
.global s4r16_island_I
s4r16_island_I:
 b s4r16_island_slow
.global s4r16_lost_fence_slow
s4r16_lost_fence_slow:
.global s4r16_lost_fence_plain
s4r16_lost_fence_plain:
 ldrsw x16, [x28,x16]
.global s4r16_lost_fence_fence
s4r16_lost_fence_fence:
 nop
.global s4r16_lost_fence_return
s4r16_lost_fence_return:
 b s4r16_lost_fence_done
.global s4r16_wrong_cond_slow
s4r16_wrong_cond_slow:
.global s4r16_wrong_cond_plain
s4r16_wrong_cond_plain:
 ldrsw x16, [x28,x16]
.global s4r16_wrong_cond_fence
s4r16_wrong_cond_fence:
 dmb ishld
.global s4r16_wrong_cond_return
s4r16_wrong_cond_return:
 b s4r16_wrong_cond_done
.global s4r16_lost_sign_slow
s4r16_lost_sign_slow:
.global s4r16_lost_sign_plain
s4r16_lost_sign_plain:
 ldrsw x16, [x28,x16]
.global s4r16_lost_sign_fence
s4r16_lost_sign_fence:
 dmb ishld
.global s4r16_lost_sign_return
s4r16_lost_sign_return:
 b s4r16_lost_sign_done
.global s4r16_lost_route_slow
s4r16_lost_route_slow:
.global s4r16_lost_route_plain
s4r16_lost_route_plain:
 ldrsw x16, [x28,x16]
.global s4r16_lost_route_fence
s4r16_lost_route_fence:
 dmb ishld
.global s4r16_lost_route_return
s4r16_lost_route_return:
 b s4r16_lost_route_done
.global s4r16_wrong_island_slow
s4r16_wrong_island_slow:
.global s4r16_wrong_island_plain
s4r16_wrong_island_plain:
 ldrsw x16, [x28,x16]
.global s4r16_wrong_island_fence
s4r16_wrong_island_fence:
 dmb ishld
.global s4r16_wrong_island_return
s4r16_wrong_island_return:
 b s4r16_wrong_island_done
.global s4r16_wrong_island_I
s4r16_wrong_island_I:
 b s4r16_wrong_island_done
.global s4r17_new_slow
s4r17_new_slow:
.global s4r17_new_plain
s4r17_new_plain:
 ldrsw x17, [x28,x16]
.global s4r17_new_fence
s4r17_new_fence:
 dmb ishld
.global s4r17_new_return
s4r17_new_return:
 b s4r17_new_done
.global s4r17_island_slow
s4r17_island_slow:
.global s4r17_island_plain
s4r17_island_plain:
 ldrsw x17, [x28,x16]
.global s4r17_island_fence
s4r17_island_fence:
 dmb ishld
.global s4r17_island_return
s4r17_island_return:
 b s4r17_island_done
.global s4r17_island_I
s4r17_island_I:
 b s4r17_island_slow
.global s4r17_lost_fence_slow
s4r17_lost_fence_slow:
.global s4r17_lost_fence_plain
s4r17_lost_fence_plain:
 ldrsw x17, [x28,x16]
.global s4r17_lost_fence_fence
s4r17_lost_fence_fence:
 nop
.global s4r17_lost_fence_return
s4r17_lost_fence_return:
 b s4r17_lost_fence_done
.global s4r17_wrong_cond_slow
s4r17_wrong_cond_slow:
.global s4r17_wrong_cond_plain
s4r17_wrong_cond_plain:
 ldrsw x17, [x28,x16]
.global s4r17_wrong_cond_fence
s4r17_wrong_cond_fence:
 dmb ishld
.global s4r17_wrong_cond_return
s4r17_wrong_cond_return:
 b s4r17_wrong_cond_done
.global s4r17_lost_sign_slow
s4r17_lost_sign_slow:
.global s4r17_lost_sign_plain
s4r17_lost_sign_plain:
 ldrsw x17, [x28,x16]
.global s4r17_lost_sign_fence
s4r17_lost_sign_fence:
 dmb ishld
.global s4r17_lost_sign_return
s4r17_lost_sign_return:
 b s4r17_lost_sign_done
.global s4r17_lost_route_slow
s4r17_lost_route_slow:
.global s4r17_lost_route_plain
s4r17_lost_route_plain:
 ldrsw x17, [x28,x16]
.global s4r17_lost_route_fence
s4r17_lost_route_fence:
 dmb ishld
.global s4r17_lost_route_return
s4r17_lost_route_return:
 b s4r17_lost_route_done
.global s4r17_wrong_island_slow
s4r17_wrong_island_slow:
.global s4r17_wrong_island_plain
s4r17_wrong_island_plain:
 ldrsw x17, [x28,x16]
.global s4r17_wrong_island_fence
s4r17_wrong_island_fence:
 dmb ishld
.global s4r17_wrong_island_return
s4r17_wrong_island_return:
 b s4r17_wrong_island_done
.global s4r17_wrong_island_I
s4r17_wrong_island_I:
 b s4r17_wrong_island_done
.global s4r20_new_slow
s4r20_new_slow:
.global s4r20_new_plain
s4r20_new_plain:
 ldrsw x20, [x28,x16]
.global s4r20_new_fence
s4r20_new_fence:
 dmb ishld
.global s4r20_new_return
s4r20_new_return:
 b s4r20_new_done
.global s4r20_island_slow
s4r20_island_slow:
.global s4r20_island_plain
s4r20_island_plain:
 ldrsw x20, [x28,x16]
.global s4r20_island_fence
s4r20_island_fence:
 dmb ishld
.global s4r20_island_return
s4r20_island_return:
 b s4r20_island_done
.global s4r20_island_I
s4r20_island_I:
 b s4r20_island_slow
.global s4r20_lost_fence_slow
s4r20_lost_fence_slow:
.global s4r20_lost_fence_plain
s4r20_lost_fence_plain:
 ldrsw x20, [x28,x16]
.global s4r20_lost_fence_fence
s4r20_lost_fence_fence:
 nop
.global s4r20_lost_fence_return
s4r20_lost_fence_return:
 b s4r20_lost_fence_done
.global s4r20_wrong_cond_slow
s4r20_wrong_cond_slow:
.global s4r20_wrong_cond_plain
s4r20_wrong_cond_plain:
 ldrsw x20, [x28,x16]
.global s4r20_wrong_cond_fence
s4r20_wrong_cond_fence:
 dmb ishld
.global s4r20_wrong_cond_return
s4r20_wrong_cond_return:
 b s4r20_wrong_cond_done
.global s4r20_lost_sign_slow
s4r20_lost_sign_slow:
.global s4r20_lost_sign_plain
s4r20_lost_sign_plain:
 ldrsw x20, [x28,x16]
.global s4r20_lost_sign_fence
s4r20_lost_sign_fence:
 dmb ishld
.global s4r20_lost_sign_return
s4r20_lost_sign_return:
 b s4r20_lost_sign_done
.global s4r20_lost_route_slow
s4r20_lost_route_slow:
.global s4r20_lost_route_plain
s4r20_lost_route_plain:
 ldrsw x20, [x28,x16]
.global s4r20_lost_route_fence
s4r20_lost_route_fence:
 dmb ishld
.global s4r20_lost_route_return
s4r20_lost_route_return:
 b s4r20_lost_route_done
.global s4r20_wrong_island_slow
s4r20_wrong_island_slow:
.global s4r20_wrong_island_plain
s4r20_wrong_island_plain:
 ldrsw x20, [x28,x16]
.global s4r20_wrong_island_fence
s4r20_wrong_island_fence:
 dmb ishld
.global s4r20_wrong_island_return
s4r20_wrong_island_return:
 b s4r20_wrong_island_done
.global s4r20_wrong_island_I
s4r20_wrong_island_I:
 b s4r20_wrong_island_done
.global s5r14_new_slow
s5r14_new_slow:
.global s5r14_new_plain
s5r14_new_plain:
 ldr x14, [x28,x16]
.global s5r14_new_fence
s5r14_new_fence:
 dmb ishld
.global s5r14_new_return
s5r14_new_return:
 b s5r14_new_done
.global s5r14_island_slow
s5r14_island_slow:
.global s5r14_island_plain
s5r14_island_plain:
 ldr x14, [x28,x16]
.global s5r14_island_fence
s5r14_island_fence:
 dmb ishld
.global s5r14_island_return
s5r14_island_return:
 b s5r14_island_done
.global s5r14_island_I
s5r14_island_I:
 b s5r14_island_slow
.global s5r14_lost_fence_slow
s5r14_lost_fence_slow:
.global s5r14_lost_fence_plain
s5r14_lost_fence_plain:
 ldr x14, [x28,x16]
.global s5r14_lost_fence_fence
s5r14_lost_fence_fence:
 nop
.global s5r14_lost_fence_return
s5r14_lost_fence_return:
 b s5r14_lost_fence_done
.global s5r14_wrong_cond_slow
s5r14_wrong_cond_slow:
.global s5r14_wrong_cond_plain
s5r14_wrong_cond_plain:
 ldr x14, [x28,x16]
.global s5r14_wrong_cond_fence
s5r14_wrong_cond_fence:
 dmb ishld
.global s5r14_wrong_cond_return
s5r14_wrong_cond_return:
 b s5r14_wrong_cond_done
.global s5r14_lost_sign_slow
s5r14_lost_sign_slow:
.global s5r14_lost_sign_plain
s5r14_lost_sign_plain:
 ldr x14, [x28,x16]
.global s5r14_lost_sign_fence
s5r14_lost_sign_fence:
 dmb ishld
.global s5r14_lost_sign_return
s5r14_lost_sign_return:
 b s5r14_lost_sign_done
.global s5r14_lost_route_slow
s5r14_lost_route_slow:
.global s5r14_lost_route_plain
s5r14_lost_route_plain:
 ldr x14, [x28,x16]
.global s5r14_lost_route_fence
s5r14_lost_route_fence:
 dmb ishld
.global s5r14_lost_route_return
s5r14_lost_route_return:
 b s5r14_lost_route_done
.global s5r14_wrong_island_slow
s5r14_wrong_island_slow:
.global s5r14_wrong_island_plain
s5r14_wrong_island_plain:
 ldr x14, [x28,x16]
.global s5r14_wrong_island_fence
s5r14_wrong_island_fence:
 dmb ishld
.global s5r14_wrong_island_return
s5r14_wrong_island_return:
 b s5r14_wrong_island_done
.global s5r14_wrong_island_I
s5r14_wrong_island_I:
 b s5r14_wrong_island_done
.global s5r16_new_slow
s5r16_new_slow:
.global s5r16_new_plain
s5r16_new_plain:
 ldr x16, [x28,x16]
.global s5r16_new_fence
s5r16_new_fence:
 dmb ishld
.global s5r16_new_return
s5r16_new_return:
 b s5r16_new_done
.global s5r16_island_slow
s5r16_island_slow:
.global s5r16_island_plain
s5r16_island_plain:
 ldr x16, [x28,x16]
.global s5r16_island_fence
s5r16_island_fence:
 dmb ishld
.global s5r16_island_return
s5r16_island_return:
 b s5r16_island_done
.global s5r16_island_I
s5r16_island_I:
 b s5r16_island_slow
.global s5r16_lost_fence_slow
s5r16_lost_fence_slow:
.global s5r16_lost_fence_plain
s5r16_lost_fence_plain:
 ldr x16, [x28,x16]
.global s5r16_lost_fence_fence
s5r16_lost_fence_fence:
 nop
.global s5r16_lost_fence_return
s5r16_lost_fence_return:
 b s5r16_lost_fence_done
.global s5r16_wrong_cond_slow
s5r16_wrong_cond_slow:
.global s5r16_wrong_cond_plain
s5r16_wrong_cond_plain:
 ldr x16, [x28,x16]
.global s5r16_wrong_cond_fence
s5r16_wrong_cond_fence:
 dmb ishld
.global s5r16_wrong_cond_return
s5r16_wrong_cond_return:
 b s5r16_wrong_cond_done
.global s5r16_lost_sign_slow
s5r16_lost_sign_slow:
.global s5r16_lost_sign_plain
s5r16_lost_sign_plain:
 ldr x16, [x28,x16]
.global s5r16_lost_sign_fence
s5r16_lost_sign_fence:
 dmb ishld
.global s5r16_lost_sign_return
s5r16_lost_sign_return:
 b s5r16_lost_sign_done
.global s5r16_lost_route_slow
s5r16_lost_route_slow:
.global s5r16_lost_route_plain
s5r16_lost_route_plain:
 ldr x16, [x28,x16]
.global s5r16_lost_route_fence
s5r16_lost_route_fence:
 dmb ishld
.global s5r16_lost_route_return
s5r16_lost_route_return:
 b s5r16_lost_route_done
.global s5r16_wrong_island_slow
s5r16_wrong_island_slow:
.global s5r16_wrong_island_plain
s5r16_wrong_island_plain:
 ldr x16, [x28,x16]
.global s5r16_wrong_island_fence
s5r16_wrong_island_fence:
 dmb ishld
.global s5r16_wrong_island_return
s5r16_wrong_island_return:
 b s5r16_wrong_island_done
.global s5r16_wrong_island_I
s5r16_wrong_island_I:
 b s5r16_wrong_island_done
.global s5r17_new_slow
s5r17_new_slow:
.global s5r17_new_plain
s5r17_new_plain:
 ldr x17, [x28,x16]
.global s5r17_new_fence
s5r17_new_fence:
 dmb ishld
.global s5r17_new_return
s5r17_new_return:
 b s5r17_new_done
.global s5r17_island_slow
s5r17_island_slow:
.global s5r17_island_plain
s5r17_island_plain:
 ldr x17, [x28,x16]
.global s5r17_island_fence
s5r17_island_fence:
 dmb ishld
.global s5r17_island_return
s5r17_island_return:
 b s5r17_island_done
.global s5r17_island_I
s5r17_island_I:
 b s5r17_island_slow
.global s5r17_lost_fence_slow
s5r17_lost_fence_slow:
.global s5r17_lost_fence_plain
s5r17_lost_fence_plain:
 ldr x17, [x28,x16]
.global s5r17_lost_fence_fence
s5r17_lost_fence_fence:
 nop
.global s5r17_lost_fence_return
s5r17_lost_fence_return:
 b s5r17_lost_fence_done
.global s5r17_wrong_cond_slow
s5r17_wrong_cond_slow:
.global s5r17_wrong_cond_plain
s5r17_wrong_cond_plain:
 ldr x17, [x28,x16]
.global s5r17_wrong_cond_fence
s5r17_wrong_cond_fence:
 dmb ishld
.global s5r17_wrong_cond_return
s5r17_wrong_cond_return:
 b s5r17_wrong_cond_done
.global s5r17_lost_sign_slow
s5r17_lost_sign_slow:
.global s5r17_lost_sign_plain
s5r17_lost_sign_plain:
 ldr x17, [x28,x16]
.global s5r17_lost_sign_fence
s5r17_lost_sign_fence:
 dmb ishld
.global s5r17_lost_sign_return
s5r17_lost_sign_return:
 b s5r17_lost_sign_done
.global s5r17_lost_route_slow
s5r17_lost_route_slow:
.global s5r17_lost_route_plain
s5r17_lost_route_plain:
 ldr x17, [x28,x16]
.global s5r17_lost_route_fence
s5r17_lost_route_fence:
 dmb ishld
.global s5r17_lost_route_return
s5r17_lost_route_return:
 b s5r17_lost_route_done
.global s5r17_wrong_island_slow
s5r17_wrong_island_slow:
.global s5r17_wrong_island_plain
s5r17_wrong_island_plain:
 ldr x17, [x28,x16]
.global s5r17_wrong_island_fence
s5r17_wrong_island_fence:
 dmb ishld
.global s5r17_wrong_island_return
s5r17_wrong_island_return:
 b s5r17_wrong_island_done
.global s5r17_wrong_island_I
s5r17_wrong_island_I:
 b s5r17_wrong_island_done
.global s5r20_new_slow
s5r20_new_slow:
.global s5r20_new_plain
s5r20_new_plain:
 ldr x20, [x28,x16]
.global s5r20_new_fence
s5r20_new_fence:
 dmb ishld
.global s5r20_new_return
s5r20_new_return:
 b s5r20_new_done
.global s5r20_island_slow
s5r20_island_slow:
.global s5r20_island_plain
s5r20_island_plain:
 ldr x20, [x28,x16]
.global s5r20_island_fence
s5r20_island_fence:
 dmb ishld
.global s5r20_island_return
s5r20_island_return:
 b s5r20_island_done
.global s5r20_island_I
s5r20_island_I:
 b s5r20_island_slow
.global s5r20_lost_fence_slow
s5r20_lost_fence_slow:
.global s5r20_lost_fence_plain
s5r20_lost_fence_plain:
 ldr x20, [x28,x16]
.global s5r20_lost_fence_fence
s5r20_lost_fence_fence:
 nop
.global s5r20_lost_fence_return
s5r20_lost_fence_return:
 b s5r20_lost_fence_done
.global s5r20_wrong_cond_slow
s5r20_wrong_cond_slow:
.global s5r20_wrong_cond_plain
s5r20_wrong_cond_plain:
 ldr x20, [x28,x16]
.global s5r20_wrong_cond_fence
s5r20_wrong_cond_fence:
 dmb ishld
.global s5r20_wrong_cond_return
s5r20_wrong_cond_return:
 b s5r20_wrong_cond_done
.global s5r20_lost_sign_slow
s5r20_lost_sign_slow:
.global s5r20_lost_sign_plain
s5r20_lost_sign_plain:
 ldr x20, [x28,x16]
.global s5r20_lost_sign_fence
s5r20_lost_sign_fence:
 dmb ishld
.global s5r20_lost_sign_return
s5r20_lost_sign_return:
 b s5r20_lost_sign_done
.global s5r20_lost_route_slow
s5r20_lost_route_slow:
.global s5r20_lost_route_plain
s5r20_lost_route_plain:
 ldr x20, [x28,x16]
.global s5r20_lost_route_fence
s5r20_lost_route_fence:
 dmb ishld
.global s5r20_lost_route_return
s5r20_lost_route_return:
 b s5r20_lost_route_done
.global s5r20_wrong_island_slow
s5r20_wrong_island_slow:
.global s5r20_wrong_island_plain
s5r20_wrong_island_plain:
 ldr x20, [x28,x16]
.global s5r20_wrong_island_fence
s5r20_wrong_island_fence:
 dmb ishld
.global s5r20_wrong_island_return
s5r20_wrong_island_return:
 b s5r20_wrong_island_done
.global s5r20_wrong_island_I
s5r20_wrong_island_I:
 b s5r20_wrong_island_done
.global s6r14_new_slow
s6r14_new_slow:
.global s6r14_new_fence
s6r14_new_fence:
 dmb ish
.global s6r14_new_plain
s6r14_new_plain:
 strh w14, [x28,x16]
.global s6r14_new_return
s6r14_new_return:
 b s6r14_new_done
.global s6r14_island_slow
s6r14_island_slow:
.global s6r14_island_fence
s6r14_island_fence:
 dmb ish
.global s6r14_island_plain
s6r14_island_plain:
 strh w14, [x28,x16]
.global s6r14_island_return
s6r14_island_return:
 b s6r14_island_done
.global s6r14_island_I
s6r14_island_I:
 b s6r14_island_slow
.global s6r14_lost_fence_slow
s6r14_lost_fence_slow:
.global s6r14_lost_fence_fence
s6r14_lost_fence_fence:
 nop
.global s6r14_lost_fence_plain
s6r14_lost_fence_plain:
 strh w14, [x28,x16]
.global s6r14_lost_fence_return
s6r14_lost_fence_return:
 b s6r14_lost_fence_done
.global s6r14_wrong_cond_slow
s6r14_wrong_cond_slow:
.global s6r14_wrong_cond_fence
s6r14_wrong_cond_fence:
 dmb ish
.global s6r14_wrong_cond_plain
s6r14_wrong_cond_plain:
 strh w14, [x28,x16]
.global s6r14_wrong_cond_return
s6r14_wrong_cond_return:
 b s6r14_wrong_cond_done
.global s6r14_lost_sign_slow
s6r14_lost_sign_slow:
.global s6r14_lost_sign_fence
s6r14_lost_sign_fence:
 dmb ish
.global s6r14_lost_sign_plain
s6r14_lost_sign_plain:
 strh w14, [x28,x16]
.global s6r14_lost_sign_return
s6r14_lost_sign_return:
 b s6r14_lost_sign_done
.global s6r14_lost_route_slow
s6r14_lost_route_slow:
.global s6r14_lost_route_fence
s6r14_lost_route_fence:
 dmb ish
.global s6r14_lost_route_plain
s6r14_lost_route_plain:
 strh w14, [x28,x16]
.global s6r14_lost_route_return
s6r14_lost_route_return:
 b s6r14_lost_route_done
.global s6r14_wrong_island_slow
s6r14_wrong_island_slow:
.global s6r14_wrong_island_fence
s6r14_wrong_island_fence:
 dmb ish
.global s6r14_wrong_island_plain
s6r14_wrong_island_plain:
 strh w14, [x28,x16]
.global s6r14_wrong_island_return
s6r14_wrong_island_return:
 b s6r14_wrong_island_done
.global s6r14_wrong_island_I
s6r14_wrong_island_I:
 b s6r14_wrong_island_done
.global s6r16_new_slow
s6r16_new_slow:
.global s6r16_new_fence
s6r16_new_fence:
 dmb ish
.global s6r16_new_plain
s6r16_new_plain:
 strh w16, [x28,x16]
.global s6r16_new_return
s6r16_new_return:
 b s6r16_new_done
.global s6r16_island_slow
s6r16_island_slow:
.global s6r16_island_fence
s6r16_island_fence:
 dmb ish
.global s6r16_island_plain
s6r16_island_plain:
 strh w16, [x28,x16]
.global s6r16_island_return
s6r16_island_return:
 b s6r16_island_done
.global s6r16_island_I
s6r16_island_I:
 b s6r16_island_slow
.global s6r16_lost_fence_slow
s6r16_lost_fence_slow:
.global s6r16_lost_fence_fence
s6r16_lost_fence_fence:
 nop
.global s6r16_lost_fence_plain
s6r16_lost_fence_plain:
 strh w16, [x28,x16]
.global s6r16_lost_fence_return
s6r16_lost_fence_return:
 b s6r16_lost_fence_done
.global s6r16_wrong_cond_slow
s6r16_wrong_cond_slow:
.global s6r16_wrong_cond_fence
s6r16_wrong_cond_fence:
 dmb ish
.global s6r16_wrong_cond_plain
s6r16_wrong_cond_plain:
 strh w16, [x28,x16]
.global s6r16_wrong_cond_return
s6r16_wrong_cond_return:
 b s6r16_wrong_cond_done
.global s6r16_lost_sign_slow
s6r16_lost_sign_slow:
.global s6r16_lost_sign_fence
s6r16_lost_sign_fence:
 dmb ish
.global s6r16_lost_sign_plain
s6r16_lost_sign_plain:
 strh w16, [x28,x16]
.global s6r16_lost_sign_return
s6r16_lost_sign_return:
 b s6r16_lost_sign_done
.global s6r16_lost_route_slow
s6r16_lost_route_slow:
.global s6r16_lost_route_fence
s6r16_lost_route_fence:
 dmb ish
.global s6r16_lost_route_plain
s6r16_lost_route_plain:
 strh w16, [x28,x16]
.global s6r16_lost_route_return
s6r16_lost_route_return:
 b s6r16_lost_route_done
.global s6r16_wrong_island_slow
s6r16_wrong_island_slow:
.global s6r16_wrong_island_fence
s6r16_wrong_island_fence:
 dmb ish
.global s6r16_wrong_island_plain
s6r16_wrong_island_plain:
 strh w16, [x28,x16]
.global s6r16_wrong_island_return
s6r16_wrong_island_return:
 b s6r16_wrong_island_done
.global s6r16_wrong_island_I
s6r16_wrong_island_I:
 b s6r16_wrong_island_done
.global s6r17_new_slow
s6r17_new_slow:
.global s6r17_new_fence
s6r17_new_fence:
 dmb ish
.global s6r17_new_plain
s6r17_new_plain:
 strh w17, [x28,x16]
.global s6r17_new_return
s6r17_new_return:
 b s6r17_new_done
.global s6r17_island_slow
s6r17_island_slow:
.global s6r17_island_fence
s6r17_island_fence:
 dmb ish
.global s6r17_island_plain
s6r17_island_plain:
 strh w17, [x28,x16]
.global s6r17_island_return
s6r17_island_return:
 b s6r17_island_done
.global s6r17_island_I
s6r17_island_I:
 b s6r17_island_slow
.global s6r17_lost_fence_slow
s6r17_lost_fence_slow:
.global s6r17_lost_fence_fence
s6r17_lost_fence_fence:
 nop
.global s6r17_lost_fence_plain
s6r17_lost_fence_plain:
 strh w17, [x28,x16]
.global s6r17_lost_fence_return
s6r17_lost_fence_return:
 b s6r17_lost_fence_done
.global s6r17_wrong_cond_slow
s6r17_wrong_cond_slow:
.global s6r17_wrong_cond_fence
s6r17_wrong_cond_fence:
 dmb ish
.global s6r17_wrong_cond_plain
s6r17_wrong_cond_plain:
 strh w17, [x28,x16]
.global s6r17_wrong_cond_return
s6r17_wrong_cond_return:
 b s6r17_wrong_cond_done
.global s6r17_lost_sign_slow
s6r17_lost_sign_slow:
.global s6r17_lost_sign_fence
s6r17_lost_sign_fence:
 dmb ish
.global s6r17_lost_sign_plain
s6r17_lost_sign_plain:
 strh w17, [x28,x16]
.global s6r17_lost_sign_return
s6r17_lost_sign_return:
 b s6r17_lost_sign_done
.global s6r17_lost_route_slow
s6r17_lost_route_slow:
.global s6r17_lost_route_fence
s6r17_lost_route_fence:
 dmb ish
.global s6r17_lost_route_plain
s6r17_lost_route_plain:
 strh w17, [x28,x16]
.global s6r17_lost_route_return
s6r17_lost_route_return:
 b s6r17_lost_route_done
.global s6r17_wrong_island_slow
s6r17_wrong_island_slow:
.global s6r17_wrong_island_fence
s6r17_wrong_island_fence:
 dmb ish
.global s6r17_wrong_island_plain
s6r17_wrong_island_plain:
 strh w17, [x28,x16]
.global s6r17_wrong_island_return
s6r17_wrong_island_return:
 b s6r17_wrong_island_done
.global s6r17_wrong_island_I
s6r17_wrong_island_I:
 b s6r17_wrong_island_done
.global s6r20_new_slow
s6r20_new_slow:
.global s6r20_new_fence
s6r20_new_fence:
 dmb ish
.global s6r20_new_plain
s6r20_new_plain:
 strh w20, [x28,x16]
.global s6r20_new_return
s6r20_new_return:
 b s6r20_new_done
.global s6r20_island_slow
s6r20_island_slow:
.global s6r20_island_fence
s6r20_island_fence:
 dmb ish
.global s6r20_island_plain
s6r20_island_plain:
 strh w20, [x28,x16]
.global s6r20_island_return
s6r20_island_return:
 b s6r20_island_done
.global s6r20_island_I
s6r20_island_I:
 b s6r20_island_slow
.global s6r20_lost_fence_slow
s6r20_lost_fence_slow:
.global s6r20_lost_fence_fence
s6r20_lost_fence_fence:
 nop
.global s6r20_lost_fence_plain
s6r20_lost_fence_plain:
 strh w20, [x28,x16]
.global s6r20_lost_fence_return
s6r20_lost_fence_return:
 b s6r20_lost_fence_done
.global s6r20_wrong_cond_slow
s6r20_wrong_cond_slow:
.global s6r20_wrong_cond_fence
s6r20_wrong_cond_fence:
 dmb ish
.global s6r20_wrong_cond_plain
s6r20_wrong_cond_plain:
 strh w20, [x28,x16]
.global s6r20_wrong_cond_return
s6r20_wrong_cond_return:
 b s6r20_wrong_cond_done
.global s6r20_lost_sign_slow
s6r20_lost_sign_slow:
.global s6r20_lost_sign_fence
s6r20_lost_sign_fence:
 dmb ish
.global s6r20_lost_sign_plain
s6r20_lost_sign_plain:
 strh w20, [x28,x16]
.global s6r20_lost_sign_return
s6r20_lost_sign_return:
 b s6r20_lost_sign_done
.global s6r20_lost_route_slow
s6r20_lost_route_slow:
.global s6r20_lost_route_fence
s6r20_lost_route_fence:
 dmb ish
.global s6r20_lost_route_plain
s6r20_lost_route_plain:
 strh w20, [x28,x16]
.global s6r20_lost_route_return
s6r20_lost_route_return:
 b s6r20_lost_route_done
.global s6r20_wrong_island_slow
s6r20_wrong_island_slow:
.global s6r20_wrong_island_fence
s6r20_wrong_island_fence:
 dmb ish
.global s6r20_wrong_island_plain
s6r20_wrong_island_plain:
 strh w20, [x28,x16]
.global s6r20_wrong_island_return
s6r20_wrong_island_return:
 b s6r20_wrong_island_done
.global s6r20_wrong_island_I
s6r20_wrong_island_I:
 b s6r20_wrong_island_done
.global s7r14_new_slow
s7r14_new_slow:
.global s7r14_new_fence
s7r14_new_fence:
 dmb ish
.global s7r14_new_plain
s7r14_new_plain:
 str w14, [x28,x16]
.global s7r14_new_return
s7r14_new_return:
 b s7r14_new_done
.global s7r14_island_slow
s7r14_island_slow:
.global s7r14_island_fence
s7r14_island_fence:
 dmb ish
.global s7r14_island_plain
s7r14_island_plain:
 str w14, [x28,x16]
.global s7r14_island_return
s7r14_island_return:
 b s7r14_island_done
.global s7r14_island_I
s7r14_island_I:
 b s7r14_island_slow
.global s7r14_lost_fence_slow
s7r14_lost_fence_slow:
.global s7r14_lost_fence_fence
s7r14_lost_fence_fence:
 nop
.global s7r14_lost_fence_plain
s7r14_lost_fence_plain:
 str w14, [x28,x16]
.global s7r14_lost_fence_return
s7r14_lost_fence_return:
 b s7r14_lost_fence_done
.global s7r14_wrong_cond_slow
s7r14_wrong_cond_slow:
.global s7r14_wrong_cond_fence
s7r14_wrong_cond_fence:
 dmb ish
.global s7r14_wrong_cond_plain
s7r14_wrong_cond_plain:
 str w14, [x28,x16]
.global s7r14_wrong_cond_return
s7r14_wrong_cond_return:
 b s7r14_wrong_cond_done
.global s7r14_lost_sign_slow
s7r14_lost_sign_slow:
.global s7r14_lost_sign_fence
s7r14_lost_sign_fence:
 dmb ish
.global s7r14_lost_sign_plain
s7r14_lost_sign_plain:
 str w14, [x28,x16]
.global s7r14_lost_sign_return
s7r14_lost_sign_return:
 b s7r14_lost_sign_done
.global s7r14_lost_route_slow
s7r14_lost_route_slow:
.global s7r14_lost_route_fence
s7r14_lost_route_fence:
 dmb ish
.global s7r14_lost_route_plain
s7r14_lost_route_plain:
 str w14, [x28,x16]
.global s7r14_lost_route_return
s7r14_lost_route_return:
 b s7r14_lost_route_done
.global s7r14_wrong_island_slow
s7r14_wrong_island_slow:
.global s7r14_wrong_island_fence
s7r14_wrong_island_fence:
 dmb ish
.global s7r14_wrong_island_plain
s7r14_wrong_island_plain:
 str w14, [x28,x16]
.global s7r14_wrong_island_return
s7r14_wrong_island_return:
 b s7r14_wrong_island_done
.global s7r14_wrong_island_I
s7r14_wrong_island_I:
 b s7r14_wrong_island_done
.global s7r16_new_slow
s7r16_new_slow:
.global s7r16_new_fence
s7r16_new_fence:
 dmb ish
.global s7r16_new_plain
s7r16_new_plain:
 str w16, [x28,x16]
.global s7r16_new_return
s7r16_new_return:
 b s7r16_new_done
.global s7r16_island_slow
s7r16_island_slow:
.global s7r16_island_fence
s7r16_island_fence:
 dmb ish
.global s7r16_island_plain
s7r16_island_plain:
 str w16, [x28,x16]
.global s7r16_island_return
s7r16_island_return:
 b s7r16_island_done
.global s7r16_island_I
s7r16_island_I:
 b s7r16_island_slow
.global s7r16_lost_fence_slow
s7r16_lost_fence_slow:
.global s7r16_lost_fence_fence
s7r16_lost_fence_fence:
 nop
.global s7r16_lost_fence_plain
s7r16_lost_fence_plain:
 str w16, [x28,x16]
.global s7r16_lost_fence_return
s7r16_lost_fence_return:
 b s7r16_lost_fence_done
.global s7r16_wrong_cond_slow
s7r16_wrong_cond_slow:
.global s7r16_wrong_cond_fence
s7r16_wrong_cond_fence:
 dmb ish
.global s7r16_wrong_cond_plain
s7r16_wrong_cond_plain:
 str w16, [x28,x16]
.global s7r16_wrong_cond_return
s7r16_wrong_cond_return:
 b s7r16_wrong_cond_done
.global s7r16_lost_sign_slow
s7r16_lost_sign_slow:
.global s7r16_lost_sign_fence
s7r16_lost_sign_fence:
 dmb ish
.global s7r16_lost_sign_plain
s7r16_lost_sign_plain:
 str w16, [x28,x16]
.global s7r16_lost_sign_return
s7r16_lost_sign_return:
 b s7r16_lost_sign_done
.global s7r16_lost_route_slow
s7r16_lost_route_slow:
.global s7r16_lost_route_fence
s7r16_lost_route_fence:
 dmb ish
.global s7r16_lost_route_plain
s7r16_lost_route_plain:
 str w16, [x28,x16]
.global s7r16_lost_route_return
s7r16_lost_route_return:
 b s7r16_lost_route_done
.global s7r16_wrong_island_slow
s7r16_wrong_island_slow:
.global s7r16_wrong_island_fence
s7r16_wrong_island_fence:
 dmb ish
.global s7r16_wrong_island_plain
s7r16_wrong_island_plain:
 str w16, [x28,x16]
.global s7r16_wrong_island_return
s7r16_wrong_island_return:
 b s7r16_wrong_island_done
.global s7r16_wrong_island_I
s7r16_wrong_island_I:
 b s7r16_wrong_island_done
.global s7r17_new_slow
s7r17_new_slow:
.global s7r17_new_fence
s7r17_new_fence:
 dmb ish
.global s7r17_new_plain
s7r17_new_plain:
 str w17, [x28,x16]
.global s7r17_new_return
s7r17_new_return:
 b s7r17_new_done
.global s7r17_island_slow
s7r17_island_slow:
.global s7r17_island_fence
s7r17_island_fence:
 dmb ish
.global s7r17_island_plain
s7r17_island_plain:
 str w17, [x28,x16]
.global s7r17_island_return
s7r17_island_return:
 b s7r17_island_done
.global s7r17_island_I
s7r17_island_I:
 b s7r17_island_slow
.global s7r17_lost_fence_slow
s7r17_lost_fence_slow:
.global s7r17_lost_fence_fence
s7r17_lost_fence_fence:
 nop
.global s7r17_lost_fence_plain
s7r17_lost_fence_plain:
 str w17, [x28,x16]
.global s7r17_lost_fence_return
s7r17_lost_fence_return:
 b s7r17_lost_fence_done
.global s7r17_wrong_cond_slow
s7r17_wrong_cond_slow:
.global s7r17_wrong_cond_fence
s7r17_wrong_cond_fence:
 dmb ish
.global s7r17_wrong_cond_plain
s7r17_wrong_cond_plain:
 str w17, [x28,x16]
.global s7r17_wrong_cond_return
s7r17_wrong_cond_return:
 b s7r17_wrong_cond_done
.global s7r17_lost_sign_slow
s7r17_lost_sign_slow:
.global s7r17_lost_sign_fence
s7r17_lost_sign_fence:
 dmb ish
.global s7r17_lost_sign_plain
s7r17_lost_sign_plain:
 str w17, [x28,x16]
.global s7r17_lost_sign_return
s7r17_lost_sign_return:
 b s7r17_lost_sign_done
.global s7r17_lost_route_slow
s7r17_lost_route_slow:
.global s7r17_lost_route_fence
s7r17_lost_route_fence:
 dmb ish
.global s7r17_lost_route_plain
s7r17_lost_route_plain:
 str w17, [x28,x16]
.global s7r17_lost_route_return
s7r17_lost_route_return:
 b s7r17_lost_route_done
.global s7r17_wrong_island_slow
s7r17_wrong_island_slow:
.global s7r17_wrong_island_fence
s7r17_wrong_island_fence:
 dmb ish
.global s7r17_wrong_island_plain
s7r17_wrong_island_plain:
 str w17, [x28,x16]
.global s7r17_wrong_island_return
s7r17_wrong_island_return:
 b s7r17_wrong_island_done
.global s7r17_wrong_island_I
s7r17_wrong_island_I:
 b s7r17_wrong_island_done
.global s7r20_new_slow
s7r20_new_slow:
.global s7r20_new_fence
s7r20_new_fence:
 dmb ish
.global s7r20_new_plain
s7r20_new_plain:
 str w20, [x28,x16]
.global s7r20_new_return
s7r20_new_return:
 b s7r20_new_done
.global s7r20_island_slow
s7r20_island_slow:
.global s7r20_island_fence
s7r20_island_fence:
 dmb ish
.global s7r20_island_plain
s7r20_island_plain:
 str w20, [x28,x16]
.global s7r20_island_return
s7r20_island_return:
 b s7r20_island_done
.global s7r20_island_I
s7r20_island_I:
 b s7r20_island_slow
.global s7r20_lost_fence_slow
s7r20_lost_fence_slow:
.global s7r20_lost_fence_fence
s7r20_lost_fence_fence:
 nop
.global s7r20_lost_fence_plain
s7r20_lost_fence_plain:
 str w20, [x28,x16]
.global s7r20_lost_fence_return
s7r20_lost_fence_return:
 b s7r20_lost_fence_done
.global s7r20_wrong_cond_slow
s7r20_wrong_cond_slow:
.global s7r20_wrong_cond_fence
s7r20_wrong_cond_fence:
 dmb ish
.global s7r20_wrong_cond_plain
s7r20_wrong_cond_plain:
 str w20, [x28,x16]
.global s7r20_wrong_cond_return
s7r20_wrong_cond_return:
 b s7r20_wrong_cond_done
.global s7r20_lost_sign_slow
s7r20_lost_sign_slow:
.global s7r20_lost_sign_fence
s7r20_lost_sign_fence:
 dmb ish
.global s7r20_lost_sign_plain
s7r20_lost_sign_plain:
 str w20, [x28,x16]
.global s7r20_lost_sign_return
s7r20_lost_sign_return:
 b s7r20_lost_sign_done
.global s7r20_lost_route_slow
s7r20_lost_route_slow:
.global s7r20_lost_route_fence
s7r20_lost_route_fence:
 dmb ish
.global s7r20_lost_route_plain
s7r20_lost_route_plain:
 str w20, [x28,x16]
.global s7r20_lost_route_return
s7r20_lost_route_return:
 b s7r20_lost_route_done
.global s7r20_wrong_island_slow
s7r20_wrong_island_slow:
.global s7r20_wrong_island_fence
s7r20_wrong_island_fence:
 dmb ish
.global s7r20_wrong_island_plain
s7r20_wrong_island_plain:
 str w20, [x28,x16]
.global s7r20_wrong_island_return
s7r20_wrong_island_return:
 b s7r20_wrong_island_done
.global s7r20_wrong_island_I
s7r20_wrong_island_I:
 b s7r20_wrong_island_done
.global s8r14_new_slow
s8r14_new_slow:
.global s8r14_new_fence
s8r14_new_fence:
 dmb ish
.global s8r14_new_plain
s8r14_new_plain:
 str x14, [x28,x16]
.global s8r14_new_return
s8r14_new_return:
 b s8r14_new_done
.global s8r14_island_slow
s8r14_island_slow:
.global s8r14_island_fence
s8r14_island_fence:
 dmb ish
.global s8r14_island_plain
s8r14_island_plain:
 str x14, [x28,x16]
.global s8r14_island_return
s8r14_island_return:
 b s8r14_island_done
.global s8r14_island_I
s8r14_island_I:
 b s8r14_island_slow
.global s8r14_lost_fence_slow
s8r14_lost_fence_slow:
.global s8r14_lost_fence_fence
s8r14_lost_fence_fence:
 nop
.global s8r14_lost_fence_plain
s8r14_lost_fence_plain:
 str x14, [x28,x16]
.global s8r14_lost_fence_return
s8r14_lost_fence_return:
 b s8r14_lost_fence_done
.global s8r14_wrong_cond_slow
s8r14_wrong_cond_slow:
.global s8r14_wrong_cond_fence
s8r14_wrong_cond_fence:
 dmb ish
.global s8r14_wrong_cond_plain
s8r14_wrong_cond_plain:
 str x14, [x28,x16]
.global s8r14_wrong_cond_return
s8r14_wrong_cond_return:
 b s8r14_wrong_cond_done
.global s8r14_lost_sign_slow
s8r14_lost_sign_slow:
.global s8r14_lost_sign_fence
s8r14_lost_sign_fence:
 dmb ish
.global s8r14_lost_sign_plain
s8r14_lost_sign_plain:
 str x14, [x28,x16]
.global s8r14_lost_sign_return
s8r14_lost_sign_return:
 b s8r14_lost_sign_done
.global s8r14_lost_route_slow
s8r14_lost_route_slow:
.global s8r14_lost_route_fence
s8r14_lost_route_fence:
 dmb ish
.global s8r14_lost_route_plain
s8r14_lost_route_plain:
 str x14, [x28,x16]
.global s8r14_lost_route_return
s8r14_lost_route_return:
 b s8r14_lost_route_done
.global s8r14_wrong_island_slow
s8r14_wrong_island_slow:
.global s8r14_wrong_island_fence
s8r14_wrong_island_fence:
 dmb ish
.global s8r14_wrong_island_plain
s8r14_wrong_island_plain:
 str x14, [x28,x16]
.global s8r14_wrong_island_return
s8r14_wrong_island_return:
 b s8r14_wrong_island_done
.global s8r14_wrong_island_I
s8r14_wrong_island_I:
 b s8r14_wrong_island_done
.global s8r16_new_slow
s8r16_new_slow:
.global s8r16_new_fence
s8r16_new_fence:
 dmb ish
.global s8r16_new_plain
s8r16_new_plain:
 str x16, [x28,x16]
.global s8r16_new_return
s8r16_new_return:
 b s8r16_new_done
.global s8r16_island_slow
s8r16_island_slow:
.global s8r16_island_fence
s8r16_island_fence:
 dmb ish
.global s8r16_island_plain
s8r16_island_plain:
 str x16, [x28,x16]
.global s8r16_island_return
s8r16_island_return:
 b s8r16_island_done
.global s8r16_island_I
s8r16_island_I:
 b s8r16_island_slow
.global s8r16_lost_fence_slow
s8r16_lost_fence_slow:
.global s8r16_lost_fence_fence
s8r16_lost_fence_fence:
 nop
.global s8r16_lost_fence_plain
s8r16_lost_fence_plain:
 str x16, [x28,x16]
.global s8r16_lost_fence_return
s8r16_lost_fence_return:
 b s8r16_lost_fence_done
.global s8r16_wrong_cond_slow
s8r16_wrong_cond_slow:
.global s8r16_wrong_cond_fence
s8r16_wrong_cond_fence:
 dmb ish
.global s8r16_wrong_cond_plain
s8r16_wrong_cond_plain:
 str x16, [x28,x16]
.global s8r16_wrong_cond_return
s8r16_wrong_cond_return:
 b s8r16_wrong_cond_done
.global s8r16_lost_sign_slow
s8r16_lost_sign_slow:
.global s8r16_lost_sign_fence
s8r16_lost_sign_fence:
 dmb ish
.global s8r16_lost_sign_plain
s8r16_lost_sign_plain:
 str x16, [x28,x16]
.global s8r16_lost_sign_return
s8r16_lost_sign_return:
 b s8r16_lost_sign_done
.global s8r16_lost_route_slow
s8r16_lost_route_slow:
.global s8r16_lost_route_fence
s8r16_lost_route_fence:
 dmb ish
.global s8r16_lost_route_plain
s8r16_lost_route_plain:
 str x16, [x28,x16]
.global s8r16_lost_route_return
s8r16_lost_route_return:
 b s8r16_lost_route_done
.global s8r16_wrong_island_slow
s8r16_wrong_island_slow:
.global s8r16_wrong_island_fence
s8r16_wrong_island_fence:
 dmb ish
.global s8r16_wrong_island_plain
s8r16_wrong_island_plain:
 str x16, [x28,x16]
.global s8r16_wrong_island_return
s8r16_wrong_island_return:
 b s8r16_wrong_island_done
.global s8r16_wrong_island_I
s8r16_wrong_island_I:
 b s8r16_wrong_island_done
.global s8r17_new_slow
s8r17_new_slow:
.global s8r17_new_fence
s8r17_new_fence:
 dmb ish
.global s8r17_new_plain
s8r17_new_plain:
 str x17, [x28,x16]
.global s8r17_new_return
s8r17_new_return:
 b s8r17_new_done
.global s8r17_island_slow
s8r17_island_slow:
.global s8r17_island_fence
s8r17_island_fence:
 dmb ish
.global s8r17_island_plain
s8r17_island_plain:
 str x17, [x28,x16]
.global s8r17_island_return
s8r17_island_return:
 b s8r17_island_done
.global s8r17_island_I
s8r17_island_I:
 b s8r17_island_slow
.global s8r17_lost_fence_slow
s8r17_lost_fence_slow:
.global s8r17_lost_fence_fence
s8r17_lost_fence_fence:
 nop
.global s8r17_lost_fence_plain
s8r17_lost_fence_plain:
 str x17, [x28,x16]
.global s8r17_lost_fence_return
s8r17_lost_fence_return:
 b s8r17_lost_fence_done
.global s8r17_wrong_cond_slow
s8r17_wrong_cond_slow:
.global s8r17_wrong_cond_fence
s8r17_wrong_cond_fence:
 dmb ish
.global s8r17_wrong_cond_plain
s8r17_wrong_cond_plain:
 str x17, [x28,x16]
.global s8r17_wrong_cond_return
s8r17_wrong_cond_return:
 b s8r17_wrong_cond_done
.global s8r17_lost_sign_slow
s8r17_lost_sign_slow:
.global s8r17_lost_sign_fence
s8r17_lost_sign_fence:
 dmb ish
.global s8r17_lost_sign_plain
s8r17_lost_sign_plain:
 str x17, [x28,x16]
.global s8r17_lost_sign_return
s8r17_lost_sign_return:
 b s8r17_lost_sign_done
.global s8r17_lost_route_slow
s8r17_lost_route_slow:
.global s8r17_lost_route_fence
s8r17_lost_route_fence:
 dmb ish
.global s8r17_lost_route_plain
s8r17_lost_route_plain:
 str x17, [x28,x16]
.global s8r17_lost_route_return
s8r17_lost_route_return:
 b s8r17_lost_route_done
.global s8r17_wrong_island_slow
s8r17_wrong_island_slow:
.global s8r17_wrong_island_fence
s8r17_wrong_island_fence:
 dmb ish
.global s8r17_wrong_island_plain
s8r17_wrong_island_plain:
 str x17, [x28,x16]
.global s8r17_wrong_island_return
s8r17_wrong_island_return:
 b s8r17_wrong_island_done
.global s8r17_wrong_island_I
s8r17_wrong_island_I:
 b s8r17_wrong_island_done
.global s8r20_new_slow
s8r20_new_slow:
.global s8r20_new_fence
s8r20_new_fence:
 dmb ish
.global s8r20_new_plain
s8r20_new_plain:
 str x20, [x28,x16]
.global s8r20_new_return
s8r20_new_return:
 b s8r20_new_done
.global s8r20_island_slow
s8r20_island_slow:
.global s8r20_island_fence
s8r20_island_fence:
 dmb ish
.global s8r20_island_plain
s8r20_island_plain:
 str x20, [x28,x16]
.global s8r20_island_return
s8r20_island_return:
 b s8r20_island_done
.global s8r20_island_I
s8r20_island_I:
 b s8r20_island_slow
.global s8r20_lost_fence_slow
s8r20_lost_fence_slow:
.global s8r20_lost_fence_fence
s8r20_lost_fence_fence:
 nop
.global s8r20_lost_fence_plain
s8r20_lost_fence_plain:
 str x20, [x28,x16]
.global s8r20_lost_fence_return
s8r20_lost_fence_return:
 b s8r20_lost_fence_done
.global s8r20_wrong_cond_slow
s8r20_wrong_cond_slow:
.global s8r20_wrong_cond_fence
s8r20_wrong_cond_fence:
 dmb ish
.global s8r20_wrong_cond_plain
s8r20_wrong_cond_plain:
 str x20, [x28,x16]
.global s8r20_wrong_cond_return
s8r20_wrong_cond_return:
 b s8r20_wrong_cond_done
.global s8r20_lost_sign_slow
s8r20_lost_sign_slow:
.global s8r20_lost_sign_fence
s8r20_lost_sign_fence:
 dmb ish
.global s8r20_lost_sign_plain
s8r20_lost_sign_plain:
 str x20, [x28,x16]
.global s8r20_lost_sign_return
s8r20_lost_sign_return:
 b s8r20_lost_sign_done
.global s8r20_lost_route_slow
s8r20_lost_route_slow:
.global s8r20_lost_route_fence
s8r20_lost_route_fence:
 dmb ish
.global s8r20_lost_route_plain
s8r20_lost_route_plain:
 str x20, [x28,x16]
.global s8r20_lost_route_return
s8r20_lost_route_return:
 b s8r20_lost_route_done
.global s8r20_wrong_island_slow
s8r20_wrong_island_slow:
.global s8r20_wrong_island_fence
s8r20_wrong_island_fence:
 dmb ish
.global s8r20_wrong_island_plain
s8r20_wrong_island_plain:
 str x20, [x28,x16]
.global s8r20_wrong_island_return
s8r20_wrong_island_return:
 b s8r20_wrong_island_done
.global s8r20_wrong_island_I
s8r20_wrong_island_I:
 b s8r20_wrong_island_done
.section .note.GNU-stack,"",%progbits
