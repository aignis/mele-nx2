#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p build-audio-test
cc -std=gnu11 -O2 -Dmain=legacy_test_main -I../switch/source -c test_io_hle.c -o build-audio-test/legacy_mocks.o
cc -std=gnu11 -O2 -Wall -Wextra -Wno-unused-parameter -Wno-unused-function -DME1_HOST_AUDIO_TEST -DME1_HOST_AUDIO_PACED -I../switch/source -I. -pthread lift_audio_silent.c test_audio_silent.c ../switch/source/lift_hle_io.c ../switch/source/overlay.c build-audio-test/legacy_mocks.o -o build-audio-test/test
timeout 10s build-audio-test/test
