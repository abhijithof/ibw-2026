"""Print duration / peak time / loudness / brightness of candidate SFX so they can be synced by their peak."""
import sys, glob, os, subprocess, numpy as np
B = "C:/Users/USER/Downloads/Botanica v4 520+ SFX, Presets, and a Smart Extension to Create Faster/Botanica V4/Botanica V4/"
DL = "C:/Users/USER/Downloads/"
pats = [B + "Transition ⏩/Whoosh/*.wav", B + "Impact & Hit 🔨/*.wav", B + "Transition ⏩/DJ Spinner/*.wav",
        B + "Transition ⏩/Risers/*.wav", B + "Cartoon/Cartoon Pop*.wav", B + "Cartoon/Cartoon Boing*.wav",
        B + "Cartoon/Cartoon Bonk.wav", B + "Cartoon/Cartoon Tire Screech.wav", B + "Foley 👣/Camera Shutter*.wav",
        B + "Glitch & Flicker ⚡/Glitch (*.wav", B + "Power Down & Up 🔽🔼/PowerDown*.wav",
        DL + "vine-boom.mp3", DL + "dragon-studio-whoosh-cinematic-376875.mp3", DL + "lucadialessandro-cinematic-impact-464937.mp3",
        DL + "dragon-studio-cinematic-riser-03-414575.mp3", DL + "dragon-studio-swoosh-riser-reverb-390309.mp3",
        DL + "ksjsbwuil-whoosh3-481204.mp3", DL + "makoto-ae-swoosh-5-359829.mp3", DL + "soundreality-whoosh-tonal-light-243114.mp3",
        DL + "universfield-cinematic-piano-hit-567216.mp3", DL + "sdanezis-cinematic-tonal-riser-3-592451.mp3",
        DL + "soundreality-riser-hole-391174.mp3", DL + "voicebosch-camera-shutter-187326.mp3", DL + "11325622-sweep-sound-effect-240243.mp3",
        DL + "47313572-ui-pop-sound-316482.mp3", DL + "koiroylers-light-transition-351939.mp3"]
for p in pats:
    for f in sorted(glob.glob(p)):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", "48000", "-f", "f32le", "-"], capture_output=True).stdout
        x = np.frombuffer(raw, np.float32)
        if not len(x): continue
        env = np.sqrt(np.convolve(x * x, np.ones(480) / 480, "same"))
        pk = env.argmax() / 48000
        on = np.argmax(env > env.max() * 0.1) / 48000
        sp = np.abs(np.fft.rfft(x[:48000 * 3])); fr = np.fft.rfftfreq(len(x[:48000 * 3]), 1 / 48000)
        cen = (sp * fr).sum() / sp.sum()
        print(f"{len(x)/48000:5.2f}s on {on:4.2f} pk {pk:4.2f} rms {20*np.log10(env.max()+1e-9):6.1f} cen {cen:5.0f}  {os.path.relpath(f, 'C:/Users/USER/Downloads')}")
