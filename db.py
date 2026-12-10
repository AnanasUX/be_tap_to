import sqlite3
import os
import hashlib
import secrets
import json
from datetime import datetime, timedelta

DB_PATH = os.path.join(os.path.dirname(__file__), "color_learn.db")
UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(os.path.join(UPLOAD_DIR, "images"), exist_ok=True)
os.makedirs(os.path.join(UPLOAD_DIR, "audio"), exist_ok=True)
os.makedirs(os.path.join(UPLOAD_DIR, "completed"), exist_ok=True)


def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def hash_password(password: str, salt: str = None) -> str:
    if salt is None:
        salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000)
    return f"{salt}${dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt, hex_hash = stored.split("$", 1)
        return hash_password(password, salt) == stored
    except Exception:
        return False


def init_db():
    conn = get_conn()
    cur = conn.cursor()

    cur.executescript("""
    CREATE TABLE IF NOT EXISTS admin_users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        display_name TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'admin',
        is_active INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        letter TEXT NOT NULL,
        name TEXT NOT NULL,
        theme_class TEXT NOT NULL DEFAULT 'cat-theme-green',
        letter_color TEXT NOT NULL DEFAULT '#5cb80c',
        title_color TEXT NOT NULL DEFAULT '#85d124',
        mascot_svg TEXT DEFAULT '',
        avatar_url TEXT DEFAULT '',
        display_order INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'published',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS vocabulary (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category_id INTEGER NOT NULL,
        word TEXT NOT NULL,
        ipa TEXT NOT NULL DEFAULT '',
        vietnamese_meaning TEXT NOT NULL DEFAULT '',
        description TEXT DEFAULT '',
        thumbnail_url TEXT DEFAULT '',
        audio_url TEXT DEFAULT '',
        display_order INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'published',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS coloring_images (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        vocabulary_id INTEGER NOT NULL,
        category_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        art_key TEXT DEFAULT '',
        line_art_url TEXT DEFAULT '',
        preview_url TEXT DEFAULT '',
        svg_content TEXT DEFAULT '',
        regions_json TEXT DEFAULT '[]',
        default_colors_json TEXT DEFAULT '{}',
        is_featured_sample INTEGER NOT NULL DEFAULT 0,
        display_order INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'published',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        FOREIGN KEY (vocabulary_id) REFERENCES vocabulary(id) ON DELETE CASCADE,
        FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS media_assets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        filename TEXT NOT NULL,
        original_name TEXT NOT NULL,
        file_type TEXT NOT NULL,
        mime_type TEXT NOT NULL,
        file_size INTEGER NOT NULL,
        url TEXT NOT NULL,
        uploaded_by TEXT DEFAULT 'admin',
        created_at TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS learning_progress (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        learner_id TEXT NOT NULL,
        image_id INTEGER NOT NULL,
        vocabulary_id INTEGER NOT NULL,
        category_id INTEGER NOT NULL,
        stars INTEGER NOT NULL DEFAULT 0,
        completed INTEGER NOT NULL DEFAULT 0,
        completed_image_url TEXT DEFAULT '',
        raw_color_url TEXT DEFAULT '',
        updated_at TEXT NOT NULL,
        UNIQUE(learner_id, image_id),
        FOREIGN KEY (image_id) REFERENCES coloring_images(id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS coloring_sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        learner_id TEXT NOT NULL,
        image_id INTEGER NOT NULL,
        started_at TEXT NOT NULL,
        ended_at TEXT,
        duration_seconds INTEGER DEFAULT 0
    );

    CREATE TABLE IF NOT EXISTS user_activity (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        learner_id TEXT NOT NULL,
        action_type TEXT NOT NULL,
        target_type TEXT NOT NULL,
        target_id INTEGER,
        detail TEXT DEFAULT '',
        created_at TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS system_settings (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL,
        updated_at TEXT NOT NULL
    );
    """)

    now = datetime.utcnow().isoformat()

    # Seed admin user if empty
    if cur.execute("SELECT COUNT(*) FROM admin_users").fetchone()[0] == 0:
        cur.execute(
            "INSERT INTO admin_users (username, password_hash, display_name, role, created_at) VALUES (?, ?, ?, ?, ?)",
            ("admin", hash_password("admin123"), "Administrator", "admin", now),
        )
        cur.execute(
            "INSERT INTO admin_users (username, password_hash, display_name, role, created_at) VALUES (?, ?, ?, ?, ?)",
            ("editor", hash_password("editor123"), "Content Editor", "editor", now),
        )

    # Seed system settings
    default_settings = {
        "site_title": "Color & Learn - Vocabulary & Coloring Game",
        "default_sound": "true",
        "default_grid": "true",
        "allow_anonymous_learners": "true",
        "max_upload_mb": "5",
    }
    for k, v in default_settings.items():
        cur.execute(
            "INSERT OR IGNORE INTO system_settings (key, value, updated_at) VALUES (?, ?, ?)",
            (k, v, now),
        )

    # Seed categories, vocabulary, and coloring_images matching the Figma Design if empty
    if cur.execute("SELECT COUNT(*) FROM categories").fetchone()[0] == 0:
        cats = [
            ("1", "Động vật", "cat-theme-green", "#22a06b", "#6b3910", "/static/figma_assets/cards_svg/card_1_dong_vat.svg", 1),
            ("2", "Kẹo ngọt", "cat-theme-gold", "#e67e22", "#10426b", "/static/figma_assets/cards_svg/card_2_keo_ngot.svg", 2),
            ("3", "Loài bay", "cat-theme-purple", "#7c3aed", "#146139", "/static/figma_assets/cards_svg/card_3_loai_bay.svg", 3),
            ("4", "Tập tô", "cat-theme-pink", "#ea580c", "#10426b", "/static/figma_assets/cards_svg/card_4_tap_to.svg", 4),
            ("5", "PNG", "cat-theme-blue", "#0284c7", "#10426b", "/static/figma_assets/cards_svg/card_5_png.svg", 5),
            ("6", "SVG", "cat-theme-purple", "#db2777", "#6b3910", "/static/figma_assets/cards_svg/card_6_svg.svg", 6),
        ]
        cat_ids = {}
        for letter, name, theme, lcol, tcol, avatar, order in cats:
            cur.execute(
                """INSERT INTO categories (letter, name, theme_class, letter_color, title_color, avatar_url, display_order, status, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, 'published', ?, ?)""",
                (letter, name, theme, lcol, tcol, avatar, order, now, now),
            )
            cat_ids[letter] = cur.lastrowid

        vocab_seed = [
            # 1 · Động vật (10 tranh từ Figma 23:10)
            ("1", "Nhím", "hedgehog", "/ˈhedʒ.hɒɡ/", "Con nhím", "nhim", "/static/figma_assets/art/nhim.svg", "", 0, 1),
            ("1", "Gà", "rooster", "/ˈruː.stər/", "Con gà", "ga", "/static/figma_assets/art/ga.svg", "", 0, 2),
            ("1", "Thỏ", "rabbit", "/ˈræb.ɪt/", "Con thỏ", "tho", "/static/figma_assets/art/tho.svg", "", 0, 3),
            ("1", "Vịt", "duck", "/dʌk/", "Con vịt", "vit", "/static/figma_assets/art/vit.svg", "", 0, 4),
            ("1", "Cừu", "sheep", "/ʃiːp/", "Con cừu", "cuu", "/static/figma_assets/art/cuu.svg", "", 0, 5),
            ("1", "Chó", "dog", "/dɒɡ/", "Con chó", "cho", "/static/figma_assets/art/cho.svg", "", 0, 6),
            ("1", "Sói", "wolf", "/wʊlf/", "Con sói", "soi", "/static/figma_assets/art/soi.svg", "", 0, 7),
            ("1", "Rùa", "turtle", "/ˈtɜːr.təl/", "Con rùa", "rua", "/static/figma_assets/art/rua.svg", "", 0, 8),
            ("1", "Hươu", "giraffe", "/dʒəˈræf/", "Hươu cao cổ", "huou", "/static/figma_assets/art/huou.svg", "", 0, 9),
            ("1", "Nai", "deer", "/dɪr/", "Con nai", "nai", "/static/figma_assets/art/nai.svg", "", 0, 10),
            # 2 · Kẹo ngọt (10 tranh từ Component keo_ngot 44:58318)
            ("2", "Kẹo xoắn", "candy", "/ˈkæn.di/", "Kẹo xoắn", "keo_xoan", "/static/figma_assets/art/keo_xoan.svg", "", 0, 1),
            ("2", "Trái cây", "fruit", "/fruːt/", "Trái cây", "trai_cay", "/static/figma_assets/art/trai_cay.svg", "", 0, 2),
            ("2", "Ngựa", "unicorn", "/ˈjuː.nɪ.kɔːrn/", "Ngựa kẹo", "ngua_keo", "/static/figma_assets/art/ngua_keo.svg", "", 0, 3),
            ("2", "Trái tim", "heart", "/hɑːrt/", "Trái tim", "trai_tim", "/static/figma_assets/art/trai_tim.svg", "", 0, 4),
            ("2", "Sao", "star", "/stɑːr/", "Ngôi sao", "sao", "/static/figma_assets/art/sao.svg", "", 0, 5),
            ("2", "Bánh ngọt", "cupcake", "/ˈkʌp.keɪk/", "Bánh ngọt", "banh_ngot", "/static/figma_assets/art/banh_ngot.svg", "", 0, 6),
            ("2", "Kim cương", "diamond", "/ˈdaɪ.mənd/", "Kẹo kim cương", "keo_kim_cuong", "/static/figma_assets/art/keo_kim_cuong.svg", "", 0, 7),
            ("2", "Vương miện", "crown", "/kraʊn/", "Vương miện kẹo", "vuong_mien", "/static/figma_assets/art/vuong_mien.svg", "", 0, 8),
            ("2", "Vỏ sò", "seashell", "/ˈsiː.ʃel/", "Vỏ sò ngọt", "vo_so", "/static/figma_assets/art/vo_so.svg", "", 0, 9),
            ("2", "Cây kem", "cotton candy", "/ˈkɒt.ən ˈkæn.di/", "Kẹo bông gòn", "cay_kem", "/static/figma_assets/art/cay_kem.svg", "", 0, 10),
            # 3 · Loài bay (10 tranh từ Component con_chim 44:58657)
            ("3", "Chim bay", "bird", "/bɜːrd/", "Chim bay", "chim_bay", "/static/figma_assets/art/chim_bay.svg", "", 0, 1),
            ("3", "Chim sẻ", "sparrow", "/ˈsper.oʊ/", "Chim sẻ", "bay_01", "/static/figma_assets/art/bay_01.svg", "", 0, 2),
            ("3", "Toucan", "toucan", "/ˈtuː.kæn/", "Chim Toucan", "bay_02", "/static/figma_assets/art/bay_02.svg", "", 0, 3),
            ("3", "Chim én", "swallow", "/ˈswɒl.oʊ/", "Chim én", "bay_03", "/static/figma_assets/art/bay_03.svg", "", 0, 4),
            ("3", "Chim non", "chick", "/tʃɪk/", "Chim non", "bay_04", "/static/figma_assets/art/bay_04.svg", "", 0, 5),
            ("3", "Trứng chim", "egg", "/eɡ/", "Trứng chim", "bay_05", "/static/figma_assets/art/bay_05.svg", "", 0, 6),
            ("3", "Tổ chim", "nest", "/nest/", "Tổ chim", "bay_06", "/static/figma_assets/art/bay_06.svg", "", 0, 7),
            ("3", "Quạ đen", "crow", "/kroʊ/", "Con quạ", "bay_07", "/static/figma_assets/art/bay_07.svg", "", 0, 8),
            ("3", "Bồ nông", "pelican", "/ˈpel.ɪ.kən/", "Chim bồ nông", "bay_08", "/static/figma_assets/art/bay_08.svg", "", 0, 9),
            ("3", "Hồng hạc", "flamingo", "/fləˈmɪŋ.ɡoʊ/", "Chim hồng hạc", "bay_09", "/static/figma_assets/art/bay_09.svg", "", 0, 10),
            ("3", "Cú mèo", "owl", "/aʊl/", "Chim cú mèo", "bay_10", "/static/figma_assets/art/bay_10.svg", "", 0, 11),
            # 4 · Tập tô (6 tranh nền thơ + Khủng long mẫu bảng gỗ Figma)
            ("4", "Khủng long", "dinosaur", "/ˈdaɪ.nə.sɔːr/", "Chú khủng long", "dino", "/static/figma_assets/art/dino.svg", "/static/figma_assets/art/dino_colored.svg", 1, 1),
            ("4", "Gấu", "bear", "/ber/", "Con gấu", "gau", "/static/figma_assets/art/gau.svg", "", 0, 2),
            ("4", "Hươu", "deer", "/dɪr/", "Hươu bên hoa", "huou_canh", "/static/figma_assets/art/huou_canh.svg", "", 0, 3),
            ("4", "Gấu yêu", "lovely bear", "/ˈlʌv.li ber/", "Gấu yêu", "gau_yeu", "/static/figma_assets/art/gau_yeu.svg", "", 0, 4),
            ("4", "Chim bay", "bird", "/bɜːrd/", "Chim bay", "chim_bay", "/static/figma_assets/art/chim_bay.svg", "", 0, 5),
            ("4", "Ếch", "frog", "/frɒɡ/", "Con ếch", "ech", "/static/figma_assets/art/ech.svg", "", 0, 6),
            ("4", "Ngựa", "horse", "/hɔːrs/", "Con ngựa", "ngua", "/static/figma_assets/art/ngua.svg", "", 0, 7),
            # 5 · PNG (9 tranh PNG)
            ("5", "PNG #2", "PNG #2", "", "Tranh PNG số 2", "", "/uploads/images/png_2_f5b863cb.png", "", 0, 1),
            ("5", "PNG #3", "PNG #3", "", "Tranh PNG số 3", "", "/uploads/images/png_3_8865c1c1.png", "", 0, 2),
            ("5", "PNG #4", "PNG #4", "", "Tranh PNG số 4", "", "/uploads/images/png_4_a38dddbd.png", "", 0, 3),
            ("5", "PNG #5", "PNG #5", "", "Tranh PNG số 5", "", "/uploads/images/png_5_d8756d33.png", "", 0, 4),
            ("5", "PNG #6", "PNG #6", "", "Tranh PNG số 6", "", "/uploads/images/png_6_98c5ff71.png", "", 0, 5),
            ("5", "PNG #7", "PNG #7", "", "Tranh PNG số 7", "", "/uploads/images/png_7_fd552115.png", "", 0, 6),
            ("5", "PNG #8", "PNG #8", "", "Tranh PNG số 8", "", "/uploads/images/png_8_5535adc3.png", "", 0, 7),
            ("5", "PNG #9", "PNG #9", "", "Tranh PNG số 9", "", "/uploads/images/png_9_f34f37fc.png", "", 0, 8),
            ("5", "PNG #10", "PNG #10", "", "Tranh PNG số 10", "", "/uploads/images/png_10_df051341.png", "", 0, 9),
            # 6 · SVG (9 tranh SVG)
            ("6", "SVG #2", "SVG #2", "", "Tranh SVG số 2", "", "/uploads/images/svg_2_d0fdb466.svg", "", 0, 1),
            ("6", "SVG #3", "SVG #3", "", "Tranh SVG số 3", "", "/uploads/images/svg_3_7a887387.svg", "", 0, 2),
            ("6", "SVG #4", "SVG #4", "", "Tranh SVG số 4", "", "/uploads/images/svg_4_5882fea2.svg", "", 0, 3),
            ("6", "SVG #5", "SVG #5", "", "Tranh SVG số 5", "", "/uploads/images/svg_5_85292bda.svg", "", 0, 4),
            ("6", "SVG #6", "SVG #6", "", "Tranh SVG số 6", "", "/uploads/images/svg_6_501e59ff.svg", "", 0, 5),
            ("6", "SVG #7", "SVG #7", "", "Tranh SVG số 7", "", "/uploads/images/svg_7_932d6a45.svg", "", 0, 6),
            ("6", "SVG #8", "SVG #8", "", "Tranh SVG số 8", "", "/uploads/images/svg_8_31f19b48.svg", "", 0, 7),
            ("6", "SVG #9", "SVG #9", "", "Tranh SVG số 9", "", "/uploads/images/svg_9_b18ba7b6.svg", "", 0, 8),
            ("6", "SVG #10", "SVG #10", "", "Tranh SVG số 10", "", "/uploads/images/svg_10_947b70a7.svg", "", 0, 9),
        ]

        for letter, title, word, ipa, vi, art_key, line_url, prev_url, featured, order in vocab_seed:
            cid = cat_ids[letter]
            cur.execute(
                """INSERT INTO vocabulary (category_id, word, ipa, vietnamese_meaning, display_order, status, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, 'published', ?, ?)""",
                (cid, word, ipa, vi, order, now, now),
            )
            vid = cur.lastrowid
            cur.execute(
                """INSERT INTO coloring_images (vocabulary_id, category_id, title, art_key, line_art_url, preview_url, is_featured_sample, display_order, status, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'published', ?, ?)""",
                (vid, cid, title, art_key, line_url, prev_url, featured, order, now, now),
            )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print("Database initialized at", DB_PATH)
