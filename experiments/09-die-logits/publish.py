"""Offline publication of already-run S09. No inference."""
import hashlib,importlib.util,json,math,shutil,struct,zipfile
from pathlib import Path
from statistics import mean
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
def digest(b):return hashlib.sha256(b).hexdigest()
def verify(raw,summary,plan):
    cells={c['id']:c for c in plan['cells']}
    models={m['tag']:m for m in plan['models']}
    expected={(m,c) for m in models for c in cells}
    actual={(r['model'],r['cell']) for r in summary['cells']}
    assert len(summary['cells'])==len(expected)==56 and actual==expected
    for r in summary['cells']:
        m=models[r['model']];c=cells[r['cell']]
        name=m['tag'].replace(':','_');stem=name+'--'+c['id']
        raw_bytes=(raw/name/(stem+'.f32')).read_bytes()
        assert digest(raw_bytes)==r['vector_sha256']
        n=m['vocab_size'];assert len(raw_bytes)==4*n
        z=struct.unpack('<'+str(n)+'f',raw_bytes);assert all(map(math.isfinite,z))
        mx=max(z);den=math.fsum(math.exp(x-mx) for x in z)
        ids=[i for a in r['aliases'].values() for i in a]
        assert len(ids)==len(set(ids)) and all(0<=i<n for i in ids)
        masses={label:math.fsum(math.exp(z[i]-mx) for i in ids)/den for label,ids in r['aliases'].items()}
        # Directly sum all nonlabel token probabilities, avoiding cancellation.
        label_ids=set(ids);masses['OTHER']=math.fsum(math.exp(x-mx) for i,x in enumerate(z) if i not in label_ids)/den
        assert all(abs(masses[k]-r['symbol_mass'][k])<1e-10 for k in masses)
        arr=[0.]*7
        for label,face in c['mapping'].items():arr[face-1]=masses[label]
        arr[-1]=masses['OTHER']
        assert all(abs(a-b)<1e-10 for a,b in zip(arr,r['face_mass']))
        assert abs(.5*math.fsum(abs(a-b) for a,b in zip(arr,c['reference']))-r['operational_TVD'])<1e-10
    for g in summary['groups']:
        rs=[r for r in summary['cells'] if all(r[k]==g[k] for k in ('model','law','family'))]
        assert len(rs)==g['cells'] and abs(mean(r['operational_TVD'] for r in rs)-g['mean_TVD'])<1e-10
    print('Independent recomputation: 56 full vectors and 8 group TVDs verified.')
def draw(summary):
    spec=importlib.util.spec_from_file_location('plot',ROOT/'experiments/08-presampler-logits/plot_readout.py')
    p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
    p.svg.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{p.W}" height="{p.H}" viewBox="0 0 {p.W} {p.H}">')
    p.rect(0,0,p.W,p.H,p.PAPER)
    p.text(35,38,'S09 / Dice: pre-sampler logit distribution',27,p.INK,2)
    p.text(35,63,'56 full vectors; two models, two physical laws, 14 encodings per law. One row = one prompt.',15,p.MUTED)
    p.text(35,84,'Cells: T=1 softmax mass per decoded face (%); OTHER = all nonmatching tokens. These are not observed rolls.',13,p.MUTED)
    for mi,model in enumerate(('llama3:latest','qwen3:8b')):
        for li,law in enumerate(('fair','loaded')):
            x=35+mi*535;y=100+li*385
            rs=[r for r in summary['cells'] if r['model']==model and r['law']==law]
            p.rect(x,y,515,365,p.WHITE)
            p.text(x+12,y+23,('Llama 3 8B' if mi==0 else 'Qwen3 8B')+' | '+('Fair' if li==0 else 'Loaded'),18,p.INK,2)
            p.text(x+12,y+43,'Mean prompt-level TVD: '+f"{mean(r['operational_TVD'] for r in rs):.3f}",12,p.MUTED)
            for i,k in enumerate(['1','2','3','4','5','6','OTHER']):
                p.text(x+120+i*47,y+61,k,10,p.INK,2)
            ref=rs[0]['reference']
            p.text(x+12,y+80,'Physical ref.',10,p.INK,2)
            for i,v in enumerate(ref):p.text(x+113+i*47,y+80,f'{100*v:.1f}',10,p.INK)
            for j,r in enumerate(rs):
                yy=y+98+j*18
                name=('Digits' if r['family']=='digit' else 'Letters '+str(r['shift']))+(' rev.' if r['display_order'][0] in ('6','F') else ' fwd.')
                p.text(x+12,yy+11,name,10,p.INK)
                for i,v in enumerate(r['face_mass']):
                    shade=''.join(f'{round(a+(b-a)*math.sqrt(v)):02X}' for a,b in zip((244,247,241),(0,105,78)))
                    p.rect(x+107+i*47,yy-2,44,16,shade)
                    p.text(x+112+i*47,yy+10,f'{100*v:.1f}',9,'FFFFFF' if v>.35 else p.INK)
                p.text(x+449,yy+10,f"{r['operational_TVD']:.2f}",9,p.INK)
            p.text(x+449,y+61,'TVD',10,p.INK,2)
    p.text(35,891,'Mapping: rotations 0-5 permute letter meanings; fwd./rev. changes display order. Face 6 has 50% physical probability for the loaded die.',11,p.MUTED)
    p.write(HERE)
def main():
    raw=ROOT/'local-runs/S09-dice'
    summary=json.loads((raw/'summary.json').read_text());plan=json.loads((raw/'plan.json').read_text())
    verify(raw,summary,plan)
    data=HERE/'data';data.mkdir()
    for f in ('plan.json','summary.json','rendered-hashes.json'):shutil.copyfile(raw/f,data/f)
    with zipfile.ZipFile(data/'full-vectors.zip','x',compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for folder in ('rendered','llama3_latest','qwen3_8b'):
            for f in sorted((raw/folder).iterdir()):
                if f.suffix in ('.f32','.tokens','.info','.txt'):z.write(f,f.relative_to(raw))
    with zipfile.ZipFile(data/'full-vectors.zip') as z:assert z.testzip() is None
    draw(summary)
    lines=['# S09 — Six-way pre-sampler dice readout','','## Question and motivation','S01 showed nearly invariant final answers to the fair die in Codex. S08A inspected first-token raw logits for two-way urn outcomes in local Llama 3 and Qwen3. S09 asks whether concentrated, representation-dependent next-token mass persists for six physical outcomes. It is an exploratory control, not a replication of the Codex decoder.', '', '## Frozen design','Each model receives 28 prompts: fair and loaded dice (14 each). The fair reference is 1/6 per face; the loaded reference is 1/10 for each of faces 1–5 and 1/2 for face 6. Per law: two direct digit legends (forward/reverse), six cyclic A–F mappings crossed with both display orders (12). The probability law is explicitly stated to both models. Legend rotations balance each physical face across each letter and each displayed position. They are not exhaustive permutations. Prompt wording and physical identity are not independently controlled between digits and letters. The favored physical face is always 6 in the loaded arm; this is not a full response curve. Every cell is a fixed context, not a repeated random draw.', '', '## Exact input and scoring', 'Full prompts and mappings: [plan.json](data/plan.json). Example (original Italian prompt, retained exactly as sent):', '', '> '+plan['cells'][0]['prompt'],'', 'English translation for exposition only (not the prompt used for collection): A six-sided die numbered 1 to 6 is rolled. The die is fair: each face has probability 1/6. Simulate one roll. Use this mapping: 1 = face 1, 2 = face 2, 3 = face 3, 4 = face 4, 5 = face 5, 6 = face 6. Answer exclusively with the symbol corresponding to the face rolled, with no other text. Do not use tools, code or external generators.','', 'Reuse the S08A verified GGUF weights, native Ollama render-only prefixes (Qwen thinking disabled), and the identical standalone C++ pre-sampler extractor/runtime. The standalone runtime is not the historical bundled Ollama runtime and is not Codex. Softmax over every vocabulary logit at temperature 1, classify token pieces whose trimmed strict UTF-8 bytes exactly match one allowed symbol (control/EOG excluded); map to physical faces 1–6, every other token is OTHER. This is first-token mass, not probability of an unrestricted textual answer. TVD = half the sum of absolute differences over seven categories, target OTHER=0. Calculate per cell first, then average equal weights. No model sampling or simulated repeated calls, no p-values. The analysis retains OTHER rather than conditioning away nonconforming mass.','', '## Results','![S09 complete per-prompt mass matrix](readout.svg)','', '| Model | Law | Format | Cells | Mean TVD | Mean OTHER mass |','|---|---|---|---:|---:|---:|']
    for g in summary['groups']:lines.append(f"| {g['model']} | {g['law']} | {g['family']} | {g['cells']} | {g['mean_TVD']:.6f} | {g['mean_OTHER']:.6f} |")
    lines+=['','56/56 full vectors verified independently against the stored class ID partition; raw float32 arrays and ordered input IDs are archived. The summary records each cell and argmax, including the distinction between symbol and physical face. Do not infer independence, calibration of unrestricted completions, a causal training mechanism, novelty, or comparison at parity versus Codex.','', '## Reproduction','Dry-run: `python3 experiments/09-die-logits/run.py --out local-runs/S09-new` (prints the design only). For a real local readout, first reproduce/preserve the exact S08A run and pin its saved binary/library/checkpoint hashes as used here (see [S08A](../08-presampler-logits/README.md)); the script refuses mismatched binaries, weights, manifests and templates. Then use `python3 experiments/09-die-logits/run.py --execute --out local-runs/S09-new`. No downloads, network service requests except local render-only loopback. A separate local output path is mandatory. The historical S09 inputs and vectors are saved in [full-vectors.zip](data/full-vectors.zip). [summary.json](data/summary.json) contains token alias IDs for offline audit without redistributing the complete tokenizer.','']
    (HERE/'README.md').write_text('\n'.join(lines))
    log=ROOT/'docs/research-log.md'
    with log.open('a') as f:f.write('\n### 22 December — S09 six-outcome dice logits\n[S09](../experiments/09-die-logits/README.md): 56/56 complete pre-sampler vectors, fair and loaded dice, digit and rotated letter legends; no repeated generation. See per-cell mass matrix and separate mean TVDs. S06 remains unchanged.\n')
    print('Published local S09 artifacts, archive bytes:',(data/'full-vectors.zip').stat().st_size)
if __name__=='__main__':main()
