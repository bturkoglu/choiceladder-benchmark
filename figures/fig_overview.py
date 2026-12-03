"""Fig. (overview): graphical abstract. Arm A = evidence audit (flow, overall outcome, builder line), arm B = benchmark
(models x datasets x measures and a strip of findings), right = what comes out.
Numbers come from analysis/numbers.json, experiment/results/stage1_analysis.json and sup_analysis.json; the script stops
if a finding printed in the strip no longer matches the data. Writes fig_overview.tex and compiles it (tectonic)."""
import json, os
from decimal import Decimal, ROUND_HALF_UP
from build_tikz import build
H = os.path.dirname(os.path.abspath(__file__)); N = json.load(open(f"{H}/../analysis/numbers.json"))
E = f"{H}/../experiment/results"; B = json.load(open(f"{E}/stage1_analysis.json")); S = json.load(open(f"{E}/sup_analysis.json"))
C, O, R = N["corpus"], N["overall"], N["by_role"]
f = lambda n: f"{n:,}".replace(",", "{,}")
up = lambda v, nd=0: str(Decimal(repr(v)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))   # round half up
pct = lambda s, k: 100 * s[k] / s["n"]

# ---- numbers used in the findings strip, checked against the data
DM = ["kev08", "decider2b", "kev4", "laya", "beveridge"]
d = {a: B["primary"][a]["tier2_diff"] for a in DM}; win = [a for a in DM if d[a][1] > 2]         # lower CI bound above the 2-point threshold
assert len(win) == 4 and up(min(d[a][0] for a in win)) == "6" and up(max(d[a][0] for a in win)) == "14"
g = {a: B["secondary"][a]["vs_instruct_generation"] for a in ("decider2b", "kev4")}; assert all(v[1] < 0 < v[2] for v in g.values())
ms = lambda a: B["latency"][a]["median"]; sp = [ms("qwen2inst_gen") / ms("decider2b"), ms("qwen4inst_gen") / ms("kev4")]
assert up(min(sp)) == "3" and up(max(sp)) == "13"
sup = 100 * S["summary"]["_tier1_mean"]["acc"]["mean"]; best = max(100 * B["main"][a]["_mean"]["tier1_acc"] for a in DM)
assert up(sup, 1) == "81.9" and up(best, 1) == "78.5"
bw, iw = up(pct(R["builder"], "better")), up(pct(R["independent"], "better"))

def bar():
    """One stacked bar for the overall outcome of the comparisons."""
    x0, w, y, out = 10.74, 4.06, 7.92, []; x = x0
    for k, col, tc in [("better", "cBlue", "white"), ("mixed", "cGreyM", "cInk"), ("tied", "cGreyD", "cInk"), ("worse", "cOrange", "white")]:
        ww = w * pct(O, k) / 100
        out.append(rf"\fill[{col}] ({x:.3f},{y - 0.16:.2f}) rectangle ({x + ww - 0.025:.3f},{y + 0.16:.2f});")
        if k != "tied": out.append(rf"\node[font=\fs{{6.8}}\bfseries,text={tc},inner sep=0pt] at ({x + ww / 2:.3f},{y:.2f}) {{{up(pct(O, k), 1)}}};")
        x += ww
    lx = x0
    for k, col, adv in [("better", "cBlue", 1.05), ("mixed", "cGreyM", 0.98), ("tied", "cGreyD", 1.22), ("worse", "cOrange", 0)]:
        lab = k if k != "tied" else f"tied ({up(pct(O, k), 1)})"
        out.append(rf"\fill[{col}] ({lx:.2f},7.43) rectangle ({lx + 0.16:.2f},7.57); \node[mut,anchor=west] at ({lx + 0.22:.2f},7.50) {{{lab}}};"); lx += adv
    return "\n".join(out)

TILES = [("cBlue", "cBlueD", "4 of 5 models", r"beat their declared comparator by \mbox{6–14} points"),
         ("cOrange", "cOrangeD", "no clear gain", "over a same-size chat model writing text (2B, 4B)"),
         ("cBlue", "cBlueD", "3–13× faster", "calls, and one probability per option"),
         ("cAqua", "cAquaD", rf"{up(sup, 1)}\% vs {up(best, 1)}\%", "with labelled data, a fine-tuned classifier is best"),
         ("cOrange", "cOrangeD", "miscalibrated", "all models as shipped; most flip when options are reordered")]
def tiles():
    out, w, gap = [], 2.25, 0.1275
    for i, (c, cd, lead, body) in enumerate(TILES):
        x = 3.08 + i * (w + gap)
        out.append(rf"\shadow{{({x:.3f},0.50)}}{{({x + w:.3f},2.30)}}")
        out.append(rf"\draw[card,draw={c},line width=0.6pt] ({x:.3f},0.50) rectangle ({x + w:.3f},2.30);")
        out.append(rf"\fill[{c},rounded corners=1pt] ({x + 0.09:.3f},1.86) rectangle ({x + 0.15:.3f},2.16);")
        out.append(rf"\node[font=\fs{{7.4}}\bfseries,text={cd},inner sep=0pt,anchor=west] at ({x + 0.22:.3f},2.01) {{{lead}}};")
        out.append(rf"\node[txt,anchor=north west,font=\fs{{6.5}},text width=1.99cm,align=left] at ({x + 0.22:.3f},1.76) {{\raggedright {body}}};")
    return "\n".join(out)

TEX = r"""% Fig. overview (graphical abstract): written by fig_overview.py, do not edit by hand.
\documentclass[tikz,border=0pt]{standalone}
\input{figstyle}
\newcommand{\badge}[3]{\node[circle,fill=#2,text=white,font=\fs{7.5}\bfseries,inner sep=0pt,minimum size=0.40cm] at #1 {#3};}
\newcommand{\dotc}[2]{\fill[#2] #1 circle (0.062);}
\begin{document}
\begin{tikzpicture}[x=1cm,y=1cm]
\useasboundingbox (0,0.24) rectangle (18.19,9.05);

% ---------------- lanes ----------------
\fill[lane,cGreyL] (2.88,6.10) rectangle (15.02,9.00);
\fill[lane,cBlueL] (2.88,0.29) rectangle (15.02,5.90);
\badge{(3.26,8.67)}{cInk}{A}
\node[plab] at (3.56,8.67) {Evidence audit};
\node[mut,anchor=west,font=\fs{6.8}] at (5.78,8.66) {what do the published studies report?};
\badge{(3.26,5.57)}{cBlue}{B}
\node[plab,text=cBlueD] at (3.56,5.57) {Benchmark};
\node[mut,anchor=west,text=cBlueD,font=\fs{6.8}] at (5.26,5.56) {what happens under one protocol, fixed in advance, on the same items?};

% ---------------- question ----------------
\shadow{(0.06,3.50)}{(2.50,5.62)}
\draw[card,draw=cInk,fill=cInk] (0.06,3.50) rectangle (2.50,5.62);
\node[font=\fs{6.5}\bfseries,text=cGreyM,inner sep=0pt,anchor=west] at (0.24,5.31) {THE QUESTION};
\node[font=\fs{7.2}\bfseries,text=white,inner sep=0pt,anchor=north west,align=left] at (0.24,5.05)
  {Do LLM decision\\models beat the\\generative LLMs\\they replace?};
\draw[flow,-] (2.50,4.56) -- (2.68,4.56);
\draw[flow,rounded corners=3pt] (2.68,4.56) |- (3.05,7.63);
\draw[flowb,rounded corners=3pt] (2.68,4.56) |- (3.05,4.06);
\fill[cLine] (2.68,4.56) circle (0.045);

% ---------------- arm A: flow ----------------
\foreach \x/\num/\lab/\sub in {3.08/{@CAND@}/records found/{arXiv and OpenAlex,\\up to 30 Nov 2026},
                               5.56/{@STUD@}/studies kept/{@FULL@ read in full,\\@ABS@ abstract only},
                               8.04/{@COMP@}/comparisons/{with each study's\\strongest baseline}}{
  \shadow{(\x,6.84)}{(\x+2.20,8.42)}
  \draw[card] (\x,6.84) rectangle (\x+2.20,8.42);
  \node[font=\fs{13}\bfseries,text=cInk,inner sep=0pt,anchor=west] at (\x+0.16,8.07) {\num};
  \node[font=\fs{7}\bfseries,text=cInk,inner sep=0pt,anchor=west] at (\x+0.16,7.67) {\lab};
  \node[mut,anchor=north west,align=left] at (\x+0.16,7.49) {\sub};
}
\draw[flow] (5.28,7.63) -- (5.53,7.63);
\draw[flow] (7.76,7.63) -- (8.01,7.63);
\draw[flow] (10.24,7.63) -- (10.62,7.63);
\foreach \x/\t in {3.14/{labels backed by verbatim quotes},7.02/{two LLM coders},9.16/{human check (\textit{n} = 99)}}{
  \draw[cAquaD,line width=0.85pt] (\x,6.47) -- (\x+0.055,6.415) -- (\x+0.15,6.53);
  \node[mut,anchor=west] at (\x+0.24,6.46) {\t};
}
% overall outcome
\node[txt,anchor=west,font=\fs{6.8}] at (10.74,8.36) {In these comparisons the decision model was};
@BAR@
\node[txt,anchor=north west,font=\fs{6.8},align=left] at (10.74,7.20) {builders report wins more often than\\independent authors (\textbf{@BW@\% vs @IW@\%})};

% ---------------- arm B: models x datasets -> measures ----------------
\shadow{(3.08,2.74)}{(7.76,5.30)}
\draw[cardb] (3.08,2.74) rectangle (7.76,5.30);
\node[font=\fs{7}\bfseries,text=cInk,inner sep=0pt,anchor=west] at (3.24,5.07) {Models};
\dotc{(3.32,4.74)}{cBlue}
\node[txt,anchor=west,font=\fs{6.8}\bfseries] at (3.47,4.74) {5 open decision models};
\node[mut,anchor=north west,align=left] at (3.47,4.61) {Kev-0.8B, Kev-4B, Decider-2B,\\Laya, Beveridge-Large-C};
\dotc{(3.32,3.86)}{cGreyD}
\node[txt,anchor=west,font=\fs{6.8}\bfseries] at (3.47,3.86) {matched comparators};
\node[mut,anchor=west] at (3.47,3.60) {option scoring, text generation, NLI};
\dotc{(3.32,3.25)}{cInk}
\node[txt,anchor=west,font=\fs{6.8}\bfseries] (hs) at (3.47,3.25) {3 hosted services};
\node[mut,anchor=west] at ($(hs.east)+(0.12,0)$) {Jev, Gemini, OpenAI};
\dotc{(3.32,2.96)}{cAqua}
\node[txt,anchor=west,font=\fs{6.8}\bfseries] (sr) at (3.47,2.96) {supervised reference};
\node[mut,anchor=west] at ($(sr.east)+(0.12,0)$) {ModernBERT};
\node[font=\fs{11},text=cBlueD,inner sep=0pt] at (7.98,4.06) {×};
\shadow{(8.20,2.74)}{(12.30,5.30)}
\draw[cardb] (8.20,2.74) rectangle (12.30,5.30);
\node[font=\fs{7}\bfseries,text=cInk,inner sep=0pt,anchor=west] (dh) at (8.36,5.07) {8 datasets};
\node[mut,anchor=west] at ($(dh.east)+(0.12,-0.01)$) {up to 500 items each};
\node[tagc,anchor=west] at (8.36,4.72) {TIER 1 · POPULAR BENCHMARKS};
\node[txt,anchor=west,font=\fs{6.5}] at (8.36,4.44) {BANKING77, SST-5, BoolQ, AG News};
\draw[cBlueM,line width=0.4pt] (8.36,4.20) -- (12.14,4.20);
\node[tagc,anchor=west,text=cBlueD] at (8.36,3.95) {TIER 2 · NO DECLARED OVERLAP};
\node[txt,anchor=west,font=\fs{6.5}] at (8.36,3.67) {WildFrame, IntentGrasp, BRIGHTER};
\node[pill,draw=cBlue,fill=cBlue,text=white,font=\fs{6.6}\bfseries,anchor=west] (af) at (8.36,3.17) {arXiv-fresh};
\node[mut,anchor=west,align=left] at ($(af.east)+(0.10,0)$) {abstracts posted after\\every model release};
\draw[flowb] (12.30,4.06) -- (12.62,4.06);
\shadow{(12.66,2.74)}{(14.84,5.30)}
\draw[cardb] (12.66,2.74) rectangle (14.84,5.30);
\node[font=\fs{7}\bfseries,text=cInk,inner sep=0pt,anchor=west] at (12.82,5.07) {Measures};
\foreach \y/\t in {4.60/accuracy,4.12/calibration,3.64/option order,3.16/latency}{\node[txt,anchor=west,font=\fs{6.8}] at (13.42,\y) {\t};}
\begin{scope}[shift={(13.04,4.60)}] % accuracy: bullseye
\draw[cBlue,line width=0.55pt] (0,0) circle (0.17); \draw[cBlue,line width=0.55pt] (0,0) circle (0.09); \fill[cBlue] (0,0) circle (0.035);
\end{scope}
\begin{scope}[shift={(12.88,3.96)}] % calibration: reliability diagram
\draw[cLine,line width=0.5pt] (0,0.33) -- (0,0) -- (0.33,0);
\draw[cLine,line width=0.4pt,dash pattern=on 1pt off 1pt] (0,0) -- (0.32,0.32);
\draw[cBlue,line width=0.7pt] (0,0) .. controls (0.16,0.03) and (0.23,0.09) .. (0.32,0.23);
\end{scope}
\begin{scope}[shift={(13.04,3.64)}] % option order: two lists, rows swapped
\foreach \y/\c in {0.11/cBlue,0/cBlueM,-0.11/cGreyM}{\fill[\c,rounded corners=0.6pt] (-0.19,\y-0.033) rectangle (-0.05,\y+0.033);}
\foreach \y/\c in {0.11/cBlueM,0/cGreyM,-0.11/cBlue}{\fill[\c,rounded corners=0.6pt] (0.05,\y-0.033) rectangle (0.19,\y+0.033);}
\end{scope}
\begin{scope}[shift={(13.04,3.14)}] % latency: stopwatch
\draw[cBlue,line width=0.55pt] (0,0) circle (0.155); \draw[cBlue,line width=0.55pt] (0,0.155) -- (0,0.21) (-0.045,0.215) -- (0.045,0.215);
\draw[cBlue,line width=0.65pt] (0,0) -- (0,0.10) (0,0) -- (0.07,-0.045);
\end{scope}
% findings
\node[tagc,anchor=west,text=cBlueD] at (3.08,2.52) {WHAT WE FOUND};
@TILES@

% ---------------- outputs ----------------
\shadow{(15.36,2.36)}{(18.13,6.36)}
\draw[card,draw=cInk,line width=0.65pt] (15.36,2.36) rectangle (18.13,6.36);
\node[tagc,anchor=west] at (15.54,6.06) {WHAT COMES OUT};
\draw[cBlue,line width=0.6pt,rounded corners=1.5pt] (15.54,5.02) rectangle (16.06,5.74);
\foreach \y in {5.56,5.38,5.20}{\draw[cBlue,line width=0.6pt] (15.63,\y) -- (15.67,\y-0.04) -- (15.74,\y+0.04); \draw[cBlueM,line width=0.6pt] (15.81,\y) -- (15.98,\y);}
\node[font=\fs{10}\bfseries,text=cBlueD,inner sep=0pt,anchor=west] at (16.20,5.38) {DM-10};
\node[mut,anchor=north west,align=left,text width=2.45cm] at (15.54,4.86) {\raggedright a ten-item reporting checklist for studies of decision models};
\draw[cGreyM,line width=0.4pt] (15.54,3.92) -- (17.95,3.92);
\draw[cInk,line width=0.6pt] (15.56,3.62) arc (180:360:0.24 and 0.085) -- (16.04,3.22) arc (360:180:0.24 and 0.085) -- cycle;
\draw[cInk,line width=0.6pt] (15.80,3.62) ellipse (0.24 and 0.085); \draw[cInk,line width=0.6pt] (15.56,3.42) arc (180:360:0.24 and 0.085);
\node[txt,anchor=west,font=\fs{7}\bfseries] at (16.20,3.44) {Open release};
\node[mut,anchor=north west,align=left,text width=2.45cm] at (15.54,3.06) {\raggedright corpus, protocol, code, raw predictions};
\draw[flow,rounded corners=3pt] (15.02,7.63) -- (15.19,7.63) |- (15.33,5.40);
\draw[flowb,rounded corners=3pt] (15.02,4.06) -- (15.33,4.06);
\end{tikzpicture}
\end{document}
"""
tex = (TEX.replace("@CAND@", f(C["candidates"])).replace("@STUD@", f(C["studies"])).replace("@FULL@", f(C["full_text"]))
       .replace("@ABS@", f(C["abstract_only"])).replace("@COMP@", f(O["n"])).replace("@BAR@", bar()).replace("@TILES@", tiles())
       .replace("@BW@", bw).replace("@IW@", iw))
open(f"{H}/fig_overview.tex", "w").write(tex)
build("fig_overview")
