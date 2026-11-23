# Switch 2 audout probe

Build with `DEVKITPRO=/opt/devkitpro DEVKITA64=/opt/devkitpro/devkitA64 make -C probe/audio`. The output is `dist/me1-audio-probe.nro`. The probe uses the loader-provided heap through stock libounce startup, without its own heap setup or console. It writes and fsyncs one descriptor at `sdmc:/me1/audio-probe.log`, falling back to `sdmc:/audio-probe.log` if the first open fails.

The probe requires stereo S16 at 48 kHz and produces 94 buffers of 1024 frames (2.005 seconds of audio) at 440 Hz and amplitude 8000. Four page-aligned buffers are reused in turn, with each append followed by a bounded wait and a durable log record. Logging and sequential waits can add pauses between buffers. `AUDIO_PROBE PASS played=94` confirms the API sequence, while audible output must be assessed on hardware. Run the host mock with `bash probe/audio/test/run.sh`.
