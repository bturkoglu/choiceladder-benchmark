"""PDF -> page-marked text (lit/pages/<key>.txt) with pdftotext, one '=== PAGE n ===' marker per page."""
import glob,os,subprocess
os.chdir(os.path.dirname(os.path.abspath(__file__)))
for p in sorted(glob.glob("pdfs/*.pdf")):
    k=os.path.basename(p)[:-4]; out=f"pages/{k}.txt"
    if os.path.exists(out): continue
    n=0
    try: n=int([l for l in subprocess.run(["pdfinfo",p],capture_output=True,text=True).stdout.splitlines() if l.startswith("Pages:")][0].split()[1])
    except Exception: continue
    parts=[]
    for i in range(1,n+1):
        t=subprocess.run(["pdftotext","-f",str(i),"-l",str(i),"-layout",p,"-"],capture_output=True,text=True).stdout
        parts.append(f"=== PAGE {i} ===\n{t}")
    open(out,"w").write("\n".join(parts))
