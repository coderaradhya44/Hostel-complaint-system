from flask import Flask, request, jsonify, render_template, session
import sqlite3, os
from werkzeug.security import check_password_hash
from werkzeug.security import generate_password_hash
from werkzeug.utils import secure_filename
from flask import send_file
from openpyxl import Workbook
from flask_mail import Mail, Message
from datetime import datetime
import random

app = Flask(__name__, static_folder='static', static_url_path='/static')
app.secret_key = "supersecurekey"

# Image upload settings
UPLOAD_FOLDER = "static/uploads/"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg"}

# Create upload folder if it doesn't exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# EMAIL CONFIG (Optional - set up if needed)
try:
    app.config.update(
        MAIL_SERVER="smtp.gmail.com",
        MAIL_PORT=587,
        MAIL_USE_TLS=True,
        MAIL_USERNAME="YOUR_EMAIL@gmail.com",
        MAIL_PASSWORD="YOUR_APP_PASSWORD",
        MAIL_DEFAULT_SENDER="noreply@hostelsystem.com"
    )
    mail = Mail(app)
except Exception as e:
    mail = None
    print(f"Mail configuration skipped: {e}")


def get_db():
    return sqlite3.connect("hostel.db")


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


# --------------------------------
# PAGE ROUTES
# --------------------------------
@app.route("/")
def home():
    return render_template("index.html")


@app.route("/submit")
def submit():
    return render_template("submit.html")


@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")


@app.route("/track")
def track():
    return render_template("track.html")


@app.route("/admin")
def admin():
    return render_template("admin.html")


@app.route("/feedback")
def feedback():
    return render_template("feedback.html")


# --------------------------------
# LOGIN (SECURE)
# --------------------------------
@app.route("/login", methods=["POST"])
def login():
    data = request.json
    username = data["username"]
    password = data["password"]

    print(f"--- Login Attempt ---")
    print(f"Received username: {username}")

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM users WHERE username=?", (username,))
    user = cursor.fetchone()
    conn.close()

    if not user:
        print(f"User '{username}' not found in database.")
        return jsonify({"message": "User not found"}), 404

    stored_password = user[2]
    print(f"Found user '{username}'. Comparing passwords...")

    if check_password_hash(stored_password, password):
        session["username"] = username
        session["role"] = user[3]
        print(f"Login successful for user: {username} with role: {user[3]}")
        return jsonify({"message": "Login successful", "role": user[3]})
    else:
        print(f"Login failed for user: {username}. Invalid password provided.")
        return jsonify({"message": "Invalid password"}), 401


# --------------------------------
# AUTO COMPLAINT ID GENERATOR
# --------------------------------
def generate_complaint_id():
    now = datetime.now()
    return f"CMP-{now.strftime('%Y%m%d')}-{random.randint(100,999)}"


# --------------------------------
# ADD COMPLAINT (WITH IMAGE)
# --------------------------------
@app.route("/add_complaint", methods=["POST"])
def add_complaint():
    try:
        # Handle both JSON and form data
        if request.is_json:
            data = request.json
            student_name = data.get("student_name")
            hostel = data.get("hostel")
            room_number = data.get("room_number")
            issue = data.get("issue")
        else:
            student_name = request.form.get("student_name")
            hostel = request.form.get("hostel")
            room_number = request.form.get("room_number")
            issue = request.form.get("issue")

        if not all([student_name, hostel, room_number, issue]):
            return jsonify({"message": "Missing required fields"}), 400

        file = request.files.get("image")
        image_path = None

        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
            file.save(path)
            image_path = path

        complaint_id = generate_complaint_id()

        conn = get_db()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO complaints (complaint_id, student_name, hostel, room_number, issue, image_path)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (complaint_id, student_name, hostel, room_number, issue, image_path))

        conn.commit()
        conn.close()

        return jsonify({"message": "Complaint submitted", "complaint_id": complaint_id})
    except Exception as e:
        return jsonify({"message": f"Error: {str(e)}"}), 500


@app.route("/submit_feedback", methods=["POST"])
def submit_feedback():
    try:
        data = request.json
        complaint_id = data.get("complaint_id")
        rating = data.get("rating")
        comments = data.get("comments")

        conn = get_db()
        cursor = conn.cursor()

        # Verify complaint exists and is Resolved
        cursor.execute("SELECT status FROM complaints WHERE complaint_id=?", (complaint_id,))
        row = cursor.fetchone()
        
        if not row:
            return jsonify({"message": "Invalid Complaint ID"}), 404
        if row[0] != "Resolved":
            return jsonify({"message": "Feedback can only be submitted for Resolved complaints"}), 400

        cursor.execute("""
            INSERT INTO feedback (complaint_id, rating, comments)
            VALUES (?, ?, ?)
        """, (complaint_id, rating, comments))
        
        conn.commit()
        conn.close()
        return jsonify({"message": "Thank you for your feedback!"})
    except Exception as e:
        return jsonify({"message": str(e)}), 500


# --------------------------------
# GET COMPLAINTS (WITH SEARCH + FILTER)
# --------------------------------
@app.route("/get_complaints", methods=["GET"])
def get_complaints():
    search = request.args.get("search", "")
    status = request.args.get("status", "")

    query = "SELECT * FROM complaints WHERE 1=1"
    params = []

    if search:
        query += " AND (student_name LIKE ? OR issue LIKE ?)"
        params.extend((f"%{search}%", f"%{search}%"))

    if status:
        query += " AND status=?"
        params.append(status)

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(query, params)
    data = cursor.fetchall()
    conn.close()

    return jsonify(data)


# --------------------------------
# UPDATE COMPLAINT STATUS (ADMIN)
# --------------------------------
@app.route("/update_status/<int:complaint_id>", methods=["PUT"])
def update_status(complaint_id):
    new_status = request.json["status"]

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE complaints SET status=? WHERE id=?", (new_status, complaint_id))
    conn.commit()
    conn.close()

    return jsonify({"message": "Status updated"})


# --------------------------------
# EXPORT TO EXCEL
# --------------------------------
@app.route("/export_excel", methods=["GET"])
def export_excel():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM complaints")
    rows = cursor.fetchall()
    conn.close()

    wb = Workbook()
    ws = wb.active

    ws.append(["ID", "Complaint ID", "Name", "Hostel", "Room", "Issue", "Image", "Status", "Timestamp"])

    for r in rows:
        ws.append(r)

    file_path = "complaints_export.xlsx"
    wb.save(file_path)

    return send_file(file_path, as_attachment=True)


# --------------------------------
# CHART DATA (FOR ADMIN DASHBOARD)
# --------------------------------
@app.route("/chart_data")
def chart_data():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT status, COUNT(*) FROM complaints GROUP BY status")
    data = cursor.fetchall()
    conn.close()

    result = {row[0]: row[1] for row in data}
    return jsonify(result)


# --------------------------------
# LOGOUT
# --------------------------------
@app.route("/logout")
def logout():
    session.clear()
    return jsonify({"message": "Logged out"})


if __name__ == "__main__":
    # Initialize DB and add default admins
    try:
        from database import create_tables, add_default_admin, add_admin_user
        create_tables()
        add_default_admin()
        add_admin_user("xyz", "1234567890")
    except Exception as e:
        print(f"DB init error: {e}")
    
    app.run(debug=True)