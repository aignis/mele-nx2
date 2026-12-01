#pragma once
#ifdef __cplusplus
extern "C" {
#endif
/* One session, initialized before guest. begin closes admission without waiting.
 * poll(expired) is nonblocking; expiration permanently latches PARTIAL (2).
 * phases RUNNING=0 STOPPING=1 PARTIAL=2 READY=3 CLOSING=4 DESTROYED=5.
 * READY proves graphics only. Runtime must independently prove all other roles.
 * No destructor/arena cleanup is permitted unless destroy_allowed returns 1.
 */
int lift_vc_safe_stop_begin(void);
unsigned lift_vc_safe_stop_poll(int deadline_expired);
unsigned lift_vc_safe_stop_proofs(void);
int lift_vc_safe_stop_destroy_allowed(void);
/* Runtime supplies this strong symbol: 1 ONLY after all external producers have
 * stopped/joined, closed their admission and cannot touch guest/graphics memory.
 * Missing symbol fails closed; this is not a request to stop those producers. */
int lift_safe_graphics_external_quiescent(void);
#ifdef __cplusplus
}
#endif
