"""Cut out a photo for a speaker who is not in the PIP generator (e.g. a last-minute panellist),
using the generator's own photo pipeline but writing only into ibw-session-videos/pip_extra.
usage: python extra_cutout.py <sid> <photo.png>
"""
import sys, os, pathlib
PG = pathlib.Path(r"C:/Users/USER/ibw-pip-generator")
X = pathlib.Path(__file__).resolve().parent.parent / "pip_extra"
sys.path.insert(0, str(PG / "generator")); sys.path.insert(0, r"C:/Users/USER")
os.chdir(PG)
import photo as P
P.ROOT = X  # work/ and cutouts/ go to pip_extra, never into the generator
print(P.process(sys.argv[1], sys.argv[2], mode="asis", bw=True))
