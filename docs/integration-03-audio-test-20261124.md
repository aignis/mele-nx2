# Delivery03: local audio candidate and expected hardware test

Status:local candidate awaiting TWO independent closure reviews before FTP.
No audio hardware validation is claimed. Implementation181e9d8f was accepted
under509;these tests and the final link do not replace console playback.

Recipe keeps ME1_AUDIO?=0 in source and explicitly sets ME1_AUDIO=1 for03.
02 remains the exact O2/no-audio backup. Graphics library stays154733112B,
SHA2569bf40f05cabf0ba042785d38c14688000f1c505892921e511850ae9eeff8427f.
No indirect cache,persistent GPU cache,dirty-check or Step3b is included.

## Expected console sequence after review/deployment approval

1. Run /switch/00-me1-audio-probe.nro first. Its documented expectation is a
   440Hz tone for2seconds,48kHz S16 stereo. Source artifact SHA256:
   9cfa117e0c641a47414cc8ee4608712df826fdc2e0838a713f1c9d28d8e2d730.
   Collect its service/buffer/completion log and record whether the tone was
   actually heard. FTP verification of00 alone is not audible validation.
2. Run03-ME1-videocore-audio.nro and exercise the same menus/video/game path
   as02. At the first sceAudioOutOpen,sound opens lazily. Expected logs include
   LIFT_AUDIO initialize/start/thread_create/thread_start with rc0. Listen
   for ME1 sound through the console output and record missing channels,
   clipping,stutter and underruns,while checking input/graphics still advance.
3. ME1's known port is256frames,S16 eight-channel,48kHz. The backend downmixes
   to stereo using the accepted matrix/volume/clipping path. Stereo S16 is
   also supported;other guest formats/rates remain silent. Multiple producers
   serialize ring writes;multiple sources are queued,not mixed. Two initial
   device buffers are silent;underruns fill zeros and log counters.
4. Exit with Plus+Minus. Expect worker termination and audout stop/exit without
   a hang;retain shutdown/underrun logs. Relaunch the unchanged02 backup to
   check the prior graphics path remains available. Plus alone is Start/Options.

## Fallback expected from code and mocks

If audout initialization/device format/worker startup fails,the state becomes
unavailable and the game retains silent HLE output rather than waiting for
unavailable sound. Runtime worker failure also releases producer/drain waits.
A NULL guest output drains queued audio only while the backend is active.
The worker treats empty releases/timeouts as retryable;other errors disable
output. This behavior passed mocks;its Horizon behavior remains unvalidated.

## Completed local checks

Audio core/ring/downmix,HLE pointer/volume/output/drain,producer concurrency,
zero-release retries,initialization fallback and blocked-shutdown contracts
PASS. devkitA64 HLE ON/OFF,worker/core:0 prohibited instructions/MRS TPIDR_EL0.
Legacy audio-OFF IO:402checks/0failures in host and AArch64. Window/chord/
fallback and pthread wrapper/link modes PASS. Final-path NRO and matching
patched ELF check_nro PASS;6 strong lift_vc functions,audio symbols,75320guest
functions,0 undefined symbols/consoleInit. Five known guarded libgcc SME/GCS
instructions were patched by the existing verified build step.

No long QEMU per497:audout is Switch-only and QEMU does not reproduce its
service. Short AArch64 HLE tests were run. No NRO was transferred by this task.
Exact command:/home/icasula/e1-audio-integration-evidence/build-command.json.
Full artifact/test identity:integration-03-videocore-audio-20261124.json.
