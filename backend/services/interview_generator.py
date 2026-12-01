import os
import json
import re
import hashlib

from difflib import SequenceMatcher
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

GEMINI_MODEL = os.getenv(
    "GEMINI_INTERVIEW_MODEL",
    "gemini-3.5-flash-lite"
)

QUESTION_COUNT = 20
TECHNICAL_QUESTION_COUNT = 12
PROGRAMMING_QUESTION_COUNT = 4
APTITUDE_QUESTION_COUNT = 4


TECHNICAL_FALLBACKS = {
    "Python": [
        "Your resume mentions Python. What is one project where you used Python, and what was your main responsibility?",
        "How did you use Python to solve a practical problem in one of your projects?",
        "What Python data structure did you use most often in your project work, and why?",
        "How did you handle errors in a Python project you worked on?",
        "What Python library from your resume did you find most useful, and what did you use it for?",
        "How did you test or debug your Python code during project development?",
        "What part of your Python project required the most problem-solving?",
        "How did Python help you connect different parts of one of your projects?",
        "What did you learn while working with Python that improved your programming skills?",
        "How did you organize Python code in one of your projects?",
        "What is one Python concept from your resume experience that you can explain with an example?",
        "If you improved one Python project from your resume, what would you improve first?",
    ],
    "Java": [
        "Your resume mentions Java. What is one project where you used Java, and what was your main responsibility?",
        "How did you use Java to solve a practical problem in one of your projects?",
        "What Java concept did you use most often in your project work, and why?",
        "How did you handle exceptions in a Java project you worked on?",
        "What Java library or framework from your resume did you find most useful?",
        "How did you test or debug your Java code during project development?",
        "What part of your Java project required the most problem-solving?",
        "How did Java help you organize the backend or application logic in a project?",
        "What did you learn while working with Java that improved your programming skills?",
        "How did you structure Java classes in one of your projects?",
        "What is one Java concept from your resume experience that you can explain with an example?",
        "If you improved one Java project from your resume, what would you improve first?",
    ],
    "JavaScript": [
        "Your resume mentions JavaScript or frontend development. What is one project where you used it, and what was your main responsibility?",
        "How did you use JavaScript to solve a practical problem in one of your projects?",
        "What JavaScript concept did you use most often in your project work, and why?",
        "How did you handle errors or unexpected behavior in a JavaScript project?",
        "What frontend library or framework from your resume did you find most useful?",
        "How did you test or debug your JavaScript code during project development?",
        "What part of your frontend project required the most problem-solving?",
        "How did JavaScript help you connect the user interface with backend services?",
        "What did you learn while working with JavaScript that improved your development skills?",
        "How did you organize components or JavaScript code in one of your projects?",
        "What is one JavaScript concept from your resume experience that you can explain with an example?",
        "If you improved one JavaScript or React project from your resume, what would you improve first?",
    ],
}

PROGRAMMING_FALLBACKS = {
    "Python": [
        "Given a Python list of integers, how would you find the first value that appears only once?",
        "How would you check whether a string is a palindrome in Python?",
        "Given a Python list, how would you remove duplicates while keeping the original order?",
        "How would you find the second-largest distinct number in a Python list?",
        "How would you count the frequency of each word in a Python sentence?",
        "How would you merge two sorted Python lists into one sorted list?",
        "How would you find the common elements between two Python lists?",
        "How would you reverse a string in Python without using a built-in reverse method?",
    ],
    "Java": [
        "Given a Java array of integers, how would you find the first value that appears only once?",
        "How would you check whether a string is a palindrome in Java?",
        "Given a Java list, how would you remove duplicates while keeping the original order?",
        "How would you find the second-largest distinct number in a Java array?",
        "How would you count the frequency of each word in a Java sentence?",
        "How would you merge two sorted Java arrays into one sorted array?",
        "How would you find common elements between two Java lists?",
        "How would you reverse a string in Java without using a built-in reverse method?",
    ],
    "JavaScript": [
        "Given a JavaScript array of numbers, how would you find the first value that appears only once?",
        "How would you check whether a string is a palindrome in JavaScript?",
        "Given a JavaScript array, how would you remove duplicates while keeping the original order?",
        "How would you find the second-largest distinct number in a JavaScript array?",
        "How would you count the frequency of each word in a JavaScript sentence?",
        "How would you merge two sorted JavaScript arrays into one sorted array?",
        "How would you find common elements between two JavaScript arrays?",
        "How would you reverse a string in JavaScript without using reverse()?",
    ],
}

APTITUDE_FALLBACKS = [
    "A product costs ₹800 and is sold at a 15% profit. What is its selling price?",
    "The ratio of two numbers is 3:5 and their sum is 64. What are the two numbers?",
    "A train travels 240 km in 4 hours. What is its average speed in km/h?",
    "Find the next number in the series: 2, 6, 12, 20, 30, ?",
    "If 5 workers complete a task in 12 days at the same rate, how many days would 10 workers take?",
    "A number is increased by 20% and then decreased by 20%. What is the net percentage change?",
    "If the probability of an event is 0.25, what is the probability that the event does not occur?",
    "A clock shows 3:00. What is the angle between the hour and minute hands?",
    "If A can complete a job in 10 days and B in 15 days, how long will they take together?",
    "Find the odd one out: 3, 5, 11, 14, 17, 23.",
    "A bag contains 5 red and 3 blue balls. What is the probability of drawing a blue ball?",
    "If 40% of a number is 72, what is the number?",
]

def _question_tokens(question):
    stop_words = {
        "what", "how", "why", "when", "where", "which",
        "would", "could", "should", "can", "you", "your",
        "the", "a", "an", "is", "are", "was", "were",
        "to", "in", "on", "of", "for", "and", "or",
        "with", "from", "using", "use", "used", "does",
        "do", "did", "this", "that", "it", "one"
    }

    words = re.findall(r"[a-z0-9+#.]+", question.lower())
    return {word for word in words if word not in stop_words}


def _is_semantic_duplicate(question, existing_questions):
    tokens = _question_tokens(question)

    if not tokens:
        return False

    def normalize_tokens(words):
        normalized = set()

        for word in words:
            # Treat simple singular/plural forms as equivalent.
            if len(word) > 4 and word.endswith("ies"):
                word = word[:-3] + "y"
            elif len(word) > 3 and word.endswith("s"):
                word = word[:-1]

            normalized.add(word)

        return normalized

    tokens = normalize_tokens(tokens)

    for existing in existing_questions:
        existing_tokens = normalize_tokens(
            _question_tokens(existing)
        )

        if not existing_tokens:
            continue

        intersection = len(tokens & existing_tokens)
        smaller_set = min(len(tokens), len(existing_tokens))

        overlap = intersection / smaller_set if smaller_set else 0

        if overlap >= 0.60:
            return True

    return False


def _unique(items, count, single_focus=False):
    result = []

    for item in items:
        if not isinstance(item, str):
            continue

        item = item.strip()

        if not item:
            continue

        if single_focus and item.count("?") != 1:
            continue

        if _is_semantic_duplicate(item, result):
            continue

        result.append(item)

        if len(result) >= count:
            break

    return result

def _fallback_plan(resume_text, skill):
    """Build a 20-question fallback with balanced question categories."""

    def unique_exact(items, count):
        result = []
        seen = set()

        for item in items:
            if not isinstance(item, str):
                continue

            item = item.strip()
            key = re.sub(r"\s+", " ", item).casefold()

            if not key or key in seen:
                continue

            seen.add(key)
            result.append(item)

            if len(result) >= count:
                break

        return result

    technical = _fallback_resume_technical(resume_text, skill)

    if len(technical) < TECHNICAL_QUESTION_COUNT:
        extra = TECHNICAL_FALLBACKS.get(
            skill, TECHNICAL_FALLBACKS["Python"]
        )
        technical = unique_exact(
            technical + extra, TECHNICAL_QUESTION_COUNT
        )

    programming = PROGRAMMING_FALLBACKS.get(
        skill, PROGRAMMING_FALLBACKS["Python"]
    )
    aptitude = APTITUDE_FALLBACKS

    seed = int(
        hashlib.sha256(
            str(resume_text or "").encode("utf-8")
        ).hexdigest()[:8],
        16,
    )

    programming = (
        programming[seed % len(programming):]
        + programming[:seed % len(programming)]
    )

    aptitude_offset = (seed // 13) % len(aptitude)
    aptitude = (
        aptitude[aptitude_offset:]
        + aptitude[:aptitude_offset]
    )

    return (
        unique_exact(technical, TECHNICAL_QUESTION_COUNT)
        + unique_exact(programming, PROGRAMMING_QUESTION_COUNT)
        + unique_exact(aptitude, APTITUDE_QUESTION_COUNT)
    )

def _gemini_client():
    """Create a bounded Gemini client; never log secrets."""
    if not GEMINI_API_KEY:
        return None
    timeout_ms = int(os.getenv("GEMINI_QUESTION_TIMEOUT_MS", "15000"))
    timeout_ms = max(3000, min(timeout_ms, 60000))
    retries = int(os.getenv("GEMINI_HTTP_RETRY_ATTEMPTS", "1"))
    retries = max(1, min(retries, 2))
    return genai.Client(
        api_key=GEMINI_API_KEY,
        http_options=types.HttpOptions(
            timeout=timeout_ms,
            retry_options=types.HttpRetryOptions(
                attempts=retries,
                initial_delay=0.3,
                max_delay=1.5,
                jitter=0.1,
            ),
        ),
    )


def _resume_facts(resume_text: str):
    """Extract only literal facts present in the supplied resume text."""
    text = str(resume_text or "")
    lower = text.lower()
    known = [
        "Python", "Java", "JavaScript", "TypeScript", "C++", "C#", "C",
        "React", "Node.js", "Express", "Spring Boot", "FastAPI", "Django", "Flask",
        "HTML", "CSS", "SQL", "PostgreSQL", "MySQL", "MongoDB", "SQLite",
        "SQLAlchemy", "Docker", "AWS", "Git", "GitHub", "Pandas", "NumPy",
        "TensorFlow", "PyTorch", "Machine Learning", "Deep Learning",
        "Artificial Intelligence", "REST APIs"
    ]
    skills = [
    item for item in known
    if re.search(
        r"(?<![a-z0-9])" + re.escape(item.lower()) + r"(?![a-z0-9])",
        lower
    )
]

    lines = [re.sub(r"\s+", " ", line).strip(" •\t-") for line in text.splitlines()]
    headings = {"projects", "academic projects", "project", "experience", "work experience", "internship", "education", "skills", "technical skills", "certifications"}
    projects = []
    in_projects = False
    for line in lines:
        norm = line.lower().strip().rstrip(":")
        if norm in headings:
            in_projects = norm in {"projects", "academic projects", "project"}
            continue
        if in_projects and 3 <= len(line) <= 100 and not line.endswith((".", ";")):
            if not re.search(r"\b(developed|built|created|implemented|designed|using|worked|responsible)\b", line, re.I):
                if line.lower() not in {x.lower() for x in projects}:
                    projects.append(line)
        if len(projects) >= 6:
            break

    # Keep concise, literal snippets for model grounding.
    snippets = []
    for line in lines:
        if len(line) >= 35 and re.search(r"\b(developed|built|created|implemented|designed|integrated|optimized|deployed|trained|analyzed)\b", line, re.I):
            snippets.append(line[:260])
        if len(snippets) >= 8:
            break
    return {"skills": skills[:20], "projects": projects[:6], "evidence": snippets[:8]}


def _fallback_resume_technical(resume_text: str, skill: str):
    """Prioritize implementation evidence and project-specific questions."""
    facts = _resume_facts(resume_text)
    skills = facts["skills"] or [skill]
    projects = facts["projects"]
    evidence = facts["evidence"]

    questions = []

    # First priority: actual implementation evidence from the resume.
    for snippet in evidence:
        short = snippet[:150].rstrip(" .")
        questions.append(
            f"Your resume states: '{short}'. "
            "Explain the implementation approach and how you verified the result."
        )

    # Second priority: different aspects of the candidate's projects.
    for project in projects:
        questions.extend([
            f"What specific technical problem does '{project}' solve, "
            "and how does its main workflow address it?",
            f"What technical challenge would you consider when developing '{project}', "
"and how would you approach solving it?",
        ])

    # Third priority: practical application of individual technologies.
    skill_questions = [
        "Describe an actual implementation where you used {tech}. "
        "What responsibility did it handle?",
        "What limitation of {tech} did you need to consider in your work?",
        "How would you troubleshoot a failure involving {tech} "
        "in one of your projects?",
    ]

    for index, tech in enumerate(skills):
        questions.append(
            skill_questions[index % len(skill_questions)].format(tech=tech)
        )

    # Use generic questions only if resume facts are insufficient.
        if not questions:
         questions = TECHNICAL_FALLBACKS.get(
            skill, TECHNICAL_FALLBACKS["Python"]
        )

    unique_questions = []
    seen = set()

    for question in questions:
        key = re.sub(r"\s+", " ", question).strip().casefold()

        if key and key not in seen:
            seen.add(key)
            unique_questions.append(question)

        if len(unique_questions) >= TECHNICAL_QUESTION_COUNT:
            break

    return unique_questions

def generate_adaptive_question(
    resume_text: str,
    skill: str,
    history: list,
    section: str,
    difficulty: str,
    asked_questions: list,
):
    """Generate the next question using resume facts and the candidate's actual answer history."""
    section = section if section in {"technical", "programming", "aptitude"} else "technical"
    difficulty = difficulty if difficulty in {"easier", "same", "harder"} else "same"
    history = history if isinstance(history, list) else []
    asked = {str(q).strip().lower() for q in (asked_questions or []) if q}
    facts = _resume_facts(resume_text)

    if GEMINI_API_KEY:
        try:
            client = _gemini_client()
            prompt = f"""You are conducting a live adaptive technical mock interview for INTERVIA.
Generate exactly ONE next interview question. It must depend on the candidate's resume AND their previous answers, not a static question bank.

SECTION: {section}
DIFFICULTY: {difficulty} (easier = clarify fundamentals; same = probe a gap at similar level; harder = deeper trade-off/design/edge case)
PRIMARY SKILL: {skill}
RESUME FACTS (only these may be treated as facts):
{json.dumps(facts, ensure_ascii=False)}
RESUME EXCERPT:
{str(resume_text or '')[:10000]}
RECENT INTERVIEW HISTORY (oldest to newest):
{json.dumps(history[-6:], ensure_ascii=False)}
ALREADY ASKED (do not repeat or paraphrase):
{json.dumps(list(asked)[:30], ensure_ascii=False)}

Rules:
- Technical section: ask a focused question about an actual project, skill, implementation choice or evidence in the resume. If the latest answer is weak, clarify the missing foundational idea. If strong, ask a deeper follow-up tied to the same topic or a different resume fact.
- Programming section: ask a distinct practical coding/algorithm problem using the candidate's strongest listed language; vary the problem, not just wording.
- Aptitude section: ask a distinct moderate logical/numerical reasoning problem; do not make it resume-dependent.
- Ask one question only, no preamble, no answer, no hints, no multi-part compound question.
- Never invent a project, employer, achievement, technology or responsibility.
Return only JSON: {{"question":"..."}}.
"""
            response = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.8,
                    max_output_tokens=180,
                ),
            )
            data = json.loads((response.text or "").strip())
            question = str(data.get("question", "")).strip() if isinstance(data, dict) else ""
            if question and question.count("?") >= 1 and question.lower() not in asked:
                return question
        except Exception as exc:
            print(f"WARNING: Adaptive question generation failed ({type(exc).__name__}); using contextual fallback.")

    # Contextual fallback remains category-aware and avoids repeats.
    if section == "technical":
        candidates = _fallback_resume_technical(resume_text, skill)
        if difficulty == "harder":
            candidates = [
                f"What trade-off would you consider when scaling or extending this resume-listed work: {facts['projects'][0] if facts['projects'] else skill}?",
                f"How would you diagnose a production issue involving {facts['skills'][0] if facts['skills'] else skill}?",
            ] + candidates
        elif difficulty == "easier":
            candidates = [
                f"In simple terms, what problem does {facts['projects'][0] if facts['projects'] else 'one project on your resume'} solve?",
                f"What is the main purpose of {facts['skills'][0] if facts['skills'] else skill} in application development?",
            ] + candidates
    elif section == "programming":
        candidates = PROGRAMMING_FALLBACKS.get(skill, PROGRAMMING_FALLBACKS["Python"])
    else:
        candidates = APTITUDE_FALLBACKS

    for candidate in candidates:
        if candidate.strip().lower() not in asked:
            return candidate
    # Last-resort novel question grounded in available facts.
    if section == "technical":
        subject = facts["projects"][0] if facts["projects"] else (facts["skills"][0] if facts["skills"] else skill)
        return f"What would you improve first about {subject}, and what evidence would show the improvement worked?"
    return f"Explain a different practical approach to solving a {section} problem, including the key steps."

def generate_resume_questions(resume_text: str, skill: str):
    """Generate a 20-question resume-grounded plan; use factual fallback on provider failure."""
    resume_text = str(resume_text or "").strip()
    if not resume_text:
        return _fallback_plan(resume_text, skill)
    if not GEMINI_API_KEY:
        print("WARNING: GEMINI_API_KEY missing; using resume-grounded fallback questions.")
        return _fallback_plan(resume_text, skill)

    facts = _resume_facts(resume_text)
    prompt = f"""You are INTERVIA's technical interviewer. Create a fresh interview for THIS candidate only.
Return exactly 20 distinct questions in JSON with keys technical (12), programming (4), aptitude (4).

CANDIDATE PRIMARY SKILL: {skill}
EXTRACTED RESUME FACTS: {json.dumps(facts, ensure_ascii=False)}
FULL RESUME TEXT:
---
{resume_text[:18000]}
---

TECHNICAL 1-12:
- Each question must be traceable to a specific fact in this resume: a named project, technology, work/internship item, implementation detail or achievement.
- Spread questions across multiple projects/skills when available. Do not ask twelve generic questions about the primary language.
- Never invent facts or imply the candidate used a technology in a particular project unless the resume says so.
- Ask one clear, focused question per item. No multi-part questions.
PROGRAMMING 13-16:
- Four different moderate coding/problem-solving tasks suitable for the candidate's listed programming language.
- Do not repeat common task types; make each problem meaningfully different.
APTITUDE 17-20:
- Four different moderate logical/numerical reasoning questions.
- Use distinct topics and values.
GLOBAL:
- Questions must be specific and not paraphrases of each other.
- Return only valid JSON. Do not include answers, explanations, markdown or comments.
"""
    try:
        client = _gemini_client()
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.85,
                response_mime_type="application/json",
                max_output_tokens=2200,
            ),
        )
        raw = (response.text or "").strip()
        if raw.startswith("```"):
            raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.IGNORECASE).strip()
        data = json.loads(raw)
        technical = _unique(data.get("technical", []), TECHNICAL_QUESTION_COUNT, single_focus=True)
        programming = _unique(data.get("programming", []), PROGRAMMING_QUESTION_COUNT)
        aptitude = _unique(data.get("aptitude", []), APTITUDE_QUESTION_COUNT)
        if len(technical) == 12 and len(programming) == 4 and len(aptitude) == 4:
            plan = technical + programming + aptitude
            print("Gemini generated a candidate-specific 20-question interview plan.")
            return plan
        print("WARNING: Gemini returned an incomplete/invalid question plan; using resume-grounded fallback.")
    except Exception as exc:
        print(f"WARNING: Resume question generation failed ({type(exc).__name__}); using resume-grounded fallback.")
    return _fallback_plan(resume_text, skill)
