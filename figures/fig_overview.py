"""Fig. (overview): the study at a glance. Two arms (evidence audit, benchmark) and the outputs.
Numbers for arm A come from analysis/numbers.json; writes fig_overview.tex and compiles it (tectonic)."""
import json, os
from build_tikz import build
H = os.path.dirname(os.path.abspath(__file__)); N = json.load(open(f"{H}/../analysis/numbers.json"))
C, O, R = N["corpus"], N["overall"], N["by_role"]
f = lambda n: f"{n:,}".replace(",", "{,}")

def bars():
    """Three stacked outcome bars: all comparisons, builders, independent."""
    x0, w, out = 10.42, 3.72, []
    rows = [("All comparisons", O, 6.02), ("By the model's own builders", R["builder"], 5.40), ("Independent studies", R["independent"], 4.78)]
    for lab, s, y in rows:
        out.append(rf"\node[txt,anchor=west,font=\fs{{6.6}}] at ({x0},{y + 0.27:.2f}) {{{lab}}};")
        out.append(rf"\node[mut,anchor=east,font=\fs{{6}}] at ({x0 + w:.2f},{y + 0.27:.2f}) {{\textit{{n}} = {s['n']}}};")
        x = x0
        for k, col in [("better", "cBlue"), ("mixed", "cGreyM"), ("tied", "cGreyD"), ("worse", "cOrange")]:
            ww = w * s[f"{k}_pct"] / 100
            out.append(rf"\fill[{col}] ({x:.3f},{y - 0.13:.2f}) rectangle ({x + ww - 0.02:.3f},{y + 0.13:.2f});")
            if k == "better": out.append(rf"\node[font=\fs{{6.2}}\bfseries,text=white,inner sep=0pt] at ({x + ww / 2:.3f},{y:.2f}) {{{s['better_pct']:.1f}}};")
            if k == "mixed": out.append(rf"\node[font=\fs{{6.2}},text=cInk,inner sep=0pt] at ({x + ww / 2:.3f},{y:.2f}) {{{s['mixed_pct']:.1f}}};")
            x += ww
        out.append(rf"\node[font=\fs{{6.2}}\bfseries,text=cOrangeD,inner sep=0pt,anchor=west] at ({x0 + w + 0.06:.2f},{y:.2f}) {{{s['worse_pct']:.1f}}};")
    return "\n".join(out)

TEX = r"""% Fig. overview: written by fig_overview.py, do not edit by hand.
\documentclass[tikz,border=0pt]{standalone}
\input{figstyle}
\newcommand{\badge}[3]{\node[circle,fill=#2,text=white,font=\fs{7.5}\bfseries,inner sep=0pt,minimum size=0.40cm] at #1 {#3};}
\newcommand{\dotc}[2]{\fill[#2] #1 circle (0.062);}
\begin{document}
\begin{tikzpicture}[x=1cm,y=1cm]
\useasboundingbox (0,0) rectangle (18.19,7.10);

% ---------------- lanes ----------------
\fill[lane,cGreyL] (2.85,3.70) rectangle (14.90,7.05);
\fill[lane,cBlueL] (2.85,0.05) rectangle (14.90,3.48);
\badge{(3.22,6.72)}{cInk}{A}
\node[plab] at (3.52,6.72) {Evidence audit};
\node[mut,anchor=west] at (5.72,6.71) {what do the published studies report?};
\badge{(3.22,3.15)}{cBlue}{B}
\node[plab,text=cBlueD] at (3.52,3.15) {Benchmark};
\node[mut,anchor=west,text=cBlueD] at (5.22,3.14) {what happens under one protocol, fixed in advance, on the same items?};

% ---------------- question ----------------
\shadow{(0.06,2.50)}{(2.46,4.64)}
\draw[card,draw=cInk,fill=cInk] (0.06,2.50) rectangle (2.46,4.64);
\node[font=\fs{5.8}\bfseries,text=cGreyM,inner sep=0pt,anchor=west] at (0.24,4.33) {THE QUESTION};
\node[font=\fs{7.2}\bfseries,text=white,inner sep=0pt,anchor=north west,align=left] at (0.24,4.08)
  {Do LLM decision\\models beat the\\generative LLMs\\they replace?};
\draw[flow,-] (2.46,3.57) -- (2.64,3.57);
\draw[flow,rounded corners=3pt] (2.64,3.57) |- (3.02,5.25);
\draw[flowb,rounded corners=3pt] (2.64,3.57) |- (3.02,1.55);
\fill[cLine] (2.64,3.57) circle (0.045);

% ---------------- arm A: funnel ----------------
\foreach \x/\num/\lab/\sub in {3.05/{@CAND@}/records found/{arXiv and OpenAlex,\\up to 30 Nov 2026},
                               5.45/{@STUD@}/studies kept/{@FULL@ read in full text,\\@ABS@ abstract only},
                               7.85/{@COMP@}/comparisons/{against the strongest\\baseline in each study}}{
  \shadow{(\x,4.62)}{(\x+2.08,6.30)}
  \draw[card] (\x,4.62) rectangle (\x+2.08,6.30);
  \node[font=\fs{13}\bfseries,text=cInk,inner sep=0pt,anchor=west] at (\x+0.16,5.93) {\num};
  \node[font=\fs{7}\bfseries,text=cInk,inner sep=0pt,anchor=west] at (\x+0.16,5.52) {\lab};
  \node[mut,anchor=north west,font=\fs{5.9},align=left] at (\x+0.16,5.33) {\sub};
}
\draw[flow] (5.13,5.46) -- (5.42,5.46);
\draw[flow] (7.53,5.46) -- (7.82,5.46);
\draw[flow] (9.93,5.46) -- (10.30,5.46);
% how the labels were checked
\foreach \x/\t in {3.12/{labels backed by verbatim quotes},6.78/{two LLM coders},8.78/{human check}}{
  \draw[cAquaD,line width=0.85pt] (\x,4.14) -- (\x+0.055,4.085) -- (\x+0.15,4.20);
  \node[mut,anchor=west,font=\fs{6.1}] at (\x+0.24,4.13) {\t};
}
% outcome bars
\node[mut,anchor=west,font=\fs{6.2}] at (10.42,6.71) {the decision model was \ldots};
@BARS@
\fill[cBlue] (10.42,4.07) rectangle (10.58,4.19); \node[mut,anchor=west,font=\fs{5.9}] at (10.63,4.13) {better};
\fill[cGreyM] (11.36,4.07) rectangle (11.52,4.19); \node[mut,anchor=west,font=\fs{5.9}] at (11.57,4.13) {mixed};
\fill[cGreyD] (12.26,4.07) rectangle (12.42,4.19); \node[mut,anchor=west,font=\fs{5.9}] at (12.47,4.13) {tied};
\fill[cOrange] (12.98,4.07) rectangle (13.14,4.19); \node[mut,anchor=west,font=\fs{5.9}] at (13.19,4.13) {worse\enspace(\%)};

% ---------------- arm B: models x datasets -> measures ----------------
\shadow{(3.05,0.28)}{(7.66,2.82)}
\draw[cardb] (3.05,0.28) rectangle (7.66,2.82);
\node[font=\fs{7}\bfseries,text=cInk,inner sep=0pt,anchor=west] at (3.21,2.58) {Models};
\dotc{(3.29,2.24)}{cBlue}
\node[txt,anchor=west,font=\fs{6.5}\bfseries] at (3.44,2.24) {5 open decision models};
\node[mut,anchor=north west,font=\fs{6},align=left] at (3.44,2.11) {Kev-0.8B, Kev-4B, Decider-2B,\\Laya, Beveridge-Large-C};
\dotc{(3.29,1.46)}{cGreyD}
\node[txt,anchor=west,font=\fs{6.5}\bfseries] at (3.44,1.46) {matched comparators};
\node[mut,anchor=west,font=\fs{6}] at (3.44,1.22) {option scoring, text generation, NLI};
\dotc{(3.29,0.88)}{cInk}
\node[txt,anchor=west,font=\fs{6.5}\bfseries] at (3.44,0.88) {3 hosted services};
\node[mut,anchor=west,font=\fs{6}] at (5.52,0.88) {Jev, Gemini, OpenAI};
\dotc{(3.29,0.54)}{cAqua}
\node[txt,anchor=west,font=\fs{6.5}\bfseries] at (3.44,0.54) {supervised reference};
\node[mut,anchor=west,font=\fs{6}] at (5.86,0.54) {ModernBERT};
\node[font=\fs{11},text=cBlueD,inner sep=0pt] at (7.84,1.55) {×};
\shadow{(8.02,0.28)}{(11.86,2.82)}
\draw[cardb] (8.02,0.28) rectangle (11.86,2.82);
\node[font=\fs{7}\bfseries,text=cInk,inner sep=0pt,anchor=west] (dh) at (8.18,2.58) {8 datasets};
\node[mut,anchor=west,font=\fs{6}] at ($(dh.east)+(0.12,-0.01)$) {up to 500 items each};
\node[tagc,anchor=west] at (8.18,2.20) {TIER 1 · POPULAR BENCHMARKS};
\node[txt,anchor=west,font=\fs{6}] at (8.18,1.93) {BANKING77\,·\,SST-5\,·\,BoolQ\,·\,AG News};
\draw[cBlueM,line width=0.4pt] (8.18,1.68) -- (11.70,1.68);
\node[tagc,anchor=west,text=cBlueD] at (8.18,1.42) {TIER 2 · NO DECLARED OVERLAP};
\node[txt,anchor=west,font=\fs{6}] at (8.18,1.15) {WildFrame\,·\,IntentGrasp\,·\,BRIGHTER};
\node[pill,draw=cBlue,fill=cBlue,text=white,font=\fs{6.4}\bfseries,anchor=west] (af) at (8.18,0.66) {arXiv-fresh};
\node[mut,anchor=west,font=\fs{5.9},align=left] at ($(af.east)+(0.10,0)$) {abstracts posted after\\every model release};
\draw[flowb] (11.86,1.55) -- (12.12,1.55);
% measures: 2 x 2 tiles with small icons
\foreach \x/\y/\t in {12.16/1.60/accuracy,13.48/1.60/calibration,12.16/0.28/option order,13.48/0.28/latency}{
  \draw[cardb,line width=0.5pt] (\x,\y) rectangle (\x+1.24,\y+1.22);
  \node[font=\fs{6},text=cInk,inner sep=0pt] at (\x+0.62,\y+0.20) {\t};
}
\begin{scope}[shift={(12.78,2.35)}] % accuracy: bullseye
\draw[cBlue,line width=0.6pt] (0,0) circle (0.27); \draw[cBlue,line width=0.6pt] (0,0) circle (0.15); \fill[cBlue] (0,0) circle (0.05);
\end{scope}
\begin{scope}[shift={(13.81,2.07)}] % calibration: reliability diagram
\draw[cLine,line width=0.5pt] (0,0.58) -- (0,0) -- (0.58,0);
\draw[cLine,line width=0.45pt,dash pattern=on 1.2pt off 1.2pt] (0,0) -- (0.56,0.56);
\draw[cBlue,line width=0.75pt] (0,0) .. controls (0.28,0.06) and (0.40,0.16) .. (0.56,0.40);
\end{scope}
\begin{scope}[shift={(12.78,1.03)}] % option order: two lists, rows swapped
\foreach \y/\c in {0.17/cBlue,0/cBlueM,-0.17/cGreyM}{\fill[\c,rounded corners=0.8pt] (-0.40,\y-0.05) rectangle (-0.10,\y+0.05);}
\foreach \y/\c in {0.17/cBlueM,0/cGreyM,-0.17/cBlue}{\fill[\c,rounded corners=0.8pt] (0.10,\y-0.05) rectangle (0.40,\y+0.05);}
\draw[cBlueD,line width=0.45pt] (-0.07,0.17) -- (0.07,-0.17) (-0.07,0) -- (0.07,0.17) (-0.07,-0.17) -- (0.07,0);
\end{scope}
\begin{scope}[shift={(14.10,0.99)}] % latency: stopwatch
\draw[cBlue,line width=0.6pt] (0,0) circle (0.25); \draw[cBlue,line width=0.6pt] (0,0.25) -- (0,0.33) (-0.07,0.34) -- (0.07,0.34);
\draw[cBlue,line width=0.7pt] (0,0) -- (0,0.16) (0,0) -- (0.11,-0.07);
\end{scope}

% ---------------- outputs ----------------
\shadow{(15.30,1.52)}{(18.13,5.42)}
\draw[card,draw=cInk,line width=0.65pt] (15.30,1.52) rectangle (18.13,5.42);
\node[font=\fs{5.8}\bfseries,text=cMuted,inner sep=0pt,anchor=west] at (15.48,5.13) {WHAT COMES OUT};
% checklist icon
\draw[cBlue,line width=0.6pt,rounded corners=1.5pt] (15.48,4.08) rectangle (16.00,4.80);
\foreach \y in {4.62,4.44,4.26}{\draw[cBlue,line width=0.6pt] (15.57,\y) -- (15.61,\y-0.04) -- (15.68,\y+0.04); \draw[cBlueM,line width=0.6pt] (15.75,\y) -- (15.92,\y);}
\node[font=\fs{10}\bfseries,text=cBlueD,inner sep=0pt,anchor=west] at (16.14,4.60) {DM-10};
\node[txt,anchor=west,font=\fs{6.3},align=left] at (16.14,4.20) {reporting checklist};
\node[mut,anchor=north west,font=\fs{6},align=left,text width=2.5cm] at (15.48,3.92) {ten items a study of a decision model should report};
\draw[cGreyM,line width=0.4pt] (15.48,3.16) -- (17.95,3.16);
% database icon
\draw[cInk,line width=0.6pt] (15.50,2.90) arc (180:360:0.24 and 0.085) -- (15.98,2.50) arc (360:180:0.24 and 0.085) -- cycle;
\draw[cInk,line width=0.6pt] (15.74,2.90) ellipse (0.24 and 0.085); \draw[cInk,line width=0.6pt] (15.50,2.70) arc (180:360:0.24 and 0.085);
\node[txt,anchor=west,font=\fs{7}\bfseries,align=left] at (16.14,2.72) {Open release};
\node[mut,anchor=north west,font=\fs{6},align=left,text width=2.5cm] at (15.48,2.30) {coded studies, protocol, code and raw predictions};
\draw[flow,rounded corners=3pt] (14.90,5.40) -- (15.10,5.40) |- (15.27,4.10);
\draw[flowb,rounded corners=3pt] (14.90,1.55) -- (15.10,1.55) |- (15.27,3.05);
\end{tikzpicture}
\end{document}
"""
tex = (TEX.replace("@CAND@", f(C["candidates"])).replace("@STUD@", f(C["studies"])).replace("@FULL@", f(C["full_text"]))
       .replace("@ABS@", f(C["abstract_only"])).replace("@COMP@", f(O["n"])).replace("@BARS@", bars()))
open(f"{H}/fig_overview.tex", "w").write(tex)
build("fig_overview")
