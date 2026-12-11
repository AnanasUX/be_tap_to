import sqlite3, os

conn = sqlite3.connect(r"d:\Python\Paintgame\color_learn.db")
conn.row_factory = sqlite3.Row

print("=== CATEGORIES ===")
for r in conn.execute("SELECT id, letter, name, avatar_url, display_order, status FROM categories ORDER BY display_order, id"):
    print(dict(r))

print("\n=== IMAGES + VOCAB ===")
rows = conn.execute("""
    SELECT ci.id as img_id, ci.category_id, ci.title as img_title, ci.line_art_url, ci.preview_url, ci.display_order as img_sort, ci.status as img_status,
           v.id as vocab_id, v.word, v.ipa, v.vietnamese_meaning, v.thumbnail_url as vocab_thumb, v.display_order as vocab_sort, v.status as vocab_status
    FROM coloring_images ci
    LEFT JOIN vocabulary v ON ci.vocabulary_id = v.id
    ORDER BY CAST(ci.category_id AS INTEGER), ci.display_order, ci.id
""").fetchall()

for r in rows:
    d = dict(r)
    art_path = d["line_art_url"] or ""
    exists = False
    if art_path.startswith("/static/"):
        exists = os.path.exists(os.path.join(r"d:\Python\Paintgame", art_path.lstrip("/").replace("/", os.sep)))
    elif art_path.startswith("/uploads/"):
        exists = os.path.exists(os.path.join(r"d:\Python\Paintgame\static", art_path.lstrip("/").replace("/", os.sep)))
    print(f"Cat {d['category_id']} | img={d['img_id']} title={d['img_title']!r} | word={d['word']!r} ({d['ipa']}) | vn={d['vietnamese_meaning']!r} | url={d['line_art_url']} | exists={exists} | status={d['img_status']}")
