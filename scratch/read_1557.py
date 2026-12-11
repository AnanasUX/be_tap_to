import json

p1 = r"C:\Users\HP\.gemini\antigravity\brain\6d495da4-255f-4fcd-a46a-d2aa0179a0c2\.system_generated\steps\1557\output.txt"
d1 = json.load(open(p1, encoding="utf-8"))
print("=== DETAILS OF KEY SCREENS ===")
for det in d1["details"]:
    print(f"\nScreen [{det['id']}] {det['name']}")
    print("  frame fills:", det["fills"])
    print("  texts:", det["texts"][:12])
    print("  children:")
    for c in det["ch"]:
        if c["fills"]:
            print(f"    {c['id']} {c['name']} ({c['x']},{c['y']} {c['w']}x{c['h']}) op={c['op']} fills={c['fills']}")

print("\n=== LIBRARY ROW 1 SAMPLE (44:59280) ===")
print(json.dumps(d1["row1CardSample"], ensure_ascii=False, indent=2))

print("\n=== LƯỚI TỔNG KẾT (84:23272) ===")
print(json.dumps(d1["gridSummary"], ensure_ascii=False, indent=2))
