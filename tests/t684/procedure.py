#!/usr/bin/env python3
# Print the falsifiable contract; never starts a console run.
import json
contract = {'base': '02ecff964c34075fc35d88b96169b1108327894e',
 'units': {'frames': 'time-domain frames, 2 device samples/frame, 48000 frames/s',
           'q': '256-frame grains; 16 grains/port; 4-grain rebuffer threshold',
           '3d_frames': 'bed=input accepted; advance=successfully mixed; push=dequeued mixed '
                        'frames (not device consumption)',
           'ns': 'CLOCK_MONOTONIC; call duration includes conversion/waits; gaps between starts; '
                 'counters cumulative'},
 'run64': {'grain_frames': 1024,
           'period_ns': 21333333.333333332,
           'batches': '18..26',
           'elapsed_ms': 47346,
           'accepted_frames': 2142208,
           'mean_frames_per_second': 45245.8074599755,
           'underruns': 92,
           'zero_frames': 132608,
           'final_mixed_minus_accepted_frames': 2048},
 'falsifiable': ['Collect existing 5 s SAMPLER batches with build/run identity. No PCM or '
                 'per-block logs.',
                 'Production deficit: single-source advance/push/accepted frame deltas below '
                 '48000/s with growing empty/q_zero, no full_retries or long source calls support '
                 'late production. Timely mixed production with accumulating mixed_q falsifies '
                 'that explanation.',
                 'Push bottleneck: advance frames run ahead of push-dequeued and accepted frames; '
                 'mixed_q approaches depth. Long push/source call_ns plus full_retries support '
                 'sink backpressure.',
                 'Late consumer: release late_2period grows with q_ready/q_max and timely '
                 'production; this supports delayed worker/device observation, not proof of '
                 'hardware starvation. A late release alone is insufficient.',
                 'Publication/rebuffer: empty_mid means depletion mid-output; empty_active '
                 'observes a submit in flight, not proof of a race. hold counts retained nonempty '
                 '1..3-grain queues; hold_grains sums observations, not unique frames.',
                 'Reopen excludes closed time from gaps. Counters persist across opens and current '
                 'grain/depth can change; compare adjacent interval deltas, not one cumulative '
                 'maximum. empty_age is time since last completed submit.',
                 'Tests use real Audio3d/queues/worker and virtual device deadlines matching mean '
                 'production, not unavailable physical timestamps. Physical attribution remains '
                 'pending; no NRO/FTP in T684.']}
contract['units']['consumption'] = 'SOURCE popped_frames=per-slot frames removed into device buffers; played_frames=those frames in validated audout completions. Neither counts inserted zeros; overlapping ports are separate, not summed as device duration.'
contract['units']['association'] = '3D_OPEN records latest effective grain/depth/buffer_mode, opens/open_ns and lazy audioout_handle/slot (-1 before first Push). Join 3D_CLOCK port via 3D_OPEN to SOURCE slot within matching batch/ms and build/run.'
contract['falsifiable'].append('Difference adjacent complete batches by port/slot and dt_ms; require unchanged 3D opens and AudioOut open/close counts, no errors or q_unknown increments. Snapshots are approximate across writers: tolerate in-flight calls/boundary skew, never infer a per-call atomic snapshot. Rebase on reopen or slot reuse; pre-link counters cannot be assigned to Audio3d.')
contract['falsifiable'].append('At quiescent boundaries, accepted-popped equals queued grains*256; popped-played equals per-slot PCM in pending device buffers. Production/Push/accepted deltas correlate using mixed_queue backlog; Push dequeue is not proof of playback. Two-source test reserves slot0 to detect accidental port==slot joins, runs source1 at half cadence, and checks nine 5s intervals.')
print(json.dumps(contract,indent=2))
