import json

p2 = r"C:\Users\HP\.gemini\antigravity\brain\6d495da4-255f-4fcd-a46a-d2aa0179a0c2\.system_generated\steps\1559\output.txt"
d2 = json.load(open(p2, encoding="utf-8"))
for b in d2["boards"]:
    print(f"\n========================================\nBOARD [{b['id']}]: {b['name']}\n========================================")
    for sec in b["sections"]:
        print(f"  -- {sec['name']} ({sec['id']}):")
        for t in sec["texts"][:35]:
            print("    •", t.replace("\n", " | "))
