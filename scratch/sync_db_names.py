import sqlite3
from datetime import datetime

DB_PATH = r"d:\Python\Paintgame\color_learn.db"
conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row
cur = conn.cursor()
now = datetime.utcnow().isoformat()

# 1. Remove duplicate cupcake in Cat 2 (trai_cay.svg) and misplaced Duck in Cat 3 (vit.svg in cat 3)
to_remove = cur.execute("""
    SELECT ci.id, ci.vocabulary_id, ci.category_id, ci.title, ci.line_art_url
    FROM coloring_images ci
    WHERE (ci.category_id = 2 AND ci.line_art_url = '/static/figma_assets/art/trai_cay.svg')
       OR (ci.category_id = 3 AND ci.line_art_url = '/static/figma_assets/art/vit.svg')
""").fetchall()

for r in to_remove:
    print("Removing redundant/duplicate:", dict(r))
    cur.execute("DELETE FROM learning_progress WHERE image_id = ?", (r["id"],))
    cur.execute("DELETE FROM coloring_sessions WHERE image_id = ?", (r["id"],))
    cur.execute("DELETE FROM coloring_images WHERE id = ?", (r["id"],))
    if r["vocabulary_id"]:
        # only delete vocab if not referenced elsewhere
        ref = cur.execute("SELECT COUNT(*) FROM coloring_images WHERE vocabulary_id = ?", (r["vocabulary_id"],)).fetchone()[0]
        if ref == 0:
            cur.execute("DELETE FROM vocabulary WHERE id = ?", (r["vocabulary_id"],))

# 2. Exact desired name-to-artwork updates keyed by (category_id, line_art_url)
SPEC = [
    # Cat 1
    (1, "/static/figma_assets/art/nhim.svg", "Nhím", "hedgehog", "/ˈhedʒ.hɒɡ/", "Con nhím", "nhim", 1),
    (1, "/static/figma_assets/art/ga.svg", "Gà", "rooster", "/ˈruː.stər/", "Con gà", "ga", 2),
    (1, "/static/figma_assets/art/tho.svg", "Thỏ", "rabbit", "/ˈræb.ɪt/", "Con thỏ", "tho", 3),
    (1, "/static/figma_assets/art/vit.svg", "Vịt", "duck", "/dʌk/", "Con vịt", "vit", 4),
    (1, "/static/figma_assets/art/cuu.svg", "Cừu", "sheep", "/ʃiːp/", "Con cừu", "cuu", 5),
    (1, "/static/figma_assets/art/cho.svg", "Chó", "dog", "/dɒɡ/", "Con chó", "cho", 6),
    (1, "/static/figma_assets/art/soi.svg", "Cáo", "fox", "/fɒks/", "Con cáo", "soi", 7),
    (1, "/static/figma_assets/art/rua.svg", "Rùa", "turtle", "/ˈtɜːr.təl/", "Con rùa", "rua", 8),
    (1, "/static/figma_assets/art/huou.svg", "Hươu cao cổ", "giraffe", "/dʒəˈræf/", "Hươu cao cổ", "huou", 9),
    (1, "/static/figma_assets/art/nai.svg", "Nai", "deer", "/dɪr/", "Con nai", "nai", 10),
    # Cat 2
    (2, "/static/figma_assets/art/keo_xoan.svg", "Kẹo xoắn", "candy", "/ˈkæn.di/", "Kẹo xoắn", "keo_xoan", 1),
    (2, "/static/figma_assets/art/banh_ngot.svg", "Bánh ngọt", "cupcake", "/ˈkʌp.keɪk/", "Bánh ngọt", "banh_ngot", 2),
    (2, "/static/figma_assets/art/ngua_keo.svg", "Kỳ lân", "unicorn", "/ˈjuː.nɪ.kɔːrn/", "Kỳ lân kẹo", "ngua_keo", 3),
    (2, "/static/figma_assets/art/trai_tim.svg", "Trái tim", "heart", "/hɑːrt/", "Trái tim", "trai_tim", 4),
    (2, "/static/figma_assets/art/sao.svg", "Ngôi sao", "star", "/stɑːr/", "Ngôi sao", "sao", 5),
    (2, "/static/figma_assets/art/keo_kim_cuong.svg", "Kim cương", "diamond", "/ˈdaɪ.mənd/", "Kẹo kim cương", "keo_kim_cuong", 6),
    (2, "/static/figma_assets/art/vuong_mien.svg", "Vương miện", "crown", "/kraʊn/", "Vương miện kẹo", "vuong_mien", 7),
    (2, "/static/figma_assets/art/vo_so.svg", "Vỏ sò", "seashell", "/ˈsiː.ʃel/", "Vỏ sò ngọt", "vo_so", 8),
    (2, "/static/figma_assets/art/cay_kem.svg", "Kẹo bông", "cotton candy", "/ˈkɒt.ən ˈkæn.di/", "Kẹo bông gòn", "cay_kem", 9),
    # Cat 3
    (3, "/static/figma_assets/art/chim_bay.svg", "Chim bay", "bird", "/bɜːrd/", "Chim bay", "chim_bay", 1),
    (3, "/static/figma_assets/art/bay_01.svg", "Chim sẻ", "sparrow", "/ˈsper.oʊ/", "Chim sẻ", "bay_01", 2),
    (3, "/static/figma_assets/art/bay_02.svg", "Chim Toucan", "toucan", "/ˈtuː.kæn/", "Chim Toucan", "bay_02", 3),
    (3, "/static/figma_assets/art/bay_03.svg", "Chim én", "swallow", "/ˈswɒl.oʊ/", "Chim én", "bay_03", 4),
    (3, "/static/figma_assets/art/bay_04.svg", "Chim non", "chick", "/tʃɪk/", "Chim non", "bay_04", 5),
    (3, "/static/figma_assets/art/bay_05.svg", "Trứng chim", "egg", "/eɡ/", "Trứng chim", "bay_05", 6),
    (3, "/static/figma_assets/art/bay_06.svg", "Tổ chim", "nest", "/nest/", "Tổ chim", "bay_06", 7),
    (3, "/static/figma_assets/art/bay_07.svg", "Bồ nông", "pelican", "/ˈpel.ɪ.kən/", "Chim bồ nông", "bay_07", 8),
    (3, "/static/figma_assets/art/bay_08.svg", "Quạ đen", "crow", "/kroʊ/", "Con quạ", "bay_08", 9),
    (3, "/static/figma_assets/art/bay_09.svg", "Cú mèo", "owl", "/aʊl/", "Chim cú mèo", "bay_09", 10),
    (3, "/static/figma_assets/art/bay_10.svg", "Hồng hạc", "flamingo", "/fləˈmɪŋ.ɡoʊ/", "Chim hồng hạc", "bay_10", 11),
    # Cat 4
    (4, "/static/figma_assets/art/dino.svg", "Khủng long", "dinosaur", "/ˈdaɪ.nə.sɔːr/", "Chú khủng long", "dino", 1),
    (4, "/static/figma_assets/art/gau.svg", "Thỏ vườn", "rabbit", "/ˈræb.ɪt/", "Thỏ trong vườn", "gau", 2),
    (4, "/static/figma_assets/art/huou_canh.svg", "Hươu cao cổ", "giraffe", "/dʒəˈræf/", "Hươu trong rừng", "huou_canh", 3),
    (4, "/static/figma_assets/art/gau_yeu.svg", "Gấu yêu", "panda", "/ˈpæn.də/", "Gấu yêu", "gau_yeu", 4),
    (4, "/static/figma_assets/art/chim_bay.svg", "Chim bay", "bird", "/bɜːrd/", "Chim bay", "chim_bay", 5),
    (4, "/static/figma_assets/art/ech.svg", "Ếch xanh", "frog", "/frɒɡ/", "Con ếch", "ech", 6),
    (4, "/static/figma_assets/art/ngua.svg", "Ngựa con", "horse", "/hɔːrs/", "Chú ngựa nhỏ", "ngua", 7),
    # Cat 5 PNG
    (5, "/uploads/images/png_2_f5b863cb.png", "Gấu", "bear", "/ber/", "Con gấu", "", 1),
    (5, "/uploads/images/png_3_8865c1c1.png", "Chim", "bird", "/bɜːrd/", "Con chim", "", 2),
    (5, "/uploads/images/png_4_a38dddbd.png", "Mèo", "cat", "/kæt/", "Con mèo", "", 3),
    (5, "/uploads/images/png_5_d8756d33.png", "Thỏ", "rabbit", "/ˈræb.ɪt/", "Con thỏ", "", 4),
    (5, "/uploads/images/png_6_98c5ff71.png", "Voi", "elephant", "/ˈel.ɪ.fənt/", "Con voi", "", 5),
    (5, "/uploads/images/png_7_fd552115.png", "Sư tử", "lion", "/ˈlaɪ.ən/", "Con sư tử", "", 6),
    (5, "/uploads/images/png_8_5535adc3.png", "Sóc", "squirrel", "/ˈskwɜːr.əl/", "Con sóc", "", 7),
    (5, "/uploads/images/png_9_f34f37fc.png", "Gấu con", "teddy bear", "/ˈted.i ber/", "Gấu bông nhỏ", "", 8),
    (5, "/uploads/images/png_10_df051341.png", "Cú mèo", "owl", "/aʊl/", "Chim cú mèo", "", 9),
    # Cat 6 SVG
    (6, "/uploads/images/svg_2_d0fdb466.svg", "Gấu", "bear", "/ber/", "Con gấu", "", 1),
    (6, "/uploads/images/svg_3_7a887387.svg", "Chim", "bird", "/bɜːrd/", "Con chim", "", 2),
    (6, "/uploads/images/svg_4_5882fea2.svg", "Mèo", "cat", "/kæt/", "Con mèo", "", 3),
    (6, "/uploads/images/svg_5_85292bda.svg", "Thỏ", "rabbit", "/ˈræb.ɪt/", "Con thỏ", "", 4),
    (6, "/uploads/images/svg_6_501e59ff.svg", "Voi", "elephant", "/ˈel.ɪ.fənt/", "Con voi", "", 5),
    (6, "/uploads/images/svg_7_932d6a45.svg", "Sư tử", "lion", "/ˈlaɪ.ən/", "Con sư tử", "", 6),
    (6, "/uploads/images/svg_8_31f19b48.svg", "Sóc", "squirrel", "/ˈskwɜːr.əl/", "Con sóc", "", 7),
    (6, "/uploads/images/svg_9_b18ba7b6.svg", "Gấu con", "teddy bear", "/ˈted.i ber/", "Gấu bông nhỏ", "", 8),
    (6, "/uploads/images/svg_10_947b70a7.svg", "Cú mèo", "owl", "/aʊl/", "Chim cú mèo", "", 9),
]

updated = 0
for cid, url, title, word, ipa, vi, art_key, order in SPEC:
    row = cur.execute(
        "SELECT id, vocabulary_id FROM coloring_images WHERE category_id = ? AND line_art_url = ?",
        (cid, url),
    ).fetchone()
    if not row:
        print("MISSING ROW:", cid, url)
        continue
    cur.execute(
        """UPDATE coloring_images
           SET title = ?, art_key = ?, display_order = ?, status = 'published', updated_at = ?
           WHERE id = ?""",
        (title, art_key, order, now, row["id"]),
    )
    if row["vocabulary_id"]:
        cur.execute(
            """UPDATE vocabulary
               SET word = ?, ipa = ?, vietnamese_meaning = ?, display_order = ?, status = 'published', updated_at = ?
               WHERE id = ?""",
            (word, ipa, vi, order, now, row["vocabulary_id"]),
        )
    updated += 1

conn.commit()
print(f"\nUpdated {updated} records.")

print("\n=== CATEGORY COUNTS ===")
for r in cur.execute("""
    SELECT c.id, c.letter, c.name, COUNT(ci.id) as cnt
    FROM categories c
    LEFT JOIN coloring_images ci ON ci.category_id = c.id AND ci.status = 'published'
    GROUP BY c.id
    ORDER BY c.display_order, c.id
"""):
    print(dict(r))

conn.close()
