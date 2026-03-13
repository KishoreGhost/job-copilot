"""
Resume text → structured data parser using regex/heuristics (no LLM).
"""
import re
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class ExperienceEntry:
    company: str = ""
    title: str = ""
    start_date: str = ""
    end_date: str = ""
    description: str = ""


@dataclass
class EducationEntry:
    degree: str = ""
    institution: str = ""
    year: str = ""


@dataclass
class ParsedResume:
    name: str = ""
    email: str = ""
    phone: str = ""
    summary: str = ""
    skills: List[str] = field(default_factory=list)
    experience: List[ExperienceEntry] = field(default_factory=list)
    education: List[EducationEntry] = field(default_factory=list)
    current_title: str = ""
    current_company: str = ""
    total_years: int = 0


# ── Section header patterns ──────────────────────────────────────

_SECTION_PATTERNS = {
    "summary": re.compile(
        r"^(?:summary|profile|objective|about\s*me|professional\s*summary|career\s*objective)\s*:?\s*$",
        re.IGNORECASE,
    ),
    "skills": re.compile(
        r"^(?:skills|key\s*skills|technical\s*skills|core\s*competencies|technologies)\s*:?\s*$",
        re.IGNORECASE,
    ),
    "experience": re.compile(
        r"^(?:experience|work\s*experience|professional\s*experience|employment|work\s*history)\s*:?\s*$",
        re.IGNORECASE,
    ),
    "education": re.compile(
        r"^(?:education|academic|qualifications|academics)\s*:?\s*$",
        re.IGNORECASE,
    ),
}

# ── Extraction helpers ───────────────────────────────────────────

_EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
_PHONE_RE = re.compile(
    r"(?:\+?\d{1,3}[\s-]?)?"       # country code
    r"(?:\(?\d{2,5}\)?[\s-]?)?"     # area code
    r"\d{4,5}[\s-]?\d{4,5}"        # number
)
_DATE_RANGE_RE = re.compile(
    r"((?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*[\s,]*\d{2,4}|"
    r"\d{1,2}[/-]\d{2,4}|\d{4})"
    r"\s*(?:[-–—to]+)\s*"
    r"((?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*[\s,]*\d{2,4}|"
    r"\d{1,2}[/-]\d{2,4}|\d{4}|present|current|till\s*date|ongoing)",
    re.IGNORECASE,
)
_YEAR_RE = re.compile(r"\b((?:19|20)\d{2})\b")
_YEARS_EXP_RE = re.compile(r"(\d+)\+?\s*(?:years?|yrs?)", re.IGNORECASE)

_DEGREE_KEYWORDS = [
    "ph.d", "phd", "doctorate",
    "m.tech", "mtech", "m.s.", "ms", "m.sc", "msc", "mba", "m.e.", "me",
    "master",
    "b.tech", "btech", "b.e.", "be", "b.sc", "bsc", "bca", "b.com", "bcom",
    "bachelor",
    "diploma", "12th", "10th", "hsc", "ssc",
]


def parse_resume(text: str) -> ParsedResume:
    """Parse raw resume text into structured data."""
    result = ParsedResume()
    lines = [l.strip() for l in text.split("\n")]

    # ── Contact info (scan first 15 lines) ──
    header_lines = lines[:15]
    header_block = "\n".join(header_lines)

    emails = _EMAIL_RE.findall(header_block)
    if emails:
        result.email = emails[0]

    phones = _PHONE_RE.findall(header_block)
    if phones:
        result.phone = phones[0].strip()

    # Name = first non-empty line that isn't an email/phone/url
    for line in header_lines:
        if not line:
            continue
        if _EMAIL_RE.search(line) and len(line) < 60:
            continue
        if _PHONE_RE.fullmatch(line.replace(" ", "")):
            continue
        if line.startswith("http"):
            continue
        # Likely the name
        result.name = line
        break

    # ── Split into sections ──
    sections: dict[str, list[str]] = {}
    current_section: Optional[str] = None

    for line in lines:
        matched = False
        for section_name, pattern in _SECTION_PATTERNS.items():
            if pattern.match(line):
                current_section = section_name
                sections[current_section] = []
                matched = True
                break
        if not matched and current_section is not None:
            sections.setdefault(current_section, []).append(line)

    # ── Summary ──
    if "summary" in sections:
        result.summary = "\n".join(
            l for l in sections["summary"] if l
        ).strip()[:1000]
    elif not result.summary:
        # Fallback: first paragraph after name (before any section header)
        para_lines = []
        started = False
        for line in lines[1:]:
            if not line:
                if started:
                    break
                continue
            # Stop at section headers
            if any(p.match(line) for p in _SECTION_PATTERNS.values()):
                break
            para_lines.append(line)
            started = True
        if len(para_lines) >= 2:
            result.summary = " ".join(para_lines).strip()[:1000]

    # ── Skills ──
    if "skills" in sections:
        raw_skills = " ".join(sections["skills"])
        # Split on commas, pipes, bullets, semicolons
        tokens = re.split(r"[,|;•●▪►\n]+", raw_skills)
        result.skills = [
            s.strip().strip("-").strip()
            for s in tokens
            if s.strip() and len(s.strip()) < 50
        ]

    # ── Experience ──
    if "experience" in sections:
        result.experience = _parse_experience_entries(sections["experience"])
        if result.experience:
            result.current_title = result.experience[0].title
            result.current_company = result.experience[0].company

    # ── Education ──
    if "education" in sections:
        result.education = _parse_education_entries(sections["education"])

    # ── Total years ──
    yrs_match = _YEARS_EXP_RE.search(text)
    if yrs_match:
        result.total_years = int(yrs_match.group(1))
    elif result.experience:
        # Estimate from date ranges
        result.total_years = _estimate_years(result.experience)

    return result


def _parse_experience_entries(lines: list[str]) -> list[ExperienceEntry]:
    """Parse experience section into structured entries."""
    entries: list[ExperienceEntry] = []
    current: Optional[ExperienceEntry] = None

    for line in lines:
        if not line:
            continue

        date_match = _DATE_RANGE_RE.search(line)

        # Heuristic: a line with a date range likely starts a new entry
        if date_match:
            if current:
                entries.append(current)
            current = ExperienceEntry(
                start_date=date_match.group(1),
                end_date=date_match.group(2),
            )
            # Title/company is the text before the date
            before_date = line[: date_match.start()].strip().rstrip("–-—|,")
            parts = re.split(r"\s*(?:[|–—@]|\bat\b)\s*", before_date, maxsplit=1)
            if len(parts) == 2:
                current.title = parts[0].strip()
                current.company = parts[1].strip()
            elif before_date:
                current.title = before_date.strip()
        elif current is None:
            # First non-date line might be title/company
            current = ExperienceEntry()
            parts = re.split(r"\s*(?:[|–—@]|\bat\b)\s*", line, maxsplit=1)
            if len(parts) == 2:
                current.title = parts[0].strip()
                current.company = parts[1].strip()
            else:
                current.title = line.strip()
        else:
            # Description line
            desc_line = line.lstrip("-•●▪► ").strip()
            if desc_line:
                if current.description:
                    current.description += "\n" + desc_line
                else:
                    current.description = desc_line

    if current:
        entries.append(current)

    return entries


def _parse_education_entries(lines: list[str]) -> list[EducationEntry]:
    """Parse education section into structured entries."""
    entries: list[EducationEntry] = []

    combined = " ".join(l for l in lines if l)
    # Split on degree keywords to find entries
    segments = re.split(r"(?=\b(?:" + "|".join(re.escape(d) for d in _DEGREE_KEYWORDS) + r")\b)", combined, flags=re.IGNORECASE)

    for seg in segments:
        seg = seg.strip()
        if not seg:
            continue

        entry = EducationEntry()

        # Find degree
        for kw in _DEGREE_KEYWORDS:
            if re.search(r"\b" + re.escape(kw) + r"\b", seg, re.IGNORECASE):
                # Extract degree phrase (up to next comma/pipe/dash)
                deg_match = re.search(
                    r"(" + re.escape(kw) + r"[^,|;\n]*)",
                    seg, re.IGNORECASE,
                )
                if deg_match:
                    entry.degree = deg_match.group(1).strip()
                break

        if not entry.degree:
            continue

        # Find year
        years = _YEAR_RE.findall(seg)
        if years:
            entry.year = years[-1]

        # Institution = remaining text after removing degree and year
        remainder = seg
        if entry.degree:
            remainder = remainder.replace(entry.degree, "", 1)
        for y in years:
            remainder = remainder.replace(y, "", 1)
        remainder = re.sub(r"[,|;\-–—]+", " ", remainder).strip()
        if remainder:
            entry.institution = remainder.strip()

        entries.append(entry)

    return entries


def _estimate_years(experience: list[ExperienceEntry]) -> int:
    """Rough estimate of total years from experience entries."""
    years = set()
    for exp in experience:
        for date_str in [exp.start_date, exp.end_date]:
            found = _YEAR_RE.findall(date_str)
            for y in found:
                years.add(int(y))

    if len(years) >= 2:
        return max(years) - min(years)
    return 0


def generate_headline(title: str, years: int) -> str:
    """Generate a resume headline from title and experience."""
    if title and years:
        return f"{title} with {years}+ years of experience"
    if title:
        return title
    if years:
        return f"Professional with {years}+ years of experience"
    return "Experienced Professional"
