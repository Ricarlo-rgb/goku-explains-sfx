#!/bin/bash
# usage: mix_bleep.sh VOICE SFX VIDEO OUT "a1:b1 a2:b2"
V="$1"; S="$2"; VID="$3"; OUT="$4"; BL="$5"; D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$V")
EN=""; for p in $BL; do a=${p%:*}; b=${p#*:}; EN="${EN:+$EN+}between(t,$a,$b)"; done
ffmpeg -v error -y -i "$V" -i "$S" -filter_complex "\
[0:a]aformat=channel_layouts=stereo,volume=0:enable='$EN',asplit=2[v][key];\
aevalsrc='0.22*sin(2*PI*1000*t)*gt($EN,0)':s=44100:d=$D,aformat=channel_layouts=stereo,lowpass=f=4000[bp];\
[1:a][key]sidechaincompress=threshold=0.05:ratio=3:attack=15:release=250[sd];\
[v][bp][sd]amix=inputs=3:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[out]" -map "[out]" -ar 48000 mix_tmp.wav && \
ffmpeg -v error -y -i "$VID" -i mix_tmp.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -shortest "$OUT"
