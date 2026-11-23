"""Voice chain after DeepFilterNet: usage proc.py in.wav out.wav
Gentler than the first pass (2:1, less makeup) so the reduced-but-present room tone doesn't pump."""
import sys, subprocess
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", sys.argv[1], "-af",
    "highpass=f=80,equalizer=f=250:t=q:w=1.2:g=-2,equalizer=f=3200:t=q:w=1.0:g=2.5,equalizer=f=9000:t=q:w=1.0:g=1.5,"
    "deesser=i=0.35,acompressor=threshold=-22dB:ratio=2:attack=10:release=180:makeup=2dB",
    "-c:a", "pcm_f32le", sys.argv[2]], check=True)
