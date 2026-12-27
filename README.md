# AI Career Copilot 🚀

An AI-powered Resume Analysis and Career Recommendation Platform built using **Python, Flask, and MySQL**.

## 📌 About the Project

AI Career Copilot helps students and job seekers prepare for their careers through resume analysis, skill gap identification, interview practice, and career guidance.

## ✨ Features

- **User Authentication** – Secure Registration and Login.
- **Forgot Password** – OTP-based password reset through email.
- **AI Resume Analyzer** – Analyze resumes and identify relevant skills.
- **Skill Gap Analysis** – Find missing skills for selected job roles.
- **AI Interview Coach** – Practice technical and HR interview questions.
- **Career Roadmap** – Get structured learning roadmaps.
- **Job Recommendation** – Get job role recommendations based on skills.
- **Progress Tracking** – Track career preparation activities.
- **Activity History** – View previous activities.

## 🛠️ Technologies Used

- Python
- Flask
- MySQL
- HTML
- CSS
- JavaScript
- Bootstrap
- Python Libraries: Flask-Mail, PyPDF, MySQL Connector

## 📂 Project Structure

```text
AI-Career-Copilot/
│
├── app.py
├── database.py
├── requirements.txt
├── .gitignore
│
├── templates/
│   ├── welcome.html
│   ├── login.html
│   ├── register.html
│   ├── resume.html
│   ├── skill_gap.html
│   ├── interview.html
│   └── ...
│
├── static/
├── uploads/
└── README.md
```

## ⚙️ Installation and Setup

1. Clone the repository:

```bash
git clone https://github.com/dnyaneshwari-patil/AI-Career-Copilot.git
```

2. Open the project folder:

```bash
cd AI-Career-Copilot
```

3. Install required dependencies:

```bash
pip install -r requirements.txt
```

4. Configure your environment variables in a `.env` file:

```env
SECRET_KEY=your_secret_key

DB_HOST=localhost
DB_USER=your_database_user
DB_PASSWORD=your_database_password
DB_NAME=your_database_name
DB_PORT=3306

MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=True
MAIL_USERNAME=your_email
MAIL_PASSWORD=your_email_app_password
```

5. Configure the MySQL database and required tables.

6. Run the application:

```bash
python app.py
```

7. Open your browser and visit:

```text
http://127.0.0.1:5000/
```

## 🔐 Security

- Passwords are stored using password hashing.
- Environment variables are used for sensitive configuration.
- Uploaded resume files are handled temporarily.
- Sensitive files are excluded using `.gitignore`.

## 👩‍💻 Author

**Dnyaneshwari Patil**

Computer Engineering Student

GitHub: [dnyaneshwari-patil](https://github.com/dnyaneshwari-patil)

---

⭐ If you find this project useful, consider giving it a star!
