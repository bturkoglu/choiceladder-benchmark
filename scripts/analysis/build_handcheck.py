"""Build the blind hand-check package for a student coder (Turkish instructions).

Output: handcheck/ (give this folder to the student)
  OKU_BENI.md        instructions in Turkish
  kodlama.xlsx       one row per paper, drop-down answers, instructions + definitions sheets
  kartlar.html       one card per paper: title, link, the paper's own abstract and conclusion text
  pdf/Pxxx.pdf       the full text of each paper
Kept private (NOT for the student): analysis/handcheck_key.json  (row id -> record key + LLM labels)
Sampling: 100 full-text studies, stratified by study role x LLM outcome label, fixed seed.
"""
import json, glob, os, re, random, shutil, html, collections as C
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation

H = os.path.dirname(os.path.abspath(__file__)); L = os.path.join(H, "..", "lit"); OUT = os.path.join(H, "..", "handcheck")
dd = json.load(open(f"{H}/dedup.json")); drop = {k for g in dd["groups"] for k in g["others"]} | set(dd["artifacts_only"])
R = [json.load(open(f)) for f in sorted(glob.glob(f"{L}/extract/*.json"))]
R = [r for r in R if r.get("is_decision_model_study") is True and r["key"] not in drop
     and r.get("evidence_level") != "abstract_only" and os.path.exists(f"{L}/pdfs/{r['key']}.pdf")]
role = lambda r: {"new_model": "builder", "method": "builder", "evaluation_benchmark": "evaluator",
                  "audit_or_critique": "evaluator"}.get(r.get("doc_type"), "other")
strata = C.defaultdict(list)
for r in R: strata[(role(r), r.get("outcome_vs_strongest_baseline"))].append(r)
quota = {"builder": 40, "evaluator": 40, "other": 20}
rng = random.Random(20261124); pick = []
for g, q in quota.items():
    cells = {k: v for k, v in strata.items() if k[0] == g}
    for v in cells.values(): rng.shuffle(v)
    # round-robin over outcome cells so rare outcomes (better / worse) are well represented
    order = sorted(cells, key=lambda k: len(cells[k])); i = 0; got = []
    while len(got) < q and any(cells.values()):
        k = order[i % len(order)]
        if cells[k]: got.append(cells[k].pop())
        i += 1
    pick += got
rng.shuffle(pick)

def link(k):
    if k.startswith("arxiv_"): return "https://arxiv.org/abs/" + k[6:]
    if k.startswith("zenodo_"): return "https://zenodo.org/records/" + k[7:]
    if k.startswith("https:__openalex.org_"): return "https://openalex.org/" + k.split("_")[-1]
    return "https://doi.org/" + k.replace("_", "/", 1)

def sections(k):
    import subprocess
    t = subprocess.run(["pdftotext", f"{L}/pdfs/{k}.pdf", "-"], capture_output=True, text=True).stdout  # reading order, not layout
    flat = re.sub(r"[ \t]+", " ", t)
    m = re.search(r"(?is)\babstract\b[\s.:\u2014-]*(.{200,2500}?)(?:\n\s*(?:1|I)\.?\s+introduction|\n\s*introduction\b|keywords|index terms)", flat)
    ab = m.group(1) if m else flat[:1800]
    pat = re.compile(r"(?im)^\s*(?:(?:\d+|[IVX]+|[A-Z])(?:\.\d+)*\.?\s+)?(conclusions?|concluding remarks|discussion and conclusions?|summary and conclusions?|conclusion and future work|conclusions and future work)\b[^\n]{0,30}$")
    cs = list(pat.finditer(flat))
    if not cs: cs = list(re.finditer(r"(?im)^\s*(?:(?:\d+|[IVX]+)(?:\.\d+)*\.?\s+)?(discussion|limitations)\b[^\n]{0,30}$", flat))
    co = flat[cs[-1].end(): cs[-1].end() + 2200] if cs else ""
    co = re.split(r"(?im)^\s*(references|acknowledg|bibliography|appendix)", co)[0]
    clean = lambda s: re.sub(r"\s*\n\s*", " ", s).strip()
    return clean(ab), clean(co)

os.makedirs(f"{OUT}/pdf", exist_ok=True); key = {}; cards = []
for i, r in enumerate(pick, 1):
    pid = f"P{i:03d}"; k = r["key"]; shutil.copy(f"{L}/pdfs/{k}.pdf", f"{OUT}/pdf/{pid}.pdf")
    ab, co = sections(k)
    key[pid] = {"key": k, "role": role(r), "doc_type": r.get("doc_type"), "outcome": r.get("outcome_vs_strongest_baseline"),
                "speed_cost": r.get("speed_cost_vs_accuracy"), "is_dm": r.get("is_decision_model_study")}
    cards.append((pid, r.get("title", ""), link(k), ab, co))
json.dump(key, open(f"{H}/handcheck_key.json", "w"), indent=1)

# ---------- definitions shared by xlsx and md ----------
Q = [
 ("S1 Konu", "Bu makale gerçekten bir LLM decision model'i (aşağıdaki tanım) kuruyor, eğitiyor, test ediyor ya da kullanıyor mu?",
  ["evet", "hayır", "emin değilim"]),
 ("S2 Kimin modeli", "Makalede asıl incelenen decision model'i yazarlar mı geliştirmiş/eğitmiş (ya da modeli satan şirkette mi çalışıyorlar)?",
  ["kendi modeli", "başkasının modeli", "ikisi de"]),
 ("S3 En güçlü rakip", "Decision model'in karşılaştırıldığı EN GÜÇLÜ rakip hangi türden? (Makalede hiç karşılaştırma yoksa 'yok')",
  ["üretken LLM", "LLM log-olasılık", "ince ayarlı sınıflandırıcı", "başka decision model", "embedding / kNN", "kural / çoğunluk", "insan", "yok"]),
 ("S4 Sonuç", "Bu en güçlü rakibe göre decision model'in DOĞRULUK/başarı sonucu ne?",
  ["daha iyi", "karışık", "eşit", "daha kötü", "karşılaştırma yok"]),
 ("S5 Hız-maliyet", "Makale hız/maliyet hakkında ne söylüyor?",
  ["daha hızlı/ucuz ve aynı veya daha iyi", "daha hızlı/ucuz ama daha az doğru", "hız/maliyet yok", "diğer"]),
 ("S6 Güven", "Bu cevaplardan ne kadar eminsiniz?", ["emin", "biraz emin", "emin değil"]),
]
DEF = [
 ("LLM decision model", "Bir girdi (metin, görüntü, durum) ve SABİT bir seçenek listesi (ör. evet/hayır, A/B/C/D, 1-5) alıp bu seçeneklerin her birine bir OLASILIK veren model. Serbest metin yazmaz; genelde tek ileri geçişte (one forward pass) karar verir. Örnekler: Jev, Laya, Elephant-1, Gemini Decision 1, OpenAI Decisions, Clef, Kev. Makale kendi modelini de kurmuş olabilir."),
 ("Üretken LLM", "GPT, Claude, Gemini, Llama gibi modelin cevabı METİN olarak üretmesi (ör. 'Cevap: B')."),
 ("LLM log-olasılık", "Aynı tür bir LLM'in cevabı metin üretmeden, etiket kelimelerinin (ör. 'Yes'/'No') log-olasılıklarından okunması."),
 ("İnce ayarlı sınıflandırıcı", "BERT, DeBERTa, RoBERTa gibi bir encoder ya da klasik sınıflandırıcının (lojistik regresyon, XGBoost) o görev için eğitilmiş hali."),
 ("Başka decision model", "Rakip de bir decision model (ör. yeni model Jev'e karşı test ediliyor)."),
 ("En güçlü rakip", "Makalenin kendi tablolarında decision model'e en yakın ya da onu geçen sonuçları veren rakip. Birden fazla görev varsa ana tabloya/ana sonuca bakın."),
 ("daha iyi", "Ana görev(ler)de decision model en güçlü rakipten açıkça daha iyi."),
 ("karışık", "Bazı görevlerde/metriklerde iyi, bazılarında kötü; ya da biraz daha kötü ama çok daha ucuz/hızlı."),
 ("eşit", "Fark yok sayılacak kadar küçük ya da yazarlar 'eşdeğer/karşılaştırılabilir' diyor."),
 ("daha kötü", "Ana görev(ler)de en güçlü rakip açıkça daha iyi."),
 ("kendi modeli", "Yazarlar modeli eğitmiş, ince ayar yapmış, damıtmış ya da modelin şirketinde çalışıyorlar."),
 ("başkasının modeli", "Yazarlar başkasının modelini (çoğu zaman bir API) sadece test ediyor/kullanıyor."),
]

# ---------- xlsx ----------
wb = Workbook(); ws0 = wb.active; ws0.title = "1_Talimat"
bold = Font(bold=True); wrap = Alignment(wrap_text=True, vertical="top")
steps = ["Kör kodlama: ~100 makale için 6 kısa soru",
 "", "Ne yapıyorsunuz? Bir derleme (survey) makalesinde, bir yapay zekâ modelinin makaleleri doğru sınıflayıp sınıflamadığını kontrol ediyoruz. Siz bağımsız ikinci kodlayıcısınız. Cevaplarınız modelin cevaplarıyla karşılaştırılacak (Cohen's kappa).",
 "", "Adımlar:",
 "0. Önce ORNEK_P001.md dosyasını okuyun: ilk makale (P001) birlikte çözülmüş bir örnektir, sarı satırdır ve sayılmaz.",
 "1. 'kartlar.html' dosyasını tarayıcıda açın. Her makale için Türkçe başlık, link, makalenin KENDİ özeti ve sonuç bölümünün Türkçe çevirisi var; orijinal İngilizce metin de kartın altında.",
 "2. Önce kartı okuyun (1-2 dk). Karar veremezseniz 'pdf/Pxxx.pdf' dosyasında sonuç tablolarına bakın.",
 "3. '2_Kodlama' sayfasında o satırdaki S1-S6 hücrelerini açılır listeden seçin. Kendiniz yazmayın, listeden seçin.",
 "4. Emin olmadığınız yerde en iyi tahmininizi seçin ve S6'yı 'emin değil' yapın; isterseniz 'Not' sütununa kısa açıklama yazın.",
 "5. Satırları sırayla yapın. İnternette makale hakkında başka yorum aramayın; sadece makalenin kendisine bakın.",
 "6. Bir oturumda en fazla 25 makale yapın, ara verin. Toplam süre tahmini 3-4 saat.",
 "7. Bitince sadece 'kodlama.xlsx' dosyasını geri gönderin.",
 "", "Önemli: Yapay zekâ aracı (ChatGPT, Claude vb.) KULLANMAYIN. Amaç insan yargısını ölçmek.",
 "", "Tanımlar '3_Tanimlar' sayfasında. Soru 'S3 En güçlü rakip' ve 'S4 Sonuç' en önemli iki soru."]
for i, s in enumerate(steps, 1):
    c = ws0.cell(row=i, column=1, value=s); c.alignment = wrap
    if i == 1 or s.startswith("Adımlar") or s.startswith("Önemli"): c.font = Font(bold=True, size=13 if i == 1 else 11)
ws0.column_dimensions["A"].width = 120

ws = wb.create_sheet("2_Kodlama")
TR = json.load(open(f"{H}/handcheck_tr.json")) if os.path.exists(f"{H}/handcheck_tr.json") else {}
head = ["ID", "Başlık (Türkçe)", "Link"] + [q[0] for q in Q] + ["Not"]
ws.append(head)
fill = PatternFill("solid", fgColor="DDEBF7"); thin = Side(style="thin", color="BBBBBB")
for c in ws[1]: c.font = bold; c.fill = fill; c.alignment = wrap
for pid, t, u, _, _ in cards:
    ws.append([pid, (TR.get(pid) or {}).get("title") or t, u] + [""] * len(Q) + [""])
    ws.cell(row=ws.max_row, column=3).hyperlink = u
for j, q in enumerate(Q):
    col = chr(ord("D") + j)
    dv = DataValidation(type="list", formula1='"' + ",".join(q[2]) + '"', allow_blank=True, showDropDown=False)
    dv.promptTitle = q[0]; dv.prompt = q[1][:250]; dv.showInputMessage = True
    ws.add_data_validation(dv); dv.add(f"{col}2:{col}{len(cards) + 1}")
widths = [7, 60, 30] + [20] * len(Q) + [40]
for j, w in enumerate(widths): ws.column_dimensions[chr(ord("A") + j)].width = w
for row in ws.iter_rows(min_row=2):
    for c in row: c.alignment = wrap; c.border = Border(bottom=thin)
ws.freeze_panes = "D2"

wd = wb.create_sheet("3_Tanimlar"); wd.append(["Soru / Terim", "Açıklama", "Seçenekler"])
for c in wd[1]: c.font = bold; c.fill = fill
for q in Q: wd.append([q[0], q[1], " | ".join(q[2])])
wd.append([])
for t, d in DEF: wd.append([t, d, ""])
for row in wd.iter_rows():
    for c in row: c.alignment = wrap
wd.column_dimensions["A"].width = 28; wd.column_dimensions["B"].width = 100; wd.column_dimensions["C"].width = 50
ex = {"S1 Konu": "evet", "S2 Kimin modeli": "başkasının modeli", "S3 En güçlü rakip": "üretken LLM", "S4 Sonuç": "daha kötü", "S5 Hız-maliyet": "hız/maliyet yok", "S6 Güven": "emin"}
for j, h in enumerate(head):
    if h in ex: ws.cell(row=2, column=j + 1, value=ex[h])
ws.cell(row=2, column=len(head), value="ÖRNEK, sayılmaz: çözümü ORNEK_P001.md dosyasında")
for c in ws[2]: c.fill = PatternFill("solid", fgColor="FFF2CC")
wb.save(f"{OUT}/kodlama.xlsx")
shutil.copy(f"{H}/handcheck_example.md", f"{OUT}/ORNEK_P001.md")

# ---------- html cards ----------
css = """body{font-family:-apple-system,Segoe UI,Roboto,sans-serif;max-width:900px;margin:24px auto;padding:0 16px;color:#1f2328;background:#fff;line-height:1.5}
.card{border:1px solid #d0d7de;border-radius:8px;padding:16px 20px;margin:18px 0}
.id{font-weight:700;color:#0969da;font-size:20px}.t{font-weight:600;font-size:17px;margin:4px 0}
h4{margin:12px 0 4px;color:#57606a;font-size:13px;text-transform:uppercase;letter-spacing:.04em}
.box{background:#f6f8fa;border-radius:6px;padding:8px 12px;font-size:14px}.nav{position:sticky;top:0;background:#fff;padding:6px 0;border-bottom:1px solid #eee;font-size:12px}
.nav a{margin-right:6px}.orig{color:#57606a;font-size:13px;margin-bottom:4px}details{margin-top:10px}summary{cursor:pointer;color:#0969da;font-size:13px}"""
body = [f"<!doctype html><html lang='tr'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Kodlama kartları</title><style>{css}</style></head><body>",
        "<h2>Kodlama kartları</h2><p>Her kartta makalenin kendi özeti ve sonuç bölümünün <b>Türkçe çevirisi</b> var. Çeviri yardımcıdır: sayılar ve model adları değiştirilmedi. Emin olamazsanız karttaki <i>Orijinal İngilizce metin</i> kutusunu açın ya da PDF'e bakın (<code>pdf/ID.pdf</code>). Metin otomatik kesildiği için bazen eksik olabilir.</p>",
        "<div class='nav'>" + " ".join(f"<a href='#{c[0]}'>{c[0]}</a>" for c in cards) + "</div>"]
for pid, t, u, ab, co in cards:
    tr = TR.get(pid) or {}
    body.append(f"<div class='card' id='{pid}'><div class='id'>{pid}</div><div class='t'>{html.escape(tr.get('title') or t)}</div>"
                f"<div class='orig'>{html.escape(t)}</div>"
                f"<a href='{u}' target='_blank'>{u}</a> · <a href='pdf/{pid}.pdf' target='_blank'>PDF</a>"
                f"<h4>Özet (Türkçe çeviri)</h4><div class='box'>{html.escape(tr.get('abstract') or '') or '<i>çeviri yok, orijinale bakın</i>'}</div>"
                f"<h4>Sonuç bölümü (Türkçe çeviri)</h4><div class='box'>{html.escape(tr.get('conclusion') or '') or '<i>bulunamadı, PDF sonuç/tartışma bölümüne bakın</i>'}</div>"
                f"<details><summary>Orijinal İngilizce metin</summary><h4>Abstract</h4><div class='box'>{html.escape(ab)}</div>"
                f"<h4>Conclusion</h4><div class='box'>{html.escape(co) or '<i>-</i>'}</div></details></div>")
body.append("</body></html>")
open(f"{OUT}/kartlar.html", "w").write("\n".join(body))

# ---------- README ----------
md = ["# Kör kodlama görevi: LLM decision model makaleleri", "",
      "Bu klasörde: `kodlama.xlsx` (cevap dosyası), `kartlar.html` (her makalenin özeti ve sonucu, Türkçe çevirisiyle), `pdf/` (makalelerin tam metni, İngilizce).", "",
      "## Kısaca", "Önce `ORNEK_P001.md` dosyasındaki çözümlü örneği okuyun (P001 örnektir, sayılmaz). Sonra kalan 99 makale için 6 soruyu Excel'de açılır listeden cevaplayın. Önce `kartlar.html`'deki kartı okuyun, gerekirse PDF'e bakın. "
      "Yapay zekâ aracı kullanmayın; sadece makalenin kendisine bakın. Bitince `kodlama.xlsx` dosyasını geri gönderin.", "",
      "## Sorular"] + [f"- **{q[0]}**: {q[1]}  \n  Seçenekler: `{' | '.join(q[2])}`" for q in Q] + ["", "## Tanımlar"] + [f"- **{t}**: {d}" for t, d in DEF] + [
      "", "## Örnek", "Makale: \"Yeni modelimiz X, Jev ve GPT-6'yı test setinde %4 geçiyor, 20 kat daha ucuz.\"  \n"
      "S1 evet · S2 kendi modeli · S3 üretken LLM (GPT-6, Jev'den güçlüyse) · S4 daha iyi · S5 daha hızlı/ucuz ve aynı veya daha iyi · S6 emin", "",
      "Makale: \"Jev'i 3 tıbbi veri setinde test ettik; ince ayarlı BioBERT ikisinde daha iyi, birinde Jev önde.\"  \n"
      "S1 evet · S2 başkasının modeli · S3 ince ayarlı sınıflandırıcı · S4 karışık · S5 hız/maliyet yok (söylenmiyorsa) · S6 emin", "",
      "Süre: kart başına 1-3 dakika, toplam 3-4 saat. Bir oturumda en fazla 25 makale."]
open(f"{OUT}/OKU_BENI.md", "w").write("\n".join(md))
print("rows", len(cards), "| strata", C.Counter((v["role"], v["outcome"]) for v in key.values()))
print("empty abstracts", sum(1 for c in cards if not c[3]), "empty conclusions", sum(1 for c in cards if not c[4]))
