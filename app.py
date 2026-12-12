import json
import os
from functools import wraps
from pathlib import Path
from urllib.parse import urlparse

from flask import (
    Flask,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-in-production")
app.config["SESSION_PERMANENT"] = False

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "portfolio_data.json"
UPLOAD_DIR = BASE_DIR / "static" / "images" / "uploads"
ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}
PROJECT_SECTIONS = ["Photoshop Design", "Website", "Other"]

ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "")
ADMIN_PASSWORD_HASH = os.environ.get("ADMIN_PASSWORD_HASH", "")

DEFAULT_DATA = {
    "home": {
        "greeting": "Hello!",
        "headline": "JOVI HERNANDO",
        "bio": "I'm Jovi. BSIT Student at FEU Cavite. Welcome to my personal blog",
        "highlights": [],
    },
    "about": {
        "background": (
            "I’m a dedicated and practical IT student from Cavite, Philippines, "
            "balancing my academic journey with hands-on technical work and creative "
            "projects. I approach problem-solving with an analytical, methodical "
            "mindset—whether that means debugging code line-by-line, troubleshooting "
            "system hardware, or optimizing digital workflows. Outside of tech, I enjoy "
            "dynamic creative pursuits like multimedia editing and canvas painting, as "
            "well as staying physically active through strength training and sports."
        ),
        "interests": [
            "Technical & Software Development: Passionate about software application development, system architecture, database management, and UI/UX design.",
            "Creative & Multimedia: Video editing, visual graphic design, and artistic projects.",
            "Fitness & Athletics: Dedicated to structured strength training and competitive sports.",
            "Career Path: Aiming to excel as a well-rounded IT professional—combining back-end logic, database structures, and intuitive front-end design to build efficient, real-world tech solutions.",
        ],
        "college": [
            "FEU Cavite - 2025 - Onwards",
            "CvSU - 2024-2025",
        ],
        "high_school": [
            "SASM - 2022-2024 SHS (STEM Strand)",
            "MNM - 2018-2022 JHS",
        ],
        "goals": [
            "Short-Term: Successfully build robust software projects, master core computer science and IT concepts, and maintain high academic performance while managing employment responsibilities.",
            "Long-Term: Launch an impactful career in the IT industry as a software/systems engineer or developer, continuously expand my technical skillset, and bridge technical systems with creative graphic design.",
        ],
    },
    "skills": {
        "technical": [
            "Software & Application Development: Desktop application development (Windows Forms), full-stack web development, and object-oriented programming (OOP) principles.",
            "Database & Data Management: Database design, relational schema structuring, and SQL query writing using MySQL/MariaDB.",
            "Systems & Networking: Network infrastructure fundamentals, hardware troubleshooting, system POST debugging, and custom PC building.",
            "UI/UX & Graphic Design: User interface layout, coffee-toned/modern color palette design, and visual graphic composition.",
        ],
        "soft": [
            "Methodical Problem-Solving: Systematic, line-by-line code tracing and analytical system troubleshooting.",
            "Time Management & Adaptability: Proven ability to balance employment responsibilities as a working student alongside academic deadlines.",
            "Communication & Collaboration: Collaborative project experience across team settings and academic technical presentations.",
            "Self-Motivation & Independence: Proactive, hands-on learner comfortable independently troubleshooting technical challenges.",
        ],
        "languages_tools": [
            "Languages: C#, PHP, Python, SQL, HTML5.",
            "Design & Multimedia Tools: Adobe Photoshop (NC III Certified), CapCut, and Adobe Animate.",
            "Developer Tools & IDEs: Visual Studio, VS Code, Git, MySQL Workbench, XAMPP / MariaDB.",
        ],
    },
    "projects": [
        {
            "id": "inventory-db",
            "title": "Business Inventory Database Website",
            "section": "Website",
            "description": "A full-stack stock management web app built with PHP, MySQL, XAMPP, and VS Code.",
            "link": "",
            "image": "images/inventory.png",
            "preview_modal": "inventoryModal",
        },
        {
            "id": "cafe-site",
            "title": "Business Website",
            "section": "Website",
            "description": "A responsive cafe landing page designed using HTML, CSS, and VS Code.",
            "link": "https://jovihernando.github.io/ITC_Website/",
            "image": "images/cafe.png",
            "preview_modal": "",
        },
        {
            "id": "daily-brew-logo",
            "title": "Website’s Logo",
            "section": "Photoshop Design",
            "description": "A custom coffee-themed visual brand emblem designed using Adobe Photoshop.",
            "link": "",
            "image": "images/logo.png",
            "preview_modal": "logoModal",
        },
    ],
    "achievements": [
        {
            "title": "TESDA National Certificate III (NC III)",
            "description": "Official national certification in Visual Graphic Design verifying core UI/UX and graphic design competencies issued by TESDA.",
        },
        {
            "title": "Tech Webinar Certificate",
            "description": "Webinar certificate on game development tools and engines earned from Xinyx Design.",
        },
    ],
    "contact": {
        "email": "jovihernan23do@gmail.com",
        "address": "135 Simeon Vida St. Panungyan, Mendez, Cavite",
        "maps_url": "https://maps.app.goo.gl/qbnRKExiKmM24aQn8",
        "phone": "09271172470",
        "github_label": "Jovi Hernando",
        "github_url": "https://github.com/jovihernando",
    },
}


def _deep_copy_defaults():
    return json.loads(json.dumps(DEFAULT_DATA))


def normalize_section(raw_section):
    cleaned = (raw_section or "").strip()
    for sec in PROJECT_SECTIONS:
        if cleaned.lower() == sec.lower():
            return sec
    return cleaned or "Other"


def load_data():
    if not DATA_FILE.exists():
        fresh = _deep_copy_defaults()
        save_data(fresh)
        return fresh

    with DATA_FILE.open("r", encoding="utf-8") as f:
        data = json.load(f)

    defaults = _deep_copy_defaults()
    for section, values in defaults.items():
        if section not in data:
            data[section] = values
        elif isinstance(values, dict) and isinstance(data[section], dict):
            for k, v in values.items():
                data[section].setdefault(k, v)

    for proj in data.get("projects", []):
        if isinstance(proj, dict):
            proj["section"] = normalize_section(proj.get("section"))

    return data


def save_data(data):
    DATA_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")


def parse_lines(raw_text):
    return [line.strip() for line in raw_text.splitlines() if line.strip()]


def is_safe_http_url(url):
    if not url:
        return False
    try:
        parsed = urlparse(url.strip())
        return parsed.scheme in ("http", "https") and bool(parsed.netloc)
    except ValueError:
        return False


def save_uploaded_project_image(file_storage):
    if not file_storage or not file_storage.filename:
        return "", None

    original_name = secure_filename(file_storage.filename)
    if "." not in original_name:
        return "", "Uploaded image must have a valid file extension (png, jpg, jpeg, webp, gif)."

    ext = original_name.rsplit(".", 1)[1].lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        return "", "Unsupported image format. Use PNG, JPG, JPEG, WEBP, or GIF."

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    unique_name = f"{os.urandom(4).hex()}_{original_name}"
    destination = UPLOAD_DIR / unique_name
    file_storage.save(destination)
    return f"images/uploads/{unique_name}", None


def admin_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if not session.get("is_admin"):
            flash("Please log in with your admin account first.", "error")
            return redirect(url_for("admin_page", next=request.path))
        return view_func(*args, **kwargs)

    return wrapped


@app.context_processor
def inject_globals():
    return {
        "is_admin": bool(session.get("is_admin")),
        "project_sections": PROJECT_SECTIONS,
    }


@app.route("/")
def home():
    data = load_data()
    return render_template("index.html", page="home", home_info=data["home"])


@app.route("/about")
def about():
    data = load_data()
    return render_template("about.html", page="about", about_info=data["about"])


@app.route("/skills")
def skills():
    data = load_data()
    return render_template("skills.html", page="skills", skills_info=data["skills"])


@app.route("/projects")
def projects():
    data = load_data()
    active_sections = list(PROJECT_SECTIONS)
    for proj in data["projects"]:
        sec = normalize_section(proj.get("section"))
        if sec not in active_sections:
            active_sections.append(sec)

    return render_template(
        "projects.html",
        page="projects",
        projects=data["projects"],
        project_sections=active_sections,
        achievements=data["achievements"],
    )


@app.route("/contact")
def contact():
    data = load_data()
    return render_template("contact.html", page="contact", contact_info=data["contact"])


@app.route("/admin", methods=["GET", "POST"])
def admin_page():
    if request.method == "POST" and not session.get("is_admin"):
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if username == ADMIN_USERNAME and check_password_hash(
            ADMIN_PASSWORD_HASH, password
        ):
            session.clear()
            session["is_admin"] = True
            next_url = request.args.get("next") or url_for("admin_page")
            if not next_url.startswith("/"):
                next_url = url_for("admin_page")
            flash("Welcome back! Admin editing mode is active.", "success")
            return redirect(next_url)

        flash("Invalid username or password.", "error")
        return render_template("admin_login.html", page="admin")

    if not session.get("is_admin"):
        return render_template("admin_login.html", page="admin")

    data = load_data()
    return render_template(
        "admin_dashboard.html",
        page="admin",
        home_info=data["home"],
        about_info=data["about"],
        skills_info=data["skills"],
        projects=data["projects"],
        project_sections=PROJECT_SECTIONS,
        achievements=data["achievements"],
        contact_info=data["contact"],
    )


@app.route("/admin/data.json")
@admin_required
def admin_export_json():
    data = load_data()
    return jsonify(data)


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if username == ADMIN_USERNAME and check_password_hash(
            ADMIN_PASSWORD_HASH, password
        ):
            session.clear()
            session["is_admin"] = True
            next_url = request.args.get("next") or url_for("admin_page")
            if not next_url.startswith("/"):
                next_url = url_for("admin_page")
            flash("Welcome back! Admin editing mode is active.", "success")
            return redirect(next_url)
        flash("Invalid username or password.", "error")
        return render_template("admin_login.html", page="admin")

    return redirect(url_for("admin_page", next=request.args.get("next")))


@app.route("/admin/logout", methods=["POST"])
@admin_required
def admin_logout():
    session.clear()
    flash("You have logged out of admin mode.", "info")
    return redirect(url_for("admin_page"))


@app.route("/admin/home", methods=["POST"])
@admin_required
def update_home():
    data = load_data()
    data["home"] = {
        "greeting": request.form.get("greeting", "").strip(),
        "headline": request.form.get("headline", "").strip(),
        "bio": request.form.get("bio", "").strip(),
        "highlights": parse_lines(request.form.get("highlights", "")),
    }
    save_data(data)
    flash("Home page updated.", "success")
    return redirect(url_for("admin_page"))


@app.route("/admin/about", methods=["POST"])
@admin_required
def update_about():
    data = load_data()
    data["about"] = {
        "background": request.form.get("background", "").strip(),
        "interests": parse_lines(request.form.get("interests", "")),
        "college": parse_lines(request.form.get("college", "")),
        "high_school": parse_lines(request.form.get("high_school", "")),
        "goals": parse_lines(request.form.get("goals", "")),
    }
    save_data(data)
    flash("About page updated.", "success")
    return redirect(url_for("admin_page"))


@app.route("/admin/skills", methods=["POST"])
@admin_required
def update_skills():
    data = load_data()
    data["skills"] = {
        "technical": parse_lines(request.form.get("technical", "")),
        "soft": parse_lines(request.form.get("soft", "")),
        "languages_tools": parse_lines(request.form.get("languages_tools", "")),
    }
    save_data(data)
    flash("Skills page updated.", "success")
    return redirect(url_for("admin_page"))


@app.route("/admin/contact", methods=["POST"])
@admin_required
def update_contact():
    maps_url = request.form.get("maps_url", "").strip()
    github_url = request.form.get("github_url", "").strip()
    if not is_safe_http_url(maps_url) or not is_safe_http_url(github_url):
        flash("Maps and GitHub links must start with http:// or https://.", "error")
        return redirect(url_for("admin_page"))

    data = load_data()
    data["contact"] = {
        "email": request.form.get("email", "").strip(),
        "address": request.form.get("address", "").strip(),
        "maps_url": maps_url,
        "phone": request.form.get("phone", "").strip(),
        "github_label": request.form.get("github_label", "").strip(),
        "github_url": github_url,
    }
    save_data(data)
    flash("Contact page updated.", "success")
    return redirect(url_for("admin_page"))


@app.route("/admin/projects/add", methods=["POST"])
@admin_required
def add_project():
    title = request.form.get("title", "").strip()
    section = normalize_section(request.form.get("section"))
    description = request.form.get("description", "").strip()
    link = request.form.get("link", "").strip()

    if not title or not description:
        flash("Project title and description are required.", "error")
        return redirect(url_for("admin_page"))

    if link and not is_safe_http_url(link):
        flash("Project link must start with http:// or https://.", "error")
        return redirect(url_for("admin_page"))

    uploaded_file = request.files.get("image_file")
    image, upload_error = save_uploaded_project_image(uploaded_file)
    if upload_error:
        flash(upload_error, "error")
        return redirect(url_for("admin_page"))

    data = load_data()
    proj_id = f"proj-{len(data['projects']) + 1}-{os.urandom(3).hex()}"
    data["projects"].append(
        {
            "id": proj_id,
            "title": title,
            "section": section,
            "description": description,
            "link": link,
            "image": image,
            "preview_modal": "",
        }
    )
    save_data(data)
    flash("New project added.", "success")
    return redirect(url_for("admin_page"))


@app.route("/admin/projects/<proj_id>/edit", methods=["POST"])
@admin_required
def edit_project(proj_id):
    title = request.form.get("title", "").strip()
    section = normalize_section(request.form.get("section"))
    description = request.form.get("description", "").strip()
    link = request.form.get("link", "").strip()
    redirect_target = request.form.get("next", "projects")

    fallback_url = (
        url_for("projects") if redirect_target == "projects" else url_for("admin_page")
    )

    if not title or not description:
        flash("Project title and description are required.", "error")
        return redirect(fallback_url)

    if link and not is_safe_http_url(link):
        flash("Project link must start with http:// or https://.", "error")
        return redirect(fallback_url)

    data = load_data()
    target_project = next((p for p in data["projects"] if p.get("id") == proj_id), None)
    if not target_project:
        flash("Project not found.", "error")
        return redirect(fallback_url)

    uploaded_file = request.files.get("image_file")
    if uploaded_file and uploaded_file.filename:
        new_image, upload_error = save_uploaded_project_image(uploaded_file)
        if upload_error:
            flash(upload_error, "error")
            return redirect(fallback_url)
        target_project["image"] = new_image

    target_project["title"] = title
    target_project["section"] = section
    target_project["description"] = description
    target_project["link"] = link
    save_data(data)
    flash("Project updated.", "success")
    return redirect(fallback_url)


@app.route("/admin/projects/reorder", methods=["POST"])
@admin_required
def reorder_projects():
    payload = request.get_json(silent=True) or {}
    ordered_ids = payload.get("order")
    if not isinstance(ordered_ids, list):
        return jsonify({"ok": False, "error": "Invalid order payload."}), 400

    data = load_data()
    projects = data.get("projects", [])
    by_id = {str(p.get("id")): p for p in projects}

    reordered = [by_id[str(pid)] for pid in ordered_ids if str(pid) in by_id]
    seen_ids = {str(p.get("id")) for p in reordered}
    for p in projects:
        if str(p.get("id")) not in seen_ids:
            reordered.append(p)

    data["projects"] = reordered
    save_data(data)
    return jsonify({"ok": True, "order": [p.get("id") for p in reordered]})


@app.route("/admin/projects/<proj_id>/delete", methods=["POST"])
@admin_required
def delete_project(proj_id):
    data = load_data()
    data["projects"] = [p for p in data["projects"] if p.get("id") != proj_id]
    save_data(data)
    flash("Project deleted.", "success")
    return redirect(url_for("admin_page"))


@app.route("/admin/achievements/add", methods=["POST"])
@admin_required
def add_achievement():
    title = request.form.get("title", "").strip()
    description = request.form.get("description", "").strip()
    if not title or not description:
        flash("Achievement title and description are required.", "error")
        return redirect(url_for("admin_page"))

    data = load_data()
    data["achievements"].append({"title": title, "description": description})
    save_data(data)
    flash("Achievement added.", "success")
    return redirect(url_for("admin_page"))


@app.route("/admin/achievements/<int:index>/delete", methods=["POST"])
@admin_required
def delete_achievement(index):
    data = load_data()
    if 0 <= index < len(data["achievements"]):
        data["achievements"].pop(index)
        save_data(data)
        flash("Achievement deleted.", "success")
    return redirect(url_for("admin_page"))


if __name__ == "__main__":
    app.run(debug=True)