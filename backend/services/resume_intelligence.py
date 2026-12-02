
import re


SKILL_KEYWORDS = [
    # Programming languages
    "JavaScript", "TypeScript", "Python", "Java", "C++", "C",
    "C#", "PHP", "SQL", "R", "Go", "Rust", "Kotlin", "Swift",

    # Web and backend
    "React.js", "React", "Next.js", "Node.js", "Express.js",
    "Express", "FastAPI", "Django", "Flask", "HTML5", "HTML",
    "Tailwind CSS", "CSS3", "CSS", "REST APIs", "GraphQL",

    # Databases and tools
    "PostgreSQL", "MySQL", "MongoDB", "SQLite", "SQLAlchemy",
    "Firebase", "Redis", "GitHub", "Git", "Docker", "Kubernetes",
    "AWS", "Azure",

    # AI and data
    "Machine Learning", "Deep Learning", "Artificial Intelligence",
    "Data Science", "Prompt Engineering", "Pandas", "NumPy",
    "TensorFlow", "PyTorch", "OpenCV",

    # UI/UX and design
    "Adobe Photoshop", "Photoshop", "Adobe XD", "Figma",
    "Adobe Illustrator", "Illustrator", "Canva", "Sketch",
    "Wireframing", "Prototyping", "User Flows",
    "Responsive Design", "User Experience", "User Interface",
    "Product Design", "Design Research", "Miro", "Notion",
    "Trello",

    # Video and creative tools
    "Adobe Premiere Pro", "Premiere Pro", "After Effects",
    "DaVinci Resolve", "CapCut", "VN",
]


SECTION_HEADINGS = {
    "projects": [
        "projects", "project", "academic projects",
        "personal projects", "key projects"
    ],
    "experience": [
        "experience", "work experience", "professional experience",
        "internship", "internships", "employment history"
    ],
    "skills": [
        "skills", "technical skills", "design skills",
        "core competencies", "technical expertise",
        "key skills", "areas of expertise",
        "technical proficiencies", "tools and technologies",
        "tools & technologies", "technical toolkit"
    ],
    "achievements": [
        "achievements", "certifications", "certifications & training",
        "awards", "accomplishments"
    ],
}

ALL_HEADINGS = {
    heading.casefold()
    for values in SECTION_HEADINGS.values()
    for heading in values
}


ACTION_PATTERN = re.compile(
    r"\b(developed|designed|built|created|implemented|"
    r"integrated|engineered|deployed|led|managed|"
    r"automated|optimized|contributed|maintained|"
    r"focused|featuring|using|utilizing|leveraged)\b",
    re.IGNORECASE
)

URL_PATTERN = re.compile(
    r"(?:https?://|www\.)\S+",
    re.IGNORECASE
)

URL_FRAGMENT_PATTERN = re.compile(
    r"^(?:https?://|www\.|"
    r"(?:id|node-id|page-id|p|t|scaling|content-scaling|"
    r"starting-point-node-id)=)",
    re.IGNORECASE
)

METADATA_PATTERN = re.compile(
    r"^(?:technologies|technology|tech stack|tools used|"
    r"tools|platform|role|team size|duration)\s*:",
    re.IGNORECASE
)


def _normalize_line(line):
    line = str(line or "")
    line = line.replace("\u2022", " ")
    line = line.replace("\uf0b7", " ")
    line = re.sub(r"\s+", " ", line)
    return line.strip(" \t-–•")


def _normalize_heading(line):
    return _normalize_line(line).casefold().rstrip(":").strip()


def _is_heading(line):
    return _normalize_heading(line) in ALL_HEADINGS


def _contains_skill(text, skill):
    escaped = re.escape(skill)

    if skill.casefold() == "c":
        pattern = r"(?<![A-Za-z0-9+#])C(?![A-Za-z0-9+#])"
    else:
        pattern = (
            r"(?<![A-Za-z0-9+#])"
            + escaped
            + r"(?![A-Za-z0-9+#])"
        )

    return bool(re.search(pattern, text, re.IGNORECASE))


def _section_lines(text, section_names):
    wanted = {name.casefold() for name in section_names}
    lines = []
    active = False

    for raw_line in str(text or "").splitlines():
        line = _normalize_line(raw_line)

        if not line:
            continue

        normalized = _normalize_heading(line)

        if normalized in ALL_HEADINGS:
            if active:
                break

            if normalized in wanted:
                active = True

            continue

        if active:
            lines.append(line)

    return lines


def extract_section(text, section_names, next_sections=None):
    return "\n".join(
        _section_lines(text, section_names)
    ).strip()


def extract_skills(text: str):
    """
    Prefer explicitly listed skills.

    If the resume has a recognizable Skills section, only that section
    is used. Otherwise, scan the complete resume as a fallback.
    """
    skill_lines = _section_lines(
        text,
        SECTION_HEADINGS["skills"]
    )

    if skill_lines:
        search_text = "\n".join(skill_lines)
    else:
        search_text = str(text or "")

    found = []

    for skill in SKILL_KEYWORDS:
        if _contains_skill(search_text, skill):
            if skill not in found:
                found.append(skill)

    # Avoid classifying C as a separate language when C++ or C#
    # is the actual detected language.
    if "C++" in found or "C#" in found:
        found = [
            skill for skill in found
            if skill != "C"
        ]

    # Avoid duplicate names for the same technology.
    if "Adobe Premiere Pro" in found:
        found = [
            skill for skill in found
            if skill != "Premiere Pro"
        ]

    if "Adobe Photoshop" in found:
        found = [
            skill for skill in found
            if skill != "Photoshop"
        ]

    if "Adobe Illustrator" in found:
        found = [
            skill for skill in found
            if skill != "Illustrator"
        ]

    return found


def _clean_project_line(line):
    """Remove URLs and URL fragments without discarding nearby prose."""
    line = URL_PATTERN.sub(" ", line)
    return _normalize_line(line)


def _is_project_heading(line):
    if not line:
        return False

    if URL_FRAGMENT_PATTERN.match(line):
        return False

    if METADATA_PATTERN.match(line):
        return False

    if ACTION_PATTERN.search(line):
        return False

    words = line.split()

    if len(words) > 12 or len(line) > 130:
        return False

    if re.fullmatch(
        r"[\d\s./-]+|(?:19|20)\d{2}\s*[-–]\s*(?:present|current|\d{4})",
        line,
        re.IGNORECASE
    ):
        return False

    if line[0].islower():
        return False

    if line.endswith((".", ";", "!", "?", ",")):
        return False

    return True


def extract_projects(text: str):
    lines = _section_lines(
        text,
        SECTION_HEADINGS["projects"]
    )

    if not lines:
        return []

    projects = []
    current = None
    ignoring_url_continuation = False

    def save_current():
        if not current:
            return

        name = current["name"].strip(" :-–")
        description = " ".join(current["description"])
        description = re.sub(r"\s+", " ", description).strip()

        if name:
            projects.append({
                "name": name,
                "description": description
            })

    for raw_line in lines:
        if URL_PATTERN.search(raw_line):
            cleaned = _clean_project_line(raw_line)

            if not cleaned:
                ignoring_url_continuation = True
                continue

            raw_line = cleaned
            ignoring_url_continuation = True

        elif ignoring_url_continuation:
            if URL_FRAGMENT_PATTERN.match(raw_line):
                continue

            if re.match(
                r"^(?:id|node-id|page-id|p|t|scaling|"
                r"content-scaling|starting-point-node-id)=",
                raw_line,
                re.IGNORECASE
            ):
                continue

            ignoring_url_continuation = False

        line = _clean_project_line(raw_line)

        if not line:
            continue

        if URL_FRAGMENT_PATTERN.match(line):
            continue

        if METADATA_PATTERN.match(line):
            if current:
                current["description"].append(line)
            continue

        if _is_project_heading(line):
            save_current()
            current = {
                "name": line,
                "description": []
            }
            continue

        if current:
            current["description"].append(line)

    save_current()

    unique = []
    seen = set()

    for project in projects:
        key = re.sub(
            r"\W+",
            " ",
            project["name"].casefold()
        ).strip()

        if key and key not in seen:
            seen.add(key)
            unique.append(project)

    return unique[:30]


def extract_experience(text: str):
    lines = _section_lines(
        text,
        SECTION_HEADINGS["experience"]
    )

    return "\n".join(lines)[:5000]


def analyze_resume(text: str):
    return {
        "skills": extract_skills(text),
        "projects": extract_projects(text),
        "experience": extract_experience(text),
    }
