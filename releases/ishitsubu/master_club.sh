#!/bin/sh
set -eu
stem=$1
title=$2
gain=${3:-4.0}
eq=${4:-1.1}
ffmpeg -y -v error -i "${stem}_Premaster.wav" -map_metadata -1 \
    -af "highpass=f=26:p=2:r=f64,equalizer=f=53:t=o:w=1:g=-0.9:r=f64,equalizer=f=310:t=o:w=1.5:g=-0.7:r=f64,equalizer=f=2350:t=o:w=1.9:g=$eq:r=f64,volume=${gain}dB:precision=double,aresample=192000,alimiter=limit=0.818:attack=4:release=58:level=0:latency=1,aresample=48000:osf=s32:output_sample_bits=24:dither_method=triangular" \
    -c:a pcm_s24le -metadata title="$title" "${stem}.wav"
ffmpeg -y -v error -i "${stem}.wav" -c:a libmp3lame -b:a 320k "${stem}.mp3"
