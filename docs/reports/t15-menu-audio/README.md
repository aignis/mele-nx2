# T15 menu audio on validated 09 (4d323e05)

Candidate PENDING: no audible menu defect was reproduced from the available bank
and evidence. No CPU/runtime source was changed; no NRO or audio improvement is
claimed. The tests below cannot establish that console audio is defect-free.

Implementation comparison, performed before testing:

- origin/e2/t8-audio-sw2 (181e9d8f): original audout backend with serialized
  producers; the 09 implementation already extends this with float/headroom and
  underrun rebuffering. Reintroducing that older branch is not a new correction.
- origin/e2/t8-audio-float-headroom (50cb9f16): lift_audio_core.c is byte-identical
  to 09. It supports S16 and FLOAT mono/stereo/8-channel at the HLE boundary,
  applies the stereo downmix with margin and outputs S16 to the device. The 09
  worker's further changes are diagnostics and affinity binding.
- origin/e2/audio-diagnostic-source: core and lift_hle_io.c are byte-identical to
  09; the 09 worker adds affinity binding. Counters do not contain a PCM recording.
- origin/e2/t8-host-silent-audio (a09e720f): bounded **silent** host sink for
  producer pacing, not an audible renderer. The later native-runtime same-sink
  instant/paced controls also measure cadence/waits rather than menu audio.
  Those experimental runtime controls are not part of the validated 09 base.

branch-comparison.json preserves per-file hashes and exact comparisons. The old
README in tests/e2_audio still describes S16-only support and is stale relative to
the actual 09 implementation; this investigation used the source and tests.

Commands run from this clean 09-based task worktree:

```sh
bash tests/e2_audio/run.sh
bash tests/e2_audio/audit_switch.sh
```

Both exit 0. host-baseline.log records all PASS results: standard surround
impulses, conversion core, HLE silence/drop/backend/3D counters, configuration,
concurrent delivery, zero retry, rebuffering, backend failure fallback and blocked
shutdown. devkita64-baseline.log records DEVKITA64_AUDIO_ISA_PASS. The PC bank
executes the real conversion/HLE/worker with a mocked audout device and synthetic
inputs. Burst/starvation controls deliberately insert gaps; they are not a
reproduction of a menu symptom. A full QEMU game run uses silent audio in this
base and would not supply the missing audible before/after evidence.

No WAV/PCM/FLAC/OGG/AAC/MP3 of the menu was found under the consulted out/data
artifacts after excluding vendor source/third_party/externals trees. The known
09 console run (IDs in evidence.json) has one initial LIFT_AUDIO_STATS batch:
state=0, pop_frames=0, append=0. It supplies no active-menu audio interval.
The available native audio pacing outputs likewise provide timing, not a recording.

To resume, provide the audible symptom and exact short menu workload plus an
actual PCM/output capture (format, frequency, channel order, block timestamps),
and audio counters from that same build/run during the symptom. Preserve the
same interval/input sequence and volume for any PC before/after comparison.
A comparable reference recording would help distinguish clipping, missing
channels, silence or discontinuities from the source content.

For the next console observation on 09, keep the same volume, let the background
music play on one fixed menu screen, and repeat a short fixed navigation sequence.
Record whether the music drops, clicks/distorts, loses a channel, or navigation
sounds are missing, with timestamps and session IDs. There is currently no new
correction to listen for and no justified candidate to promote. The shortest
menu screen is sufficient; no narrative-card run is requested for this task.
