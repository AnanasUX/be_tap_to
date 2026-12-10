import os
import json
import hmac
import hashlib
import base64
import secrets
import asyncio
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from typing import Optional, List

from fastapi import FastAPI, Request, Response, HTTPException, UploadFile, File, Form, Depends
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import db

db.init_db()

app = FastAPI(title="Color & Learn Platform")

BASE_DIR = os.path.dirname(__file__)
STATIC_DIR = os.path.join(BASE_DIR, "static")
os.makedirs(STATIC_DIR, exist_ok=True)

app.mount("/uploads", StaticFiles(directory=db.UPLOAD_DIR), name="uploads")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

SECRET_KEY = os.environ.get("COLOR_LEARN_SECRET", "color-learn-dev-secret-key-2026")
SESSION_COOKIE = "cl_admin_session"

# Real-time SSE subscribers
sse_subscribers: List[asyncio.Queue] = []


async def broadcast_event(event_type: str, payload: dict = None):
    msg = json.dumps({"type": event_type, "payload": payload or {}, "ts": datetime.utcnow().isoformat()})
    for q in list(sse_subscribers):
        try:
            await q.put(msg)
        except Exception:
            pass


def sign_token(data: dict) -> str:
    raw = base64.urlsafe_b64encode(json.dumps(data).encode()).decode()
    sig = hmac.new(SECRET_KEY.encode(), raw.encode(), hashlib.sha256).hexdigest()
    return f"{raw}.{sig}"


def verify_token(token: str) -> Optional[dict]:
    try:
        raw, sig = token.split(".", 1)
        expected = hmac.new(SECRET_KEY.encode(), raw.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected):
            return None
        data = json.loads(base64.urlsafe_b64decode(raw.encode()).decode())
        if data.get("exp", 0) < datetime.utcnow().timestamp():
            return None
        return data
    except Exception:
        return None


def get_current_admin(request: Request) -> dict:
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    data = verify_token(token)
    if not data:
        raise HTTPException(status_code=401, detail="Session expired or invalid")
    return data


def save_data_url_to_file(data_url: str, subdir: str, prefix: str) -> str:
    if not data_url or not data_url.startswith("data:image/"):
        return ""
    try:
        header, b64 = data_url.split(",", 1)
        ext = "png" if "png" in header else "jpg"
        filename = f"{prefix}_{secrets.token_hex(6)}.{ext}"
        filepath = os.path.join(db.UPLOAD_DIR, subdir, filename)
        with open(filepath, "wb") as f:
            f.write(base64.b64decode(b64))
        return f"/uploads/{subdir}/{filename}"
    except Exception:
        return ""


# ==========================================
# HTML ROUTES
# ==========================================
@app.get("/", response_class=HTMLResponse)
async def serve_user_app():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


@app.get("/admin", response_class=HTMLResponse)
@app.get("/admin/{subpath:path}", response_class=HTMLResponse)
async def serve_admin_app(subpath: str = ""):
    return FileResponse(os.path.join(STATIC_DIR, "admin.html"))


# ==========================================
# SSE REALTIME SYNC
# ==========================================
@app.get("/api/events")
async def sse_events(request: Request):
    queue: asyncio.Queue = asyncio.Queue()
    sse_subscribers.append(queue)

    async def event_generator():
        try:
            yield f"data: {json.dumps({'type': 'connected'})}\n\n"
            while True:
                if await request.is_disconnected():
                    break
                try:
                    msg = await asyncio.wait_for(queue.get(), timeout=20.0)
                    yield f"data: {msg}\n\n"
                except asyncio.TimeoutError:
                    yield ": keepalive\n\n"
        finally:
            if queue in sse_subscribers:
                sse_subscribers.remove(queue)

    return StreamingResponse(event_generator(), media_type="text/event-stream")


# ==========================================
# AUTHENTICATION
# ==========================================
class LoginPayload(BaseModel):
    username: str
    password: str


@app.post("/api/admin/login")
async def admin_login(payload: LoginPayload, response: Response):
    conn = db.get_conn()
    user = conn.execute(
        "SELECT * FROM admin_users WHERE username = ? AND is_active = 1",
        (payload.username.strip(),),
    ).fetchone()
    conn.close()

    if not user or not db.verify_password(payload.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid username or password")

    token = sign_token({
        "id": user["id"],
        "username": user["username"],
        "display_name": user["display_name"],
        "role": user["role"],
        "exp": (datetime.utcnow() + timedelta(hours=24)).timestamp(),
    })
    response.set_cookie(
        key=SESSION_COOKIE,
        value=token,
        httponly=True,
        samesite="lax",
        max_age=86400,
    )
    return {
        "user": {
            "id": user["id"],
            "username": user["username"],
            "display_name": user["display_name"],
            "role": user["role"],
        }
    }


@app.post("/api/admin/logout")
async def admin_logout(response: Response):
    response.delete_cookie(SESSION_COOKIE)
    return {"ok": True}


@app.get("/api/admin/me")
async def admin_me(admin: dict = Depends(get_current_admin)):
    return {"user": admin}


# ==========================================
# PUBLIC USER WEBSITE API
# ==========================================
@app.get("/api/public/data")
async def get_public_data(learner_id: str = ""):
    conn = db.get_conn()
    cats = conn.execute(
        "SELECT * FROM categories WHERE status = 'published' ORDER BY display_order ASC, id ASC"
    ).fetchall()

    vocabs = conn.execute(
        "SELECT * FROM vocabulary WHERE status = 'published' ORDER BY display_order ASC, id ASC"
    ).fetchall()

    images = conn.execute(
        "SELECT * FROM coloring_images WHERE status = 'published' ORDER BY display_order ASC, id ASC"
    ).fetchall()

    progress_map = {}
    if learner_id:
        rows = conn.execute(
            "SELECT * FROM learning_progress WHERE learner_id = ?", (learner_id,)
        ).fetchall()
        for r in rows:
            progress_map[r["image_id"]] = dict(r)

    settings_rows = conn.execute("SELECT key, value FROM system_settings").fetchall()
    settings = {r["key"]: r["value"] for r in settings_rows}
    conn.close()

    vocab_by_id = {v["id"]: dict(v) for v in vocabs}
    images_by_cat = {}
    for img in images:
        v = vocab_by_id.get(img["vocabulary_id"])
        if not v:
            continue
        p = progress_map.get(img["id"], {})
        item = {
            "id": img["id"],
            "vocabulary_id": v["id"],
            "category_id": img["category_id"],
            "title": img["title"],
            "word": v["word"],
            "ipa": v["ipa"],
            "vietnamese_meaning": v["vietnamese_meaning"],
            "audio_url": v["audio_url"],
            "art_key": img["art_key"],
            "line_art_url": img["line_art_url"],
            "preview_url": img["preview_url"],
            "svg_content": img["svg_content"],
            "is_featured_sample": bool(img["is_featured_sample"]),
            "stars": p.get("stars", 0),
            "completed": bool(p.get("completed", 0)),
            "savedDataUrl": p.get("completed_image_url") or None,
            "rawColorLayerUrl": p.get("raw_color_url") or None,
        }
        images_by_cat.setdefault(img["category_id"], []).append(item)

    result_cats = []
    for c in cats:
        items = images_by_cat.get(c["id"], [])
        result_cats.append({
            "id": c["id"],
            "letter": c["letter"],
            "name": c["name"],
            "theme_class": c["theme_class"],
            "letter_color": c["letter_color"],
            "title_color": c["title_color"],
            "mascot_svg": c["mascot_svg"],
            "avatar_url": c["avatar_url"],
            "totalCount": len(items),
            "items": items,
        })

    return {"categories": result_cats, "settings": settings}


class ProgressPayload(BaseModel):
    learner_id: str
    image_id: int
    vocabulary_id: int
    category_id: int
    stars: int = 3
    completed: bool = True
    completed_image_data_url: Optional[str] = None
    raw_color_data_url: Optional[str] = None


@app.post("/api/public/progress")
async def save_public_progress(payload: ProgressPayload):
    now = datetime.utcnow().isoformat()
    completed_url = ""
    raw_url = ""
    if payload.completed_image_data_url:
        completed_url = save_data_url_to_file(payload.completed_image_data_url, "completed", f"done_{payload.image_id}")
    if payload.raw_color_data_url:
        raw_url = save_data_url_to_file(payload.raw_color_data_url, "completed", f"raw_{payload.image_id}")

    conn = db.get_conn()
    existing = conn.execute(
        "SELECT * FROM learning_progress WHERE learner_id = ? AND image_id = ?",
        (payload.learner_id, payload.image_id),
    ).fetchone()

    if existing:
        conn.execute(
            """UPDATE learning_progress
               SET stars = MAX(stars, ?), completed = MAX(completed, ?),
                   completed_image_url = COALESCE(NULLIF(?, ''), completed_image_url),
                   raw_color_url = COALESCE(NULLIF(?, ''), raw_color_url),
                   updated_at = ?
               WHERE id = ?""",
            (payload.stars, 1 if payload.completed else 0, completed_url, raw_url, now, existing["id"]),
        )
    else:
        conn.execute(
            """INSERT INTO learning_progress
               (learner_id, image_id, vocabulary_id, category_id, stars, completed, completed_image_url, raw_color_url, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                payload.learner_id,
                payload.image_id,
                payload.vocabulary_id,
                payload.category_id,
                payload.stars,
                1 if payload.completed else 0,
                completed_url,
                raw_url,
                now,
            ),
        )

    conn.execute(
        """INSERT INTO user_activity (learner_id, action_type, target_type, target_id, detail, created_at)
           VALUES (?, 'completed_coloring', 'coloring_image', ?, ?, ?)""",
        (payload.learner_id, payload.image_id, f"Earned {payload.stars} stars", now),
    )
    conn.commit()
    conn.close()

    await broadcast_event("progress_updated", {"learner_id": payload.learner_id, "image_id": payload.image_id})
    return {"ok": True, "completed_image_url": completed_url}


@app.delete("/api/public/progress/{image_id}")
async def delete_public_progress_item(image_id: int, learner_id: str):
    conn = db.get_conn()
    conn.execute(
        "DELETE FROM learning_progress WHERE learner_id = ? AND image_id = ?",
        (learner_id, image_id),
    )
    conn.commit()
    conn.close()
    await broadcast_event("progress_updated", {"learner_id": learner_id, "image_id": image_id, "reset": True})
    return {"ok": True}


@app.delete("/api/public/progress")
async def reset_public_progress_category(learner_id: str, category_id: Optional[int] = None):
    conn = db.get_conn()
    if category_id is not None:
        conn.execute(
            "DELETE FROM learning_progress WHERE learner_id = ? AND category_id = ?",
            (learner_id, category_id),
        )
    else:
        conn.execute("DELETE FROM learning_progress WHERE learner_id = ?", (learner_id,))
    conn.commit()
    conn.close()
    await broadcast_event("progress_updated", {"learner_id": learner_id, "category_id": category_id, "reset": True})
    return {"ok": True}


# ==========================================
# ADMIN STATS & DASHBOARD
# ==========================================
@app.get("/api/admin/stats")
async def admin_stats(admin: dict = Depends(get_current_admin)):
    conn = db.get_conn()
    total_categories = conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0]
    total_words = conn.execute("SELECT COUNT(*) FROM vocabulary").fetchone()[0]
    total_images = conn.execute("SELECT COUNT(*) FROM coloring_images").fetchone()[0]
    pending_images = conn.execute("SELECT COUNT(*) FROM coloring_images WHERE status != 'published'").fetchone()[0]
    total_learners = conn.execute("SELECT COUNT(DISTINCT learner_id) FROM learning_progress").fetchone()[0]
    total_completions = conn.execute("SELECT COUNT(*) FROM learning_progress WHERE completed = 1").fetchone()[0]

    # Daily completions (last 7 days)
    daily_rows = conn.execute(
        """SELECT substr(updated_at, 1, 10) as day, COUNT(*) as cnt
           FROM learning_progress
           GROUP BY day ORDER BY day DESC LIMIT 7"""
    ).fetchall()
    daily_chart = [{"day": r["day"], "count": r["cnt"]} for r in reversed(daily_rows)]

    # Top words
    top_words = conn.execute(
        """SELECT v.word, COUNT(lp.id) as cnt
           FROM learning_progress lp
           JOIN vocabulary v ON v.id = lp.vocabulary_id
           GROUP BY lp.vocabulary_id ORDER BY cnt DESC LIMIT 5"""
    ).fetchall()

    # Top categories
    top_cats = conn.execute(
        """SELECT c.letter, c.name, COUNT(lp.id) as cnt
           FROM learning_progress lp
           JOIN categories c ON c.id = lp.category_id
           GROUP BY lp.category_id ORDER BY cnt DESC LIMIT 5"""
    ).fetchall()

    # Recent activity
    recent = conn.execute(
        "SELECT * FROM user_activity ORDER BY id DESC LIMIT 10"
    ).fetchall()

    conn.close()
    return {
        "summary": {
            "total_categories": total_categories,
            "total_words": total_words,
            "total_images": total_images,
            "pending_images": pending_images,
            "total_learners": total_learners,
            "total_completions": total_completions,
        },
        "daily_chart": daily_chart,
        "top_words": [dict(r) for r in top_words],
        "top_categories": [dict(r) for r in top_cats],
        "recent_activity": [dict(r) for r in recent],
    }


# ==========================================
# ADMIN CATEGORIES CRUD
# ==========================================
class CategoryPayload(BaseModel):
    letter: str
    name: str
    theme_class: str = "cat-theme-green"
    letter_color: str = "#5cb80c"
    title_color: str = "#85d124"
    avatar_url: str = ""
    display_order: int = 0
    status: str = "published"


@app.get("/api/admin/categories")
async def admin_list_categories(admin: dict = Depends(get_current_admin)):
    conn = db.get_conn()
    rows = conn.execute(
        """SELECT c.*, COUNT(ci.id) as image_count
           FROM categories c
           LEFT JOIN coloring_images ci ON ci.category_id = c.id
           GROUP BY c.id
           ORDER BY c.display_order ASC, c.id ASC"""
    ).fetchall()
    conn.close()
    return {"categories": [dict(r) for r in rows]}


@app.post("/api/admin/categories")
async def admin_create_category(payload: CategoryPayload, admin: dict = Depends(get_current_admin)):
    now = datetime.utcnow().isoformat()
    conn = db.get_conn()
    cur = conn.execute(
        """INSERT INTO categories (letter, name, theme_class, letter_color, title_color, avatar_url, display_order, status, created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (payload.letter.upper()[:2], payload.name.strip(), payload.theme_class, payload.letter_color, payload.title_color, payload.avatar_url, payload.display_order, payload.status, now, now),
    )
    cid = cur.lastrowid
    conn.execute(
        "INSERT INTO user_activity (learner_id, action_type, target_type, target_id, detail, created_at) VALUES (?, 'admin_create', 'category', ?, ?, ?)",
        (admin["username"], cid, f"Created category {payload.letter.upper()}", now),
    )
    conn.commit()
    conn.close()
    await broadcast_event("content_updated", {"entity": "category", "id": cid})
    return {"id": cid}


@app.put("/api/admin/categories/{cid}")
async def admin_update_category(cid: int, payload: CategoryPayload, admin: dict = Depends(get_current_admin)):
    now = datetime.utcnow().isoformat()
    conn = db.get_conn()
    conn.execute(
        """UPDATE categories
           SET letter=?, name=?, theme_class=?, letter_color=?, title_color=?, avatar_url=?, display_order=?, status=?, updated_at=?
           WHERE id=?""",
        (payload.letter.upper()[:2], payload.name.strip(), payload.theme_class, payload.letter_color, payload.title_color, payload.avatar_url, payload.display_order, payload.status, now, cid),
    )
    conn.commit()
    conn.close()
    await broadcast_event("content_updated", {"entity": "category", "id": cid})
    return {"ok": True}


@app.delete("/api/admin/categories/{cid}")
async def admin_delete_category(cid: int, admin: dict = Depends(get_current_admin)):
    conn = db.get_conn()
    conn.execute("DELETE FROM categories WHERE id = ?", (cid,))
    conn.commit()
    conn.close()
    await broadcast_event("content_updated", {"entity": "category", "id": cid})
    return {"ok": True}


# ==========================================
# ADMIN VOCABULARY CRUD
# ==========================================
class VocabPayload(BaseModel):
    category_id: int
    word: str
    ipa: str = ""
    vietnamese_meaning: str = ""
    description: str = ""
    thumbnail_url: str = ""
    audio_url: str = ""
    display_order: int = 0
    status: str = "published"


@app.get("/api/admin/vocabulary")
async def admin_list_vocab(admin: dict = Depends(get_current_admin)):
    conn = db.get_conn()
    rows = conn.execute(
        """SELECT v.*, c.letter as category_letter, c.name as category_name
           FROM vocabulary v
           JOIN categories c ON c.id = v.category_id
           ORDER BY v.display_order ASC, v.id DESC"""
    ).fetchall()
    conn.close()
    return {"vocabulary": [dict(r) for r in rows]}


@app.post("/api/admin/vocabulary")
async def admin_create_vocab(payload: VocabPayload, admin: dict = Depends(get_current_admin)):
    now = datetime.utcnow().isoformat()
    conn = db.get_conn()
    cur = conn.execute(
        """INSERT INTO vocabulary (category_id, word, ipa, vietnamese_meaning, description, thumbnail_url, audio_url, display_order, status, created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (payload.category_id, payload.word.strip(), payload.ipa.strip(), payload.vietnamese_meaning.strip(), payload.description, payload.thumbnail_url, payload.audio_url, payload.display_order, payload.status, now, now),
    )
    vid = cur.lastrowid
    conn.execute(
        "INSERT INTO user_activity (learner_id, action_type, target_type, target_id, detail, created_at) VALUES (?, 'admin_create', 'vocabulary', ?, ?, ?)",
        (admin["username"], vid, f"Added word '{payload.word.strip()}'", now),
    )
    conn.commit()
    conn.close()
    await broadcast_event("content_updated", {"entity": "vocabulary", "id": vid})
    return {"id": vid}


@app.put("/api/admin/vocabulary/{vid}")
async def admin_update_vocab(vid: int, payload: VocabPayload, admin: dict = Depends(get_current_admin)):
    now = datetime.utcnow().isoformat()
    conn = db.get_conn()
    conn.execute(
        """UPDATE vocabulary
           SET category_id=?, word=?, ipa=?, vietnamese_meaning=?, description=?, thumbnail_url=?, audio_url=?, display_order=?, status=?, updated_at=?
           WHERE id=?""",
        (payload.category_id, payload.word.strip(), payload.ipa.strip(), payload.vietnamese_meaning.strip(), payload.description, payload.thumbnail_url, payload.audio_url, payload.display_order, payload.status, now, vid),
    )
    conn.commit()
    conn.close()
    await broadcast_event("content_updated", {"entity": "vocabulary", "id": vid})
    return {"ok": True}


@app.delete("/api/admin/vocabulary/{vid}")
async def admin_delete_vocab(vid: int, admin: dict = Depends(get_current_admin)):
    conn = db.get_conn()
    conn.execute("DELETE FROM vocabulary WHERE id = ?", (vid,))
    conn.commit()
    conn.close()
    await broadcast_event("content_updated", {"entity": "vocabulary", "id": vid})
    return {"ok": True}


# ==========================================
# ADMIN COLORING IMAGES CRUD & VALIDATION
# ==========================================
class ImagePayload(BaseModel):
    vocabulary_id: int
    category_id: int
    title: str
    art_key: str = ""
    line_art_url: str = ""
    preview_url: str = ""
    svg_content: str = ""
    regions_json: str = "[]"
    default_colors_json: str = "{}"
    display_order: int = 0
    status: str = "draft"


@app.get("/api/admin/images")
async def admin_list_images(admin: dict = Depends(get_current_admin)):
    conn = db.get_conn()
    rows = conn.execute(
        """SELECT ci.*, v.word as vocab_word, c.letter as category_letter
           FROM coloring_images ci
           JOIN vocabulary v ON v.id = ci.vocabulary_id
           JOIN categories c ON c.id = ci.category_id
           ORDER BY ci.display_order ASC, ci.id DESC"""
    ).fetchall()
    conn.close()
    return {"images": [dict(r) for r in rows]}


@app.post("/api/admin/images")
async def admin_create_image(payload: ImagePayload, admin: dict = Depends(get_current_admin)):
    now = datetime.utcnow().isoformat()
    conn = db.get_conn()
    cur = conn.execute(
        """INSERT INTO coloring_images (vocabulary_id, category_id, title, art_key, line_art_url, preview_url, svg_content, regions_json, default_colors_json, display_order, status, created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (payload.vocabulary_id, payload.category_id, payload.title.strip(), payload.art_key, payload.line_art_url, payload.preview_url, payload.svg_content, payload.regions_json, payload.default_colors_json, payload.display_order, payload.status, now, now),
    )
    iid = cur.lastrowid
    conn.execute(
        "INSERT INTO user_activity (learner_id, action_type, target_type, target_id, detail, created_at) VALUES (?, 'admin_create', 'coloring_image', ?, ?, ?)",
        (admin["username"], iid, f"Created image '{payload.title.strip()}'", now),
    )
    conn.commit()
    conn.close()
    await broadcast_event("content_updated", {"entity": "coloring_image", "id": iid})
    return {"id": iid}


@app.put("/api/admin/images/{iid}")
async def admin_update_image(iid: int, payload: ImagePayload, admin: dict = Depends(get_current_admin)):
    now = datetime.utcnow().isoformat()
    conn = db.get_conn()
    conn.execute(
        """UPDATE coloring_images
           SET vocabulary_id=?, category_id=?, title=?, art_key=?, line_art_url=?, preview_url=?, svg_content=?, regions_json=?, default_colors_json=?, display_order=?, status=?, updated_at=?
           WHERE id=?""",
        (payload.vocabulary_id, payload.category_id, payload.title.strip(), payload.art_key, payload.line_art_url, payload.preview_url, payload.svg_content, payload.regions_json, payload.default_colors_json, payload.display_order, payload.status, now, iid),
    )
    conn.commit()
    conn.close()
    await broadcast_event("content_updated", {"entity": "coloring_image", "id": iid})
    return {"ok": True}


@app.delete("/api/admin/images/{iid}")
async def admin_delete_image(iid: int, admin: dict = Depends(get_current_admin)):
    conn = db.get_conn()
    conn.execute("DELETE FROM coloring_images WHERE id = ?", (iid,))
    conn.commit()
    conn.close()
    await broadcast_event("content_updated", {"entity": "coloring_image", "id": iid})
    return {"ok": True}


def validate_image_record(img: dict) -> dict:
    errors = []
    warnings = []
    has_artwork = bool(img["art_key"] or img["line_art_url"] or img["svg_content"])
    if not has_artwork:
        errors.append("Missing black-and-white line art (upload SVG/PNG/JPG or select built-in art).")
    if not img["title"]:
        errors.append("Image title is required.")
    if img["svg_content"]:
        try:
            ET.fromstring(img["svg_content"])
        except ET.ParseError as e:
            errors.append(f"Invalid SVG XML: {e}")
    if not img["preview_url"] and not img["is_featured_sample"]:
        warnings.append("No colored preview thumbnail set (will auto-generate from line art).")
    return {"valid": len(errors) == 0, "errors": errors, "warnings": warnings}


@app.post("/api/admin/images/{iid}/validate")
async def admin_validate_image(iid: int, admin: dict = Depends(get_current_admin)):
    conn = db.get_conn()
    img = conn.execute("SELECT * FROM coloring_images WHERE id = ?", (iid,)).fetchone()
    conn.close()
    if not img:
        raise HTTPException(status_code=404, detail="Image not found")
    return validate_image_record(dict(img))


@app.post("/api/admin/images/{iid}/publish")
async def admin_publish_image(iid: int, admin: dict = Depends(get_current_admin)):
    conn = db.get_conn()
    img = conn.execute("SELECT * FROM coloring_images WHERE id = ?", (iid,)).fetchone()
    if not img:
        conn.close()
        raise HTTPException(status_code=404, detail="Image not found")
    validation = validate_image_record(dict(img))
    if not validation["valid"]:
        conn.close()
        raise HTTPException(status_code=400, detail={"message": "Validation failed", "errors": validation["errors"]})

    now = datetime.utcnow().isoformat()
    conn.execute("UPDATE coloring_images SET status = 'published', updated_at = ? WHERE id = ?", (now, iid))
    conn.execute(
        "INSERT INTO user_activity (learner_id, action_type, target_type, target_id, detail, created_at) VALUES (?, 'admin_publish', 'coloring_image', ?, ?, ?)",
        (admin["username"], iid, f"Published '{img['title']}'", now),
    )
    conn.commit()
    conn.close()
    await broadcast_event("content_updated", {"entity": "coloring_image", "id": iid, "status": "published"})
    return {"ok": True, "validation": validation}


@app.post("/api/admin/images/{iid}/unpublish")
async def admin_unpublish_image(iid: int, admin: dict = Depends(get_current_admin)):
    now = datetime.utcnow().isoformat()
    conn = db.get_conn()
    conn.execute("UPDATE coloring_images SET status = 'hidden', updated_at = ? WHERE id = ?", (now, iid))
    conn.commit()
    conn.close()
    await broadcast_event("content_updated", {"entity": "coloring_image", "id": iid, "status": "hidden"})
    return {"ok": True}


# ==========================================
# ADMIN MEDIA LIBRARY (UPLOAD & MANAGE)
# ==========================================
ALLOWED_IMAGE_EXTS = {".svg", ".png", ".jpg", ".jpeg", ".webp"}
ALLOWED_AUDIO_EXTS = {".mp3", ".wav", ".ogg", ".m4a"}
MAX_FILE_BYTES = 5 * 1024 * 1024  # 5MB


@app.get("/api/admin/media")
async def admin_list_media(admin: dict = Depends(get_current_admin)):
    conn = db.get_conn()
    rows = conn.execute("SELECT * FROM media_assets ORDER BY id DESC").fetchall()
    conn.close()
    return {"media": [dict(r) for r in rows]}


@app.post("/api/admin/media/upload")
async def admin_upload_media(file: UploadFile = File(...), admin: dict = Depends(get_current_admin)):
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext in ALLOWED_IMAGE_EXTS:
        file_type = "image"
        subdir = "images"
    elif ext in ALLOWED_AUDIO_EXTS:
        file_type = "audio"
        subdir = "audio"
    else:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {ext}")

    content = await file.read()
    if len(content) > MAX_FILE_BYTES:
        raise HTTPException(status_code=400, detail="File exceeds 5MB limit")

    svg_text = ""
    if ext == ".svg":
        try:
            svg_text = content.decode("utf-8")
            ET.fromstring(svg_text)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Invalid SVG file: {e}")

    safe_name = f"{secrets.token_hex(8)}{ext}"
    filepath = os.path.join(db.UPLOAD_DIR, subdir, safe_name)
    with open(filepath, "wb") as f:
        f.write(content)

    url = f"/uploads/{subdir}/{safe_name}"
    now = datetime.utcnow().isoformat()
    conn = db.get_conn()
    cur = conn.execute(
        """INSERT INTO media_assets (filename, original_name, file_type, mime_type, file_size, url, uploaded_by, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (safe_name, file.filename, file_type, file.content_type or "application/octet-stream", len(content), url, admin["username"], now),
    )
    mid = cur.lastrowid
    conn.commit()
    conn.close()
    return {"id": mid, "url": url, "file_type": file_type, "svg_content": svg_text}


@app.delete("/api/admin/media/{mid}")
async def admin_delete_media(mid: int, admin: dict = Depends(get_current_admin)):
    conn = db.get_conn()
    asset = conn.execute("SELECT * FROM media_assets WHERE id = ?", (mid,)).fetchone()
    if not asset:
        conn.close()
        raise HTTPException(status_code=404, detail="Media not found")
    conn.execute("DELETE FROM media_assets WHERE id = ?", (mid,))
    conn.commit()
    conn.close()
    return {"ok": True}


# ==========================================
# ADMIN PROGRESS & SETTINGS
# ==========================================
@app.get("/api/admin/progress")
async def admin_list_progress(admin: dict = Depends(get_current_admin)):
    conn = db.get_conn()
    rows = conn.execute(
        """SELECT lp.*, v.word, c.letter, ci.title as image_title
           FROM learning_progress lp
           JOIN vocabulary v ON v.id = lp.vocabulary_id
           JOIN categories c ON c.id = lp.category_id
           JOIN coloring_images ci ON ci.id = lp.image_id
           ORDER BY lp.updated_at DESC"""
    ).fetchall()
    conn.close()
    return {"progress": [dict(r) for r in rows]}


@app.get("/api/admin/settings")
async def admin_get_settings(admin: dict = Depends(get_current_admin)):
    conn = db.get_conn()
    rows = conn.execute("SELECT key, value FROM system_settings").fetchall()
    conn.close()
    return {"settings": {r["key"]: r["value"] for r in rows}}


@app.put("/api/admin/settings")
async def admin_update_settings(payload: dict, admin: dict = Depends(get_current_admin)):
    now = datetime.utcnow().isoformat()
    conn = db.get_conn()
    for k, v in payload.items():
        conn.execute(
            "INSERT OR REPLACE INTO system_settings (key, value, updated_at) VALUES (?, ?, ?)",
            (str(k), str(v), now),
        )
    conn.commit()
    conn.close()
    await broadcast_event("settings_updated", payload)
    return {"ok": True}
