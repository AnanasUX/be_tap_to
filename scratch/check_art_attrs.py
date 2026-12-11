import os, re, glob

for p in sorted(glob.glob(r"d:\Python\Paintgame\static\figma_assets\art\*.svg")):
    txt = open(p, encoding="utf-8", errors="ignore").read()
    vb = re.search(r'viewBox="([^"]+)"', txt)
    ops = set(re.findall(r'opacity="([^"]+)"', txt))
    strokes = set(re.findall(r'stroke="([^"]+)"', txt))
    fills = set(re.findall(r'fill="([^"]+)"', txt))
    sw = set(re.findall(r'stroke-width="([^"]+)"', txt))
    fn = os.path.basename(p)
    if ops or len(strokes) or '4' in fn or fn in ('ech.svg','gau.svg','gau_yeu.svg','huou_canh.svg','ngua.svg','trai_cay.svg','banh_ngot.svg'):
        print(f"{fn:20s} size={len(txt):7d} vb={vb.group(1) if vb else '?'} ops={sorted(ops)[:5]} strokes={sorted(strokes)[:5]} sw={sorted(sw)[:4]}")

t1 = open(r"d:\Python\Paintgame\static\figma_assets\art\trai_cay.svg", encoding="utf-8").read()
t2 = open(r"d:\Python\Paintgame\static\figma_assets\art\banh_ngot.svg", encoding="utf-8").read()
print("trai_cay == banh_ngot:", t1 == t2)
g1 = open(r"d:\Python\Paintgame\static\figma_assets\art\gau_yeu.svg", encoding="utf-8").read()
g2 = open(r"d:\Python\Paintgame\static\figma_assets\art\ngua.svg", encoding="utf-8").read()
print("gau_yeu == ngua:", g1 == g2)
