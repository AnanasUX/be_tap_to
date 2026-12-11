import urllib.request, json

with urllib.request.urlopen("http://127.0.0.1:8080/api/public/data?learner_id=verify_check") as resp:
    data = json.loads(resp.read().decode("utf-8"))

print("Categories:", len(data["categories"]))
for c in data["categories"]:
    titles = [f"{it['title']}({it['word']})" for it in c["items"]]
    print(f"  Cat {c['letter']} {c['name']} [{len(titles)}]: {', '.join(titles)}")
