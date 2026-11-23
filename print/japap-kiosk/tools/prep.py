# Vector QR (same URL as the poster's QR) + icon SVGs with currentColor resolved, for Illustrator import
import qrcode, re, os
URL = 'https://japapmessenger.com/download/android'
q = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_Q, border=0); q.add_data(URL); q.make(fit=True)
M = q.get_matrix(); n = len(M)
d = []
for y, row in enumerate(M):
    x = 0
    while x < n:
        if row[x]:
            x0 = x
            while x < n and row[x]: x += 1
            d.append(f'M{x0} {y}h{x - x0}v1h{x0 - x}z')
        else: x += 1
open('work/qr.svg', 'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {n} {n}" width="{n*10}" height="{n*10}"><path fill="#000" d="{"".join(d)}"/></svg>')
print('qr modules', n, 'version', q.version)
os.makedirs('work/icons', exist_ok=True)
for f in os.listdir('dl/icons'):
    s = open('dl/icons/' + f, encoding='utf8').read()
    s = re.sub(r'<!--.*?-->', '', s, flags=re.S).replace('currentColor', '#000000')
    open('work/icons/' + f, 'w', encoding='utf8').write(s)
