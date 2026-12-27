
from flask import (
    Flask, render_template, request,
    redirect, url_for, session
)
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from database import get_db_connection
from dotenv import load_dotenv
from pypdf import PdfReader
import os
import json
import uuid
from flask_mail import Mail, Message
import random
from datetime import datetime, timedelta

load_dotenv()

app = Flask(__name__)

app.secret_key = os.getenv("SECRET_KEY")
# ---------------- EMAIL CONFIGURATION ----------------

app.config['MAIL_SERVER'] = os.getenv('MAIL_SERVER')
app.config['MAIL_PORT'] = int(os.getenv('MAIL_PORT', 587))
app.config['MAIL_USE_TLS'] = os.getenv('MAIL_USE_TLS', 'True').lower() == 'true'
app.config['MAIL_USERNAME'] = os.getenv('MAIL_USERNAME')
app.config['MAIL_PASSWORD'] = os.getenv('MAIL_PASSWORD')
app.config['MAIL_DEFAULT_SENDER'] = os.getenv('MAIL_USERNAME')

mail = Mail(app)

app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'

ALLOWED_EXTENSIONS = {'pdf'}


# ---------------- LOGIN PROTECTION ----------------

def login_required(route_function):
    @wraps(route_function)
    def wrapper(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return route_function(*args, **kwargs)
    return wrapper


# ---------------- SAVE USER HISTORY ----------------

def save_history(feature, summary, details=None):
    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            INSERT INTO activity_history
            (user_id, feature, summary, details)
            VALUES (%s, %s, %s, %s)
            """,
            (
                session['user_id'],
                feature,
                summary,
                json.dumps(details or {}, ensure_ascii=False)
            )
        )
        connection.commit()

    finally:
        cursor.close()
        connection.close()


# ---------------- JOB SKILLS ----------------

JOB_SKILLS = {
    "Java Developer": [
        "Java", "OOP", "SQL", "MySQL", "Spring Boot",
        "REST API", "Git", "Data Structures", "HTML", "CSS"
    ],
    "Python Developer": [
        "Python", "Flask", "Django", "SQL", "MySQL",
        "REST API", "Git", "OOP", "Data Structures", "MongoDB"
    ],
    "Full Stack Developer": [
        "HTML", "CSS", "JavaScript", "React", "Node.js",
        "SQL", "MySQL", "MongoDB", "REST API", "Git"
    ],
    "Frontend Developer": [
        "HTML", "CSS", "JavaScript", "React",
        "Git", "Bootstrap", "TypeScript"
    ],
    "Backend Developer": [
        "Java", "Python", "Node.js", "SQL", "MySQL",
        "MongoDB", "REST API", "Spring Boot", "Django", "Git"
    ],
    "Data Analyst": [
        "Python", "SQL", "Excel", "Power BI",
        "Tableau", "Statistics", "Machine Learning"
    ],
    "Software Engineer": [
        "Java", "Python", "C++", "OOP",
        "Data Structures", "SQL", "Git", "REST API"
    ],
    "AI/ML Engineer": [
        "Python", "Machine Learning", "Deep Learning",
        "TensorFlow", "PyTorch", "SQL", "Statistics"
    ],
    "Cybersecurity Analyst": [
        "Networking", "Linux", "Python", "Cybersecurity",
        "Ethical Hacking", "SIEM", "Security"
    ],
    "HR Manager": [
        "Recruitment", "Human Resources", "Communication",
        "Employee Relations", "Payroll", "HR Management"
    ],
    "Business Analyst": [
        "Excel", "SQL", "Power BI", "Tableau",
        "Business Analysis", "Communication", "Documentation"
    ],
    "Project Manager": [
        "Project Management", "Agile", "Scrum",
        "Leadership", "Communication", "Risk Management"
    ],
    "Marketing Manager": [
        "Marketing", "Digital Marketing", "SEO",
        "Social Media", "Communication", "Market Research"
    ],
    "Accountant": [
        "Accounting", "Tally", "GST", "Excel",
        "Bookkeeping", "Financial Reporting"
    ],
    "Financial Analyst": [
        "Financial Analysis", "Excel", "Accounting",
        "Financial Modeling", "Budgeting", "Data Analysis"
    ],
    "Banking Associate": [
        "Banking", "Finance", "Accounting",
        "Communication", "Customer Service", "Excel"
    ],
    "UI/UX Designer": [
        "UI Design", "UX Design", "Figma",
        "Wireframing", "Prototyping", "User Research"
    ],
    "Graphic Designer": [
        "Photoshop", "Illustrator", "Canva",
        "Graphic Design", "Typography", "Creativity"
    ],
    "Content Writer": [
        "Content Writing", "SEO", "Editing",
        "Research", "Grammar", "Communication"
    ],
    "Digital Marketer": [
        "SEO", "SEM", "Google Analytics",
        "Social Media", "Content Marketing", "Email Marketing"
    ],
    "Sales Executive": [
        "Sales", "Communication", "Negotiation",
        "Customer Service", "Lead Generation", "CRM"
    ],
    "Teacher": [
        "Teaching", "Communication", "Lesson Planning",
        "Classroom Management", "Subject Knowledge"
    ]
}


# ---------------- PROJECT SUGGESTIONS ----------------

PROJECT_SUGGESTIONS = {
    "Java Developer": "Build a Student Management System using Java, JDBC and MySQL.",
    "Python Developer": "Build a Python-based Library Management System using Flask.",
    "Full Stack Developer": "Build a complete Job Portal using React, Node.js and MySQL.",
    "Frontend Developer": "Build a responsive personal portfolio website.",
    "Backend Developer": "Build a REST API for an online shopping application.",
    "Data Analyst": "Create a sales dashboard using Python, Excel and Power BI.",
    "Software Engineer": "Build a task management application with database integration.",
    "AI/ML Engineer": "Build a machine learning project for predicting house prices.",
    "Cybersecurity Analyst": "Create a basic network security monitoring project.",
    "UI/UX Designer": "Design a mobile application prototype using Figma.",
    "Graphic Designer": "Create a branding and social media design portfolio."
}


# ---------------- RESUME FUNCTIONS ----------------

def allowed_file(filename):
    return (
        '.' in filename and
        filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS
    )


def analyze_skills(resume_text, job_role):
    skills = JOB_SKILLS.get(job_role)

    if not skills:
        raise ValueError("Invalid job role")

    detected_skills = []
    missing_skills = []

    text = resume_text.lower()

    for skill in skills:
        if skill.lower() in text:
            detected_skills.append(skill)
        else:
            missing_skills.append(skill)

    score = int((len(detected_skills) / len(skills)) * 100)

    if score >= 70:
        feedback = "Good skill coverage for your selected job role!"
    elif score >= 40:
        feedback = "Good start! Work on the missing skills."
    else:
        feedback = "Focus on learning the required skills for this job role."

    return detected_skills, missing_skills, score, feedback


def generate_suggestions(job_role, missing_skills):
    suggestions = []

    if missing_skills:
        skill_names = ", ".join(missing_skills[:5])
        suggestions.append(
            f"Prioritize learning these missing skills: {skill_names}."
        )
    else:
        suggestions.append(
            "All listed role-based skills were detected. "
            "Continue practising and improving your knowledge."
        )

    project = PROJECT_SUGGESTIONS.get(
        job_role,
        f"Build a practical project related to {job_role}."
    )

    suggestions.append(project)
    suggestions.append(
        "Improve your resume by adding clear project descriptions, "
        "education details and relevant skills."
    )
    suggestions.append(
        "Prepare for interviews by revising core concepts "
        "and practising explanations of your projects."
    )

    return suggestions


# ---------------- REGISTRATION ----------------


@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':

        full_name = request.form.get('full_name', '').strip()
        email = request.form.get('email', '').strip().lower()
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        if not all([full_name, email, username, password]):
            return render_template(
                'register.html',
                error="Please fill all required fields."
            )

        if len(password) < 8:
            return render_template(
                'register.html',
                error="Password must contain at least 8 characters."
            )

        if password != confirm_password:
            return render_template(
                'register.html',
                error="Passwords do not match."
            )

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        try:
            cursor.execute(
                """
                SELECT id FROM users
                WHERE email = %s OR username = %s
                """,
                (email, username)
            )

            if cursor.fetchone():
                return render_template(
                    'register.html',
                    error="Email or username already exists."
                )

            password_hash = generate_password_hash(password)

            cursor.execute(
                """
                INSERT INTO users
                (full_name, email, username, password_hash)
                VALUES (%s, %s, %s, %s)
                """,
                (full_name, email, username, password_hash)
            )

            connection.commit()

            return render_template(
                'register.html',
                success="Registration Successful! Please Login."
            )

        finally:
            cursor.close()
            connection.close()

    return render_template('register.html')



# ---------------- LOGIN ----------------

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        try:
            cursor.execute(
                """
                SELECT * FROM users
                WHERE username = %s OR email = %s
                """,
                (username, username.lower())
            )

            user = cursor.fetchone()

            if user and check_password_hash(
                user['password_hash'], password
            ):
                session.clear()
                session['user_id'] = user['id']
                session['username'] = user['username']
                session['full_name'] = user['full_name']

                return redirect(url_for('home'))

            return render_template(
                'login.html',
                error="Invalid username/email or password."
            )

        finally:
            cursor.close()
            connection.close()

    return render_template('login.html')


# ---------------- FORGOT PASSWORD ----------------

@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():

    if request.method == 'POST':

        email = request.form.get('email', '').strip().lower()

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        try:
            cursor.execute(
                "SELECT id, email FROM users WHERE email = %s",
                (email,)
            )

            user = cursor.fetchone()

            if not user:
                return render_template(
                    'forgot_password.html',
                    error="If this email is registered, an OTP will be sent."
                )

            # Generate 6 digit OTP
            otp = str(random.randint(100000, 999999))

            session['reset_user_id'] = user['id']
            session['reset_otp'] = otp
            session['otp_expiry'] = (
                datetime.now() + timedelta(minutes=5)
            ).timestamp()

            # Send OTP through email
            msg = Message(
                subject="AI Career Copilot - Password Reset OTP",
                recipients=[email]
            )

            msg.body = f"""
Hello,

Your password reset OTP is: {otp}

This OTP is valid for 5 minutes.

If you did not request this, please ignore this email.
"""

            mail.send(msg)

            return redirect(url_for('verify_otp'))

        finally:
            cursor.close()
            connection.close()

    return render_template('forgot_password.html')


# ---------------- VERIFY OTP ----------------

@app.route('/verify-otp', methods=['GET', 'POST'])
def verify_otp():

    if 'reset_user_id' not in session:
        return redirect(url_for('forgot_password'))

    if request.method == 'POST':

        entered_otp = request.form.get('otp', '').strip()

        if datetime.now().timestamp() > session.get('otp_expiry', 0):
            session.pop('reset_otp', None)
            return render_template(
                'verify_otp.html',
                error="OTP expired. Please request a new OTP."
            )

        if entered_otp == session.get('reset_otp'):
            session['otp_verified'] = True
            return redirect(url_for('reset_password'))

        return render_template(
            'verify_otp.html',
            error="Invalid OTP. Please try again."
        )

    return render_template('verify_otp.html')


# ---------------- RESET PASSWORD ----------------

@app.route('/reset-password', methods=['GET', 'POST'])
def reset_password():

    if not session.get('otp_verified'):
        return redirect(url_for('forgot_password'))

    if request.method == 'POST':

        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        if len(password) < 8:
            return render_template(
                'reset_password.html',
                error="Password must contain at least 8 characters."
            )

        if password != confirm_password:
            return render_template(
                'reset_password.html',
                error="Passwords do not match."
            )

        connection = get_db_connection()
        cursor = connection.cursor()

        try:
            password_hash = generate_password_hash(password)

            cursor.execute(
                """
                UPDATE users
                SET password_hash = %s
                WHERE id = %s
                """,
                (password_hash, session['reset_user_id'])
            )

            connection.commit()

            session.pop('reset_user_id', None)
            session.pop('reset_otp', None)
            session.pop('otp_expiry', None)
            session.pop('otp_verified', None)

            return redirect(url_for('login'))

        finally:
            cursor.close()
            connection.close()

    return render_template('reset_password.html')

# ---------------- LOGOUT ----------------

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


# ---------------- MY ACTIVITY HISTORY ----------------

@app.route('/history')
@login_required
def history():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            """
            SELECT feature, summary, details, created_at
            FROM activity_history
            WHERE user_id = %s
            ORDER BY created_at DESC
            """,
            (session['user_id'],)
        )

        activities = cursor.fetchall()

        return render_template(
            'history.html',
            activities=activities
        )

    finally:
        cursor.close()
        connection.close()


# ---------------- HOME PAGE ----------------


@app.route('/')
def landing():
    return render_template('welcome.html')


@app.route('/dashboard')
@login_required
def home():
    return render_template(
        'index.html',
        full_name=session.get('full_name'),
        username=session.get('username')
    )


# ---------------- RESUME ANALYZER ----------------

@app.route('/resume')
@login_required
def resume():
    return render_template('resume.html')


@app.route('/analyze', methods=['POST'])
@login_required
def analyze():
    if 'resume' not in request.files:
        return "No file selected", 400

    file = request.files['resume']

    if file.filename == '':
        return "No file selected", 400

    if not allowed_file(file.filename):
        return "Only PDF files are allowed", 400

    job_role = request.form.get('job_role', '')

    if job_role not in JOB_SKILLS:
        return "Please select a valid job role.", 400

    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    filename = str(uuid.uuid4()) + "_" + secure_filename(file.filename)
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)

    file.save(filepath)

    try:
        reader = PdfReader(filepath)
        resume_text = ""

        for page in reader.pages:
            resume_text += page.extract_text() or ""

        if not resume_text.strip():
            return "No readable text found in PDF.", 400

        (
            detected_skills,
            missing_skills,
            score,
            feedback
        ) = analyze_skills(resume_text, job_role)

        improvement_suggestions = generate_suggestions(
            job_role,
            missing_skills
        )

        save_history(
            "AI Resume Analyzer",
            f"{job_role} - Resume match score: {score}%",
            {
                "job_role": job_role,
                "score": score,
                "detected_skills": detected_skills,
                "missing_skills": missing_skills,
                "feedback": feedback,
                "suggestions": improvement_suggestions
            }
        )

        return render_template(
            'result.html',
            resume_text=resume_text,
            detected_skills=detected_skills,
            missing_skills=missing_skills,
            score=score,
            feedback=feedback,
            job_role=job_role,
            improvement_suggestions=improvement_suggestions
        )

    except ValueError as error:
        return str(error), 400

    except Exception:
        return "Unable to read this PDF. Please upload a valid PDF.", 400

    finally:
        if os.path.exists(filepath):
            os.remove(filepath)


# ---------------- SKILL GAP ANALYSIS ----------------

@app.route('/skill-gap', methods=['GET', 'POST'])
@login_required
def skill_gap():
    if request.method == 'GET':
        return render_template('skill_gap.html')

    job_role = request.form.get('job_role')
    current_skills_input = request.form.get('current_skills', '')

    if job_role not in JOB_SKILLS:
        return "Invalid Job Role", 400

    current_skills = [
        skill.strip()
        for skill in current_skills_input.split(',')
        if skill.strip()
    ]

    required_skills = JOB_SKILLS[job_role]
    current_lower = [skill.lower() for skill in current_skills]

    matched_skills = [
        skill for skill in required_skills
        if skill.lower() in current_lower
    ]

    missing_skills = [
        skill for skill in required_skills
        if skill.lower() not in current_lower
    ]

    gap_percentage = round(
        (len(missing_skills) / len(required_skills)) * 100
    ) if required_skills else 0

    suggestions = [
        f"Start learning {skill} to improve your {job_role} skills."
        for skill in missing_skills
    ]

    if not suggestions:
        suggestions.append(
            "Great! You have all the listed skills for this job role."
        )

    save_history(
        "Skill Gap Analysis",
        f"{job_role} - Skill gap: {gap_percentage}%",
        {
            "job_role": job_role,
            "matched_skills": matched_skills,
            "missing_skills": missing_skills,
            "gap_percentage": gap_percentage,
            "suggestions": suggestions
        }
    )

    return render_template(
        'skill_gap_result.html',
        job_role=job_role,
        current_skills=matched_skills,
        required_skills=required_skills,
        missing_skills=missing_skills,
        gap_percentage=gap_percentage,
        suggestions=suggestions
    )


# ---------------- AI INTERVIEW COACH ----------------

TECHNICAL_QUESTIONS = {
    "Java Developer": [
        "What is Java and what are its main features?",
        "Explain OOP concepts in Java.",
        "What is the difference between JDK, JRE and JVM?",
        "What is the difference between ArrayList and LinkedList?",
        "What is exception handling in Java?"
    ],
    "Python Developer": [
        "What is Python and what are its main features?",
        "What are lists and tuples in Python?",
        "What is the difference between == and is?",
        "Explain Python functions.",
        "What is exception handling in Python?"
    ]
}

DEFAULT_TECHNICAL_QUESTIONS = [
    "Explain the main concepts of your technical field.",
    "Which programming languages do you know?",
    "Explain one project you have developed.",
    "What is the difference between frontend and backend?",
    "How do you debug an error in your code?"
]

HR_QUESTIONS = [
    "Tell me about yourself.",
    "What are your strengths and weaknesses?",
    "Why should we hire you?"
]


# ---------------- EXPECTED ANSWERS ----------------

EXPECTED_ANSWERS = {
    "Java Developer": [
        "Java is a high-level, object-oriented programming language. Its main features include platform independence, security, robustness, multithreading and portability.",
        "OOP stands for Object-Oriented Programming. Its four main concepts are Encapsulation, Inheritance, Polymorphism and Abstraction.",
        "JDK is used to develop Java applications. JRE provides the environment to run Java applications. JVM executes Java bytecode.",
        "ArrayList uses a dynamic array and provides fast random access. LinkedList uses linked nodes and is suitable for frequent insertions and deletions in certain positions.",
        "Exception handling manages runtime errors. Java uses try, catch, finally, throw and throws to handle exceptions."
    ],
    "Python Developer": [
        "Python is a high-level, interpreted and general-purpose programming language. It is easy to learn and supports object-oriented, procedural and functional programming.",
        "A list is an ordered and mutable collection. A tuple is an ordered and immutable collection in Python.",
        "The == operator compares the values of two objects. The is operator checks whether two references point to the same object.",
        "A function is a reusable block of code that performs a specific task. In Python, functions are defined using the def keyword.",
        "Exception handling manages runtime errors using try and except blocks. The finally block can execute whether an exception occurs or not."
    ]
}

DEFAULT_EXPECTED_ANSWERS = [
    "Explain the important concepts of your selected field with clear definitions and practical examples.",
    "Mention the programming languages you know, your experience with them and where you have used them.",
    "Explain your project objective, technologies used, your contribution and the final result.",
    "Frontend handles the user interface. Backend handles server-side logic, business operations and database communication.",
    "Debugging means identifying and fixing errors. Explain how you reproduce the issue, inspect the code, use debugging tools and test the solution."
]

HR_EXPECTED_ANSWERS = [
    "Sample: My name is [Your Name]. I am a Computer Engineering student. I have knowledge of programming and database technologies. I am interested in software development and continuously improving my technical skills.",
    "Sample: My strengths are problem-solving, willingness to learn and teamwork. One weakness I am working on is improving my confidence while speaking in front of others.",
    "Sample: You should hire me because I am eager to learn, adaptable and interested in applying my technical knowledge to real-world projects. I am ready to work hard and contribute to the team."
]


# ---------------- INTERVIEW PAGE ----------------

@app.route('/interview', methods=['GET', 'POST'])
@login_required
def interview():
    if request.method == 'GET':
        return render_template('interview.html')

    job_role = request.form.get('job_role')

    if job_role not in JOB_SKILLS:
        return "Invalid Job Role", 400

    technical_questions = TECHNICAL_QUESTIONS.get(
        job_role,
        DEFAULT_TECHNICAL_QUESTIONS
    )

    return render_template(
        'interview_questions.html',
        job_role=job_role,
        technical_questions=technical_questions,
        hr_questions=HR_QUESTIONS
    )


# ---------------- INTERVIEW EVALUATION ----------------

@app.route('/evaluate-interview', methods=['POST'])
@login_required
def evaluate_interview():
    job_role = request.form.get('job_role')

    if job_role not in JOB_SKILLS:
        return "Invalid Job Role", 400

    technical_questions = TECHNICAL_QUESTIONS.get(
        job_role,
        DEFAULT_TECHNICAL_QUESTIONS
    )

    expected_technical = EXPECTED_ANSWERS.get(
        job_role,
        DEFAULT_EXPECTED_ANSWERS
    )

    technical_answers = request.form.getlist('technical_answers')
    hr_answers = request.form.getlist('hr_answers')

    interview_responses = []

    for question, answer, expected in zip(
        technical_questions,
        technical_answers,
        expected_technical
    ):
        interview_responses.append({
            "category": "Technical",
            "question": question,
            "answer": answer,
            "expected_answer": expected
        })

    for question, answer, expected in zip(
        HR_QUESTIONS,
        hr_answers,
        HR_EXPECTED_ANSWERS
    ):
        interview_responses.append({
            "category": "HR",
            "question": question,
            "answer": answer,
            "expected_answer": expected
        })

    all_answers = technical_answers + hr_answers

    if not all_answers:
        return "Please submit your answers.", 400

    total_score = 0
    suggestions = []

    for index, answer in enumerate(all_answers):
        word_count = len(answer.strip().split())

        if word_count >= 30:
            total_score += 100
        elif word_count >= 15:
            total_score += 70
            suggestions.append(
                f"Improve answer {index + 1} with more explanation and examples."
            )
        elif word_count >= 5:
            total_score += 40
            suggestions.append(
                f"Give a more detailed answer for question {index + 1}."
            )
        else:
            total_score += 10
            suggestions.append(
                f"Practice and expand your answer for question {index + 1}."
            )

    score = round(total_score / len(all_answers))

    if score >= 80:
        feedback = (
            "Excellent effort! Your answers are detailed. "
            "Keep practicing."
        )
    elif score >= 60:
        feedback = (
            "Good effort! Improve your explanations with examples."
        )
    else:
        feedback = (
            "Keep practicing. Try giving clear and detailed answers."
        )

    if not suggestions:
        suggestions.append(
            "Continue practicing technical and HR interview questions."
        )

    suggestions.append(
        "Compare your answers with the expected answers and improve your explanations."
    )
    suggestions.append(
        "Practice explaining your projects and technical concepts clearly."
    )

    save_history(
        "AI Interview Coach",
        f"{job_role} - Practice score: {score}%",
        {
            "job_role": job_role,
            "score": score,
            "feedback": feedback,
            "suggestions": suggestions,
            "responses": interview_responses
        }
    )

    return render_template(
        'interview_result.html',
        job_role=job_role,
        score=score,
        feedback=feedback,
        suggestions=suggestions,
        interview_responses=interview_responses
    )


# ---------------- CAREER ROADMAP ----------------

CAREER_ROADMAPS = {
    "Java Developer": {
        "beginner": ["Java Basics", "Variables and Data Types", "Loops and Arrays", "Methods", "OOP Concepts"],
        "intermediate": ["Collections Framework", "Exception Handling", "JDBC", "SQL", "MySQL"],
        "advanced": ["Spring Boot", "REST APIs", "Hibernate", "Git", "Data Structures"],
        "tools": ["VS Code / IntelliJ IDEA", "JDK 17", "MySQL", "Git and GitHub"],
        "projects": ["Student Management System", "Library Management System", "Online Job Portal"],
        "interview": ["Core Java", "OOP Concepts", "Collections", "Exception Handling", "SQL", "Spring Boot"]
    },
    "Python Developer": {
        "beginner": ["Python Basics", "Variables", "Loops", "Functions", "Lists and Dictionaries"],
        "intermediate": ["OOP", "Exception Handling", "File Handling", "SQL", "Flask or Django"],
        "advanced": ["REST APIs", "Database Integration", "Authentication", "Testing", "Deployment"],
        "tools": ["Python", "VS Code", "Flask", "MySQL", "Git"],
        "projects": ["Library Management System", "Weather Application", "Expense Tracker"],
        "interview": ["Python Basics", "OOP", "Data Structures", "Flask", "SQL"]
    },
    "Full Stack Developer": {
        "beginner": ["HTML", "CSS", "JavaScript", "Programming Basics"],
        "intermediate": ["React", "Node.js", "Express.js", "SQL", "MongoDB"],
        "advanced": ["REST APIs", "Authentication", "Deployment", "Git", "Web Security"],
        "tools": ["VS Code", "React", "Node.js", "MySQL", "GitHub"],
        "projects": ["Job Portal", "E-commerce Website", "Student Portal"],
        "interview": ["HTML", "CSS", "JavaScript", "React", "Node.js", "Database"]
    },
    "Frontend Developer": {
        "beginner": ["HTML", "CSS", "JavaScript", "Responsive Design"],
        "intermediate": ["React", "Bootstrap", "TypeScript", "API Integration"],
        "advanced": ["State Management", "Performance Optimization", "Web Accessibility", "Testing"],
        "tools": ["VS Code", "Chrome DevTools", "React", "Git"],
        "projects": ["Portfolio Website", "Weather App", "E-commerce UI"],
        "interview": ["HTML", "CSS", "JavaScript", "React", "Responsive Design"]
    },
    "Backend Developer": {
        "beginner": ["Java or Python", "Programming Basics", "OOP", "SQL"],
        "intermediate": ["Spring Boot or Django", "REST APIs", "MySQL", "Authentication"],
        "advanced": ["Microservices", "Caching", "Testing", "Deployment", "Security"],
        "tools": ["VS Code / IntelliJ", "Postman", "MySQL", "Git"],
        "projects": ["Employee Management API", "Job Portal Backend", "E-commerce API"],
        "interview": ["Programming", "OOP", "REST API", "SQL", "Database Design"]
    },
    "Data Analyst": {
        "beginner": ["Excel", "Statistics Basics", "Data Cleaning"],
        "intermediate": ["SQL", "Python", "Pandas", "Data Visualization"],
        "advanced": ["Power BI", "Tableau", "Dashboard Development", "Business Insights"],
        "tools": ["Excel", "Python", "Power BI", "Tableau", "MySQL"],
        "projects": ["Sales Dashboard", "Student Performance Analysis", "Customer Analysis"],
        "interview": ["SQL", "Excel", "Statistics", "Python", "Power BI"]
    },
    "Software Engineer": {
        "beginner": ["Java or Python", "Programming Fundamentals", "OOP"],
        "intermediate": ["Data Structures", "Algorithms", "SQL", "Git", "Testing"],
        "advanced": ["System Design Basics", "REST APIs", "Software Architecture", "Deployment"],
        "tools": ["VS Code", "GitHub", "MySQL", "Postman"],
        "projects": ["Task Management App", "Student Management System", "Job Portal"],
        "interview": ["DSA", "OOP", "DBMS", "Operating Systems", "Computer Networks"]
    },
    "AI/ML Engineer": {
        "beginner": ["Python", "Mathematics Basics", "Statistics", "NumPy"],
        "intermediate": ["Pandas", "Machine Learning", "Scikit-learn", "Data Visualization"],
        "advanced": ["Deep Learning", "TensorFlow", "PyTorch", "Model Deployment"],
        "tools": ["Python", "Jupyter Notebook", "Google Colab", "TensorFlow"],
        "projects": ["House Price Prediction", "Spam Detection", "Image Classification"],
        "interview": ["Python", "Statistics", "Machine Learning", "Deep Learning"]
    },
    "Cybersecurity Analyst": {
        "beginner": ["Computer Networks", "Operating Systems", "Linux Basics"],
        "intermediate": ["Networking Security", "Python Basics", "Security Fundamentals", "Log Analysis"],
        "advanced": ["SIEM Concepts", "Incident Response", "Risk Assessment", "Security Monitoring"],
        "tools": ["Linux", "Wireshark", "VirtualBox", "Security Learning Labs"],
        "projects": ["Network Traffic Analysis", "Security Awareness Report", "Log Analysis"],
        "interview": ["Networking", "Linux", "Security Concepts", "Incident Response"]
    },
    "HR Manager": {
        "beginner": ["Human Resources Basics", "Communication", "Recruitment Basics"],
        "intermediate": ["Interview Coordination", "Employee Relations", "Payroll Basics"],
        "advanced": ["HR Strategy", "Performance Management", "Workforce Planning"],
        "tools": ["MS Excel", "HR Management Software", "Google Workspace"],
        "projects": ["Recruitment Plan", "Employee Onboarding Plan", "HR Policy Document"],
        "interview": ["Recruitment", "Employee Relations", "Payroll", "HR Management"]
    },
    "Business Analyst": {
        "beginner": ["Excel", "Business Communication", "Business Fundamentals"],
        "intermediate": ["SQL", "Power BI", "Requirement Gathering", "Documentation"],
        "advanced": ["Process Modeling", "Data Analysis", "Stakeholder Management"],
        "tools": ["Excel", "Power BI", "SQL", "Jira"],
        "projects": ["Business Requirements Document", "Sales Analysis Dashboard", "Process Improvement Report"],
        "interview": ["SQL", "Excel", "Requirement Analysis", "Business Communication"]
    },
    "Project Manager": {
        "beginner": ["Project Management Basics", "Communication", "Planning"],
        "intermediate": ["Agile", "Scrum", "Risk Management", "Team Coordination"],
        "advanced": ["Project Budgeting", "Leadership", "Project Monitoring", "Stakeholder Management"],
        "tools": ["Jira", "Trello", "MS Project", "Excel"],
        "projects": ["Project Plan", "Task Tracking Board", "Risk Management Plan"],
        "interview": ["Agile", "Scrum", "Leadership", "Risk Management"]
    },
    "Marketing Manager": {
        "beginner": ["Marketing Fundamentals", "Communication", "Market Research"],
        "intermediate": ["Digital Marketing", "SEO", "Social Media Marketing"],
        "advanced": ["Campaign Strategy", "Marketing Analytics", "Brand Management"],
        "tools": ["Google Analytics", "Canva", "Excel", "Social Media Platforms"],
        "projects": ["Marketing Campaign Plan", "Brand Promotion Strategy", "Market Research Report"],
        "interview": ["Marketing Strategy", "SEO", "Market Research", "Campaign Management"]
    },
    "Accountant": {
        "beginner": ["Accounting Basics", "Journal Entries", "Ledger"],
        "intermediate": ["Tally", "GST Basics", "Excel", "Bookkeeping"],
        "advanced": ["Financial Reporting", "Reconciliation", "Tax Compliance"],
        "tools": ["Tally", "MS Excel", "Accounting Software"],
        "projects": ["Business Accounting Records", "GST Calculation Practice", "Financial Statement"],
        "interview": ["Accounting Principles", "GST", "Tally", "Financial Statements"]
    },
    "Financial Analyst": {
        "beginner": ["Accounting Basics", "Excel", "Financial Mathematics"],
        "intermediate": ["Financial Analysis", "Budgeting", "Data Analysis"],
        "advanced": ["Financial Modeling", "Forecasting", "Investment Analysis"],
        "tools": ["Excel", "Power BI", "Financial Modeling Software"],
        "projects": ["Company Financial Analysis", "Budget Report", "Financial Dashboard"],
        "interview": ["Financial Statements", "Excel", "Budgeting", "Financial Modeling"]
    },
    "Banking Associate": {
        "beginner": ["Banking Fundamentals", "Basic Finance", "Communication"],
        "intermediate": ["Banking Operations", "Customer Service", "Excel"],
        "advanced": ["Financial Products", "Compliance Basics", "Customer Relationship Management"],
        "tools": ["MS Excel", "Banking Software", "CRM Software"],
        "projects": ["Banking Products Comparison", "Customer Service Case Study", "Financial Literacy Report"],
        "interview": ["Banking Awareness", "Finance", "Customer Service", "Communication"]
    },
    "UI/UX Designer": {
        "beginner": ["Design Fundamentals", "Color Theory", "Typography"],
        "intermediate": ["Figma", "Wireframing", "Prototyping", "User Research"],
        "advanced": ["Usability Testing", "Design Systems", "Accessibility"],
        "tools": ["Figma", "FigJam", "Adobe XD"],
        "projects": ["Mobile App Design", "E-commerce App Prototype", "Website Redesign"],
        "interview": ["UI Principles", "UX Research", "Wireframing", "Prototyping"]
    },
    "Graphic Designer": {
        "beginner": ["Design Basics", "Color Theory", "Typography"],
        "intermediate": ["Canva", "Photoshop", "Illustrator", "Layout Design"],
        "advanced": ["Brand Identity", "Visual Communication", "Portfolio Development"],
        "tools": ["Canva", "Photoshop", "Illustrator"],
        "projects": ["Brand Logo Design", "Social Media Campaign", "Poster Design"],
        "interview": ["Design Principles", "Typography", "Color Theory", "Portfolio"]
    },
    "Content Writer": {
        "beginner": ["Grammar", "Reading", "Writing Basics"],
        "intermediate": ["Content Writing", "Research", "Editing", "SEO Basics"],
        "advanced": ["Content Strategy", "Audience Research", "Content Optimization"],
        "tools": ["Google Docs", "Grammarly", "WordPress"],
        "projects": ["Blog Portfolio", "Website Content Plan", "Product Description Collection"],
        "interview": ["Writing Skills", "SEO", "Research", "Editing"]
    },
    "Digital Marketer": {
        "beginner": ["Marketing Basics", "Social Media Basics", "Communication"],
        "intermediate": ["SEO", "SEM", "Content Marketing", "Email Marketing"],
        "advanced": ["Google Analytics", "Campaign Optimization", "Marketing Strategy"],
        "tools": ["Google Analytics", "Google Ads Learning Tools", "Canva"],
        "projects": ["SEO Audit Report", "Social Media Campaign", "Digital Marketing Plan"],
        "interview": ["SEO", "SEM", "Social Media", "Google Analytics"]
    },
    "Sales Executive": {
        "beginner": ["Communication", "Sales Fundamentals", "Product Knowledge"],
        "intermediate": ["Negotiation", "Lead Generation", "Customer Service"],
        "advanced": ["CRM Management", "Sales Strategy", "Performance Analysis"],
        "tools": ["Excel", "CRM Software", "Google Workspace"],
        "projects": ["Sales Pitch", "Customer Follow-up Plan", "Sales Performance Report"],
        "interview": ["Communication", "Negotiation", "Lead Generation", "Customer Handling"]
    },
    "Teacher": {
        "beginner": ["Subject Knowledge", "Communication", "Teaching Fundamentals"],
        "intermediate": ["Lesson Planning", "Classroom Management", "Assessment"],
        "advanced": ["Teaching Strategies", "Learning Evaluation", "Digital Teaching"],
        "tools": ["PowerPoint", "Google Classroom", "Digital Whiteboard"],
        "projects": ["Sample Lesson Plan", "Teaching Presentation", "Student Assessment Plan"],
        "interview": ["Subject Knowledge", "Teaching Methods", "Classroom Management"]
    }
}


@app.route('/career-roadmap', methods=['GET', 'POST'])
@login_required
def career_roadmap():
    if request.method == 'GET':
        return render_template('career_roadmap.html')

    job_role = request.form.get('job_role')

    if job_role not in CAREER_ROADMAPS:
        return "Invalid Job Role", 400

    roadmap = CAREER_ROADMAPS[job_role]

    save_history(
        "Career Roadmap",
        f"Generated roadmap for {job_role}",
        {
            "job_role": job_role,
            "roadmap": roadmap
        }
    )

    return render_template(
        'career_roadmap_result.html',
        job_role=job_role,
        roadmap=roadmap
    )


# ---------------- JOB RECOMMENDATION ----------------

@app.route('/job-recommendation', methods=['GET', 'POST'])
@login_required
def job_recommendation():
    if request.method == 'GET':
        return render_template('job_recommendation.html')

    user_skills = request.form.get('skills', '').strip()

    if not user_skills:
        return "Please enter your skills", 400

    entered_skills = [
        skill.strip().lower()
        for skill in user_skills.split(',')
        if skill.strip()
    ]

    recommendations = []

    for job_role, required_skills in JOB_SKILLS.items():
        matched_skills = [
            skill for skill in required_skills
            if any(
                skill.lower() == entered_skill
                for entered_skill in entered_skills
            )
        ]

        match_percentage = round(
            (len(matched_skills) / len(required_skills)) * 100
        ) if required_skills else 0

        if matched_skills:
            missing_skills = [
                skill for skill in required_skills
                if skill not in matched_skills
            ]

            recommendations.append({
                "title": job_role,
                "match": match_percentage,
                "matched_skills": matched_skills,
                "missing_skills": missing_skills
            })

    recommendations.sort(
        key=lambda job: job["match"],
        reverse=True
    )

    recommendations = recommendations[:5]

    save_history(
        "Job Recommendation",
        "Generated job recommendations",
        {
            "user_skills": user_skills,
            "recommendations": recommendations
        }
    )

    return render_template(
        'job_recommendation_result.html',
        recommendations=recommendations,
        user_skills=user_skills
    )


# ---------------- PROGRESS TRACKING ----------------

@app.route('/progress-tracking')
@login_required
def progress_tracking():
    save_history(
        "Progress Tracking",
        "Opened progress tracking page"
    )
    return render_template('progress_tracking.html')


# ---------------- RUN APPLICATION ----------------

if __name__ == '__main__':
    app.run(debug=True)
