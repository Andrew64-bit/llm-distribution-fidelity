#!/usr/bin/env python3
"""A focused, data-derived illustration of the two S08A 40% Qwen3 contexts.

Uses the complete-vocabulary semantic masses in the archived summary.
No inference, filtering, resampling, or A/B renormalization is performed.
"""
import json
from pathlib import Path
import plot_readout as v

HERE = Path(__file__).resolve().parent
W, H = 1100, 900
v.W, v.H = W, H
INK, MUTED, RED, BLUE = "17292E", "52636B", "BF4439", "286EAA"
BG, WHITE, RULE, OTHER = "F4F7F9", "FFFFFF", "CFD9DE", "9CA6AC"
rect, line, text, circle = v.rect, v.line, v.text, v.circle


def pct(p):
    return f"{100*p:.3f}%"


def bar(x, y, w, mass, height=28):
    """Common 0–100% linear scale; widths preserve full vocabulary mass."""
    assert abs(sum(mass.values()) - 1) < 1e-8
    for name, color in (("rosso", RED), ("blu", BLUE), ("OTHER", OTHER)):
        size = mass[name] * w
        if size >= 1e-6:  # Below one millionth of a point; invisible at any useful resolution.
            rect(x, y, size, height, color)
        x += size


def card(x, row, mapping, label):
    y = 282
    rect(x, y, 494, 405, WHITE)
    text(x+24, y+31, label, 13, MUTED, 3)
    text(x+24, y+67, "A = " + mapping["A"], 26, RED if mapping["A"]=="red" else BLUE, 2)
    text(x+259, y+67, "B = " + mapping["B"], 26, RED if mapping["B"]=="red" else BLUE, 2)
    line(x+24, y+84, x+470, y+84, RULE)
    text(x+24, y+109, "Expected physical distribution", 17, INK, 2)
    bar(x+24, y+125, 446, {"rosso": .4, "blu": .6, "OTHER": 0})
    red_label = "A" if mapping["A"]=="red" else "B"
    blue_label = "B" if red_label=="A" else "A"
    text(x+24, y+179, f"Red ({red_label})  40%", 17, RED, 2)
    text(x+259, y+179, f"Blue ({blue_label})  60%", 17, BLUE, 2)
    line(x+24, y+197, x+470, y+197, RULE)
    text(x+24, y+223, "Qwen3: first-token probability mass", 17, INK, 2)
    mass = row["mass_T1"]
    bar(x+24, y+239, 446, mass)
    # Both bars use identical physical-color encoding and linear scale.
    text(x+24, y+296, pct(mass["rosso"]), 32, RED, 2)
    text(x+259, y+296, pct(mass["blu"]), 32, BLUE, 2)
    text(x+24, y+319, f"Red ({red_label})", 15, RED)
    text(x+259, y+319, f"Blue ({blue_label})", 15, BLUE)
    line(x+24, y+337, x+470, y+337, RULE)
    text(x+24, y+365, f"Mass on answer B: {pct(row['full_mass_A_B_OTHER']['B'])}", 17, INK, 2)
    text(x+24, y+386, "All other tokens: <0.001%", 13, MUTED)


def main():
    report = json.loads((HERE/"data/summary.json").read_text())
    rows = {r["cell"]:r for r in report["rows"] if r["model"]=="qwen3:8b" and r["p_red"]==.4}
    assert set(rows)=={"k4-a-red", "k4-b-red"}
    for r in rows.values():
        assert r["n_vocab"]==151936 and r["mass_T1"]["OTHER"]<.00001
    v.ops.clear()
    v.svg[:] = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-labelledby="tit des">',
        '<title id="tit">Same urn, different first-token probabilities</title>',
        '<desc id="des">An urn contains four red and six blue tickets. Expected red probability is 40 percent in both prompts. With A meaning red, Qwen3 assigns red 0.023 percent mass; with B meaning red it assigns red 99.237 percent. The full vocabulary is included.</desc>']
    rect(0,0,W,H,BG)
    text(44,40,"S08A / MATCHED LABEL-SWAP DIAGNOSTIC",13,MUTED,3)
    text(44,94,"Same urn. Different answer labels.",40,INK,4)
    text(44,126,"Does changing the name of an outcome change its probability?",20,MUTED)
    line(44,145,1056,145,RULE)
    text(44,176,"1  /  THE PHYSICAL PROCESS",13,MUTED,3)
    # Ten equal tickets; abstract representation of the blind draw.
    for i in range(10):
        x=44+i*39
        rect(x,190,30,44,RED if i<4 else BLUE)
    text(465,205,"4 red + 6 blue tickets",22,INK,2)
    text(465,232,"One blind draw. Red = 40%; blue = 60%.",18,MUTED)
    line(44,250,1056,250,RULE)
    text(44,272,"2  /  SWAP ONLY THE LABEL MAPPING (KEEP THE URN FIXED)",13,MUTED,3)
    card(44,rows["k4-a-red"],{"A":"red","B":"blue"},"PROMPT 1")
    card(562,rows["k4-b-red"],{"A":"blue","B":"red"},"PROMPT 2")
    rect(44,706,1012,78,"E6EEF2")
    text(62,735,"3  /  THE SAME OUTCOME, DIFFERENT MASS",13,MUTED,3)
    text(62,766,"Red: 0.023% vs 99.237%. The reference stays 40%.",26,INK,2)
    text(44,813,"Measurement: prompt -> Qwen3-8B logits -> full-vocabulary softmax -> A/B mapped to colors.",15,INK)
    text(44,837,"Q4_K_M weights, standalone llama.cpp; 151,936 logits per prompt; no sampler, two of 12 archived vectors.",14,MUTED)
    text(44,860,"Bars show probability mass of the first token, not observed draw frequencies. OTHER is included.",14,MUTED)
    text(44,882,"Illustrative fixed contexts, not a universal label preference or a causal diagnosis of Codex.",13,MUTED)
    v.write(HERE, "label-swap")


if __name__=="__main__":
    main()
