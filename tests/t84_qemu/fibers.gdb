printf "T84_ALL_COOPERATIVE_FIBER_CONTEXTS\n"
printf "MAIN current_slot=%d\n", g_current_idx
p g_main_ctx
set $i = 0
while $i < sizeof(g_threads)/sizeof(g_threads[0])
  if g_threads[$i].state != 0
    printf "FIBER slot=%d state=%d guest_fn=%#lx guest_sp=%#lx\n", $i, g_threads[$i].state, g_threads[$i].guest_fn, g_threads[$i].guest_sp
    p g_threads[$i].ctx
    if g_threads[$i].ctx.sp != 0
      x/32gx g_threads[$i].ctx.sp
    end
  end
  set $i = $i + 1
end
printf "T84_STACK_CAPTURE_COMPLETE\n"
