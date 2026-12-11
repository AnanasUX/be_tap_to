import json

# 2. Inspect steps/1543 (Design System)
p2 = r"C:\Users\HP\.gemini\antigravity\brain\6d495da4-255f-4fcd-a46a-d2aa0179a0c2\.system_generated\steps\1543\output.txt"
d2 = json.load(open(p2, encoding="utf-8"))
print("=== PAGE 2: Design System ===")
for top in d2["topNodes"]:
    print(f"\n[{top['id']}] {top['name']} ({top['type']}) b={top['b']} ch={top['childCount']}")
    for ch in top["children"]:
        txt = f" txt={ch['txt']!r}" if ch.get("txt") else ""
        hexv = f" hex={ch['hex']}" if ch.get("hex") else ""
        rad = f" r={ch['r']}" if ch.get("r") is not None else ""
        print(f"   - {ch['id']} {ch['name']} [{ch['type']}] b={ch['b']}{hexv}{rad} subTotal={ch['subTotal']}{txt}")
        for s in (ch.get("sub") or []):
            stxt = f" txt={s['txt']!r}" if s.get("txt") else ""
            shex = f" hex={s['hex']}" if s.get("hex") else ""
            print(f"       * {s['name']} [{s['type']}] b={s['b']}{shex}{stxt}")
