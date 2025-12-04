import sys
sys.stdout.reconfigure(encoding="utf-8")

import os
import re
import sys
import subprocess
from functools import wraps
from datetime import datetime

from flask import (
    Flask, render_template, request, jsonify,
    redirect, url_for, session
)

from dotenv import load_dotenv
from pymongo import MongoClient

# Blockchain identity logger
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.abspath(os.path.join(BASE_DIR, ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from backend.blockchain.login_chain import append_identity_record

# Load .env
load_dotenv()

app = Flask(__name__)
app.config["SECRET_KEY"] = "footchain-secret"

# --------------------------------------------------
# MONGO
# --------------------------------------------------
MONGO_URI = os.getenv("MONGO_URI")
mongo_client = MongoClient(MONGO_URI)

# Global identity database (only for login records)
GLOBAL_DB = mongo_client["Footchain_Global"]
login_collection = GLOBAL_DB["identity_logins"]

# --------------------------------------------------
# PATHS
# --------------------------------------------------
BACKEND_DIR = os.path.join(ROOT_DIR, "backend")
COMPANIES_ROOT = os.path.join(BACKEND_DIR, "companies")
QR_SCRIPT = os.path.join(BACKEND_DIR, "scripts", "generate_qr_code.py")

os.makedirs(COMPANIES_ROOT, exist_ok=True)


# --------------------------------------------------
# HELPERS
# --------------------------------------------------
def timestamp():
    return datetime.utcnow().isoformat()


def slugify(name):
    return re.sub(r"[^a-zA-Z0-9]+", "-", name).strip("-").lower()


def init_company_structure(slug):
    """
    This creates the full folder structure for a new company
    and initializes MongoDB database & collections.
    """

    base = os.path.join(COMPANIES_ROOT, slug)
    manufacturer = os.path.join(base, "manufacturer")
    retailer = os.path.join(base, "retailer")
    warehouse = os.path.join(base, "warehouse")
    delivery = os.path.join(base, "delivery")
    qr_dir = os.path.join(manufacturer, "qr_codes")

    for p in [base, manufacturer, retailer, warehouse, delivery, qr_dir]:
        os.makedirs(p, exist_ok=True)

    # Create activity log file
    activity_file = os.path.join(base, "activity_log.json")
    if not os.path.exists(activity_file):
        with open(activity_file, "w", encoding="utf-8") as f:
            f.write("[]")

    # Create company-specific database
    db_name = f"Footchain_{slug}"
    company_db = mongo_client[db_name]

    # Initialize required collections
    for c in [
        "login_logs",
        "manufacturer_manifests",
        "qr_units",
        "retailer_logs",
        "warehouse_logs",
        "delivery_logs",
        "activity_log",
    ]:
        company_db[c].insert_one({"init": True})
        company_db[c].delete_one({"init": True})

    return {
        "base": base,
        "manufacturer": {
            "excel": os.path.join(manufacturer, "uploaded_manifest.xlsx"),
            "signed_json": os.path.join(manufacturer, "signed_products.json"),
            "qr_dir": qr_dir
        },
        "retailer": retailer,
        "warehouse": warehouse,
        "delivery": delivery,
        "activity_log": activity_file,
        "db": company_db
    }


def get_company_paths(slug):
    base = os.path.join(COMPANIES_ROOT, slug)
    manufacturer = os.path.join(base, "manufacturer")
    return {
        "base": base,
        "manufacturer": {
            "excel": os.path.join(manufacturer, "uploaded_manifest.xlsx"),
            "signed_json": os.path.join(manufacturer, "signed_products.json"),
            "qr_dir": os.path.join(manufacturer, "qr_codes")
        },
        "activity_log": os.path.join(base, "activity_log.json"),
    }


# --------------------------------------------------
# AUTH HELPERS
# --------------------------------------------------
ROLE_ROUTES = {
    "manufacturer": "manufacturer_dashboard",
    "retailer": "retailer_dashboard",
    "warehouse": "warehouse_dashboard",
    "delivery": "delivery_dashboard",
}


def require_role(*roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if session.get("user_role") not in roles:
                session["next"] = request.path
                return redirect(url_for("login"))
            return fn(*args, **kwargs)
        return wrapper
    return decorator


# --------------------------------------------------
# ROUTES
# --------------------------------------------------

@app.route("/")
def index():
    return render_template("index.html")


# ---------------- LOGIN ----------------

@app.route("/login", methods=["GET", "POST"])
def login():
    error = None

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip()
        company_name = request.form.get("company_name", "").strip()
        location = request.form.get("location", "").strip()
        role = request.form.get("role", "").lower()

        if not all([full_name, email, company_name, location, role]):
            error = "Please fill every field."
        elif role not in ROLE_ROUTES:
            error = "Invalid role selected."
        else:
            slug = slugify(company_name)

            # Create folders & DB if new company
            company_base = os.path.join(COMPANIES_ROOT, slug)
            is_new_company = not os.path.exists(company_base)

            if is_new_company:
                init_company_structure(slug)

            # Blockchain entry
            chain_entry = append_identity_record({
                "role": role,
                "company": company_name,
                "name": full_name,
                "email": email,
                "location": location,
                "timestamp": timestamp(),
            })

            # Log identity globally
            login_collection.insert_one({
                "role": role,
                "company": company_name,
                "name": full_name,
                "email": email,
                "location": location,
                "timestamp": timestamp(),
                "chain_entry_hash": chain_entry.get("hash"),
            })

            # Session
            session["user_role"] = role
            session["company_name"] = company_name
            session["company_slug"] = slug
            session["full_name"] = full_name

            route = ROLE_ROUTES[role]
            return redirect(url_for(route))

    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ---------------- MANUFACTURER ----------------

@app.route("/manufacturer", methods=["GET"])
@require_role("manufacturer")
def manufacturer_dashboard():
    slug = session["company_slug"]
    paths = get_company_paths(slug)
    excel_exists = os.path.exists(paths["manufacturer"]["excel"])
    return render_template(
        "manufacturer.html",
        excel_uploaded=excel_exists,
        company=session["company_name"]
    )


@app.route("/manufacturer/upload", methods=["POST"])
@require_role("manufacturer")
def manufacturer_upload():
    slug = session["company_slug"]
    paths = get_company_paths(slug)
    excel_path = paths["manufacturer"]["excel"]

    file = request.files.get("excel_file")
    if not file or not file.filename:
        return jsonify({"error": "No file selected"}), 400

    file.save(excel_path)
    return jsonify({"success": True, "message": "Excel uploaded successfully"})


@app.route("/manufacturer/generate_qr", methods=["POST"])
@require_role("manufacturer")
def manufacturer_generate_qr():
    slug = session["company_slug"]
    paths = get_company_paths(slug)

    excel_path = paths["manufacturer"]["excel"]
    signed_json_path = paths["manufacturer"]["signed_json"]
    qr_output_dir = paths["manufacturer"]["qr_dir"]

    if not os.path.exists(excel_path):
        return jsonify({"error": "Manifest not uploaded"}), 400

    env = os.environ.copy()
    env["COMPANY_SLUG"] = slug
    env["EXCEL_PATH"] = excel_path
    env["SIGNED_JSON_PATH"] = signed_json_path
    env["QR_OUTPUT_DIR"] = qr_output_dir
    env["PYTHONIOENCODING"] = "utf-8"

    result = subprocess.run(
        ["python", QR_SCRIPT],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env
    )

    if result.returncode != 0:
        return jsonify({"error": result.stderr or result.stdout}), 500

    return jsonify({"success": True, "output": result.stdout})

@app.route("/retailer/log", methods=["POST"])
@require_role("retailer")
def retailer_log():
    slug = session["company_slug"]
    company_db = mongo_client[f"Footchain_{slug}"]
    retailer_logs = company_db["retailer_logs"]

    data = request.get_json()
    if not data:
        return jsonify({"error": "Missing data"}), 400

    retailer_logs.insert_one({
        "store_name": data.get("store_name"),
        "product_uid": data.get("product_uid"),
        "notes": data.get("notes"),
        "timestamp": datetime.utcnow()
    })

    return jsonify({"success": True})
@app.route("/warehouse/log", methods=["POST"])
@require_role("warehouse")
def warehouse_log():
    slug = session["company_slug"]
    company_db = mongo_client[f"Footchain_{slug}"]
    warehouse_logs = company_db["warehouse_logs"]

    data = request.get_json()
    if not data:
        return jsonify({"error": "Missing data"}), 400

    warehouse_logs.insert_one({
        "hub_code": data.get("hub_code"),
        "batch_id": data.get("batch_id"),
        "actions": data.get("actions"),
        "timestamp": datetime.utcnow()
    })

    return jsonify({"success": True})
@app.route("/delivery/log", methods=["POST"])
@require_role("delivery")
def delivery_log():
    slug = session["company_slug"]
    company_db = mongo_client[f"Footchain_{slug}"]
    delivery_logs = company_db["delivery_logs"]

    data = request.get_json()
    if not data:
        return jsonify({"error": "Missing data"}), 400

    delivery_logs.insert_one({
        "courier_id": data.get("courier_id"),
        "package_uid": data.get("package_uid"),
        "event_notes": data.get("event_notes"),
        "timestamp": datetime.utcnow()
    })

    return jsonify({"success": True})

@app.route("/customer/verify", methods=["POST"])
def customer_verify():
    data = request.get_json()

    uid = data.get("uid")
    if not uid:
        return jsonify({"error": "Missing product UID"}), 400

    # Search through all companies
    companies = os.listdir(COMPANIES_ROOT)

    for company_slug in companies:
        db = mongo_client[f"Footchain_{company_slug}"]
        qr_units = db["qr_units"]

        product = qr_units.find_one({"unit_uid": uid})
        if product:
            return jsonify({
                "exists": True,
                "brand": product.get("brand"),
                "model": product.get("model_name"),
                "batch": product.get("batch_number"),
                "company": company_slug,
                "timestamp": product.get("timestamp").isoformat() if product.get("timestamp") else ""
            })

    return jsonify({"exists": False})
# ---------------- OTHER ROLES ----------------

@app.route("/retailer")
@require_role("retailer")
def retailer_dashboard():
    return render_template("retailer.html")


@app.route("/warehouse")
@require_role("warehouse")
def warehouse_dashboard():
    return render_template("warehouse.html")


@app.route("/delivery")
@require_role("delivery")
def delivery_dashboard():
    return render_template("delivery.html")


# ---------------- RUN SERVER ----------------

if __name__ == "__main__":
    app.run(port=8081, debug=True, use_reloader=False)
