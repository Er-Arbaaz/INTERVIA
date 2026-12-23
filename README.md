# INTERVIA – AI-Powered Mock Interview System

<p align="center">
  <strong>An Intelligent Resume-Based Mock Interview Platform</strong>
</p>

<p align="center">
  <a href="https://intervia-eta.vercel.app/">Live Demo</a> •
  <a href="https://intervia-backend-o225.onrender.com/docs">Backend API Documentation</a>
</p>

---

## 📌 Project Overview

**INTERVIA** is an AI-powered mock interview platform designed to help students and job seekers prepare for technical interviews through personalized interview experiences.

Unlike traditional interview preparation platforms that rely on fixed question banks, INTERVIA analyzes a candidate's uploaded resume and generates interview questions based on their actual skills, projects, experience, and achievements.

The system uses Google's Gemini AI to generate personalized questions and evaluate candidate responses. After completing the interview, candidates receive scores and constructive feedback to understand their performance and identify areas for improvement.

The platform provides an interactive interview environment with voice interaction, camera support, automated evaluation, and performance reporting.

## 🎯 Problem Statement

Traditional interview preparation methods often depend on generic question banks, manual guidance, and time-consuming evaluation processes. These approaches may not consider an individual's actual skills, projects, and experience, resulting in limited personalization.

INTERVIA addresses this problem by developing an intelligent mock interview platform that analyzes candidate resumes, generates relevant interview questions, evaluates answers using Artificial Intelligence, and provides performance feedback.

## ✨ Key Features

### 🔐 User Authentication
- Candidate registration and login.
- Password hashing and secure credential handling.
- Candidate-specific information management.
- Persistent authentication state in the frontend.

### 📄 Resume Upload and Analysis
- Supports PDF and DOCX resume formats.
- Extracts text from uploaded resumes.
- Identifies skills, projects, experience, and achievements.
- Stores extracted resume information for interview generation.
- Maintains the same Candidate ID when the same registered candidate uploads another resume.

### 🧠 Resume-Based Question Generation
- Uses Google Gemini AI to generate personalized interview questions.
- Questions are based on the candidate's actual resume information.
- Supports different candidate backgrounds and technical skills.
- Validates generated questions against resume evidence.
- Avoids relying on fixed generic programming and aptitude question banks.
- Stores the generated question plan for each interview session.

### 📝 Structured Interview
Each interview consists of exactly **20 questions**:

| Section | Number of Questions | Purpose |
|---|---:|---|
| Technical Questions | 12 | Assess skills and technical knowledge |
| Programming / Problem-Solving | 4 | Assess logical and problem-solving ability |
| Aptitude / Logical Reasoning | 4 | Assess analytical and reasoning ability |
| **Total** | **20** | **Complete Interview** |

**Total Interview Duration: 15 Minutes**

### 🎤 Voice Interaction
- Browser-based speech recognition support.
- Converts spoken responses into text where supported.
- Supports spoken interview questions using browser speech capabilities.
- Provides an alternative to typing answers.

### 🤖 AI-Based Answer Evaluation
- Evaluates candidate responses using Google Gemini AI.
- Considers the relevance and substance of answers.
- Generates numerical scores and constructive feedback.
- Focuses on understanding the meaning of responses rather than relying only on exact keyword matches.

### 📊 Performance Analysis
- Displays question-wise evaluation.
- Provides scores and AI-generated feedback.
- Presents completed interview results.
- Helps candidates identify strengths and areas for improvement.

## 🛠️ Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React.js |
| Frontend Build Tool | Vite |
| Programming Languages | Python, JavaScript |
| Styling | CSS |
| Backend Framework | FastAPI |
| API Communication | Axios, REST APIs |
| Database | PostgreSQL |
| Database Hosting | Supabase |
| ORM | SQLAlchemy |
| AI Integration | Google Gemini API |
| PDF Processing | pdfplumber, pypdf |
| DOCX Processing | python-docx |
| Authentication | Password hashing using pwdlib and Argon2 |
| Frontend Hosting | Vercel |
| Backend Hosting | Render |
| Version Control | Git and GitHub |

## 🏗️ System Architecture

INTERVIA follows a full-stack architecture in which the frontend communicates with the backend through REST APIs.

```text
                 CANDIDATE
                     |
                     v
           REACT FRONTEND (VITE)
              Hosted on Vercel
                     |
                     | Axios / REST API
                     v
             FASTAPI BACKEND
               Hosted on Render
                     |
          +----------+----------+
          |                     |
          v                     v
    GEMINI AI API         SQLALCHEMY ORM
          |                     |
          v                     v
   Question Generation    SUPABASE
   Answer Evaluation      POSTGRESQL
                                |
                                v
                       Persistent Data Storage
```

### Architecture Components

**1. Frontend:** React provides the user interface for registration, resume upload, interviews, and results.

**2. Backend:** FastAPI handles authentication, candidate management, resume processing, interview sessions, and answer evaluation.

**3. AI Service:** Google Gemini processes resume-related information to generate interview questions and evaluate candidate answers.

**4. Database:** Supabase PostgreSQL stores user details, candidate records, resumes, interview sessions, questions, answers, and evaluation results.

**5. Deployment:** Vercel hosts the frontend, while Render hosts the backend.

## 🔄 How INTERVIA Works

1. The candidate registers or logs in.
2. The candidate uploads a resume in PDF or DOCX format.
3. The backend extracts the resume text.
4. Resume intelligence identifies skills, projects, experience, and achievements.
5. The analyzed resume information is used by Gemini AI to generate personalized interview questions.
6. The backend validates the generated questions and creates an interview session.
7. The candidate attends the 20-question interview within the allotted 15 minutes.
8. The candidate submits answers through text or supported voice interaction.
9. Gemini AI evaluates the answers and generates scores and feedback.
10. Interview responses and evaluation details are stored in PostgreSQL.
11. The candidate views the final interview results and performance feedback.

## 🗄️ Database Design

INTERVIA uses a relational database structure to organize candidate and interview information.

The major entities include:

| Entity | Description |
|---|---|
| User | Stores registered user and authentication information |
| Candidate | Stores candidate profile information |
| Resume | Stores uploaded resume details and extracted content |
| InterviewSession | Stores interview session information and question plan |
| Interview | Stores interview questions, answers, scores, and feedback |

The database maintains relationships between candidates, resumes, interview sessions, and interview responses to support organized and persistent data management.

## 📂 Project Structure

```text
INTERVIA/
│
├── backend/
│   ├── main.py
│   ├── database/
│   ├── models/
│   ├── routes/
│   ├── schemas/
│   ├── services/
│   └── requirements.txt
│
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── services/
│   │   └── App.jsx
│   ├── package.json
│   └── vite.config.js
│
├── docs/
│
├── loadtest/
│
├── .gitignore
├── migrate_intervia_sqlite_to_postgres_v4.py
└── README.md
```

## ⚙️ Installation and Setup

### Prerequisites

Make sure the following software is installed:

- Python 3.10 or later
- Node.js and npm
- Git
- A Google Gemini API key
- A PostgreSQL database or Supabase project

### 1. Clone the Repository

```bash
git clone https://github.com/Er-Arbaaz/INTERVIA.git
cd INTERVIA
```

### 2. Backend Setup

Open a terminal in the project root:

```bash
cd backend
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it on Windows:

```bash
.venv\Scripts\activate
```

Install backend dependencies:

```bash
pip install -r requirements.txt
```

Configure the required backend environment variables, including the Gemini API key and database connection URL, using the variable names expected by the backend configuration.

Start the backend:

```bash
python -m uvicorn main:app --reload --port 8000
```

Backend API:

```text
http://127.0.0.1:8000
```

API Documentation:

```text
http://127.0.0.1:8000/docs
```

### 3. Frontend Setup

Open another terminal:

```bash
cd frontend
```

Install dependencies:

```bash
npm install
```

Configure the frontend API URL in the frontend environment configuration:

```env
VITE_API_URL=http://127.0.0.1:8000
```

Start the frontend:

```bash
npm run dev
```

Frontend:

```text
http://localhost:5173
```

**Note:** The environment variables and credentials must be configured locally. Never upload API keys, database passwords, or other secrets to GitHub.

## ☁️ Deployment

INTERVIA is deployed using cloud hosting services.

| Component | Platform | URL |
|---|---|---|
| Frontend | Vercel | https://intervia-eta.vercel.app/ |
| Backend | Render | https://intervia-backend-o225.onrender.com/ |
| API Documentation | FastAPI | https://intervia-backend-o225.onrender.com/docs |
| Database | Supabase | PostgreSQL |

The frontend communicates with the deployed backend through the configured API URL. The backend connects to the hosted PostgreSQL database and Google Gemini API.

## 🧪 Testing and Validation

The project workflow includes testing of the following areas:

- User registration and login.
- Resume upload and text extraction.
- Resume-based question generation.
- Interview session creation.
- Question and answer submission.
- AI-based answer evaluation.
- Database storage and result retrieval.
- Frontend and backend communication.
- Deployment and API availability.

The `loadtest/` directory contains load-testing utilities for evaluating application behavior under concurrent requests.

## 🔒 Security Considerations

- Passwords are hashed before database storage.
- API keys and database credentials are maintained through environment configuration.
- Backend APIs validate incoming requests.
- Candidate and interview records are associated with their respective identifiers.
- Database access is handled through SQLAlchemy.
- Sensitive configuration files should not be committed to the public repository.

## 🚀 Future Enhancements

- Advanced interview analytics and progress tracking.
- More detailed candidate performance reports.
- Expanded support for different technical and non-technical interview categories.
- Improved speech interaction and interview experience.
- Further performance optimization for concurrent users.
- Additional resume analysis capabilities.

## 🎓 Project Objective

The primary objective of INTERVIA is to make interview preparation more personalized, accessible, and effective through Artificial Intelligence.

By combining resume intelligence, AI-powered question generation, automated answer evaluation, and performance feedback, INTERVIA provides candidates with an interactive platform to practice interviews and improve their readiness for real-world opportunities.

## 👨‍💻 Project Information

**Project Name:** INTERVIA

**Project Title:** AI-Powered Mock Interview System

**Project Type:** Full-Stack Web Application

**Domain:** Artificial Intelligence and Web Development

**Live Application:** https://intervia-eta.vercel.app/

**Source Code:** https://github.com/Er-Arbaaz/INTERVIA

---

<p align="center">
  <strong>INTERVIA – Practice Smarter. Interview Better.</strong>
</p>
