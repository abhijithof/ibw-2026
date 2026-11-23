# Copy each artwork to ~/Downloads/IBW2026_PRINT_READY/<name>_PRINT.ai and run make_print.jsx on that copy (one Illustrator call per file).
import os, sys, json, shutil, subprocess
TG = 'C:/Users/USER/Downloads/Telegram Desktop'
OUT = 'C:/Users/USER/Downloads/IBW2026_PRINT_READY'; os.makedirs(OUT, exist_ok=True)
RELINK = {'100253.png': 'C:/Users/USER/Downloads/IBW2026_Entry_Pillars/Links/100253.png',
          'BG Pattern.png': 'C:/Users/USER/Downloads/BG Pattern.png',
          'Group 1321315042.png': 'C:/Users/USER/Downloads/Group 1321315042.png',
          'Final BG@0.75x.png': 'C:/Users/USER/Downloads/IBW STATICS/IBW STATICS/IBW Main Event/\u2705 [SC 1] - Flags/Final Flag Designs_Folder 1/Final Flag Designs_Folder 1/Links/Final BG@0.75x.png',
          'mudrex_dark.png': 'C:/Users/USER/ibw-card-display/logos/report/mudrex_dark.png'}
BING = 'C:/Users/USER/print-audit/imgs/BINGOLD_HQ_5032.png'
JOBS = [('Entrance Pillers.ai', {'killLone': 'h', 'bingold': BING}),
        ('Book_Display_Panels.ai', {}),
        ('Card_Display_Panels.ai', {}),
        ('EON Entry Welcome Pillar.ai', {'killLone': 'h'}),
        ('EON STAGE PANELS.ai', {}), ('EON PILLAR BRANDING.ai', {}),
        ('EON COUNTER FACIA FRONT.ai', {}), ('COUNTER FACIA FRONT.ai', {}), ('EON COUNTER BACKDROP.ai', {}),
        ('VIP COUNTER BACKDROP.ai', {'scaleToIn': 120}),
        ('C:/Users/USER/Downloads/Self standing flags.ai', {'bingold': BING}),
        ('Book_Display_Panels (2).ai', {}),
        ('C:/Users/USER/Downloads/Podcast Panels.ai', {}),
        ('C:/Users/USER/Downloads/IBW2026_Entry_Branding.ai', {}),
        ('C:/Users/USER/Downloads/IBW2026_PRINT_READY/_editable/Podcast Panels_8x8_4x8.ai', {}),
        ('C:/Users/USER/Downloads/IBW2026_PRINT_READY/_editable/Logo Garden_22x5ft_SCALE-1to12.ai', {}),
        ('C:/Users/USER/Downloads/Entry Branding.ai', {}),   # 10x8 ft NAVIGATE IBW2026 map board
        ('C:/Users/USER/Downloads/KOLs Podcast Standees.ai', {'swap': [   # 4 x 2x3 ft standees; upscaled by kols/up/prep.py
            {'L': -71.91, 'T': 68.44, 'w': 12.86, 'file': 'C:/Users/USER/print-audit/kols/up/keyur_photo_CMYK.tif'},
            {'L': -33.37, 'T': -2.20, 'w': 6.31, 'file': 'C:/Users/USER/print-audit/kols/up/icr_qr_CMYK.tif'}]})]
def resolve(f):
    p = f if os.path.isabs(f) else os.path.join(TG, f)
    if os.path.exists(p): return p
    d = os.path.dirname(p)
    for n in os.listdir(d):
        if n.replace('\u200b', '') == os.path.basename(p): return os.path.join(d, n)
    raise FileNotFoundError(f)
tpl = open('C:/Users/USER/print-audit/make_print.jsx.tpl', encoding='utf-8').read()
only = sys.argv[1:]
for name, opt in JOBS:
    base = os.path.basename(name)[:-3].replace('\u200b', '')
    if only and base not in only: continue
    src = resolve(name); dst = os.path.join(OUT, base + ('_10x10' if opt.get('scaleToIn') else '') + '_PRINT.ai').replace(chr(92), '/')
    shutil.copy2(src, dst)
    job = dict(opt, dst=dst, relink=RELINK)
    jsx = 'C:/Users/USER/print-audit/run_job.jsx'
    open(jsx, 'w', encoding='utf-8').write('#target illustrator\nvar JOB = ' + json.dumps(job) + ';\n' + tpl)
    ps = '$ai = New-Object -ComObject Illustrator.Application; $ai.DoJavaScriptFile("%s")' % jsx.replace('/', chr(92))
    r = subprocess.run(['powershell', '-NoProfile', '-Command', ps], capture_output=True, text=True, encoding='utf-8', errors='replace')
    print('==', base, '\n  ', (r.stdout.strip() or r.stderr.strip()[:600]), flush=True)
