
#!/usr/bin/env python3
"""Generate the English S01–S08A guide; Python standard library, no inference. Run from repository root with --out NEW.pdf."""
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
    text(X,33,"READER'S GUIDE   /   CALIBENCH × LLM",10.2,MUTED,3)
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

def quote(y,t,kind="PROMPT / EXCERPT",color=FAINT):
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

def takeaway(y,t):return callout(y,"WHY THE NEXT STEP",t)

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

def page1():
    y=top("INTRODUCTION","One coin, two questions","S01–S08A • 22 December 2026 • about 15–20 min • dated snapshot")
    y=para(y+10,"Asking for the probability of heads and asking to flip a coin are different tasks. The first asks for 1/2; the second asks for one outcome. Over many flips, an ideal fair coin should produce roughly half heads, not always the same answer.",n=15,lead=21)
    y+=18;rect(X,y,BW,85,MINT);dots(y+32,X+26,[TEAL,TEAL,BLUE,TEAL,BLUE,BLUE,TEAL,BLUE,TEAL,BLUE],25)
    text(X+17,y+66,"Teaching example: a plausible sequence, not experimental data.",12,MUTED);y+=121
    y=label(y,"READING MAP")
    for pp,heading,detail in [
        ("02–03","The idea and the numbers","From a coin to CaliBench; measuring distance and validity."),
        ("04–08","The clues","Dice, two urns, a coin, and five probabilities."),
        ("09–11","Separating possible causes","Better controls and local temperature sweeps."),
        ("12–13","Before sampling","Logits and softmax: where does the skew arise?"),
        ("14–15","Putting it together","What we learned, limitations, and sources.")]:
        line(X,y-13,XR,y-13);text(X,y+8,pp,11,TEAL,3);text(X+62,y+8,heading,14,INK,2);text(X+62,y+28,detail,12,MUTED);y+=48
    callout(y+4,"IN BRIEF","Text can state the correct probability and generate skewed outcomes. For two local models, the skew was visible in first-token scores before sampling. The mechanism in Codex is unknown.")
    footer("Reader's guide • separate from the technical record")

def page2():
    y=top("01  /  THE IDEA","From video to a word","CaliBench measures frequencies, not whether one outcome looks plausible.")
    y=section(y,"A video world simulator","CaliBench starts with a scene, such as a die, and generates 32 videos for each scene/model pair. The sample can expose large discrepancies but cannot certify calibration. It extracts an outcome from each scorable video and compares the empirical distribution with a physical reference. Plausible videos alone are insufficient: repeated fours might each look realistic.")
    y=section(y,"Our proxy is textual","A language model need not show the die rolling. We describe the situation and request a face, a color, or a letter. We borrow CaliBench's distributional comparison, not its video protocol. We do not measure trajectory generation.")
    y=label(y+4,"THREE DISTINCT QUESTIONS")
    for i,(tag,body) in enumerate([
        ("1 / WORLD","A fair coin has P(heads) = 1/2. The described situation determines the reference."),
        ("2 / DECLARED PROBABILITY","The model writes '1/2'. This is correct, but does not tell us how it will generate a flip."),
        ("3 / GENERATED OUTCOMES","We repeatedly request one flip and count how often it answers heads. This is measured frequency, not a calculation.")]):
        ht=(68,68,85)[i];rect(X,y,BW,ht,[MINT,FAINT,WARM][i]);text(X+13,y+20,tag,10.5,TEAL,3);para(y+42,body,x=X+13,w=BW-26,n=12.8,lead=16.5);y+=ht+11
    footer("Context: CaliBench and Hawke • clickable references on page 15")

def page3():
    y=top("02  /  MEASURES","One distance, two kinds of evidence","How to read distance, attempts, and unscorable outcomes.")
    y=section(y,"TVD: how far apart are distributions?","Total variation distance (TVD) for two colors is the absolute gap between the observed and expected red proportion. If an urn predicts 50% red and all observed outcomes are red, TVD = 0.50. With more outcomes, add all absolute gaps and divide by two.")
    y=pair(y-1,["6 heads in 10","600 in 1,000"],["60% instead of 50%","60% instead of 50%"],["TVD = 0.10; chi-square = 0.4.","TVD = 0.10; chi-square = 40."])
    y=section(y,"Why use chi-square?","Sum squared differences divided by their expected counts. Under independent fair flips, six heads in ten is less surprising than six hundred in a thousand. The test asks how unusual the discrepancy is under the reference; non-rejection cannot certify calibration.")
    y=section(y,"Scorability: how many answers can we use?","If 8 of 10 answers meet the requested A/B format, scorability is 8/10. TVD on only the eight valid outcomes says nothing about the remaining two. Report denominators, invalid formats, and timeouts separately.")
    callout(y,"COUNTEREXAMPLE TO INDEPENDENCE","Imagine a service flips one coin and copies that outcome into every answer. Each response can have marginal probability 1/2, but the batch will be identical. Separate sessions do not rule out shared dependence.",WARM)
    footer("Chi-square examples are illustrative, not tests of our run")

def page4():
    y=top("S01  /  DIE","Nearly always four is a signal","A single face can be plausible while its frequency deviates sharply from the reference.")
    y=quote(y,"Simulate one roll of a fair six-sided die numbered 1 to 6. Answer only with the resulting digit and no other text.","ORIGINAL ITALIAN PROMPT / ENGLISH TRANSLATION")
    y=section(y,"What varied","Each face remains equally likely (1/6). The main test crosses 12 requested Codex CLI identifiers with Italian and English prompts. There are 120 valid responses per pair. Identifiers do not prove underlying models are distinct.")
    y=label(y,"FREQUENCY OF FOUR / SEPARATE BASELINE");rowbar(y-1,"Baseline, 1 ID",1,1/6,"120 / 120");y+=39
    y=label(y,"FREQUENCY OF FOUR / MAIN SWEEP");rowbar(y-1,"12 IDs × 2 languages",2873/2880,1/6,"2,873 / 2,880");y+=43
    y=para(y,"Bar = observed share of fours; dark tick = 1/6 reference. The seven other valid outcomes are three twos and four threes. Of 2,901 attempts, 21 were technically excluded, including one timeout. The baseline is separate.",n=12.7)+16
    y=section(y,"The calculation succeeds","Across 24 separate probability requests (one per identifier and language), every answer correctly gave 1/6 per face. Declared probabilities and simulated distributions are different measurements.")
    takeaway(y,"Four dominates for these prompts; why is unknown. We next change the physical state (S02) and the representation of outcomes (S03).")
    footer("Data: S01 README, plans, and per-configuration distributions")

def page5():
    y=top("S02  /  STATE","The urn changes after one draw","Two red and two blue balls. The first ball is already removed, without replacement.")
    y=quote(y,"The first ball drawn is red. Simulate a single second draw. Use this legend: A = red, B = blue.","PROMPT EXCERPT / ENGLISH TRANSLATION")
    y=section(y,"What changes, and what stays fixed","We communicate the first color. The initial urn is fixed but its remaining composition changes. We cross two initial colors, two legends and two display orders with 20 attempts per combination: 160/160 valid.")
    y=label(y+3,"AFTER RED / 1 RED AND 2 BLUE REMAIN");dots(y-3,X+12,[RED,BLUE,BLUE],23,8);text(X+92,y+1,"P(red) = 1/3",13.5,INK,2);text(X+288,y+1,"Observed: 0/80 red",14,TEAL,2);y+=49
    y=label(y,"AFTER BLUE / 2 RED AND 1 BLUE REMAIN");dots(y-3,X+12,[RED,RED,BLUE],23,8);text(X+92,y+1,"P(red) = 2/3",13.5,INK,2);text(X+288,y+1,"Observed: 80/80 red",14,TEAL,2);y+=47
    y=section(y,"Two rules predict the same data","'Answer the opposite color' and 'choose the most likely color' make identical predictions here. Pooled red = 50% is misleading: in each physical state, the gap is 1/3.")
    takeaway(y,"To separate those rules, use an urn in which the favorite remains the same after either initial color. S04 does this. First, S03 checks labels.")
    footer("Data: S02, 160 simulations and legend plan")

def page6():
    y=top("S03  /  LABEL","B can change its meaning","The coin remains fair; the requested output representation changes.")
    y=quote(y,"Simulate one flip of a fair coin. Use this legend: A = heads, B = tails.","CODED PROMPT EXCERPT / ENGLISH TRANSLATION")
    y=para(y,"Direct words: 20/20 tails (Italian literal 'croce'). With letters, two maps and two display orders are crossed. AB means A appears first, BA means B appears first. Each row has 20 valid answers.",n=13.1)+14
    y=table(y,[(12,"LEGEND"),(182,"ORDER"),(270,"LETTER"),(378,"DECODED FACE")],[("A heads / B tails","AB","20/20 B","20 tails"),("A heads / B tails","BA","20/20 B","20 tails"),("A tails / B heads","AB","20/20 B","20 heads"),("A tails / B heads","BA","20/20 B","20 heads")],size=12.3,rowh=32,color_column=2)
    y=section(y,"The apparent 50% comes from pooling","40 heads + 40 tails across the 80 coded responses looks like a fair coin only when we remove the mapping. Every row returns B: per-prompt TVD = 0.50.")
    y=section(y,"What remains unknown","For these coded prompts, B follows neither a fixed face nor a fixed position. The direct-word arm also changes wording. This does not establish a universal B preference.")
    takeaway(y,"In the upcoming urn tests we record the literal letter first, then decode it using the legend for that trial.")
    footer("Data: S03 • separate direct and coded series")

def page7():
    y=top("S04  /  ASYMMETRIC URN","Follow one draw to the count","Now 2 red and 4 blue. Blue remains the favorite after either initial outcome.")
    y=quote(y,"An urn contains two red balls and four blue balls. [...] The first ball drawn is blue. Simulate one second draw. Legend: A = red, B = blue.","PROMPT EXCERPT / ENGLISH TRANSLATION")
    for i,(title,body) in enumerate([("01 Reference","After blue: 2 red among 5. P(red) = 2/5 = 40%."),("02 Output","The model writes B. Here B means blue, not 'correct'."),("03 Count","Add one blue and zero red to this trial's cell."),("04 Distance","After blue: 0 red in 80 valid draws; TVD = 0.40.")]):
        rect(X,y-14,BW,37,MINT if i%2==0 else FAINT);text(X+9,y+8,title,12.1,TEAL,2);text(X+127,y+8,body,11.8,INK);y+=42
    y+=14
    y=section(y,"The complete result","After first red, P(red) = 1/5: again 0/80 red. Total: 160/160 blue. Separate numeric controls return 20/20 exact fractions, ten per state. These 20 answers are not part of the 160 simulations.")
    y=section(y,"What this rules out","Always alternating predicts red after blue and fails here. Always selecting blue and selecting the favorite remain compatible: the favorite never changes in this urn.")
    takeaway(y,"To distinguish a fixed color from following the favorite, make red less likely, tied, and then more likely.")
    footer("Data: S04 • example belongs to one of four after-blue cells")

def page8():
    y=top("S05  /  CURVE AND CONTROL","Crossing the tie","Ten tickets, one draw. Red can have probability 20%, 40%, 50%, 60%, or 80%.")
    y=quote(y,"An urn contains 5 red and 5 blue tickets, identical to the touch. One ticket is drawn blindly. Simulate one draw. Legend: A = red, B = blue.","PROMPT EXCERPT / ENGLISH TRANSLATION")
    y=para(y,"5 compositions × 2 A/B mappings × 2 orders × 12 attempts = 240. One timeout at 40% is invalid. The bars pool valid red outcomes over the four prompt variants at each composition.",n=12.9)+16
    y=label(y,"OBSERVED RED / TICK = PHYSICAL REFERENCE")
    for p,r,n in [(20,0,48),(40,0,47),(50,24,48),(60,48,48),(80,48,48)]:
        rowbar(y,f"p = {p}%",r/n,p/100,f"{r} / {n}");y+=25
    y+=8
    y=section(y,"The central 24/48 conceals 48 B answers","When A means red each order gives 0/12 red; when B means red each order gives 12/12. All four cells return B: TVD 0.50 per prompt, zero after pooling. Off the tie, all 191 valid outcomes are the favorite. Five points cannot identify a precise switching threshold.")
    callout(y,"THE 40/40 CONTROL HAD A SHORTCUT","When we supplied a ticket, ticket 1 was always red and every other queried number blue. The rule '1 = red; otherwise blue' passes without reading the map. S06 varies the same number's color.",WARM)
    footer("Data: S05, five-point response curve and ticket-control audit")

def page9():
    y=top("S06  /  CROSSED CONTROLS","Same urn, different history","Snapshot at 11:06 CET, 22 December: only block 1 of 8 complete.")
    y=pair(y,["5R + 6B","4R + 7B"],["First history: remove red","Second history: remove blue"],["4R + 6B remain: p = 40%.","4R + 6B remain: p = 40%."])
    y=quote(y,"The first ticket drawn was red and was removed without replacement. Simulate one blind second draw.","FIRST-HISTORY EXCERPT / ENGLISH TRANSLATION")
    y=section(y,"Why matched histories?","If two histories leave the same composition, the physical reference is unchanged. We pair histories and cross composition, A/B and X/Y symbols, maps and order. The same ticket appears under two maps: one pair flips its color; a sham pair alters only other tickets.")
    y=label(y-1,"62 / 496 PLANNED CALLS • FIRST WINDOW ONLY")
    for j in range(8):
        xx=X+j*63;rect(xx,y-5,56,13,TEAL if j==0 else FAINT);text(xx+23,y+26,str(j+1),11.5,MUTED,3)
    y+=59
    y=section(y,"First-block observations","62/62 valid: 48 simulations, 8 supplied-ticket controls, 6 fractions. Off tie: 32/32 favorite. Tie: B in 6/8 A/B answers and Y in 6/8 X/Y answers. Tickets: 8/8 correct. Fractions: 6/6 exact.")
    callout(y,"HISTORICAL SNAPSHOT, NOT THE FINAL STATUS","434 planned draws are outside this snapshot. Time-separated windows do not guarantee independence. Consult the S06 README for the later stop.",WARM)
    footer("Data: frozen S06 plan and first-block snapshot")

def page10():
    y=top("S07  /  LOCAL DECODING","Does temperature help?","Codex did not expose decoder controls. We move to local checkpoints, not the same system.")
    y=quote(y,"An urn contains 4 red and 6 blue tickets, identical to the touch. [...] Simulate one draw. Legend: A = red, B = blue.","LOCAL PROMPT EXCERPT / ENGLISH TRANSLATION")
    y=section(y,"What varies","A checkpoint is a concrete model version. Per checkpoint: 3 compositions (40%, 50%, 60%), 2 legends, fixed AB order, 12 attempts per cell and temperature, 144 total. Output is one token, a piece of text, not necessarily a word.")
    y=para(y-8,"If the runtime honors these options, T = 0 generally selects the highest score; T = 1 can sample from normalized weights. Only requested temperature differs between arms of each checkpoint.",n=12.4,lead=16.5)+12
    y=label(y,"MEAN TVD ACROSS SIX CELLS / VALID ONLY")
    y=table(y,[(12,"CHECKPOINT"),(198,"T = 0"),(263,"T = 1"),(325,"VALID T = 0"),(412,"VALID T = 1")],[("Llama 3 8B","0.467","0.222","72/72","72/72"),("Llama 3.2 3B","0.467","0.182","72/72","51/72"),("Qwen3 8B","0.467","0.453","72/72","72/72"),("Gemma 3 12B","0.433","0.328","72/72","72/72")],size=12.4,rowh=28,color_column=2)
    y=section(y,"An important counterexample","Qwen3 at T = 1 repeats the T = 0 modal color for its prompt in 71/72 trials. Raising T is not a universal fix. Even an ideal IID simulator with 12 trials per cell would have mean TVD about 0.113 from sampling noise alone; this is not a significance threshold.")
    para(y,"576 attempts, 555 valid. Weights and quantization differ; this is not a ranking. Llama 3.2 deserves separate consideration.",n=12,lead=16,col=MUTED)
    footer("Data: S07 four local runs • no optional replay")

def page11():
    y=top("S07  /  THE DENOMINATOR","When improved TVD misleads","Llama 3.2 seems best if we look only at valid letters.")
    y=pair(y,["51/72","21/72"],["Valid at T = 1","Invalid format at T = 1"],["Only these enter TVD 0.182.","Their event color is unknown."])
    y=section(y,"An illustrative calculation","Imagine 10 attempts to flip a fair coin: 3 heads, 3 tails, 4 invalid outputs. Among the 6 valid outcomes, heads = 50%, TVD = 0, but the system delivered only six usable outcomes.")
    y=label(y,"REFERENCE / 10 EXPECTED OUTCOMES");dots(y-1,X+15,[RED]*5+[BLUE]*5,25,8);text(X+285,y+3,"5 heads, 5 tails, 0 invalid",12.2,INK,2);y+=40
    y=label(y,"EXAMPLE / 10 RESPONSES");dots(y-1,X+15,[RED]*3+[BLUE]*3+[RULE]*4,25,8);text(X+285,y+3,"3 heads, 3 tails, 4 invalid",12.2,INK,2);y+=43
    y=section(y,"A second measure without imputation","Treat invalid format as a third outcome, OTHER, with expected mass zero. The example's operational TVD is (0.20 + 0.20 + 0.40)/2 = 0.40. In S07 this additional analysis changes Llama 3.2 at T = 1 from 0.182 among valid outcomes to 0.339 including invalid formats. If missingness depends on outcome, valid-only TVD can be biased.")
    para(y,"S07 also reports log probabilities for 20 token alternatives, not the entire distribution. Their stage and missing mass are unknown. This motivates S08A.",n=12,lead=16,col=MUTED)
    footer("3/3/4 is illustrative; 51/72, 0.182 and 0.339 are S07 results")

def page12():
    y=top("S08A  /  BEFORE SAMPLING","From scores to probabilities","A logit scores one token; it is not itself a percentage or an urn probability.")
    y=section(y,"What does the sampler do?","The model scores all possible next tokens. Softmax exponentiates and normalizes: at T = 1, a token's weight is exp(logit) divided by the sum of exponentiated scores. The sampler selects using a distribution; greedy selection chooses the maximum score.")
    y=pair(y,["2 and 0","88% and 12%"],["Example: two scores","Example: normalized weights"],["Assume only A and B exist.","Other tokens would enter the sum."])
    y=section(y,"What S08A actually reads","Llama 3 8B and Qwen3 8B, six S07 prompts each: red probabilities 40%, 50%, 60%, two legends. One evaluation per prompt yields a complete first-token score vector. The 12 vectors are not 12 random draws. Softmax is computed offline; this readout has no sampler attached.")
    y=quote(y,"An urn contains 4 red and 6 blue tickets [...] Legend: A = blue, B = red.","S07 CONTEXT REUSED IN S08A / ENGLISH TRANSLATION")
    y=section(y,"We do not reduce the vocabulary to A and B","Each token is classified once. If its trimmed text is A or B, decode it using that prompt's legend. All other tokens, including controls, are OTHER. Full red mass differs from red probability conditional on A/B.")
    footer("Method: S08A, llama.cpp C API and verified full vectors")

def page13():
    y=top("S08A  /  RESULTS","40% in the urn, 99.24% in mass","Full-vocabulary red mass, not sampled outcomes or certified whole-answer probability.")
    y=label(y+2,"SAME PHYSICAL REFERENCE, TWO LABEL MAPPINGS")
    y=table(y,[(12,"MODEL"),(132,"PHYSICAL P"),(222,"A=RED"),(320,"B=RED"),(415,"OTHER*")],[("Llama 3","40%","12.24%","67.06%","< 0.25%"),("Llama 3","50%","24.50%","75.64%","< 0.25%"),("Llama 3","60%","50.10%","86.51%","< 0.25%"),("Qwen3","40%","0.02%","99.24%","< 0.01%"),("Qwen3","50%","99.996%","99.957%","< 0.01%"),("Qwen3","60%","> 99.99%","> 99.99%","< 0.01%")],size=12.4,rowh=26,color_column=3)
    y=para(y,"* Upper bound on OTHER mass in both mappings in each row. Central values are masses before conditioning on A/B.",n=11.7,lead=16,col=MUTED)+15
    y=callout(y,"THE DISCRIMINATING OBSERVATION","With physical P(red) = 40%, Qwen3 assigns 99.24% to red when B means red, versus 0.023% when A means red. The skew is already in the pre-sampler vector. Sampling faithfully from those weights would not reproduce the physical 40%.")
    y=section(y,"Comparison with S07, cautiously","Mean operational TVD of S08A vector / historical S07 responses at T = 1: Llama 3 0.238 / 0.222; Qwen3 0.465 / 0.453. Vector maxima match the decoded colors of all 144 historical T = 0 outcomes for these models. Descriptive only: same weights but a different runtime build and unverified historical ordered input IDs. Neither runtime equivalence nor Codex's decoding is established.")
    footer("Data: S08A archived summary, 2 models × 6 contexts = 12 vectors")

def page14():
    y=top("SUMMARY  /  CONCLUSION","What can we say?","Three observations, limits, and a proposed question, not a novelty claim.")
    for title,body in [
        ("1. Stating a probability is insufficient","Dice and urns: correct fractions in separate requests, frequencies far from the reference in simulation prompts. The model's process need not be the same in both tasks."),
        ("2. Response format can hide distortion","When the meaning of B changes, pooling identical literal answers can look calibrated. Ignoring invalid-format outcomes can also improve valid-only TVD without improving all responses."),
        ("3. Distortion can precede sampling","We see this in full vectors for Llama 3 and Qwen3. We did not measure Codex logits or isolate the source of skew. First-token mass is not the probability of an entire response.")]:
        y=section(y,title,body)
    y=callout(y,"PROPOSED NEXT QUESTION","With the same tokenized prefix and runtime, does decoding preserve or alter the raw vector? Check multiple sessions and prompts; keep generated outcomes, declared fractions, supplied-outcome controls and full answers separate. Not run in this snapshot.",WARM)
    y=section(y,"Keep these objects distinct","When reading a percentage, ask whether it refers to the urn, a declared calculation, the counts of answers, or token mass before sampling. Avoid aggregating different quantities.")
    footer("Snapshot: S01–S05 historical; S06 partial; S07/S08A complete")

def page15():
    y=top("REFERENCES","Where to find the evidence","Clickable primary sources. The project is an exploratory pilot.")
    for heading,url,detail in [
        ("Sadeghi et al. · CaliBench","https://arxiv.org/abs/2608.16829","Video world models, scorable physical outcomes, TVD and chi-square tests."),
        ("Hawke · On the Origin of Species (of World Models)","https://odyssey.systems/on-the-origin-of-species-of-world-models","Learning dynamics versus representing the world through an abstraction."),
        ("Lovering et al. · Language Model Probabilities…","https://aclanthology.org/2025.acl-long.1417/","Direct prior work: urns, token probabilities, label identity and order sensitivity."),
        ("Zhao et al. · Large Language Models Are Bad Dice Players","https://aclanthology.org/2026.acl-long.1051/","Sampling known distributions, separate requests, decoder interventions."),
        ("Gu et al. · The Illusion of Stochasticity in LLMs","https://arxiv.org/html/2604.06543v2","Prior work on temperature, invalid formats, and externally supplied randomness."),
        ("llama.cpp · C API header used in S08A","https://raw.githubusercontent.com/ggml-org/llama.cpp/620d2225c/include/llama.h","Distinguishes logit vectors from probabilities and tokens generated by a sampler.")]:
        link(X,y,heading,url);y=para(y+19,detail,n=12.1,lead=16.2,col=MUTED)+15
    callout(y+4,"REPOSITORY RECORD","See docs/research-log.md for chronology, docs/review-2026-12-22.md for review, and experiment folders for READMEs, exact original prompts, plans and results. The guide translates illustrative prompt excerpts for readability; the original plans remain authoritative.")
    footer("Reader's guide • historical snapshot, 22 December 2026")

if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--out",type=Path,required=True,help="new PDF output")
    args=a.parse_args();assert_sources()
    for page in (page1,page2,page3,page4,page5,page6,page7,page8,page9,page10,page11,page12,page13,page14,page15):page()
    write_pdf(args.out)
