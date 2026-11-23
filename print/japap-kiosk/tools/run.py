# Run a jsx in Illustrator via COM; errors (with line numbers) land in work/run_err.txt
import sys, subprocess, os
jsx = os.path.abspath(sys.argv[1]).replace(chr(92), '/')
wrap = os.path.abspath('work/_wrap.jsx')
err = 'C:/Users/USER/japap-kiosk/work/run_err.txt'
open(wrap, 'w').write('var __f=new File("%s");__f.open("w");try{$.evalFile(new File("%s"));__f.write("OK");}catch(e){__f.write("ERR line "+e.line+": "+e);}__f.close();' % (err, jsx))
if os.path.exists(err): os.remove(err)
ps = '$ai = New-Object -ComObject Illustrator.Application; $ai.DoJavaScriptFile("%s")' % wrap
r = subprocess.run(['powershell', '-NoProfile', '-Command', ps], capture_output=True, text=True)
print(r.stderr.strip()[:500]); print(open(err).read() if os.path.exists(err) else 'no result file')
log = 'work/build_log.txt'
if os.path.exists(log): print(open(log).read())
