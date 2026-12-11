import json

# 1. Inspect steps/1542 (Giao dien & Prototype)
p1 = r"C:\Users\HP\.gemini\antigravity\brain\6d495da4-255f-4fcd-a46a-d2aa0179a0c2\.system_generated\steps\1542\output.txt"
d1 = json.load(open(p1, encoding="utf-8"))
print("=== PAGE 0: Giao dien & Prototype ===")
print("Flow starting points:", d1["protoFlows"])
print(f"Total screens: {len(d1['frames'])}, Total reactions: {d1['reactionCount']}")
print("\n--- TOP-LEVEL SCREENS & CHILDREN ---")
for f in d1["frames"]:
    print(f"\n[{f['id']}] {f['name']} ({f['type']}) bounds={f['b']} fills={f['fills']}")
    for ch in f["children"]:
        extra = f" txt={ch['txt']!r}" if ch.get("txt") else ""
        op = f" op={ch['op']}" if ch.get("op", 1) != 1 else ""
        vis = " HIDDEN" if ch.get("vis") is False else ""
        print(f"   - {ch['id']} {ch['name']} [{ch['type']}] b={ch['b']}{op}{vis} nCh={ch['nCh']} fills={ch['fills']}{extra}")

print("\n--- PROTOTYPE REACTIONS ---")
for r in d1["reactions"]:
    print(f"  {r['screen']} [{r['screenId']}] :: {r['from']} ({r['fromId']}) --[{r['trig']} delay={r['timeout']}]--> {r['acts']}")
