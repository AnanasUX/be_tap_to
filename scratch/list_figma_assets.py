import os, re, glob

base = r"d:\Python\Paintgame\static\figma_assets"
for root, _, files in os.walk(base):
    for f in sorted(files):
        if f.endswith(".svg"):
            p = os.path.join(root, f)
            rel = os.path.relpath(p, base).replace("\\", "/")
            txt = open(p, encoding="utf-8", errors="ignore").read(1200)
            vb = re.search(r'viewBox="([^"]+)"', txt)
            print(f"{rel:38s} {os.path.getsize(p):7d}B  vb={vb.group(1) if vb else '?'}")
