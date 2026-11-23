"""words.py who a-b [a-b ...]: word timings from work/<who>.json in a window"""
import json, sys; sys.stdout.reconfigure(encoding="utf-8")
W = [w for s in json.load(open(f"work/{sys.argv[1]}.json", encoding="utf-8")) for w in s["w"]]
for r in sys.argv[2:]:
    a, b = map(float, r.split("-"))
    print(f"--{r}:", " ".join(f"{w[2].strip()}[{w[0]:.2f}-{w[1]:.2f}]" for w in W if a <= w[0] < b))
