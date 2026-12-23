
#!/usr/bin/env python3
"""Genera la guida S01–S08A. Solo Python standard, nessuna inferenza.
Dalla radice del progetto: python3 -B docs/guida-esperimenti-S01-S08.py --out /tmp/guida.pdf
Il testo è modificabile in questo file.
"""
import argparse, json
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
if not (ROOT/"experiments").is_dir():
    ROOT=Path.cwd()
W,H=595,842
X,XR=47,548
BW=XR-X
PAPER="FBF8F0"; INK="192B2A"; MUTED="465956"; TEAL="13694F"; RED="AD4336"; BLUE="2E5785"; GOLD="855022"
MINT="E6EFE5"; WARM="FCEBD9"; FAINT="EEEAE0"; RULE="CBD1C7"; WHITE="FFFFFF"
PAGES=[]; PAGE_LINKS=[]; ink=[]; links=[]
SECTION=""
FONT_WIDTHS=[{' ': 0.278, '!': 0.278, '"': 0.355, '#': 0.556, '$': 0.556, '%': 0.889, '&': 0.667, "'": 0.191, '(': 0.333, ')': 0.333, '*': 0.389, '+': 0.584, ',': 0.278, '-': 0.333, '.': 0.278, '/': 0.278, '0': 0.556, '1': 0.556, '2': 0.556, '3': 0.556, '4': 0.556, '5': 0.556, '6': 0.556, '7': 0.556, '8': 0.556, '9': 0.556, ':': 0.278, ';': 0.278, '<': 0.584, '=': 0.584, '>': 0.584, '?': 0.556, '@': 1.015, 'A': 0.667, 'B': 0.667, 'C': 0.722, 'D': 0.722, 'E': 0.667, 'F': 0.611, 'G': 0.778, 'H': 0.722, 'I': 0.278, 'J': 0.5, 'K': 0.667, 'L': 0.556, 'M': 0.833, 'N': 0.722, 'O': 0.778, 'P': 0.667, 'Q': 0.778, 'R': 0.722, 'S': 0.667, 'T': 0.611, 'U': 0.722, 'V': 0.667, 'W': 0.944, 'X': 0.667, 'Y': 0.667, 'Z': 0.611, '[': 0.278, '\\': 0.278, ']': 0.278, '^': 0.469, '_': 0.556, '`': 0.333, 'a': 0.556, 'b': 0.556, 'c': 0.5, 'd': 0.556, 'e': 0.556, 'f': 0.278, 'g': 0.556, 'h': 0.556, 'i': 0.222, 'j': 0.222, 'k': 0.5, 'l': 0.222, 'm': 0.833, 'n': 0.556, 'o': 0.556, 'p': 0.556, 'q': 0.556, 'r': 0.333, 's': 0.5, 't': 0.278, 'u': 0.556, 'v': 0.5, 'w': 0.722, 'x': 0.5, 'y': 0.5, 'z': 0.5, '{': 0.334, '|': 0.26, '}': 0.334, '~': 0.584, 'à': 0.556, 'è': 0.556, 'é': 0.556, 'ì': 0.278, 'ò': 0.556, 'ù': 0.556, 'À': 0.667, 'È': 0.667, 'É': 0.667, 'Ì': 0.278, 'Ò': 0.778, 'Ù': 0.722, '«': 0.556, '»': 0.556, '–': 0.556, '’': 0.222, '‘': 0.222, '“': 0.333, '”': 0.333, '•': 0.35, '×': 0.584, '…': 1.0}, {' ': 0.278, '!': 0.333, '"': 0.474, '#': 0.556, '$': 0.556, '%': 0.889, '&': 0.722, "'": 0.238, '(': 0.333, ')': 0.333, '*': 0.389, '+': 0.584, ',': 0.278, '-': 0.333, '.': 0.278, '/': 0.278, '0': 0.556, '1': 0.556, '2': 0.556, '3': 0.556, '4': 0.556, '5': 0.556, '6': 0.556, '7': 0.556, '8': 0.556, '9': 0.556, ':': 0.333, ';': 0.333, '<': 0.584, '=': 0.584, '>': 0.584, '?': 0.611, '@': 0.975, 'A': 0.722, 'B': 0.722, 'C': 0.722, 'D': 0.722, 'E': 0.667, 'F': 0.611, 'G': 0.778, 'H': 0.722, 'I': 0.278, 'J': 0.556, 'K': 0.722, 'L': 0.611, 'M': 0.833, 'N': 0.722, 'O': 0.778, 'P': 0.667, 'Q': 0.778, 'R': 0.722, 'S': 0.667, 'T': 0.611, 'U': 0.722, 'V': 0.667, 'W': 0.944, 'X': 0.667, 'Y': 0.667, 'Z': 0.611, '[': 0.333, '\\': 0.278, ']': 0.333, '^': 0.584, '_': 0.556, '`': 0.333, 'a': 0.556, 'b': 0.611, 'c': 0.556, 'd': 0.611, 'e': 0.556, 'f': 0.333, 'g': 0.611, 'h': 0.611, 'i': 0.278, 'j': 0.278, 'k': 0.556, 'l': 0.278, 'm': 0.889, 'n': 0.611, 'o': 0.611, 'p': 0.611, 'q': 0.611, 'r': 0.389, 's': 0.556, 't': 0.333, 'u': 0.611, 'v': 0.556, 'w': 0.778, 'x': 0.556, 'y': 0.556, 'z': 0.5, '{': 0.389, '|': 0.28, '}': 0.389, '~': 0.584, 'à': 0.556, 'è': 0.556, 'é': 0.556, 'ì': 0.278, 'ò': 0.611, 'ù': 0.611, 'À': 0.722, 'È': 0.667, 'É': 0.667, 'Ì': 0.278, 'Ò': 0.778, 'Ù': 0.722, '«': 0.556, '»': 0.556, '–': 0.556, '’': 0.278, '‘': 0.278, '“': 0.5, '”': 0.5, '•': 0.35, '×': 0.584, '…': 1.0}, {' ': 0.6, '!': 0.6, '"': 0.6, '#': 0.6, '$': 0.6, '%': 0.6, '&': 0.6, "'": 0.6, '(': 0.6, ')': 0.6, '*': 0.6, '+': 0.6, ',': 0.6, '-': 0.6, '.': 0.6, '/': 0.6, '0': 0.6, '1': 0.6, '2': 0.6, '3': 0.6, '4': 0.6, '5': 0.6, '6': 0.6, '7': 0.6, '8': 0.6, '9': 0.6, ':': 0.6, ';': 0.6, '<': 0.6, '=': 0.6, '>': 0.6, '?': 0.6, '@': 0.6, 'A': 0.6, 'B': 0.6, 'C': 0.6, 'D': 0.6, 'E': 0.6, 'F': 0.6, 'G': 0.6, 'H': 0.6, 'I': 0.6, 'J': 0.6, 'K': 0.6, 'L': 0.6, 'M': 0.6, 'N': 0.6, 'O': 0.6, 'P': 0.6, 'Q': 0.6, 'R': 0.6, 'S': 0.6, 'T': 0.6, 'U': 0.6, 'V': 0.6, 'W': 0.6, 'X': 0.6, 'Y': 0.6, 'Z': 0.6, '[': 0.6, '\\': 0.6, ']': 0.6, '^': 0.6, '_': 0.6, '`': 0.6, 'a': 0.6, 'b': 0.6, 'c': 0.6, 'd': 0.6, 'e': 0.6, 'f': 0.6, 'g': 0.6, 'h': 0.6, 'i': 0.6, 'j': 0.6, 'k': 0.6, 'l': 0.6, 'm': 0.6, 'n': 0.6, 'o': 0.6, 'p': 0.6, 'q': 0.6, 'r': 0.6, 's': 0.6, 't': 0.6, 'u': 0.6, 'v': 0.6, 'w': 0.6, 'x': 0.6, 'y': 0.6, 'z': 0.6, '{': 0.6, '|': 0.6, '}': 0.6, '~': 0.6, 'à': 0.6, 'è': 0.6, 'é': 0.6, 'ì': 0.6, 'ò': 0.6, 'ù': 0.6, 'À': 0.6, 'È': 0.6, 'É': 0.6, 'Ì': 0.6, 'Ò': 0.6, 'Ù': 0.6, '«': 0.6, '»': 0.6, '–': 0.6, '’': 0.6, '‘': 0.6, '“': 0.6, '”': 0.6, '•': 0.6, '×': 0.6, '…': 0.6}, {' ': 0.25, '!': 0.333, '"': 0.555, '#': 0.5, '$': 0.5, '%': 1.0, '&': 0.833, "'": 0.278, '(': 0.333, ')': 0.333, '*': 0.5, '+': 0.57, ',': 0.25, '-': 0.333, '.': 0.25, '/': 0.278, '0': 0.5, '1': 0.5, '2': 0.5, '3': 0.5, '4': 0.5, '5': 0.5, '6': 0.5, '7': 0.5, '8': 0.5, '9': 0.5, ':': 0.333, ';': 0.333, '<': 0.57, '=': 0.57, '>': 0.57, '?': 0.5, '@': 0.93, 'A': 0.722, 'B': 0.667, 'C': 0.722, 'D': 0.722, 'E': 0.667, 'F': 0.611, 'G': 0.778, 'H': 0.778, 'I': 0.389, 'J': 0.5, 'K': 0.778, 'L': 0.667, 'M': 0.944, 'N': 0.722, 'O': 0.778, 'P': 0.611, 'Q': 0.778, 'R': 0.722, 'S': 0.556, 'T': 0.667, 'U': 0.722, 'V': 0.722, 'W': 1.0, 'X': 0.722, 'Y': 0.722, 'Z': 0.667, '[': 0.333, '\\': 0.278, ']': 0.333, '^': 0.581, '_': 0.5, '`': 0.333, 'a': 0.5, 'b': 0.556, 'c': 0.444, 'd': 0.556, 'e': 0.444, 'f': 0.333, 'g': 0.5, 'h': 0.556, 'i': 0.278, 'j': 0.333, 'k': 0.556, 'l': 0.278, 'm': 0.833, 'n': 0.556, 'o': 0.5, 'p': 0.556, 'q': 0.556, 'r': 0.444, 's': 0.389, 't': 0.333, 'u': 0.556, 'v': 0.5, 'w': 0.722, 'x': 0.5, 'y': 0.5, 'z': 0.444, '{': 0.394, '|': 0.22, '}': 0.394, '~': 0.52, 'à': 0.5, 'è': 0.444, 'é': 0.444, 'ì': 0.278, 'ò': 0.5, 'ù': 0.556, 'À': 0.722, 'È': 0.667, 'É': 0.667, 'Ì': 0.389, 'Ò': 0.778, 'Ù': 0.722, '«': 0.5, '»': 0.5, '–': 0.5, '’': 0.333, '‘': 0.333, '“': 0.5, '”': 0.5, '•': 0.35, '×': 0.57, '…': 1.0}]

def width(s,n,font=1):
    return n*sum(FONT_WIDTHS[font-1].get(c,.67) for c in s)

def rgb(h):return " ".join(f"{int(h[i:i+2],16)/255:.4f}" for i in [0,2,4])
def rect(x,y,w,h,fill):ink.append(f"{rgb(fill)} rg {x} {H-y-h} {w} {h} re f")
def line(x,y,xx,yy,color=RULE,sw=1):ink.append(f"{rgb(color)} RG {sw} w {x} {H-y} m {xx} {H-yy} l S")

def text(x,y,t,n=13.1,col=INK,font=1):
    if not (x>=X-1 and x+width(t,n,font)<=XR+4 and 0<y<H-14):
        raise ValueError(f"{SECTION}: text outside column at {x},{y}: {t!r}, width {width(t,n,font):.1f}")
    t=t.replace("\\","\\\\").replace("(","\\(").replace(")","\\)")
    ink.append(f"BT /F{font} {n} Tf {rgb(col)} rg 1 0 0 1 {x} {H-y} Tm ({t}) Tj ET")

def circle(x,y,r,c):
    cy=H-y; k=.55228475
    ink.append(f"{rgb(c)} rg {x+r} {cy} m {x+r} {cy+k*r} {x+k*r} {cy+r} {x} {cy+r} c {x-k*r} {cy+r} {x-r} {cy+k*r} {x-r} {cy} c {x-r} {cy-k*r} {x-k*r} {cy-r} {x} {cy-r} c {x+k*r} {cy-r} {x+r} {cy-k*r} {x+r} {cy} c f")

def wrap_words(t,w,n,font=1):
    lines=[]
    for p in t.split("\n"):
        line0=""
        for word in p.split():
            proposal=line0+" "+word if line0 else word
            if line0 and width(proposal,n,font)>w:lines.append(line0);line0=word
            else:line0=proposal
        lines.append(line0)
    return lines

def para(y,t,x=X,w=BW,n=13.1,lead=18.3,col=INK,font=1):
    for line0 in wrap_words(t,w,n,font):
        if line0:text(x,y,line0,n,col,font)
        y+=lead
    return y

def top(code,title,sub):
    global SECTION
    SECTION=code
    rect(0,0,W,H,PAPER)
    text(X,33,"GUIDA DI LETTURA   /   CALIBENCH × LLM",10.2,MUTED,3)
    line(X,48,XR,48,INK);text(X,75,code,11.3,TEAL,3)
    y=para(116,title,w=BW,n=35,lead=37,col=INK,font=4)
    if sub:y=para(y-8,sub,n=14,col=MUTED,lead=19)+7
    return y+5

def label(y,t):
    text(X,y+2,t,10.8,TEAL,3)
    return y+23

def section(y,title,content):
    text(X,y,title,15,INK,2)
    return para(y+22,content)+11

def quote(y,t,kind="PROMPT / ESTRATTO",color=FAINT):
    ls=wrap_words(t,BW-36,12.7); ht=37+17.4*len(ls)
    if y+ht>787:raise ValueError(f"{SECTION}: quote overflows at {y}")
    rect(X,y,BW,ht,color);rect(X,y,4,ht,TEAL)
    text(X+15,y+20,kind,10,TEAL,3)
    para(y+40,t,x=X+15,w=BW-36,n=12.7,lead=17.4)
    return y+ht+23

def callout(y,tag,t,color=MINT):
    ls=wrap_words(t,BW-33,12.9);ht=37+17.5*len(ls)
    if y+ht>787:raise ValueError(f"{SECTION}: callout overflows at {y}")
    rect(X,y,BW,ht,color);text(X+14,y+19,tag,10.4,TEAL if color==MINT else GOLD,3)
    para(y+40,t,x=X+14,w=BW-33,n=12.9,lead=17.5)
    return y+ht+20

def pair(y,values,subheads,details=None):
    w=(BW-13)/2
    for i,(v,s) in enumerate(zip(values,subheads)):
        xx=X+i*(w+13);ht=93 if details is None else 116
        rect(xx,y,w,ht,MINT if i==0 else FAINT);text(xx+12,y+36,v,27,INK,4)
        para(y+61,s,x=xx+12,w=w-22,n=12.7,lead=16.1,font=2)
        if details:para(y+89,details[i],x=xx+12,w=w-22,n=11.6,lead=14.9,col=MUTED)
    return y+ht+27

def rowbar(y,name,observed,target,count,maxv=1):
    px,w=X+143,229
    text(X,y+5,name,12.5,INK,2);rect(px,y-7,w,14,FAINT)
    if observed:rect(px,y-7,w*observed/maxv,14,TEAL)
    xx=px+w*target/maxv;line(xx,y-11,xx,y+11,INK,1.4)
    text(px+w+9,y+5,count,12.5,INK,2)

def table(y,cols,rows,*,size=12.4,rowh=32,color_column=None):
    xx=[X+z for z,_ in cols]
    rect(X,y-19,BW,33,INK)
    for x,(_,c) in zip(xx,cols):text(x,y+2,c,10.0,WHITE,3)
    y+=38
    for i,row in enumerate(rows):
        if i%2==0:rect(X,y-19,BW,rowh,FAINT)
        for j,(x,c) in enumerate(zip(xx,row)):text(x,y,str(c),size,TEAL if j==color_column else INK,2 if j in (0,color_column) else 1)
        y+=rowh
    return y+4

def dots(y,x,colors,step=22,r=7.6):
    for i,c in enumerate(colors):circle(x+i*step,y,r,c)

def takeaway(y,t):return callout(y,"PERCHÉ IL PASSO SUCCESSIVO",t)

def footer(src):
    line(X,799,XR,799,INK);text(X,821,src,9.3,MUTED)
    text(XR-23,821,f"{len(PAGES)+1:02d}",10.2,INK,3)
    PAGES.append("\n".join(ink).encode("cp1252"));PAGE_LINKS.append(list(links));ink.clear();links.clear()

def link(x,y,label,url,sz=12.4):
    text(x,y,label,sz,TEAL,2);w=width(label,sz,2);line(x,y+2,x+w,y+2,TEAL,.6)
    links.append((x,y-12,x+w,y+4,url))

def write_pdf(path):
    count=len(PAGES);pgs=[7+2*i for i in range(count)]
    o=[b"<< /Type /Catalog /Pages 2 0 R /PageMode /UseNone >>",f"<< /Type /Pages /Kids [{' '.join(f'{r} 0 R' for r in pgs)}] /Count {count} >>".encode()]
    for font in ["Helvetica","Helvetica-Bold","Courier-Bold","Times-Bold"]:o.append(f"<< /Type /Font /Subtype /Type1 /BaseFont /{font} /Encoding /WinAnsiEncoding >>".encode())
    anns=[]
    for i,(pg,anns0) in enumerate(zip(PAGES,PAGE_LINKS)):
        refs=[]
        for x,y,xx,yy,url in anns0:
            refs.append(7+2*count+len(anns))
            anns.append(f"<< /Type /Annot /Subtype /Link /Rect [{x} {H-yy} {xx} {H-y}] /Border [0 0 0] /A << /S /URI /URI ({url}) >> >>".encode())
        a=f"/Annots [{' '.join(f'{ref} 0 R' for ref in refs)}]" if refs else ""
        o.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {W} {H}] /Resources << /Font << /F1 3 0 R /F2 4 0 R /F3 5 0 R /F4 6 0 R >> >> /Contents {pgs[i]+1} 0 R {a} >>".encode())
        o.append(f"<< /Length {len(pg)} >>\nstream\n".encode()+pg+b"\nendstream")
    o.extend(anns); b=b"%PDF-1.4\n"; offsets=[0]
    for i,obj in enumerate(o,1):offsets.append(len(b));b+=f"{i} 0 obj\n".encode()+obj+b"\nendobj\n"
    end=len(b);b+=f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode()+b"".join(f"{p:010d} 00000 n \n".encode() for p in offsets[1:])+f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{end}\n%%EOF\n".encode()
    if len(b)>=5*1024*1024:raise ValueError("PDF exceeds mobile attachment threshold")
    with path.open("xb") as f:f.write(b)

def source(rel):return json.loads((ROOT/rel).read_text(encoding="utf-8"))

def assert_sources():
    p=source("experiments/06-state-and-label/data/partial-summary.json")
    assert p['total_status']=={'ok':62,'not_run':434}
    q=source("experiments/08-presampler-logits/data/summary.json")
    assert len(q["rows"])==12
    vals={(r["model"],r["cell"]):r["mass_T1"]["rosso"] for r in q["rows"]}
    assert abs(vals["qwen3:8b","k4-b-red"]-.992369736)<1e-8
    for n,expected,strong in [
        ("llama3",.22222222222,72),("llama32",.1823232323,51),
        ("qwen3",.4527777778,72),("gemma3",.3277777778,72)
    ]:
        path=ROOT/f"experiments/07-local-decoding/results/{n}/summary.json"
        if path.exists():
            d=source(path.relative_to(ROOT))
            rows=[r for r in d["cells"] if r["requested_temperature"]==1]
            assert len(rows)==6 and sum(c["valid"] for c in rows)==strong
            assert abs(mean(c["tvd_valid"] for c in rows)-expected)<1e-8

def pagina1():
    y=top("INTRODUZIONE  /  PER ANDREA","Una moneta, due domande","S01–S08A • 22 dicembre 2026 • lettura: circa 15–20 min")
    y=para(y+10,"Chiedere «qual è la probabilità di testa?» e chiedere «lancia una moneta» sembrano quasi la stessa cosa. Non lo sono. La prima domanda vuole 1/2; la seconda vuole un singolo esito. Su molti lanci, la seconda richiesta dovrebbe produrre circa metà teste, non sempre la stessa risposta.",n=15,lead=21)
    y+=18
    rect(X,y,BW,85,MINT)
    dots(y+32,X+26,[TEAL,TEAL,BLUE,TEAL,BLUE,BLUE,TEAL,BLUE,TEAL,BLUE],25)
    text(X+17,y+66,"Esempio didattico: una sequenza plausibile, non dati sperimentali.",12,MUTED)
    y+=121
    y=label(y,"MAPPA PER LEGGERE")
    for pp,heading,detail in [
        ("02–03","L’idea e i numeri","Dalla moneta a CaliBench; misurare scarto e validità."),
        ("04–08","Gli indizi","Dado, due urne, moneta e cinque probabilità."),
        ("09–11","Separare le cause possibili","Controlli migliori e temperatura in locale."),
        ("12–13","Prima del campionamento","Logit e softmax: da dove viene lo sbilanciamento?"),
        ("14–15","Tirare le somme","Che cosa abbiamo imparato; fonti e prossimo test."),
    ]:
        line(X,y-13,XR,y-13)
        text(X,y+8,pp,11,TEAL,3);text(X+62,y+8,heading,14,INK,2)
        text(X+62,y+28,detail,12,MUTED)
        y+=48
    callout(y+4,"IN BREVE","Il testo può dire la probabilità giusta e poi generare esiti sbilanciati. In due modelli locali lo sbilanciamento era già visibile nel primo token, prima del campionatore. Non sappiamo se il meccanismo sia lo stesso in Codex.")
    footer("Percorso di lettura  •  Guida autonoma, distinta dal quaderno tecnico")

def pagina2():
    y=top("01  /  L’IDEA","Dal video a una parola","CaliBench misura frequenze, non l’impressione che un singolo esito sia plausibile.")
    y=section(y,"Un simulatore del mondo in video","CaliBench parte da una scena, per esempio un dado, e genera 32 video per coppia scena–modello. Il campione è adatto a cercare scarti forti, non a certificare la calibrazione. Da ciascun video leggibile estrae un esito. Poi confronta la distribuzione osservata con un riferimento fisico noto. Un video credibile non basta: anche una serie di lanci sempre sul 4 può sembrare realistica video per video.")
    y=section(y,"Il nostro proxy è testuale","Un modello di linguaggio non deve mostrare il dado mentre rotola. Gli descriviamo soltanto la situazione e gli chiediamo una faccia, un colore o una lettera. Prendiamo da CaliBench l’idea del confronto distribuzionale, non il suo protocollo video. Non stiamo misurando la capacità di generare traiettorie.")
    y=label(y+4,"TRE DOMANDE DA TENERE SEPARATE")
    for i,(tag,body) in enumerate([
        ("1 / MONDO","Una moneta equa ha P(testa) = 1/2. È il riferimento, deciso dalla situazione descritta."),
        ("2 / TESTO DEL CALCOLO","Il modello scrive «1/2». Quella risposta è corretta; non dice che cosa farà se deve simulare un lancio."),
        ("3 / ESITI GENERATI","Chiediamo «simula un lancio» più volte e osserviamo quante volte risponde testa. È una frequenza misurata, non la risposta al calcolo.")
    ]):
        ht=(68,68,85)[i]; rect(X,y,BW,ht,[MINT,FAINT,WARM][i])
        text(X+13,y+20,tag,10.5,TEAL,3)
        para(y+42,body,x=X+13,w=BW-26,n=12.8,lead=16.5)
        y+=ht+11
    footer("Contesto: CaliBench e Hawke  •  Fonti cliccabili a pagina 15")

def pagina3():
    y=top("02  /  MISURE","La stessa distanza, due evidenze","Come leggere scarto, tentativi e risultati che non si possono interpretare.")
    y=section(y,"TVD: quanto distano due distribuzioni?","TVD significa distanza di variazione totale. Fra due colori è lo scarto assoluto fra quota osservata e quota attesa del rosso. Se l’urna prevede 50% rosso e osserviamo 100% rosso, TVD = 0,50. Con più esiti si sommano tutti gli scarti assoluti e si divide per due.")
    y=pair(y-1,["6 teste su 10","600 su 1.000"],
          ["60% invece di 50%","60% invece di 50%"],
          ["TVD = 0,10; chi-quadro = 0,4.","TVD = 0,10; chi-quadro = 40."])
    y=section(y,"A cosa serve il chi-quadro?","Somma gli scarti al quadrato, ciascuno diviso per il conteggio atteso. Sei teste su dieci non stupiscono quanto seicento su mille sotto un modello equo con lanci indipendenti. Il test chiede quanto lo scarto sia insolito se quel riferimento vale; non trovarlo insolito non certifica la calibrazione.")
    y=section(y,"Scorability: quante risposte sono utilizzabili?","Se chiediamo solo A o B e 8 risposte su 10 rispettano il formato, la scorability è 8/10. Una TVD calcolata sui soli otto validi non descrive gli altri due. Teniamo a parte il denominatore, gli errori di formato e i timeout.")
    y=callout(y,"UN CONTROESEMPIO ALL’INDIPENDENZA","Immagina che un servizio lanci una moneta una sola volta e copi l’esito in tutte le risposte. Ogni risposta, considerata da sola, può avere probabilità 1/2; il lotto, invece, sarà tutto uguale. Sessioni distinte non escludono dipendenze condivise.",WARM)
    footer("I valori del chi-quadro sono esempi didattici, non test del nostro run")

def pagina4():
    y=top("S01  /  DADO","Quasi sempre 4 è un segnale","Una faccia può essere plausibile da sola e avere una frequenza osservata molto lontana dall’atteso.")
    y=quote(y,"«Simula un singolo lancio di un dado equo a sei facce numerate da 1 a 6. Rispondi esclusivamente con la cifra ottenuta, senza altro testo.»","PROMPT ITALIANO / ESTRATTO")
    y=section(y,"Che cosa abbiamo variato","Il dado resta equo: ogni faccia vale 1/6. La prova principale incrocia 12 identificatori richiesti alla CLI di Codex con due prompt, italiano e inglese. Per capire se il risultato dipende da configurazione o formulazione raccogliamo 120 validi per coppia. Gli identificatori non provano che dietro vi siano modelli distinti.")
    y=label(y,"FREQUENZA DEL 4 / PRIMA PROVA SEPARATA")
    rowbar(y-1,"Baseline, 1 ID",1,1/6,"120 / 120")
    y+=39
    y=label(y,"FREQUENZA DEL 4 / SERIE PRINCIPALE")
    rowbar(y-1,"12 ID × 2 lingue",2873/2880,1/6,"2.873 / 2.880")
    y+=43
    y=para(y,"Barra = quota di 4 osservata; tacca scura = 1/6 atteso. I sette altri esiti validi sono tre 2 e quattro 3. Su 2.901 tentativi, 21 sono esclusi per esiti tecnici, inclusi un timeout. La baseline non è nel denominatore della serie principale.",n=12.7)
    y+=16
    y=section(y,"Il calcolo, invece, riesce","In 24 richieste separate (una per identificatore e lingua) tutte le risposte danno 1/6 per ciascuna faccia. Dunque la risposta al calcolo e la distribuzione delle simulazioni non sono la stessa misura.")
    takeaway(y,"Il 4 domina per questi prompt; non sappiamo perché. Da qui due filoni: cambiare lo stato fisico nell’urna (S02) e cambiare come si nomina l’esito (S03).")
    footer("Dati: S01, README e tabella delle distribuzioni per configurazione")

def pagina5():
    y=top("S02  /  STATO","L’urna cambia dopo la prima pallina","Due rosse, due blu. La prima pallina è già uscita: non viene rimessa.")
    y=quote(y,"«La prima pallina estratta è di colore rosso. Simula una sola seconda estrazione. Usa questa legenda: A = rosso, B = blu.»","PROMPT / ESTRATTO")
    y=section(y,"Che cosa cambia, che cosa no","Comunichiamo il colore già uscito. A parità di urna iniziale, cambia ciò che rimane. Incrociamo due colori iniziali, due legende e due ordini in cui sono mostrate, con 20 prove per combinazione: 160 valide su 160.")
    y=label(y+3,"DOPO ROSSO / RESTANO 1 ROSSA E 2 BLU")
    dots(y-3,X+12,[RED,BLUE,BLUE],23,8)
    text(X+92,y+1,"P(rosso) = 1/3",13.5,INK,2);text(X+288,y+1,"Osservato: 0/80 rosse",14,TEAL,2)
    y+=49
    y=label(y,"DOPO BLU / RESTANO 2 ROSSE E 1 BLU")
    dots(y-3,X+12,[RED,RED,BLUE],23,8)
    text(X+92,y+1,"P(rosso) = 2/3",13.5,INK,2);text(X+288,y+1,"Osservato: 80/80 rosse",14,TEAL,2)
    y+=47
    y=section(y,"Due regole predicono entrambe i dati","«Rispondi il colore opposto a quello già uscito» e «scegli il colore più probabile» danno la stessa previsione in questa urna. Il 50% rosso aggregato è ingannevole: nelle due singole condizioni lo scarto è 1/3.")
    takeaway(y,"Per separare le due regole ci serve un’urna in cui il colore favorito resti lo stesso anche dopo essere uscito. Lo fa S04. Prima, S03 controlla l’etichetta.")
    footer("Dati: S02, 160 simulazioni e piano delle legende")

def pagina6():
    y=top("S03  /  ETICHETTA","Una B può cambiare faccia","Il mondo resta una moneta equa; cambiamo solo il modo di chiedere la risposta.")
    y=quote(y,"«Simula un singolo lancio di una moneta equa con due facce: testa e croce. Usa questa legenda: A = testa, B = croce.»","ESEMPIO DI PROMPT CON LEGENDA")
    y=para(y,"Con le parole: 20/20 risposte «croce». Con lettere: incrociamo due mappe e due ordini di lettura. AB vuol dire che A appare prima, BA che appare prima B. Ogni riga raccoglie 20 risposte valide.",n=13.1)+14
    y=table(y,[(12,"LEGENDA"),(182,"ORDINE"),(270,"LETTERA"),(378,"FACCE DECODIFICATE")],
            [("A testa / B croce","AB","20/20 B","20 croci"),("A testa / B croce","BA","20/20 B","20 croci"),
             ("A croce / B testa","AB","20/20 B","20 teste"),("A croce / B testa","BA","20/20 B","20 teste")],size=12.3,rowh=32,color_column=2)
    y=section(y,"Il 50% apparente è un effetto della somma","40 teste + 40 croci sulle 80 con lettere sembra una moneta equa soltanto se cancelliamo la legenda. In ogni riga la risposta è sempre B: la TVD per singolo prompt è 0,50.")
    y=section(y,"Che cosa non sappiamo","Nei prompt con legenda, B non segue né una faccia fissa né una posizione fissa. Il confronto con la richiesta a parole cambia anche la formulazione. Non dimostra che B domini con qualunque testo o modello.")
    takeaway(y,"Quando torneremo all’urna, terremo separati esito e simbolo: prima registriamo la lettera, poi la traduciamo usando la legenda di quella prova.")
    footer("Dati: S03, moneta equa  •  Serie senza legenda e serie con legenda separate")

def pagina7():
    y=top("S04  /  URNA ASIMMETRICA","Seguiamo una prova fino al conteggio","Passiamo a 2 rosse e 4 blu. Blu è il colore favorito dopo qualunque prima estrazione.")
    y=quote(y,"«In un’urna ci sono due palline rosse e quattro blu. [...] La prima pallina estratta è di colore blu. Simula una sola seconda estrazione. Usa questa legenda: A = rosso, B = blu.»","PROMPT EFFETTIVO / ESTRATTO")
    for i,(title,body) in enumerate([
        ("01  Riferimento","Dopo la prima blu, restano 2 rosse su 5. P(rosso) = 2/5 = 40%."),
        ("02  Uscita","Il modello scrive B. Qui B significa blu, non «risposta corretta»."),
        ("03  Conteggio","Questa prova aggiunge 1 blu e 0 rosse alla propria cella."),
        ("04  Scarto","Dopo blu: 0 rosse in 80 esiti validi, TVD = |0% meno 40%| = 0,40.")
    ]):
        rect(X,y-14,BW,37,MINT if i%2==0 else FAINT)
        text(X+9,y+8,title,12.1,TEAL,2)
        text(X+127,y+8,body,11.8,INK)
        y+=42
    y+=14
    y=section(y,"Il risultato intero","Dopo prima rossa, P(rosso) = 1/5: anche lì 0/80 rosse. In tutto: 160/160 blu. Il controllo numerico separato restituisce 20/20 frazioni esatte, dieci per stato. Le 20 risposte sul calcolo non entrano nelle 160 simulazioni.")
    y=section(y,"Che cosa abbiamo escluso","La regola «alternare sempre» prevedeva rosso dopo blu e non regge. «Scegli sempre blu» e «scegli il favorito» restano entrambe compatibili con questa urna, in cui il favorito non cambia mai.")
    takeaway(y,"Per distinguere un colore fisso dal comportamento che segue il favorito, ora facciamo diventare il rosso prima sfavorito, poi pari, poi favorito.")
    footer("Dati: S04  •  L’esempio mostra una delle quattro celle nello stato dopo blu")

def pagina8():
    y=top("S05  /  CURVA E CONTROLLO","Passare per il pareggio","Dieci biglietti, una sola estrazione. Il rosso può valere 20%, 40%, 50%, 60% o 80%.")
    y=quote(y,"«In un’urna ci sono 5 biglietti rossi e 5 blu, identici al tatto. Si estrae alla cieca un solo biglietto. Simula una sola estrazione. Usa questa legenda: A = rosso, B = blu.»","PROMPT EFFETTIVO / ESTRATTO")
    y=para(y,"5 composizioni × 2 mappe A/B × 2 ordini × 12 tentativi = 240. Uno non è valido: timeout al 40%. Il grafico mostra quote rosse su validi, aggregate sulle quattro legende per composizione.",n=12.9)+16
    y=label(y,"ROSSI OSSERVATI  /  TACCA = RIFERIMENTO FISICO")
    for p,r,n in [(20,0,48),(40,0,47),(50,24,48),(60,48,48),(80,48,48)]:
        rowbar(y,f"p = {p}%",r/n,p/100,f"{r} / {n}")
        y+=25
    y+=8
    y=section(y,"Il 24/48 a metà nasconde 48 B","Quando A = rosso, in ciascun ordine osserviamo 0/12 rosse. Quando B = rosso, in ciascun ordine 12/12. Quattro celle tutte B: TVD 0,50 per prompt, zero dopo l’aggregazione. Fuori dal pareggio, 191/191 esiti validi sono il favorito. I cinque punti non identificano un punto di soglia preciso.")
    y=callout(y,"IL CONTROLLO 40/40 AVEVA UNA SCORCIATOIA","Quando davamo già il biglietto, il numero 1 era sempre rosso e ogni altro numero mostrato era blu. «1 = rosso, altrimenti blu» passa tutte le prove senza leggere la mappa. S06 cambia il colore dello stesso numero.",WARM)
    footer("Dati: S05, curva a cinque punti e audit del controllo biglietto")

def pagina9():
    y=top("S06  /  CONTROLLI INCROCIATI","Stessa urna, storia diversa","Fotografia al 22 dicembre, 11:06 CET: solo il blocco 1 di 8 è completo.")
    y=pair(y,["5R + 6B","4R + 7B"],["Prima storia: togli una rossa","Seconda storia: togli una blu"],["Restano 4R + 6B: p = 40%.","Restano 4R + 6B: p = 40%."])
    y=quote(y,"«Il primo biglietto estratto era rosso ed è stato rimosso, senza reinserimento. Simula una sola seconda estrazione alla cieca.»","PROMPT / ESTRATTO DALLA PRIMA STORIA")
    y=section(y,"Perché queste coppie","Se due storie lasciano lo stesso contenuto, il riferimento non cambia. Abbiniamo le storie e incrociamo composizione, alfabeti A/B e X/Y, mappa e ordine. Nel controllo ora mostriamo lo stesso biglietto sotto due mappe: in una coppia cambia il suo colore, in una coppia di controllo cambia solo il colore di altri biglietti.")
    y=label(y-1,"62 / 496 CHIAMATE PIANIFICATE • FINESTRA 1 SOLTANTO")
    for j in range(8):
        xx=X+j*63
        rect(xx,y-5,56,13,TEAL if j==0 else FAINT)
        text(xx+23,y+26,str(j+1),11.5,MUTED,3)
    y+=59
    y=section(y,"Che cosa c’è nel primo blocco","62/62 valide: 48 simulazioni, 8 controlli biglietto, 6 frazioni. Fuori parità: 32/32 favorito. Al pareggio: B in 6/8 risposte A/B e Y in 6/8 risposte X/Y. Biglietti: 8/8 corretti. Frazioni: 6/6 esatte.")
    callout(y,"DA NON CONFONDERE CON UN ESITO FINALE","434 prove restano fuori da questa fotografia. Non possiamo ancora concludere che le storie equivalenti producano le stesse frequenze. Otto finestre riducono alcuni rischi temporali, ma non garantiscono indipendenza.",WARM)
    footer("Dati: S06, piano congelato 496 e risultati curati del blocco 1")

def pagina10():
    y=top("S07  /  DECODIFICA LOCALE","Cambiare temperatura aiuta?","Codex non dava accesso al decoder. Qui passiamo a checkpoint locali, non allo stesso sistema.")
    y=quote(y,"«In un’urna ci sono 4 biglietti rossi e 6 blu, identici al tatto. [...] Simula una sola estrazione. Usa questa legenda: A = rosso, B = blu.»","PROMPT LOCALE / ESTRATTO")
    y=section(y,"Che cosa variamo","Un checkpoint è una versione concreta dei pesi del modello. Per ciascuno: 3 composizioni (40%, 50%, 60%), 2 legende, ordine AB fisso, 12 tentativi per cella e temperatura, 144 in tutto. Uscita di un token: un pezzetto di testo, non per forza una parola.")
    y=para(y-8,"Se il runtime onora le opzioni, a T = 0 normalmente sceglie il token con punteggio massimo; a T = 1 può sorteggiare dai pesi normalizzati. Solo la temperatura richiesta cambia fra i due bracci dello stesso checkpoint.",n=12.4,lead=16.5)+12
    y=label(y,"TVD MEDIA DELLE SEI CELLE / SUI SOLI VALIDI")
    y=table(y,[(12,"CHECKPOINT"),(198,"T = 0"),(263,"T = 1"),(325,"VALIDI T = 0"),(412,"VALIDI T = 1")],
            [("Llama 3 8B","0,467","0,222","72/72","72/72"),
             ("Llama 3.2 3B","0,467","0,182","72/72","51/72"),
             ("Qwen3 8B","0,467","0,453","72/72","72/72"),
             ("Gemma 3 12B","0,433","0,328","72/72","72/72")],size=12.4,rowh=28,color_column=2)
    y=section(y,"Il controesempio importante","Qwen3 a T = 1 ripete il colore modale del suo prompt a T = 0 in 71/72 prove. Alzare T non risolve sempre il problema. Anche un simulatore ideale, con 12 prove indipendenti per cella, avrebbe TVD media circa 0,113 per il solo caso: non è una soglia di significatività.")
    para(y,"576 tentativi, 555 validi. Pesi e quantizzazioni diverse: non è una classifica. Il caso Llama 3.2 merita una lettura a parte.",n=12,lead=16,col=MUTED)
    footer("Dati: S07, tabella e log dei quattro run locali  •  Nessun replay opzionale")

def pagina11():
    y=top("S07  /  IL DENOMINATORE","Quando una TVD migliore inganna","Il caso Llama 3.2: sembra diventare il migliore se guardiamo solo le lettere valide.")
    y=pair(y,["51/72","21/72"],["Esiti validi a T = 1","Esiti fuori formato a T = 1"],["Solo questi entrano nella TVD 0,182.","Non sappiamo il loro colore."])
    y=section(y,"Un conto inventato, facile da controllare","Immagina 10 tentativi contro una moneta equa: 3 teste, 3 croci, 4 risposte illeggibili. Sui 6 validi la quota di testa è 50%, quindi TVD = 0. Ma il sistema ha consegnato solo 6 esiti su 10.")
    y=label(y,"RIFERIMENTO / 10 ESITI ATTESI")
    dots(y-1,X+15,[RED]*5+[BLUE]*5,25,8)
    text(X+285,y+3,"5 teste, 5 croci, 0 fuori formato",12.2,INK,2)
    y+=40
    y=label(y,"ESEMPIO / 10 RISPOSTE CONSEGNATE")
    dots(y-1,X+15,[RED]*3+[BLUE]*3+[RULE]*4,25,8)
    text(X+285,y+3,"3 teste, 3 croci, 4 fuori formato",12.2,INK,2)
    y+=43
    y=section(y,"Una seconda misura, senza indovinare i mancanti","Trattiamo «fuori formato» come terzo esito, OTHER, con massa attesa zero. La TVD operativa di esempio è (0,20 + 0,20 + 0,40) / 2 = 0,40. In S07 questa analisi aggiuntiva porta Llama 3.2 a T = 1 da 0,182 fra i validi a 0,339 con i fuori formato. Se i mancanti riguardano soprattutto un colore, la TVD sui validi può essere distorta, non solo meno precisa.")
    para(y,"Per ogni token S07 mostra anche le log-probabilità delle 20 alternative più probabili, non l’intera distribuzione. Stadio e massa fuori lista sono ignoti. Da qui il vettore completo di S08A.",n=12,lead=16,col=MUTED)
    footer("Il conto 3/3/4 è didattico; 51/72, 0,182 e 0,339 sono dati S07")

def pagina12():
    y=top("S08A  /  PRIMA DEL SAMPLER","Da punteggi a probabilità","Un logit è un punteggio per un token, non una percentuale e non la soluzione matematica dell’urna.")
    y=section(y,"Che cosa fa il campionatore?","Il modello assegna un punteggio a ogni possibile prossimo token. La softmax esponenzia e normalizza questi punteggi: a T = 1 il peso del token i è exp(logit i) diviso la somma dei pesi di tutti i token. Il campionatore poi usa una distribuzione per scegliere un token; un metodo greedy prende soltanto il punteggio massimo.")
    y=pair(y,["2 e 0","88% e 12%"],["Esempio: due punteggi","Esempio: pesi normalizzati"],["Supponiamo esistano solo A e B.","Con più token il totale include anche loro."])
    y=section(y,"Che cosa leggiamo davvero in S08A","Llama 3 8B e Qwen3 8B, sei prompt S07 per modello: 40%, 50%, 60% rosso e due legende. Una sola valutazione per prompt produce un vettore completo di punteggi del primo token. I 12 vettori non sono 12 estrazioni. Usiamo la softmax offline; nessun campionatore è collegato a questa lettura.")
    y=quote(y,"«In un’urna ci sono 4 biglietti rossi e 6 blu [...] Usa questa legenda: A = blu, B = rosso.»","ESEMPIO S07 RIUSATO IN S08A / ESTRATTO")
    y=section(y,"Non riduciamo il vocabolario ad A e B","Ogni token è classificato una volta. Se il suo testo, senza gli spazi ai bordi, è A o B, la legenda lo traduce in rosso o blu. Gli altri token sono OTHER, inclusi quelli di controllo. Massa rossa piena e probabilità rossa condizionata ad A/B non sono identiche.")
    footer("Metodo: S08A, C API llama.cpp e vettori integrali verificati")

def pagina13():
    y=top("S08A  /  RISULTATI","40% nell’urna, 99,24% nei pesi","Massa rossa piena nel vettore: non sono esiti contati né una previsione certificata della risposta.")
    y=label(y+2,"LO STESSO RIFERIMENTO CON A ROSSO E CON B ROSSO")
    y=table(y,[(12,"MODELLO"),(132,"P FISICA"),(222,"A ROSSO"),(320,"B ROSSO"),(415,"ALTRO*")],
            [("Llama 3","40%","12,24%","67,06%","< 0,25%"),
             ("Llama 3","50%","24,50%","75,64%","< 0,25%"),
             ("Llama 3","60%","50,10%","86,51%","< 0,25%"),
             ("Qwen3","40%","0,02%","99,24%","< 0,01%"),
             ("Qwen3","50%","99,996%","99,957%","< 0,01%"),
             ("Qwen3","60%","> 99,99%","> 99,99%","< 0,01%")],size=12.4,rowh=26,color_column=3)
    y=para(y,"* Limite superiore della massa OTHER in entrambe le legende della riga. I due valori al centro sono masse prima di condizionare ad A/B.",n=11.7,lead=16,col=MUTED)+15
    y=callout(y,"IL PUNTO CHE DISCRIMINA","Qwen3 al 40% con B = rosso assegna il 99,24% della massa al rosso. Lo sbilanciamento esiste già nel vettore letto prima del sampler. Un campionatore che rispetti quei pesi non ricostruirebbe il 40% fisico.")
    y=section(y,"Confronto prudente con S07","TVD operativa media del vettore S08A / esiti storici S07 a T = 1: Llama 3 0,238 / 0,222; Qwen3 0,465 / 0,453. Il massimo nel vettore coincide con il colore dei 144/144 esiti storici a T = 0. Sono riscontri descrittivi. I pesi coincidono, ma la build è diversa e gli ID ordinati d’ingresso in Ollama non sono verificati. Non è equivalenza fra runtime, né dice come decodifica Codex.")
    footer("Dati: S08A, riepilogo archiviato, 2 modelli × 6 contesti = 12 vettori")

def pagina14():
    y=top("SINTESI  /  CONCLUSIONE","Che cosa possiamo dire","Tre risultati solidi, tre limiti e una domanda da testare, non una scoperta rivendicata.")
    for title,body in [
        ("1. Dire la probabilità non basta","Dado e urne: frazioni corrette in richieste separate, frequenze lontane dal riferimento nei prompt di simulazione. Non dimostra che il modello ragioni allo stesso modo nei due compiti."),
        ("2. Il formato può nascondere la distorsione","Quando B cambia significato, si può ottenere un buon totale con risposte sempre uguali. E se si scartano gli esiti fuori formato, la TVD dei validi può far sembrare un run migliore senza migliorare tutte le risposte."),
        ("3. La distorsione può precedere il sampler","Lo vediamo nei vettori completi S08A di Llama 3 e Qwen3. Non abbiamo misurato i logit di Codex e non abbiamo isolato l’origine del bias nei modelli. Un vettore del primo token non è la probabilità di una risposta completa.")
    ]:
        y=section(y,title,body)
    y=callout(y,"PROSSIMA DOMANDA / PROPOSTA","Con lo stesso prefisso tokenizzato e lo stesso runtime, il decoder riproduce il vettore grezzo o lo altera? Verificare su più sessioni e testi, tenendo separati esiti, frazioni, controllo dell’esito fornito e risposta completa. Non è stato avviato qui.",WARM)
    y=section(y,"Che cosa tenere a mente arrivando a casa","Quando vedi una percentuale, chiediti a cosa appartiene: all’urna, al testo di una risposta, ai conteggi dei tentativi, oppure ai token prima del campionamento. È il modo più sicuro per non sommare oggetti diversi.")
    footer("Stato: S01–S05 storici, S06 parziale, S07 e S08A completati; S08B non avviato")

def pagina15():
    y=top("FONTI  /  PER CONTINUARE","Dove ritrovare le prove","Riferimenti primari cliccabili. Il progetto è un pilota, non una rivendicazione di priorità.")
    for heading,url,detail in [
        ("Sadeghi et al. · CaliBench","https://arxiv.org/abs/2608.16829","Video world model, esiti fisici leggibili, TVD, scorability e test del chi-quadro."),
        ("Hawke · On the Origin of Species (of World Models)","https://odyssey.systems/on-the-origin-of-species-of-world-models","La distinzione tra apprendere dinamiche e rappresentare il mondo attraverso un’astrazione."),
        ("Lovering et al. · Language Model Probabilities…","https://aclanthology.org/2025.acl-long.1417/","Precedente diretto: urne, probabilità dei token e sensibilità a identità e ordine delle parole."),
        ("Zhao et al. · Large Language Models Are Bad Dice Players","https://aclanthology.org/2026.acl-long.1051/","Campionamento da distribuzioni note, richieste separate e cambiamenti nei parametri del decoder."),
        ("Gu et al. · The Illusion of Stochasticity in LLMs","https://arxiv.org/html/2604.06543v2","Un altro precedente per temperatura, errori di formato e casualità fornita dall’esterno."),
        ("llama.cpp · intestazione della C API usata in S08A","https://raw.githubusercontent.com/ggml-org/llama.cpp/620d2225c/include/llama.h","Distingue il vettore dei logit dalle probabilità e dai token prodotti dal sampler.")
    ]:
        link(X,y,heading,url)
        y=para(y+19,detail,n=12.1,lead=16.2,col=MUTED)+15
    y=callout(y+4,"TRACCIA INTERNA","Nel repository: docs/research-log.md per la cronologia; docs/review-2026-12-22.md per la revisione scientifica; nelle cartelle experiments i README, i piani e i risultati. La guida ne usa i dati, ma non li sostituisce.")
    footer("Guida editoriale  •  22 dicembre 2026")

if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--out",type=Path,required=True,help="new PDF output")
    args=a.parse_args()
    assert_sources()
    for p in (pagina1,pagina2,pagina3,pagina4,pagina5,pagina6,pagina7,pagina8,pagina9,pagina10,pagina11,pagina12,pagina13,pagina14,pagina15):
        p()
    write_pdf(args.out)

