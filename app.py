# ==========================================================
# FINAL NO PLAYWRIGHT app.py
# Flask Resume Builder + PDFKit + Email
# Full Working Safe Version
# ==========================================================

from dotenv import load_dotenv
load_dotenv()

from flask import (
    Flask,
    render_template,
    request,
    send_file,
    session,
    redirect,
    url_for
)

from flask_mail import Mail, Message
from werkzeug.security import generate_password_hash, check_password_hash

import pdfkit
import os
import threading
import re
import sqlite3

from datetime import datetime

# ==========================================================
# APP
# ==========================================================

app = Flask(__name__, template_folder='.')

app.secret_key = os.getenv("SECRET_KEY", "supersecretkey")

# ==========================================================
# FOLDERS
# ==========================================================

PDF_FOLDER = "generated_pdfs"
os.makedirs(PDF_FOLDER, exist_ok=True)

# ==========================================================
# MAIL CONFIG
# ==========================================================

app.config["MAIL_SERVER"] = "smtp.gmail.com"
app.config["MAIL_PORT"] = 587
app.config["MAIL_USE_TLS"] = True
app.config["MAIL_USE_SSL"] = False

app.config["MAIL_USERNAME"] = os.getenv("MAIL_USERNAME")
app.config["MAIL_PASSWORD"] = os.getenv("MAIL_PASSWORD")
app.config["MAIL_DEFAULT_SENDER"] = os.getenv("MAIL_DEFAULT_SENDER")

mail = Mail(app)

# ==========================================================
# WKHTMLTOPDF PATH
# ==========================================================

WKHTML_PATH = os.getenv("WKHTML_PATH", "/usr/bin/wkhtmltopdf")

try:
    config = pdfkit.configuration(wkhtmltopdf=WKHTML_PATH)
except:
    config = None

# ==========================================================
# PDF OPTIONS
# ==========================================================

PDF_OPTIONS = {
    "page-size": "A4",

    "margin-top": "0mm",
    "margin-right": "0mm",
    "margin-bottom": "0mm",
    "margin-left": "0mm",

    "encoding": "UTF-8",

    "enable-local-file-access": None,
    "print-media-type": None,

    "background": None,
    "no-outline": None,

    "disable-smart-shrinking": "",

    "zoom": "1",

    "viewport-size": "1400x2000",

    "dpi": 300,

    "image-quality": 100,

    "enable-javascript": None,

    "javascript-delay": "1000",

    "load-error-handling": "ignore",

    "load-media-error-handling": "ignore"
}

# ==========================================================
# DATABASE
# ==========================================================

def init_db():

    conn = sqlite3.connect("users.db")
    c = conn.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT UNIQUE,
        password TEXT
    )
    """)

    conn.commit()
    conn.close()

init_db()

# ==========================================================
# HOME
# ==========================================================

@app.route('/')
def home():
    return redirect('/login')

# ==========================================================
# REGISTER
# ==========================================================

@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':

        name = request.form['name']
        email = request.form['email']

        password = generate_password_hash(
            request.form['password']
        )

        conn = sqlite3.connect("users.db")
        c = conn.cursor()

        try:

            c.execute(
                "INSERT INTO users (name,email,password) VALUES (?,?,?)",
                (name, email, password)
            )

            conn.commit()
            conn.close()

            return redirect('/login')

        except:

            conn.close()
            return "Email already exists"

    return render_template("register.html")

# ==========================================================
# LOGIN
# ==========================================================

@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        email = request.form['email']
        password = request.form['password']

        conn = sqlite3.connect("users.db")
        c = conn.cursor()

        c.execute(
            "SELECT * FROM users WHERE email=?",
            (email,)
        )

        user = c.fetchone()

        conn.close()

        if user and check_password_hash(user[3], password):

            session['user'] = user[1]

            return redirect('/dashboard')

        else:
            return "Invalid credentials"

    return render_template("login.html")

# ==========================================================
# LOGOUT
# ==========================================================

@app.route('/logout')
def logout():

    session.pop('user', None)

    return redirect('/login')

# ==========================================================
# DASHBOARD
# ==========================================================

@app.route('/dashboard')
def dashboard():

    if 'user' not in session:
        return redirect('/login')

    return render_template("dashboard.html")

# ==========================================================
# BUILDER
# ==========================================================

@app.route('/builder')
def builder():

    if 'user' not in session:
        return redirect('/login')

    return render_template("index.html")

# ==========================================================
# INTERVIEW
# ==========================================================

@app.route('/interview')
def interview():

    if 'user' not in session:
        return redirect('/login')

    return render_template("interview.html")

# ==========================================================
# TEMPLATE MAP
# ==========================================================

def get_template_file(template):

    templates = {
        "simple": "simple_resume.html",
        "professional": "professional_resume.html",
        "premium": "premium_resume.html",
        "ats": "ats_resume.html",
        "minimal": "minimal_resume.html",
        "creative": "creative_resume.html",
        "developer": "developer_resume.html",
        "executive": "executive_resume.html",
        "dark": "Dark_Theme_resume.html",
        "dual_dark": "dual_dark_resume.html"
    }

    return templates.get(
        template,
        "professional_resume.html"
    )

# ==========================================================
# SAFE FILE NAME
# ==========================================================

def safe_filename(name):

    name = name.strip()

    name = name.replace(" ", "_")

    name = re.sub(
        r'[^a-zA-Z0-9_]',
        '',
        name
    )

    if not name:
        name = "Resume"

    return name

# ==========================================================
# SEND EMAIL
# ==========================================================

def send_resume_email(user_email, user_name, pdf_path):

    try:

        with app.app_context():

            msg = Message(
                subject="Your Resume is Ready 🚀",
                recipients=[user_email]
            )

            msg.body = f"""
Hello {user_name},

Your Resume has been generated successfully.

Please find attached your Resume PDF.

Best Regards,
Resume Builder Team
"""

            with open(pdf_path, "rb") as f:

                msg.attach(
                    "Resume.pdf",
                    "application/pdf",
                    f.read()
                )

            mail.send(msg)

            print("✅ Email Sent Successfully")

    except Exception as e:

        print("❌ Email Error:", e)

# ==========================================================
# PREVIEW
# ==========================================================

@app.route('/preview', methods=['POST'])
def preview():

    return generate_resume(preview_mode=True)

# ==========================================================
# GENERATE RESUME
# ==========================================================

@app.route('/generate', methods=['POST'])
def generate_resume(preview_mode=False):

    try:

        # ==================================================
        # BASIC DATA
        # ==================================================

        data = {

            "name": request.form.get("name", "").strip(),
            "email": request.form.get("email", "").strip(),
            "phone": request.form.get("phone", "").strip(),

            "linkedin": request.form.get("linkedin", "").strip(),
            "github": request.form.get("github", "").strip(),
            "portfolio": request.form.get("portfolio", "").strip(),
            "leetcode": request.form.get("leetcode", "").strip(),

            "career_objective": request.form.get("career_objective", "").strip(),
            "summary": request.form.get("summary", "").strip(),

            "degree": request.form.get("degree", "").strip(),
            "college": request.form.get("college", "").strip(),
            "year": request.form.get("year", "").strip(),
            "cgpa": request.form.get("cgpa", "").strip(),

            "college12_name": request.form.get("college12_name", "").strip(),
            "college12_year": request.form.get("college12_year", "").strip(),
            "college12_percent": request.form.get("college12_percent", "").strip(),

            "school_name": request.form.get("school_name", "").strip(),
            "school_year": request.form.get("school_year", "").strip(),
            "school_percent": request.form.get("school_percent", "").strip(),

            "education_desc": request.form.get("education_desc", "").strip(),

            "projects": request.form.get("projects", "").strip(),
            "achievements": request.form.get("achievements", "").strip(),

            "availability": request.form.get("availability", "").strip(),

            "job_type": request.form.get("job_type", "").strip(),

            "job_description": request.form.get("job_description", "").strip()
        }

        # ==================================================
        # SKILLS
        # ==================================================

        skill_names = request.form.getlist("skills_name[]")
        skill_levels = request.form.getlist("skills_level[]")

        skills = []

        for i in range(len(skill_names)):

            if skill_names[i].strip():

                level = (
                    skill_levels[i]
                    if i < len(skill_levels)
                    else "Beginner"
                )

                skills.append({
                    "name": skill_names[i].strip(),
                    "level": level
                })

        # ==================================================
        # EXTRA
        # ==================================================

        tools = request.form.get("tools", "")
        frameworks = request.form.get("frameworks", "")
        languages = request.form.get("languages", "")
        certifications = request.form.get("certifications", "")
        soft_skills = request.form.get("soft_skills", "")

        # ==================================================
        # EXPERIENCE
        # ==================================================

        roles = request.form.getlist("job_role[]")
        companies = request.form.getlist("company[]")
        durations = request.form.getlist("duration[]")
        responsibilities = request.form.getlist("responsibilities[]")
        job_achievements = request.form.getlist("job_achievements[]")

        experiences = []

        for i in range(len(roles)):

            if roles[i].strip():

                experiences.append({

                    "role": roles[i].strip(),

                    "company": (
                        companies[i].strip()
                        if i < len(companies)
                        else ""
                    ),

                    "duration": (
                        durations[i].strip()
                        if i < len(durations)
                        else ""
                    ),

                    "responsibilities": (
                        responsibilities[i].strip()
                        if i < len(responsibilities)
                        else ""
                    ),

                    "achievements": (
                        job_achievements[i].strip()
                        if i < len(job_achievements)
                        else ""
                    )
                })

        # ==================================================
        # INTERNSHIPS
        # ==================================================

        intern_roles = request.form.getlist("intern_role[]")
        intern_companies = request.form.getlist("intern_company[]")
        intern_durations = request.form.getlist("intern_duration[]")
        intern_descs = request.form.getlist("intern_desc[]")

        internships = []

        for i in range(len(intern_roles)):

            if intern_roles[i].strip():

                internships.append({

                    "role": intern_roles[i].strip(),

                    "company": (
                        intern_companies[i].strip()
                        if i < len(intern_companies)
                        else ""
                    ),

                    "duration": (
                        intern_durations[i].strip()
                        if i < len(intern_durations)
                        else ""
                    ),

                    "desc": (
                        intern_descs[i].strip()
                        if i < len(intern_descs)
                        else ""
                    )
                })

        # ==================================================
        # TEMPLATE
        # ==================================================

        template = request.form.get(
            "template",
            "professional"
        )

        
        template_file = get_template_file(template)
        
        # ==================================================
        # PDF CREATE
        # ==================================================

        safe_name = safe_filename(data["name"])

        stamp = datetime.now().strftime(
        "%Y%m%d%H%M%S"
        )

        pdf_name = f"{safe_name}_{stamp}.pdf"

        rendered_html = render_template(

            template_file,

            data=data,

            skills=skills,

            tools=tools,
            frameworks=frameworks,
            languages=languages,
            certifications=certifications,
            soft_skills=soft_skills,

            experiences=experiences,
            internships=internships,
            pdf_name=pdf_name if not preview_mode else ""

        )

        # ==================================================
        # PDF SAFE CSS
        # ==================================================

        hide_css = """
<style>

/* PDF me buttons hide */
@media print{

.actions,
.pdf-download-btn,
.print-btn,
.download-btn{
    display:none !important;
}

html,
body{
    overflow:hidden !important;
}

}

/* Screen preview me buttons visible */
@media screen{

.actions{
    display:flex !important;
    justify-content:center !important;
    gap:15px !important;
    flex-wrap:wrap !important;
    margin:25px auto !important;
}

.print-btn,
.download-btn{
    display:inline-flex !important;
    align-items:center !important;
    justify-content:center !important;
}

}

/* Layout safe */
html,
body{
    overflow-x:hidden !important;
}

.resume,
.left,
.right,
.card{
    overflow:hidden !important;
    position:relative !important;
}

.left::before,
.left::after,
.right::before{
    z-index:0 !important;
    pointer-events:none !important;
}

.left > *,
.center > *,
.right > *{
    position:relative !important;
    z-index:2 !important;
}

</style>
"""

        if not preview_mode:
          rendered_html = rendered_html.replace("</body>", hide_css + "</body>")
        

        # ==================================================
        # PREVIEW MODE
        # ==================================================

        if preview_mode:
            return rendered_html

        # ==================================================
        # PDF CREATE
        # ==================================================

    
        pdf_path = os.path.join(
            PDF_FOLDER,
            pdf_name
        )

        pdfkit.from_string(
            rendered_html,
            pdf_path,
            configuration=config if config else None,
            options=PDF_OPTIONS
        )

        # ==================================================
        # EMAIL SEND
        # ==================================================

        if data["email"]:

            threading.Thread(
                target=send_resume_email,
                args=(
                    data["email"],
                    data["name"],
                    pdf_path
                ),
                daemon=True
            ).start()

        # ==================================================
        # DOWNLOAD BUTTON
        # ==================================================

        button = f"""
        <div class="pdf-download-btn"
        style="text-align:center;margin:25px;">

        <a href="/download/{pdf_name}"
        style="
        padding:14px 24px;
        background:#111;
        color:#fff;
        text-decoration:none;
        border-radius:8px;
        font-weight:700;
        display:inline-block;
        ">
        ⬇ Download Resume PDF
        </a>

        </div>
        """

        # ==================================================
        # SUCCESS POPUP
        # ==================================================

        popup = f"""
        <script>

        setTimeout(function(){{
            alert(
                "✅ Resume Generated Successfully! PDF Sent To {data['email']}"
            );
        }},500);

        </script>
        """

        # ==================================================
        # FINAL HTML
        # ==================================================

        final_html = rendered_html.replace(
            "</body>",
            button + popup + "</body>"
        )

        return final_html

    except Exception as e:

        return f"""
        <h1 style='color:red;text-align:center;margin-top:50px;'>
        ❌ Error: {str(e)}
        </h1>
        """

# ==========================================================
# DOWNLOAD PDF
# ==========================================================

@app.route('/download/<filename>')
def download_pdf(filename):

    path = os.path.join(
        PDF_FOLDER,
        filename
    )

    return send_file(
        path,
        as_attachment=True
    )

def build_resume_html(data, skills, tools, frameworks, languages,
                      certifications, soft_skills,
                      experiences, internships, template):

    template_file = get_template_file(template)

    html = render_template(
        template_file,
        data=data,
        skills=skills,
        tools=tools,
        frameworks=frameworks,
        languages=languages,
        certifications=certifications,
        soft_skills=soft_skills,
        experiences=experiences,
        internships=internships
    )

    return html
# ==========================================================
# RUN
# ==========================================================

if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=1500,
        debug=True
    )