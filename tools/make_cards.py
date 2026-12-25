"""Build one printable letter-size PDF per kid, each with a QR code to their page.
Usage: python tools/make_cards.py [--bw] [kid ...]   --bw makes white cards for a black-and-white printer   (needs segno, pymupdf and Google Chrome)"""
import pathlib, re, subprocess, sys, tempfile
import segno, fitz
ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = "https://toddkitta.github.io/christmas-2026/"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

def svg_from(kid, n=0):
    s = re.findall(r"<svg.*?</svg>", (ROOT / kid / "index.html").read_text(), re.S)[n]
    return s
bulb = lambda on: f'<svg viewBox="-4 -4 58 84"><path fill="{"#ffe14d" if on else "#0b2f29"}" stroke="#8fc7b5" stroke-width="3" d="M25 3a22 22 0 0 0-12 40q4 4 4 11h16q0-7 4-11A22 22 0 0 0 25 3z"/><path d="M17 58h16M18 65h14M21 72h8" stroke="#8fc7b5" stroke-width="4"/></svg>'
rings = "".join(f'<circle cx="100" cy="100" r="{r}" fill="none" stroke="#4a3532" stroke-width="1.4"/>' for r in range(42, 97, 6))
KIDS = {
 "scarlett": dict(font="DM+Serif+Display", fam="DM Serif Display", bg="linear-gradient(#4f9fd6,#dff1f5)", ink="#0f3550", name="#fff",
   line="Something about this sky isn't quite right.", sub="Find the door.",
   art='<svg viewBox="0 0 400 250"><g fill="#fff"><circle cx="70" cy="70" r="30"/><circle cx="104" cy="62" r="38"/><circle cx="140" cy="76" r="26"/><rect x="42" y="68" width="124" height="34" rx="17"/><circle cx="312" cy="112" r="24"/><circle cx="342" cy="104" r="31"/><rect x="288" y="108" width="98" height="28" rx="14"/></g><path d="M163 38h74v152h-74z" fill="#0b0f14"/><path d="M163 38l-46 16v152l46-16z" fill="#79bde2" stroke="#fff" stroke-width="2"/><circle cx="126" cy="130" r="4.5" fill="#0f3550"/><g fill="#eef7fa" stroke="#8dc6e2" stroke-width="1.5"><path d="M150 190h100v14H150zM135 204h130v14H135zM120 218h160v14H120zM105 232h190v14H105z"/></g></svg>'),
 "bella": dict(font="Abril+Fatface", fam="Abril Fatface", bg="radial-gradient(circle at 50% 40%,#e8763a 0 22%,#d9552c 22% 38%,#b83a28 38% 56%,#7e2323 56%)", ink="#fde9cf", name="#fde9cf",
   line="Last year's mission is complete.", sub="This year, you're the one they'll be looking for.",
   art=f'<svg viewBox="0 0 230 200"><circle cx="100" cy="100" r="98" fill="#17100f"/>{rings}<circle cx="100" cy="100" r="34" fill="#f0b13c"/><circle cx="100" cy="100" r="4" fill="#38150f"/><path d="M204 18L186 104l-34 34" fill="none" stroke="#fde9cf" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"/><circle cx="204" cy="18" r="13" fill="#fde9cf"/></svg>'),
 "roman": dict(font="Barlow+Condensed:ital,wght@1,800", fam="Barlow Condensed", bg="linear-gradient(115deg,#0d3fbf 0 56%,#ff6a13 56.2%)", ink="#fff", name="#fff", up=True,
   line="Before you ask, it's not a car.", sub="Still worth scanning.", art=(ROOT / "tools/art/roman.svg").read_text()),
 "gianna": dict(font="DM+Serif+Display:ital@1", fam="DM Serif Display", bg="linear-gradient(#102446,#805078 58%,#ff9763)", ink="#263348", name="#ffefce",
   line="Don't sleep through this one.", sub="The sun's about to come up.", art=(ROOT / "tools/art/gianna.svg").read_text()),
 "lucia": dict(font="Bodoni+Moda:opsz,wght@6..96,800", fam="Bodoni Moda", bg="linear-gradient(160deg,#ffd9e2,#ff5f8f 62%,#e63c70)", ink="#221019", name="#fff",
   line="The new issue is out.", sub="And look who made the cover.",
   art='<svg viewBox="-10 -14 240 250"><g transform="rotate(-7 110 115)"><rect x="38" y="8" width="150" height="206" fill="#221019"/><rect x="32" y="4" width="150" height="206" fill="#fff"/><rect x="42" y="14" width="130" height="186" fill="#ffd27a"/><text x="107" y="62" text-anchor="middle" font-family="Bodoni Moda" font-weight="800" font-size="50" fill="#d21f56">Lucia</text><path d="M107 82l13 33 35 2-27 23 9 34-30-19-30 19 9-34-27-23 35-2z" fill="#fff"/><path d="M52 188h60M52 180h40" stroke="#221019" stroke-width="4"/></g></svg>'),
 "atticus": dict(font="Silkscreen:wght@700", fam="Silkscreen", bg="linear-gradient(#5b3fd6 0 58%,#6ccf4a 58% 62%,#8a5a35 62%)", ink="#fff", name="#fff",
   sz=1.0, line="Boss battle incoming.", sub="Only you can beat him.", art=svg_from("atticus").replace("<svg", '<svg shape-rendering="crispEdges"')),
 "clark": dict(font="Bricolage+Grotesque:wght@800", fam="Bricolage Grotesque", bg="#12463e", ink="#eafff4", name="#ffe14d",
   line="Six lights. Six switches. One pattern.", sub="Can you figure it out?", art='<div class="row">' + "".join(bulb(x) for x in (0, 0, 1, 0, 1, 1)) + "</div>"),
}
BW = "--bw" in sys.argv
ONLY = [a for a in sys.argv[1:] if a != "--bw"]
if BW:  # white card, black ink, art recolored so nothing pale disappears on white
    swap = {
     "scarlett": [('<g fill="#fff">', '<g fill="#d4d4d4">'), ("#79bde2", "#e9e9e9"), ('stroke="#fff"', 'stroke="#111"'), ("#eef7fa", "#fff"), ("#8dc6e2", "#111")],
     "bella": [('<path d="M204 18L186 104l-34 34" fill="none"', '<path d="M204 18L186 104l-34 34" fill="none" stroke="#fff" stroke-width="15" stroke-linejoin="round" stroke-linecap="round"/><path d="M204 18L186 104l-34 34" fill="none"'), ("#fde9cf", "#111"), ("#f0b13c", "#fff"), ("#4a3532", "#777")],
     "gianna": [("#fff5cc", "#111"), ("#ffde95", "#111"), ('fill="#fff1b4"', 'fill="#fff" stroke="#111" stroke-width="5"'), ("#ffefce", "#111")],
     "lucia": [('<rect x="32" y="4" width="150" height="206" fill="#fff"/>', '<rect x="32" y="4" width="150" height="206" fill="#fff" stroke="#111" stroke-width="3"/>'), ("#ffd27a", "#e4e4e4"), ("#d21f56", "#111"), ('35-2z" fill="#fff"', '35-2z" fill="#111"')],
     "clark": [('<svg viewBox="-4 -4 58 84"><path fill="#ffe14d"', '<svg viewBox="-4 -4 58 84"><path d="M25-9v-13M2 1l-6-6M48 1l6-6" stroke="#111" stroke-width="4" stroke-linecap="round"/><path fill="#ffe14d"'), ("#ffe14d", "#fff"), ("#0b2f29", "#111"), ("#8fc7b5", "#111")],
    }
    for kid, k in KIDS.items():
        if kid == "gianna": k["art"] = re.sub(r'r="([\d.]+)" opacity="[\d.]+"', lambda m: f'r="{float(m[1]) * 1.35:.1f}"', k["art"])
        k.update(bg="#fff;border:.06in solid #111", ink="#111", name="#111")
        for a, b in swap.get(kid, []):
            assert a in k["art"], (kid, a); k["art"] = k["art"].replace(a, b)
def page(kid, k):
    url = BASE + kid + "/"
    qr = segno.make(url, error="q", micro=False).svg_inline(scale=10, border=3, dark="#111", light="#fff", omitsize=True)
    return f"""<!doctype html><meta charset=utf-8><link rel=stylesheet href="https://fonts.googleapis.com/css2?family={k['font']}&family=Figtree:wght@500;700&display=block"><style>
@page{{size:8.5in 11in;margin:0}}*{{box-sizing:border-box;margin:0;font-variant-ligatures:none;-webkit-print-color-adjust:exact;print-color-adjust:exact}}
body{{width:8.5in;height:10.99in;padding:.4in;font-family:Figtree,sans-serif;overflow:hidden}}
.c{{height:100%;background:{k['bg']};color:{k['ink']};border-radius:.18in;display:flex;flex-direction:column;align-items:center;text-align:center;padding:.4in .5in .38in}}
h1{{font:{'italic ' if kid in('roman','gianna') else ''}{'800' if kid in('roman','lucia','clark') else '700' if kid=='atticus' else '400'} {k.get("sz",1.32)}in/1.05 '{k['fam']}';color:{k['name']};{'text-transform:uppercase;' if k.get('up') else ''}}}
.art{{{"filter:grayscale(1) contrast(1.15);" if BW else ""}height:{4.35 if BW else 3.35}in;margin:{".3in 0 .2in" if BW else ".16in 0 .2in"};display:flex;align-items:center;justify-content:center}}.art>svg{{height:100%;max-width:6.4in}}.row{{display:flex;gap:.12in}}.row svg{{width:{1.02 if BW else .92}in;overflow:visible}}
.b{{margin-top:auto;display:flex;align-items:center;gap:.36in;background:#fff;color:#1a1a1a;border-radius:.14in;{"border:.03in solid #111;" if BW else ""}padding:.24in .36in .24in .24in;text-align:left;width:100%}}
.b svg{{width:2.55in;height:2.55in;flex:none;display:block}}.l{{font:{'italic ' if kid in('roman','gianna') else ''}{'800' if kid in('roman','lucia','clark') else '700' if kid=='atticus' else '400'} {.29 if kid=="atticus" else .37}in/1.14 '{k['fam']}'}}
.s{{font-size:.215in;font-weight:500;margin-top:.1in;line-height:1.3}}
</style><div class=c><h1>{kid.title()}</h1><div class=art>{k['art']}</div><div class=b>{qr}<div><p class=l>{k['line']}</p><p class=s>{k['sub']}</p></div></div></div>"""
out = ROOT / "print" / ("bw" if BW else ""); out.mkdir(parents=True, exist_ok=True)
allpdf = fitz.open()
with tempfile.TemporaryDirectory() as t:
    for kid, k in KIDS.items():
        h = pathlib.Path(t, kid + ".html"); h.write_text(page(kid, k)); pdf = out / f"{kid}.pdf"
        if not ONLY or kid in ONLY: subprocess.run([CHROME, "--headless=new", "--disable-gpu", f"--user-data-dir={t}/p", "--no-pdf-header-footer", "--virtual-time-budget=8000", f"--print-to-pdf={pdf}", h.as_uri()], check=True, capture_output=True, timeout=60)
        d = fitz.open(pdf); assert len(d) == 1, f"{kid}: {len(d)} pages"; allpdf.insert_pdf(d); print(kid, "ok")
allpdf.save(ROOT / "print" / ("ALL-CARDS-BW.pdf" if BW else "ALL-CARDS.pdf"))
