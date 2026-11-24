#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p build-audio-test
cc -std=gnu11 -O2 -Dmain=legacy_test_main -I../switch/source -c test_io_hle.c -o build-audio-test/legacy_mocks.o
cc -std=gnu11 -O2 -Wall -Wextra -Wno-unused-parameter -Wno-unused-function -DLIFT_SYNC_CHECKS -DME1_HOST_AUDIO_TEST -DME1_HOST_AUDIO_PACED -I../switch/source -I. -pthread lift_audio_silent.c test_audio_silent.c ../switch/source/lift_sync.c ../switch/source/lift_hle_io.c ../switch/source/overlay.c build-audio-test/legacy_mocks.o -o build-audio-test/test
ME1_HOST_AUDIO_BACKPRESSURE=0 timeout 10s build-audio-test/test bootstrap > build-audio-test/bootstrap-instant.log
ME1_HOST_AUDIO_BACKPRESSURE=1 timeout 10s build-audio-test/test bootstrap > build-audio-test/bootstrap-paced.log
cmp build-audio-test/bootstrap-instant.log build-audio-test/bootstrap-paced.log
ME1_HOST_AUDIO_BACKPRESSURE=0 timeout 10s build-audio-test/test > build-audio-test/instant.log
ME1_HOST_AUDIO_BACKPRESSURE=1 timeout 10s build-audio-test/test > build-audio-test/paced.log
cmp build-audio-test/instant.log build-audio-test/paced.log
cat build-audio-test/paced.log
