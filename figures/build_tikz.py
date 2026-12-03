"""Compile the TikZ figures (fig1_concept, fig_overview, fig2_taxonomy) with tectonic and write <name>.pdf / <name>.png here.
Usage: python build_tikz.py [name ...]   (fig_overview.tex and fig2_taxonomy.tex are written by their .py generators first)"""
import os, subprocess, sys, shutil
H = os.path.dirname(os.path.abspath(__file__)); B = f"{H}/build"; os.makedirs(B, exist_ok=True)
def build(name):
    r = subprocess.run(["tectonic", "-X", "compile", f"{name}.tex", "--outdir", B], cwd=H, capture_output=True, text=True)
    if r.returncode: print(r.stderr[-3000:]); sys.exit(1)
    shutil.copy(f"{B}/{name}.pdf", f"{H}/{name}.pdf")
    subprocess.run(["pdftoppm", "-r", "220", "-png", "-singlefile", f"{H}/{name}.pdf", f"{H}/{name}"], check=True)
    print("built", name)
if __name__ == "__main__":
    for n in sys.argv[1:] or ["fig1_concept", "fig_overview", "fig2_taxonomy"]: build(n)
