import json

p = r"C:\Users\HP\.gemini\antigravity\brain\6d495da4-255f-4fcd-a46a-d2aa0179a0c2\.system_generated\steps\1538\output.txt"
data = json.load(open(p, encoding="utf-8"))
print("PAGE:", data["pageName"], data["pageId"])
print("\n=== TOP NODES ===")
for n in data["topNodes"]:
    print(f"- {n['name']} [{n['type']}] id={n['id']} ({n['w']}x{n['h']} @ {n['x']},{n['y']}) ch={n['childCount']}: {n['childNames'][:10]}")
print(f"\n=== COMPONENT SETS ({data['componentSetCount']}) ===")
for cs in data["componentSets"]:
    print(f"* {cs['name']} (id={cs['id']}, parent={cs['parentName']}, {cs['w']}x{cs['h']}, variants={cs['variantCount']})")
    if cs["description"]:
        print(f"  desc: {cs['description']}")
    if cs["propKeys"]:
        print(f"  props: {cs['propKeys']}")
    print(f"  variants: {[v['name'] + ' [' + v['id'] + ']' for v in cs['variants']]}")
print(f"\n=== STANDALONE COMPONENTS ({data['standaloneComponentCount']}) ===")
for sc in data["standaloneComponents"]:
    print(f"* {sc['name']} (id={sc['id']}, parent={sc['parentName']}, {sc['w']}x{sc['h']}) children={sc['childNames']}")
    if sc["description"]:
        print(f"  desc: {sc['description']}")
