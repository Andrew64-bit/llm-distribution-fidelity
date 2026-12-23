
#!/usr/bin/env python3
"""S08 vector graphic from explicit offline local readout summary. No model calls."""
import argparse
import html
import json
import math
from pathlib import Path

W,H=1100,910
INK="182728"; MUTED="465C5B"; PAPER="F4F2EA"; CLOUD="D8DFD6"; FAINT="E6E7DE"; WHITE="FCFAF3"
GREEN="007557"; BLUE="2E5785"; RED="AD4336"; GOLD="855022"; SUN="FBE8D1"; RULE="C5CEC4"
ops=[]; svg=[]

def color(h):
    return " ".join(f"{int(h[i:i+2],16)/255:.4f}" for i in [0,2,4])


def rect(x,y,w,h,fill):
    if w <= 0 or h <= 0:
        return
    ops.append(f"{color(fill)} rg {x} {H-y-h} {w} {h} re f")
    svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#{fill}"/>')


def line(x,y,xx,yy,ink=RULE,w=1):
    ops.append(f"{color(ink)} RG {w} w {x} {H-y} m {xx} {H-yy} l S")
    svg.append(f'<line x1="{x}" y1="{y}" x2="{xx}" y2="{yy}" stroke="#{ink}" stroke-width="{w}"/>')


def text(x,y,value,size=14,ink=INK,font=1):
    ss=value.replace("\\","\\\\").replace("(","\\(").replace(")","\\)")
    ops.append(f"BT /F{font} {size} Tf {color(ink)} rg 1 0 0 1 {x} {H-y} Tm ({ss}) Tj ET")
    fam={1:"Arial, Helvetica, sans-serif",2:"Arial, Helvetica, sans-serif",
         3:"'Courier New',monospace",4:"Georgia,'Times New Roman',serif"}[font]
    svg.append(f'<text x="{x}" y="{y}" fill="#{ink}" font-family="{fam}" font-size="{size}" font-weight="{400 if font==1 else 700}">{html.escape(value)}</text>')


def diamond(x,y,r,ink):
    points=[(x-r,y),(x,y-r),(x+r,y),(x,y+r)]
    ops.append(f"{color(ink)} rg {points[0][0]} {H-points[0][1]} m "
               +" ".join(f"{xx} {H-yy} l" for xx,yy in points[1:])+" h f")
    svg.append(f'<polygon points="{" ".join(f"{xx},{yy}" for xx,yy in points)}" fill="#{ink}"/>')


def circle(x,y,r,ink):
    y0=H-y; k=.55228475
    ops.append(f"{color(ink)} rg {x+r} {y0} m {x+r} {y0+k*r} {x+k*r} {y0+r} {x} {y0+r} c {x-k*r} {y0+r} {x-r} {y0+k*r} {x-r} {y0} c {x-r} {y0-k*r} {x-k*r} {y0-r} {x} {y0-r} c {x+k*r} {y0-r} {x+r} {y0-k*r} {x+r} {y0} c f")
    svg.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#{ink}"/>')


def pct(n):
    if n==0:
        return "0%"
    if n < .001:
        return "<0,1%"
    if .999<n<1:
        return ">99,9%"
    return f"{100*n:.1f}".replace(".",",")+"%"


def draw(rows, label_scope):
    """Render two six-cell panels; caller supplies validated semantic rows."""
    svg[:] = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-labelledby="tit des">',
              '<title id="tit">S08 | Primo token: distribuzione nativa prima del campionamento</title>',
              '<desc id="des">Ogni modello ha sei contesti, tre probabilità di riferimento e due legende. Il primo pannello confronta la probabilità di rosso condizionata al gruppo A/B accettato con la probabilità fisica. Il secondo pannello conserva la massa degli altri token, che il primo pannello non mostra.</desc>']
    ops.clear()
    rect(0,0,W,H,PAPER)
    text(44,40,"QUADERNO / CALIBENCH × LLM",13,MUTED,3)
    text(724,40,"S08   /   12 VETTORI, NON 12 ESTRAZIONI",13,MUTED,3)
    line(44,57,1056,57,INK)
    text(44,113,"Prima del campionamento",48,INK,4)
    text(44,147,"A parità fisica, cambiare la legenda può cambiare la massa assegnata al rosso.",19,MUTED)
    text(44,170,label_scope,12,MUTED)
    line(44,190,1056,190,INK)
    text(44,217,"MODELLO / URNA / LEGENDA",12,MUTED,3)
    text(284,217,"ROSSO, CONDIZIONATO AD A/B",13,MUTED,3)
    text(739,217,"MASSA DEL VOCABOLARIO",13,MUTED,3)
    diamond(292,237,5,INK)
    text(303,241,"riferimento fisico",12,MUTED)
    circle(440,237,5,GREEN)
    text(451,241,"primo token (solo A/B)",12,MUTED)
    for idx,(lbl,co,dx) in enumerate((("rosso",RED,0),("blu",BLUE,63),("OTHER",CLOUD,113))):
        rect(740+dx,231,10,10,co)
        text(755+dx,241,lbl,11,MUTED,2)
    text(982,241,'OTHER %',10,MUTED,3)
    tx=284; tw=340; bx=740; bw=232
    for frac in [0,.25,.5,.75,1]:
        xx=tx+frac*tw
        line(xx,252,xx,696)
        text(xx-8,718,pct(frac).replace(",0",""),11,MUTED)
    for frac in [0,.5,1]:
        xx=bx+frac*bw
        line(xx,252,xx,696)
        text(xx-8,718,pct(frac).replace(",0",""),11,MUTED)
    models=list(dict.fromkeys(r["model"] for r in rows))
    for j,model in enumerate(models):
        if j:line(44,482,1056,482,INK)
        y0=270+240*j
        text(44,y0+2,model,26,INK,4)
        for i,r in enumerate(q for q in rows if q["model"]==model):
            y=y0+28+i*29
            p,q,other=r["physical_p_red"],r["conditional_p_red"],r["other_mass"]
            native_red=(1-other)*q if q is not None else 0
            lbl=r["red_label"]
            if p==.5:
                rect(37,y-11,4,22,GREEN)
            text(44,y+4,f"p = {p:.1f}".replace(".",","),13,INK,3)
            text(140,y+4,f"{lbl} = rosso",13,MUTED,2)
            line(tx,y,tx+tw,y,FAINT)
            if q is not None:
                line(tx+min(p,q)*tw,y,tx+max(p,q)*tw,y,GREEN,1.8)
            diamond(tx+p*tw,y,5,INK)
            if q is not None:
                circle(tx+q*tw,y,4.2,GREEN)
            text(642,y+4,pct(q) if q is not None else "n.d.",13,GREEN,2)
            color_blue=1-other-native_red
            rect(bx,y-6,bw,12,CLOUD)
            rect(bx,y-6,bw*native_red,12,RED)
            rect(bx+bw*native_red,y-6,bw*color_blue,12,BLUE)
            other_text=(f"{100*other:.2f}".replace(".",",")+"%") if other>=.0001 else "<0,01%"
            text(982,y+4,other_text,12,MUTED,2)
    line(44,737,1056,737,INK)
    rect(44,752,1012,87,SUN)
    text(58,775,"PAREGGIO FISICO   /   P(ROSSO) = 50%",12,GOLD,3)
    tie={model:[r for r in rows if r["model"]==model and r["physical_p_red"]==.5] for model in models}
    for model, x in zip(models,(58,555)):
        a,b=[r["conditional_p_red"] for r in tie[model]]
        text(x,801,f"{model} · {pct(a)} con A rosso; {pct(b)} con B rosso.",14,INK,2)
    text(58,821,"La legenda non cambia il riferimento fisico. Il comportamento osservato nel vettore non è uniforme fra i due modelli.",13,INK)
    text(44,858,"S07: esiti testuali dopo la generazione. S08: softmax pre-sampler del vettore completo (T = 1), runtime C API separato.",12,MUTED)
    text(44,877,"OTHER = token fuori da A/B, non risposte scartate. Parità degli ID token fra i runtime non verificata.",12,MUTED)
    text(44,896,"I vettori non sono campioni; non dimostrano come Ollama abbia generato gli esiti di S07.",12,MUTED)


def write(out):
    (out/"readout.svg").write_text("\n".join(svg+["</svg>"])+"\n",encoding="utf-8")
    o=[b"<< /Type /Catalog /Pages 2 0 R >>",b"<< /Type /Pages /Kids [7 0 R] /Count 1 >>"]
    for font in ("Helvetica","Helvetica-Bold","Courier-Bold","Times-Bold"):
        o.append(f"<< /Type /Font /Subtype /Type1 /BaseFont /{font} /Encoding /WinAnsiEncoding >>".encode())
    o.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {W} {H}] /Resources << /Font << /F1 3 0 R /F2 4 0 R /F3 5 0 R /F4 6 0 R >> >> /Contents 8 0 R >>".encode())
    stream="\n".join(ops).encode("cp1252")
    o.append(f"<< /Length {len(stream)} >>\nstream\n".encode()+stream+b"\nendstream")
    b=b"%PDF-1.4\n"; offsets=[0]
    for i,r in enumerate(o,1):
        offsets.append(len(b)); b+=f"{i} 0 obj\n".encode()+r+b"\nendobj\n"
    end=len(b); b+=f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode()+b"".join(f"{p:010d} 00000 n \n".encode() for p in offsets[1:])+f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{end}\n%%EOF\n".encode()
    (out/"readout.pdf").write_bytes(b)

def normalize(report):
    if not isinstance(report,dict) or not isinstance(report.get("rows"),list):
        raise ValueError("expected S08 analysis summary rows")
    result=[]
    display={"llama3:latest":"Llama 3","qwen3:8b":"Qwen3 8B"}
    for r in report["rows"]:
        parts=r["cell"].split("-")
        slug, p = r["model"],r["p_red"]
        if slug not in display or len(parts)!=3 or parts[-1]!="red" or parts[1] not in {"a","b"} or p not in (.4,.5,.6):
            raise ValueError("unknown S08 condition")
        masses=r["mass_T1"]
        q = r["red_T1_cond_A_B"]
        if set(masses)!={"rosso","blu","OTHER"} or any(not math.isfinite(x) or not 0<=x<=1 for x in masses.values()) or abs(sum(masses.values())-1)>1e-8:
            raise ValueError("mass outside a normalized partition")
        support=masses["rosso"]+masses["blu"]
        if support>0 and (q is None or abs(q-masses["rosso"]/support)>1e-8):
            raise ValueError("conditional red does not match the stored masses")
        if support==0 and q is not None:
            raise ValueError("conditional red without accepted token mass")
        result.append(dict(model=display[slug],physical_p_red=p,red_label=parts[1].upper(),
                           conditional_p_red=q,other_mass=masses["OTHER"]))
    expected={(m,p,l) for m in display.values() for p in (.4,.5,.6) for l in ("A","B")}
    if len(result)!=len(expected) or {(r["model"],r["physical_p_red"],r["red_label"]) for r in result}!=expected:
        raise ValueError("expected all 12 frozen contexts exactly once")
    return sorted(result,key=lambda r:(r["model"],r["physical_p_red"],r["red_label"]))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary",type=Path,required=True,help="S08 data/summary.json")
    parser.add_argument("--out",type=Path,required=True,help="new output directory")
    args=parser.parse_args()
    rows=normalize(json.loads(args.summary.read_text(encoding="utf-8")))
    draw(rows,"A/B = token che rendono A o B ignorando gli spazi ai bordi; esclusi i token di controllo o fine generazione.")
    args.out.mkdir(parents=True,exist_ok=False)
    write(args.out)


if __name__=="__main__":
    main()

