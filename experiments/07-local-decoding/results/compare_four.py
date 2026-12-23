"""Generate S07 comparison graphics from archived local summaries; no inference."""
from pathlib import Path
from statistics import mean
import json,html
R=Path(__file__).resolve().parent
models=[('Llama 3 8B','llama3'),('Llama 3.2 3B','llama32'),('Qwen3 8B','qwen3'),('Gemma 3 12B','gemma3')]
data=[]
for name,folder in models:
    d=json.loads((R/folder/'summary.json').read_text())
    row=[]
    for t in (0,1):
        cs=[c for c in d['cells'] if c['requested_temperature']==t]
        assert len(cs)==6 and sum(c['planned'] for c in cs)==72 and all(c['valid']>0 for c in cs)
        row.append((mean(c['tvd_valid'] for c in cs),sum(c['valid'] for c in cs)))
    data.append((name,*row))

def draw(data,stem):
    W,H=660,660 if len(data)==4 else 540
    C=[];S=[]
    def rgb(h):return ' '.join(f'{int(h[i:i+2],16)/255:.4f}' for i in (0,2,4))
    def box(x,y,w,h,c):
        C.append(f'{rgb(c)} rg {x} {H-y-h} {w} {h} re f')
        S.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#{c}"/>')
    def text(x,y,s,size=12,c='24364B',bold=False):
        a=s.replace('\\','\\\\').replace('(','\\(').replace(')','\\)')
        C.append(f'BT /F{2 if bold else 1} {size} Tf {rgb(c)} rg 1 0 0 1 {x} {H-y} Tm ({a}) Tj ET')
        S.append(f'<text x="{x}" y="{y}" font-family="Arial,sans-serif" font-size="{size}" fill="#{c}" font-weight="{700 if bold else 400}">{html.escape(s)}</text>')
    def ln(x,y,x2,y2,c,w=1):
        C.append(f'{rgb(c)} RG {w} w {x} {H-y} m {x2} {H-y2} l S')
        S.append(f'<line x1="{x}" y1="{y}" x2="{x2}" y2="{y2}" stroke="#{c}" stroke-width="{w}"/>')
    nav='142940';muted='536A7D';blue='386B9D';teal='137B6B';orange='AD542E'
    box(0,0,W,H,'F3F6F9');box(0,0,W,115,nav)
    text(32,27,f'S07  /  LOCAL EXPERIMENT  /  {144*len(data)} ATTEMPTS',11,'A9D4E7',True)
    text(32,66,'Temperature is not enough' if len(data)==4 else 'Two temperatures, two measures',29,'FFFFFF',True)
    text(32,92,'Same six prompts; sampling responses vary by checkpoint.',15,'DFEAF4')
    delta=120 if len(data)==2 else 0
    box(23,130,614,339-delta,'FFFFFF')
    text(37,156,'Model',13,nav,True);text(175,156,'Mean valid-only TVD',14,nav,True);text(493,156,'Valid / 72',14,nav,True)
    text(175,176,'0 = exact match to reference',10,muted);text(493,176,'T0  |  T1',11,muted)
    x0=183;dx=270
    for v in [0,.2,.4,.6]:
        x=x0+dx*v/.6
        ln(x,188,x,435-delta,'E1E9F0',.7);text(x-7,451-delta,f'{v:.1f}',10,muted)
    for i,(n,lo,hi) in enumerate(data):
        y=218+60*i
        text(37,y+4,n,13,nav,True)
        x1=x0+dx*lo[0]/.6;x2=x0+dx*hi[0]/.6
        ln(x1,y,x2,y,'B4C4D0',3);box(x1-4,y-4,8,8,blue);box(x2-4,y-4,8,8,teal)
        text(x1-10,y-12,f'{lo[0]:.3f}',10,blue,True);text(x2-10,y+17,f'{hi[0]:.3f}',10,teal,True)
        text(493,y+4,f'{lo[1]}  |  {hi[1]}',13,orange if hi[1]<72 else teal,True)
    box(37,480-delta,286,128,'E2F2EE')
    if len(data)==4:
        text(51,506,'Qwen3: almost unchanged',16,nav,True)
        text(51,530,'TVD from 0.467 to 0.453.',13,nav)
        text(51,551,'144/144 valid; at T=1 only',12,muted)
        text(51,569,'one outcome differs from the',12,muted)
        text(51,587,'T=0 modal pattern.',12,muted)
    else:
        text(51,386,'Same outcomes at T=0',16,nav,True)
        text(51,410,'Both runs agree in all six cells.',13,nav)
        text(51,431,'This does not isolate a decoder',12,muted)
        text(51,449,'or a causal model effect.',12,muted)
    box(337,480-delta,286,128,'FFF0E6')
    text(351,506-delta,'Llama 3.2: lower coverage',15,nav,True)
    text(351,530-delta,'TVD from 0.467 to 0.182.',13,nav)
    text(351,551-delta,'But 21/72 invalid at T=1.',12,muted)
    text(351,572-delta,'Do not compare conditional',12,muted)
    text(351,589-delta,'TVD alone.',12,muted)
    box(37,625-delta,9,9,blue);text(51,633-delta,'T=0',10,muted);box(100,625-delta,9,9,teal);text(114,633-delta,'T=1',10,muted)
    text(168,633-delta,'Descriptive comparison; top-logprob stage unverified.',10,muted)
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img"><title>Comparison of conditional TVD and coverage</title>'+''.join(S)+'</svg>'
    (R/f'{stem}.svg').write_text(svg,encoding='utf-8')
    st='\n'.join(C).encode('cp1252')
    o=[b'<< /Type /Catalog /Pages 2 0 R >>',b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {W} {H}] /Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >>'.encode(),b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>',b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>',f'<< /Length {len(st)} >>\nstream\n'.encode()+st+b'\nendstream']
    b=b'%PDF-1.4\n';off=[0]
    for i,obj in enumerate(o,1):off.append(len(b));b+=f'{i} 0 obj\n'.encode()+obj+b'\nendobj\n'
    last=len(b);b+=f'xref\n0 {len(off)}\n0000000000 65535 f \n'.encode()+b''.join(f'{i:010d} 00000 n \n'.encode() for i in off[1:])+f'trailer\n<< /Size {len(off)} /Root 1 0 R >>\nstartxref\n{last}\n%%EOF\n'.encode()
    (R/f'{stem}.pdf').write_bytes(b)

if __name__=='__main__':
    draw(data[:2],'comparison')
    draw(data,'comparison-four')
