"""DeepFilterNet3 speech enhancement (torchaudio>=2.9 shim). usage: enhance.py in.wav out.wav [atten_db]"""
import sys, types, dataclasses
m = types.ModuleType("torchaudio.backend"); c = types.ModuleType("torchaudio.backend.common")
@dataclasses.dataclass
class AudioMetaData:
    sample_rate: int = 0; num_frames: int = 0; num_channels: int = 0; bits_per_sample: int = 0; encoding: str = ""
c.AudioMetaData = AudioMetaData; m.common = c
sys.modules["torchaudio.backend"] = m; sys.modules["torchaudio.backend.common"] = c
import torch, soundfile as sf, numpy as np
from df.enhance import init_df, enhance
model, st, _ = init_df()
x, sr = sf.read(sys.argv[1], dtype="float32"); assert sr == 48000
lim = float(sys.argv[3]) if len(sys.argv) > 3 else None
y = enhance(model, st, torch.from_numpy(x)[None], atten_lim_db=lim)
sf.write(sys.argv[2], y[0].cpu().numpy(), sr, subtype="FLOAT")
print("ok")
