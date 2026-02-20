import streamlit as st
import json
import os
import io
import re
from datetime import datetime
from groq import Groq
from fpdf import FPDF

# --- Config ---
API_KEY = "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"
USERS_DIR = "users"

GENERAL_TOPICS = [
    "Science", "History", "Geography", "Mathematics", "Literature",
    "Technology", "Sports", "Movies & TV", "Music", "General Knowledge",
]

DIFFICULTY_CONFIG = {
    "Easy":   {"questions": 5,  "emoji": "🟢", "color": "#28a745"},
    "Medium": {"questions": 7,  "emoji": "🟡", "color": "#ffc107"},
    "Hard":   {"questions": 10, "emoji": "🔴", "color": "#dc3545"},
}


# ============================================================
# USER FOLDER SYSTEM
# ============================================================
def sanitize_name(name):
    """Create a safe folder name from user's name."""
    safe = re.sub(r'[^\w\s-]', '', name).strip().lower()
    safe = re.sub(r'[\s]+', '_', safe)
    return safe


def get_user_dir(name):
    safe = sanitize_name(name)
    path = os.path.join(USERS_DIR, safe)
    os.makedirs(path, exist_ok=True)
    return path


def get_user_file(name):
    return os.path.join(get_user_dir(name), "quiz_history.json")


def load_user_results(name):
    filepath = get_user_file(name)
    if os.path.exists(filepath):
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"user": name, "quizzes": []}


def save_user_results(name, data):
    filepath = get_user_file(name)
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def get_all_users():
    if not os.path.exists(USERS_DIR):
        return []
    users = []
    for folder in os.listdir(USERS_DIR):
        fp = os.path.join(USERS_DIR, folder, "quiz_history.json")
        if os.path.exists(fp):
            with open(fp, "r", encoding="utf-8") as f:
                data = json.load(f)
                users.append(data.get("user", folder))
    return users


# ============================================================
# AI FUNCTIONS
# ============================================================
def generate_quiz(topic, difficulty, num_questions):
    client = Groq(api_key=API_KEY)
    prompt = f"""Generate exactly {num_questions} multiple-choice quiz questions about "{topic}" at {difficulty} difficulty level.

Return ONLY valid JSON in this exact format, no extra text:
{{
  "questions": [
    {{
      "question": "What is ...?",
      "options": ["A) ...", "B) ...", "C) ...", "D) ..."],
      "correct": "A",
      "explanation": "Brief explanation why A is correct."
    }}
  ]
}}

Rules:
- Each question must have exactly 4 options labeled A, B, C, D
- "correct" field must be just the letter (A, B, C, or D)
- Questions should match the {difficulty} difficulty level
- Make questions interesting and educational
- Return ONLY the JSON, nothing else"""

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": "You are a quiz generator. Return only valid JSON."},
            {"role": "user", "content": prompt},
        ],
        temperature=0.7,
        max_tokens=4096,
    )
    raw = response.choices[0].message.content.strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1]
        raw = raw.rsplit("```", 1)[0]
    return json.loads(raw)


def generate_ai_report(name, topic, difficulty, score, total, pct, answers):
    """Ask AI to generate a personalized performance report."""
    client = Groq(api_key=API_KEY)

    wrong_topics = []
    for a in answers:
        if not a["is_correct"]:
            wrong_topics.append(a["question"])

    prompt = f"""Generate a detailed performance report for a quiz student.

Student: {name}
Topic: {topic}
Difficulty: {difficulty}
Score: {score}/{total} ({pct}%)

Questions they got WRONG:
{json.dumps(wrong_topics, indent=2) if wrong_topics else "None — perfect score!"}

Write a personalized report with these sections:
1. **Overall Performance** — summary of how they did
2. **Strengths** — what they demonstrated knowledge in
3. **Areas for Improvement** — specific weak spots based on wrong answers
4. **Study Recommendations** — concrete tips and resources to improve
5. **Motivation** — encouraging closing message

Keep it concise but helpful. Use plain text, no markdown headers (just section titles with colons)."""

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": "You are an educational coach. Write helpful, encouraging student reports."},
            {"role": "user", "content": prompt},
        ],
        temperature=0.7,
        max_tokens=2048,
    )
    return response.choices[0].message.content.strip()


# ============================================================
# REPORT GENERATORS (PDF / TXT / JSON)
# ============================================================
def build_report_data(name, topic, difficulty, score, total, pct, answers, questions, ai_report=""):
    detailed_answers = []
    for i, a in enumerate(answers):
        q = questions[i] if i < len(questions) else {}
        detailed_answers.append({
            "question_no": i + 1,
            "question": a["question"],
            "options": q.get("options", []),
            "your_answer": a["your_answer"],
            "correct_answer": a["correct_answer"],
            "is_correct": a["is_correct"],
            "explanation": q.get("explanation", "N/A"),
        })
    return {
        "report_generated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "student": name,
        "topic": topic,
        "difficulty": difficulty,
        "score": score,
        "total_questions": total,
        "percentage": pct,
        "ai_report": ai_report,
        "detailed_answers": detailed_answers,
    }


def _safe(text):
    """Make text safe for PDF (latin-1)."""
    return str(text).encode('latin-1', 'replace').decode('latin-1')


def generate_txt_report(data):
    lines = []
    lines.append("=" * 65)
    lines.append("            BIMBO QUIZ - TEST REPORT")
    lines.append("=" * 65)
    lines.append("")
    lines.append(f"  Student Name : {data['student']}")
    lines.append(f"  Date         : {data['report_generated']}")
    lines.append(f"  Topic        : {data['topic']}")
    lines.append(f"  Difficulty   : {data['difficulty'].upper()}")
    lines.append(f"  Total Marks  : {data['total_questions']}")
    lines.append(f"  Marks Scored : {data['score']}")
    lines.append(f"  Percentage   : {data['percentage']}%")
    pct = data['percentage']
    if pct == 100:
        grade = "A+"
    elif pct >= 80:
        grade = "A"
    elif pct >= 60:
        grade = "B"
    elif pct >= 40:
        grade = "C"
    else:
        grade = "F"
    lines.append(f"  Grade        : {grade}")
    lines.append("")
    lines.append("=" * 65)
    lines.append("                     QUESTION PAPER & ANSWERS")
    lines.append("=" * 65)
    lines.append("")

    for a in data["detailed_answers"]:
        no = a["question_no"]
        status = "CORRECT" if a["is_correct"] else "WRONG"
        marks = "1/1" if a["is_correct"] else "0/1"

        lines.append(f"  Q{no}. {a['question']}")
        lines.append("")
        for opt in a.get("options", []):
            marker = ""
            opt_letter = opt[0] if opt else ""
            if opt_letter == a["your_answer"] and opt_letter == a["correct_answer"]:
                marker = "  << Your Answer (Correct)"
            elif opt_letter == a["your_answer"]:
                marker = "  << Your Answer"
            elif opt_letter == a["correct_answer"]:
                marker = "  << Correct Answer"
            lines.append(f"      {opt}{marker}")
        lines.append("")
        lines.append(f"      Result: [{status}]  Marks: {marks}")
        lines.append(f"      Explanation: {a.get('explanation', 'N/A')}")
        lines.append("")
        lines.append("  " + "-" * 55)
        lines.append("")

    lines.append("")
    lines.append("=" * 65)
    lines.append("                     SCORE SUMMARY")
    lines.append("=" * 65)
    lines.append("")
    correct = sum(1 for a in data["detailed_answers"] if a["is_correct"])
    wrong = data["total_questions"] - correct
    lines.append(f"  Total Questions : {data['total_questions']}")
    lines.append(f"  Correct Answers : {correct}")
    lines.append(f"  Wrong Answers   : {wrong}")
    lines.append(f"  Score           : {data['score']}/{data['total_questions']}")
    lines.append(f"  Percentage      : {data['percentage']}%")
    lines.append(f"  Grade           : {grade}")
    lines.append("")

    if data.get("ai_report"):
        lines.append("=" * 65)
        lines.append("                     AI PERFORMANCE ANALYSIS")
        lines.append("=" * 65)
        lines.append("")
        lines.append(data["ai_report"])
        lines.append("")

    lines.append("=" * 65)
    lines.append("  Generated by BIMBO QUIZ")
    lines.append("=" * 65)
    return "\n".join(lines)


def generate_pdf_report(data):
    LM = 15        # left margin
    W = 180        # content width (210 - 15 - 15)
    IND = 25       # indent for options
    IW = 170       # indented width

    pdf = FPDF()
    pdf.set_left_margin(LM)
    pdf.set_right_margin(LM)
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.add_page()

    def reset_x():
        pdf.set_x(LM)

    # --- Header banner ---
    pdf.set_fill_color(102, 126, 234)
    pdf.rect(0, 0, 210, 50, 'F')
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 24)
    pdf.set_xy(LM, 10)
    pdf.cell(W, 14, "BIMBO QUIZ", ln=True, align="C")
    reset_x()
    pdf.set_font("Helvetica", "", 13)
    pdf.cell(W, 8, "Test Report", ln=True, align="C")
    reset_x()
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(W, 7, f"Generated: {data['report_generated']}", ln=True, align="C")

    # --- Student info box ---
    pdf.set_text_color(0, 0, 0)
    pdf.set_fill_color(245, 247, 250)
    pdf.rect(LM, 55, W, 45, 'F')
    pdf.set_draw_color(102, 126, 234)
    pdf.rect(LM, 55, W, 45, 'D')

    pdf.set_xy(20, 58)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(30, 8, "Student:")
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(55, 8, _safe(data['student']))
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(20, 8, "Date:")
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(55, 8, data['report_generated'])

    pdf.set_xy(20, 67)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(30, 8, "Topic:")
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(55, 8, _safe(data['topic']))
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(20, 8, "Level:")
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(55, 8, data['difficulty'].upper())

    # Score row
    pdf.set_xy(20, 78)
    pct = data['percentage']
    if pct == 100:
        grade = "A+"
    elif pct >= 80:
        grade = "A"
    elif pct >= 60:
        grade = "B"
    elif pct >= 40:
        grade = "C"
    else:
        grade = "F"
    pdf.set_font("Helvetica", "B", 13)
    pdf.set_text_color(102, 126, 234)
    pdf.cell(60, 10, f"Score: {data['score']}/{data['total_questions']}  ({pct}%)")
    pdf.cell(40, 10, f"Grade: {grade}")

    correct_count = sum(1 for a in data["detailed_answers"] if a["is_correct"])
    wrong_count = data["total_questions"] - correct_count
    pdf.set_font("Helvetica", "", 11)
    pdf.set_text_color(40, 167, 69)
    pdf.cell(30, 10, f"Correct: {correct_count}")
    pdf.set_text_color(220, 53, 69)
    pdf.cell(30, 10, f"Wrong: {wrong_count}")

    # --- Question & Answer Section ---
    pdf.set_xy(LM, 108)
    pdf.set_text_color(102, 126, 234)
    pdf.set_font("Helvetica", "B", 15)
    pdf.cell(W, 10, "Questions & Answers", ln=True)
    pdf.set_draw_color(102, 126, 234)
    pdf.line(LM, pdf.get_y(), LM + W, pdf.get_y())
    pdf.ln(4)

    for a in data["detailed_answers"]:
        if pdf.get_y() > 220:
            pdf.add_page()

        no = a["question_no"]
        is_correct = a["is_correct"]

        # Question text
        reset_x()
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(0, 0, 0)
        pdf.multi_cell(W, 7, _safe(f"Q{no}. {a['question']}"))

        # Options
        for opt in a.get("options", []):
            opt_letter = opt[0] if opt else ""
            is_user_pick = opt_letter == a["your_answer"]
            is_answer = opt_letter == a["correct_answer"]

            if is_answer and is_user_pick:
                pdf.set_text_color(40, 167, 69)
                pdf.set_font("Helvetica", "B", 10)
                marker = "  >> Your Answer (Correct)"
            elif is_user_pick:
                pdf.set_text_color(220, 53, 69)
                pdf.set_font("Helvetica", "B", 10)
                marker = "  >> Your Answer"
            elif is_answer:
                pdf.set_text_color(40, 167, 69)
                pdf.set_font("Helvetica", "", 10)
                marker = "  << Correct Answer"
            else:
                pdf.set_text_color(80, 80, 80)
                pdf.set_font("Helvetica", "", 10)
                marker = ""

            pdf.set_x(IND)
            pdf.multi_cell(IW, 6, _safe(f"{opt}{marker}"))

        # Explanation
        pdf.set_font("Helvetica", "I", 9)
        pdf.set_text_color(100, 100, 100)
        pdf.set_x(IND)
        pdf.multi_cell(IW, 6, _safe(f"Explanation: {a.get('explanation', 'N/A')}"))

        # Status badge
        if is_correct:
            pdf.set_text_color(40, 167, 69)
            badge = "CORRECT  [1/1]"
        else:
            pdf.set_text_color(220, 53, 69)
            badge = "WRONG  [0/1]"
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_x(IND)
        pdf.cell(IW, 6, badge, ln=True)

        # Separator
        pdf.set_draw_color(220, 220, 220)
        pdf.set_text_color(0, 0, 0)
        pdf.ln(2)
        pdf.line(20, pdf.get_y(), 190, pdf.get_y())
        pdf.ln(4)

    # --- AI Analysis (if available) ---
    if data.get("ai_report"):
        if pdf.get_y() > 200:
            pdf.add_page()
        pdf.ln(3)
        reset_x()
        pdf.set_text_color(102, 126, 234)
        pdf.set_font("Helvetica", "B", 15)
        pdf.cell(W, 10, "AI Performance Analysis", ln=True)
        pdf.set_draw_color(102, 126, 234)
        pdf.line(LM, pdf.get_y(), LM + W, pdf.get_y())
        pdf.ln(4)
        pdf.set_text_color(0, 0, 0)
        pdf.set_font("Helvetica", "", 10)
        for line in data["ai_report"].split("\n"):
            reset_x()
            pdf.multi_cell(W, 6, _safe(line))

    # --- Footer ---
    pdf.ln(15)
    pdf.set_draw_color(102, 126, 234)
    pdf.line(LM, pdf.get_y(), LM + W, pdf.get_y())
    pdf.ln(5)
    reset_x()
    pdf.set_font("Helvetica", "I", 9)
    pdf.set_text_color(150, 150, 150)
    pdf.cell(W, 8, "Generated by BIMBO QUIZ", align="C")

    return bytes(pdf.output())


# ============================================================
# PAGE CONFIG & CSS
# ============================================================
st.set_page_config(page_title="BIMBO QUIZ", page_icon="🧠", layout="centered")

st.markdown("""
<style>
    /* ========== BASE THEME ========== */
    :root {
        --accent: #6C63FF;
        --accent2: #FF6584;
        --accent3: #43E97B;
        --bg-card: rgba(255,255,255,0.06);
        --bg-card-hover: rgba(255,255,255,0.10);
        --border: rgba(255,255,255,0.08);
        --text-primary: #EAEAEA;
        --text-secondary: #A0A0A0;
        --green: #43E97B;
        --red: #FF6584;
        --yellow: #FFD93D;
        --gradient1: linear-gradient(135deg, #6C63FF 0%, #3B82F6 100%);
        --gradient2: linear-gradient(135deg, #FF6584 0%, #FF8A5C 100%);
        --gradient3: linear-gradient(135deg, #43E97B 0%, #38F9D7 100%);
        --shadow-accent: rgba(108,99,255,0.35);
    }

    /* ========== GLOBAL ========== */
    .stApp { }

    .main-title {
        text-align: center; font-size: 2.8rem; font-weight: 800;
        margin-bottom: 5px; letter-spacing: -1.5px;
        background: var(--gradient1);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    }
    .sub-title {
        text-align: center; color: var(--text-secondary);
        margin-top: 0; font-size: 1.1rem;
    }

    /* ========== WELCOME HERO ========== */
    .welcome-hero {
        text-align: center; padding: 50px 20px; border-radius: 24px;
        margin-bottom: 30px;
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
        border: 1px solid rgba(108,99,255,0.3);
        box-shadow: 0 20px 60px rgba(0,0,0,0.3), inset 0 1px 0 rgba(255,255,255,0.05);
        position: relative; overflow: hidden;
    }
    .welcome-hero::before {
        content: ''; position: absolute; top: -50%; left: -50%;
        width: 200%; height: 200%;
        background: radial-gradient(circle, rgba(108,99,255,0.1) 0%, transparent 60%);
        animation: pulse 4s ease-in-out infinite;
    }
    @keyframes pulse {
        0%, 100% { transform: scale(1); opacity: 0.5; }
        50% { transform: scale(1.1); opacity: 1; }
    }

    /* ========== SCORE BOX ========== */
    .score-box {
        text-align: center; padding: 40px 20px; border-radius: 24px;
        background: linear-gradient(135deg, #6C63FF 0%, #3B82F6 50%, #8B5CF6 100%);
        color: white; margin: 20px 0;
        box-shadow: 0 15px 50px var(--shadow-accent);
        position: relative; overflow: hidden;
    }
    .score-box::after {
        content: ''; position: absolute; top: 0; left: 0;
        width: 100%; height: 100%;
        background: linear-gradient(45deg, transparent 40%, rgba(255,255,255,0.1) 50%, transparent 60%);
        animation: shimmer 3s infinite;
    }
    @keyframes shimmer {
        0% { transform: translateX(-100%); }
        100% { transform: translateX(100%); }
    }
    .score-big { font-size: 4rem; font-weight: 800; position: relative; z-index: 1; }

    /* ========== STAT CARDS ========== */
    .stat-card {
        background: var(--bg-card); padding: 22px 15px; border-radius: 16px;
        text-align: center; border: 1px solid var(--border);
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        backdrop-filter: blur(10px);
    }
    .stat-card:hover {
        transform: translateY(-5px);
        box-shadow: 0 10px 30px rgba(0,0,0,0.2);
        border-color: var(--accent);
    }
    .stat-card b { color: var(--text-secondary); font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.5px; }
    .stat-card br + * { font-size: 1.2rem; font-weight: 700; }

    /* ========== QUIZ OPTIONS ========== */
    .correct {
        background: linear-gradient(135deg, rgba(67,233,123,0.15), rgba(56,249,215,0.1));
        padding: 16px 20px; border-radius: 12px;
        border-left: 5px solid var(--green); margin: 8px 0;
        animation: slideIn 0.4s cubic-bezier(0.4, 0, 0.2, 1);
        color: var(--green); font-weight: 600;
    }
    .wrong {
        background: linear-gradient(135deg, rgba(255,101,132,0.15), rgba(255,138,92,0.1));
        padding: 16px 20px; border-radius: 12px;
        border-left: 5px solid var(--red); margin: 8px 0;
        animation: slideIn 0.4s cubic-bezier(0.4, 0, 0.2, 1);
        color: var(--red); font-weight: 600;
    }
    .neutral-opt {
        padding: 16px 20px; border-radius: 12px; margin: 8px 0;
        border-left: 5px solid rgba(255,255,255,0.1);
        color: var(--text-secondary);
    }

    /* ========== DIFF CARDS ========== */
    .diff-card {
        text-align: center; padding: 24px 15px; border-radius: 18px;
        border: 2px solid var(--border);
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        cursor: pointer;
        background: var(--bg-card);
    }
    .diff-card:hover {
        transform: translateY(-4px) scale(1.02);
        box-shadow: 0 10px 30px rgba(0,0,0,0.2);
        border-color: var(--accent);
    }

    /* ========== QUESTION COUNTER ========== */
    .q-counter {
        background: var(--gradient1);
        color: white; padding: 6px 20px; border-radius: 25px;
        font-weight: 700; font-size: 0.9rem; display: inline-block;
        box-shadow: 0 4px 15px var(--shadow-accent);
    }

    /* ========== USER BADGE ========== */
    .user-badge {
        display: inline-block; padding: 6px 18px; border-radius: 25px;
        background: var(--gradient1);
        color: white; font-size: 0.85rem; font-weight: 700;
        box-shadow: 0 4px 15px var(--shadow-accent);
    }

    /* ========== REPORT BOX ========== */
    .report-box {
        background: var(--bg-card); padding: 28px; border-radius: 18px;
        border: 1px solid var(--border); margin: 15px 0;
        line-height: 1.8; white-space: pre-wrap;
    }

    /* ========== DOWNLOAD CARD ========== */
    .dl-card {
        text-align: center; padding: 20px; border-radius: 16px;
        border: 2px dashed var(--border);
        transition: all 0.3s; cursor: pointer;
    }
    .dl-card:hover {
        border-color: var(--accent); background: var(--bg-card-hover);
    }

    /* ========== BUTTONS ========== */
    div.stButton > button {
        border-radius: 12px; font-weight: 700; transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        letter-spacing: 0.3px;
    }
    div.stButton > button:hover {
        transform: translateY(-3px);
        box-shadow: 0 8px 25px rgba(0,0,0,0.25);
    }
    div.stButton > button[kind="primary"] {
        background: var(--gradient1) !important;
        border: none !important;
    }
    div.stButton > button[kind="primary"]:hover {
        box-shadow: 0 8px 30px var(--shadow-accent);
    }

    /* ========== DOWNLOAD BUTTONS ========== */
    div.stDownloadButton > button {
        border-radius: 12px; font-weight: 700;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        border: 2px solid var(--accent) !important;
    }
    div.stDownloadButton > button:hover {
        transform: translateY(-3px);
        box-shadow: 0 8px 25px var(--shadow-accent);
        background: var(--gradient1) !important;
        color: white !important;
    }

    /* ========== EXPANDER ========== */
    .streamlit-expanderHeader {
        font-weight: 600 !important; border-radius: 12px !important;
    }

    /* ========== PROGRESS BAR ========== */
    .stProgress > div > div {
        background: var(--gradient1) !important;
    }

    /* ========== ANIMATIONS ========== */
    @keyframes slideIn {
        from { opacity: 0; transform: translateX(-15px); }
        to { opacity: 1; transform: translateX(0); }
    }
    @keyframes fadeIn {
        from { opacity: 0; transform: translateY(15px); }
        to { opacity: 1; transform: translateY(0); }
    }
    @keyframes scaleIn {
        from { opacity: 0; transform: scale(0.9); }
        to { opacity: 1; transform: scale(1); }
    }
    .fade-in { animation: fadeIn 0.6s cubic-bezier(0.4, 0, 0.2, 1); }
    .scale-in { animation: scaleIn 0.5s cubic-bezier(0.4, 0, 0.2, 1); }

    /* ========== SIDEBAR ========== */
    section[data-testid="stSidebar"] .user-badge { margin-bottom: 15px; }
    section[data-testid="stSidebar"] [data-testid="stMetric"] {
        background: var(--bg-card); padding: 15px; border-radius: 12px;
        border: 1px solid var(--border);
    }
</style>
""", unsafe_allow_html=True)


# ============================================================
# SESSION STATE
# ============================================================
defaults = {
    "page": "welcome",
    "name": "",
    "difficulty": "",
    "topic": "",
    "questions": [],
    "current_q": 0,
    "score": 0,
    "answers": [],
    "answered": False,
    "selected": None,
    "ai_report": "",
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v


# ============================================================
# PAGE: Welcome
# ============================================================
def page_welcome():
    st.markdown("""
    <div class="welcome-hero fade-in">
        <div style="font-size:4.5rem; position:relative; z-index:1;">🧠</div>
        <h1 style="margin:10px 0 5px; font-size:3rem; font-weight:800; letter-spacing:-1.5px;
            background:linear-gradient(135deg,#6C63FF,#3B82F6,#8B5CF6);
            -webkit-background-clip:text; -webkit-text-fill-color:transparent; position:relative; z-index:1;">
            BIMBO QUIZ
        </h1>
        <p style="color:#8888aa; font-size:1.15rem; margin:0; position:relative; z-index:1;">
            Test your knowledge with BIMBO QUIZ
        </p>
        <div style="margin-top:15px; display:flex; justify-content:center; gap:20px; position:relative; z-index:1;">
            <span style="color:#43E97B; font-size:0.85rem;">✦ AI Generated</span>
            <span style="color:#FFD93D; font-size:0.85rem;">✦ Instant Results</span>
            <span style="color:#FF6584; font-size:0.85rem;">✦ PDF Reports</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        name = st.text_input("👤 Enter your name to begin", placeholder="Your name here...")

        existing_users = get_all_users()
        if existing_users:
            st.caption(f"Returning players: {', '.join(existing_users)}")

        st.markdown("")
        c1, c2 = st.columns(2)
        with c1:
            if st.button("🚀 Start Quiz", type="primary", use_container_width=True):
                if name.strip():
                    st.session_state.name = name.strip()
                    st.session_state.page = "setup"
                    st.rerun()
                else:
                    st.error("Please enter your name.")
        with c2:
            if st.button("📊 View History", use_container_width=True):
                st.session_state.page = "all_history"
                st.rerun()


# ============================================================
# PAGE: Setup
# ============================================================
def page_setup():
    # Sidebar
    with st.sidebar:
        st.markdown(f'<span class="user-badge">👤 {st.session_state.name}</span>', unsafe_allow_html=True)
        user_data = load_user_results(st.session_state.name)
        total_quizzes = len(user_data.get("quizzes", []))
        st.metric("Quizzes Taken", total_quizzes)
        if total_quizzes > 0:
            avg = sum(q["percentage"] for q in user_data["quizzes"]) / total_quizzes
            st.metric("Average Score", f"{avg:.0f}%")

    st.markdown(f'<p class="main-title fade-in">👋 Hello, {st.session_state.name}!</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-title">Configure your quiz below</p>', unsafe_allow_html=True)
    st.markdown("")

    # --- Difficulty ---
    st.markdown("### ⚡ Difficulty Level")
    cols = st.columns(3)
    for i, (level, cfg) in enumerate(DIFFICULTY_CONFIG.items()):
        with cols[i]:
            selected = st.session_state.difficulty == level
            border = f"border-color:{cfg['color']}; background:rgba(102,126,234,0.05);" if selected else ""
            st.markdown(f"""
            <div class="diff-card" style="{border}">
                <div style="font-size:2rem;">{cfg['emoji']}</div>
                <div style="font-weight:700; font-size:1.1rem;">{level}</div>
                <div style="color:#888; font-size:0.85rem;">{cfg['questions']} questions</div>
            </div>
            """, unsafe_allow_html=True)
            if st.button(f"Select {level}", key=f"diff_{level}", use_container_width=True):
                st.session_state.difficulty = level
                st.rerun()

    st.markdown("")

    # --- Topic ---
    st.markdown("### 📚 Topic")
    topic_mode = st.radio(
        "Choose how to pick your topic",
        ["Pick a general topic", "Type your own topic"],
        horizontal=True,
        label_visibility="collapsed",
    )

    if topic_mode == "Pick a general topic":
        selected_topic = st.selectbox("General topics", GENERAL_TOPICS, label_visibility="collapsed")
    else:
        selected_topic = st.text_input(
            "Custom topic",
            placeholder="e.g. Quantum Physics, World War II, Python Programming...",
            label_visibility="collapsed",
        )

    st.markdown("")
    st.divider()

    if st.button("🎯 Generate Quiz", type="primary", use_container_width=True):
        if not st.session_state.difficulty:
            st.error("Please select a difficulty level.")
        elif not selected_topic or not selected_topic.strip():
            st.error("Please choose or type a topic.")
        else:
            st.session_state.topic = selected_topic.strip()
            diff = st.session_state.difficulty.lower()
            num = DIFFICULTY_CONFIG[st.session_state.difficulty]["questions"]
            with st.spinner(f"🤖 AI is generating {num} {diff} questions on **{st.session_state.topic}**..."):
                try:
                    data = generate_quiz(st.session_state.topic, diff, num)
                    st.session_state.questions = data["questions"]
                    st.session_state.current_q = 0
                    st.session_state.score = 0
                    st.session_state.answers = []
                    st.session_state.answered = False
                    st.session_state.selected = None
                    st.session_state.ai_report = ""
                    st.session_state.page = "quiz"
                    st.rerun()
                except Exception as e:
                    st.error(f"Failed to generate quiz: {e}")


# ============================================================
# PAGE: Quiz
# ============================================================
def page_quiz():
    questions = st.session_state.questions
    idx = st.session_state.current_q
    total = len(questions)
    q = questions[idx]

    # Sidebar
    with st.sidebar:
        st.markdown(f'<span class="user-badge">👤 {st.session_state.name}</span>', unsafe_allow_html=True)
        st.markdown(f"**Topic:** {st.session_state.topic}")
        st.markdown(f"**Difficulty:** {st.session_state.difficulty}")
        st.divider()
        st.markdown(f"### Score: {st.session_state.score}/{idx}")
        if idx > 0:
            pct = (st.session_state.score / idx) * 100
            st.progress(pct / 100)

    # Progress
    st.progress((idx) / total)
    st.markdown(f'<span class="q-counter">Question {idx + 1} of {total}</span>', unsafe_allow_html=True)
    st.markdown("")

    # Question
    st.markdown(f"### {q['question']}")
    st.markdown("")

    option_labels = q["options"]
    option_keys = ["A", "B", "C", "D"]

    if not st.session_state.answered:
        for i, opt in enumerate(option_labels):
            if st.button(opt, key=f"opt_{idx}_{i}", use_container_width=True):
                user_answer = option_keys[i]
                correct = q["correct"].upper()
                is_correct = user_answer == correct
                if is_correct:
                    st.session_state.score += 1
                st.session_state.answers.append({
                    "question": q["question"],
                    "your_answer": user_answer,
                    "correct_answer": correct,
                    "is_correct": is_correct,
                })
                st.session_state.selected = user_answer
                st.session_state.answered = True
                st.rerun()
    else:
        correct = q["correct"].upper()
        selected = st.session_state.selected

        for i, opt in enumerate(option_labels):
            key = option_keys[i]
            if key == correct:
                st.markdown(f'<div class="correct">✅ {opt}</div>', unsafe_allow_html=True)
            elif key == selected and selected != correct:
                st.markdown(f'<div class="wrong">❌ {opt}</div>', unsafe_allow_html=True)
            else:
                st.markdown(f'<div class="neutral-opt">{opt}</div>', unsafe_allow_html=True)

        st.markdown("")
        if selected == correct:
            st.success("🎉 Correct!")
        else:
            st.error(f"❌ Wrong! The correct answer was **{correct}**.")
        st.info(f"💡 **Explanation:** {q.get('explanation', 'N/A')}")

        st.markdown("")
        if idx + 1 < total:
            if st.button("Next Question ➡️", type="primary", use_container_width=True):
                st.session_state.current_q += 1
                st.session_state.answered = False
                st.session_state.selected = None
                st.rerun()
        else:
            if st.button("🏆 Finish & See Results", type="primary", use_container_width=True):
                save_quiz_record()
                st.session_state.page = "results"
                st.rerun()


# ============================================================
# Save record to user folder
# ============================================================
def save_quiz_record():
    total = len(st.session_state.questions)
    score = st.session_state.score
    name = st.session_state.name

    record = {
        "topic": st.session_state.topic,
        "difficulty": st.session_state.difficulty.lower(),
        "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "score": score,
        "total_questions": total,
        "percentage": round((score / total) * 100, 1) if total else 0,
        "answers": st.session_state.answers,
    }

    data = load_user_results(name)
    data["quizzes"].append(record)
    save_user_results(name, data)


# ============================================================
# PAGE: Results
# ============================================================
def page_results():
    score = st.session_state.score
    total = len(st.session_state.questions)
    pct = round((score / total) * 100, 1) if total else 0
    name = st.session_state.name

    if pct == 100:
        rating, icon = "PERFECT!", "🏆"
    elif pct >= 80:
        rating, icon = "Excellent!", "🌟"
    elif pct >= 60:
        rating, icon = "Good Job!", "👍"
    elif pct >= 40:
        rating, icon = "Keep Practicing!", "📚"
    else:
        rating, icon = "Better Luck Next Time!", "💪"

    # Score hero
    st.markdown(f"""
    <div class="score-box fade-in">
        <div style="font-size:3.5rem;">{icon}</div>
        <div class="score-big">{score}/{total}</div>
        <div style="font-size:1.4rem; margin-top:5px;">{pct}% &mdash; {rating}</div>
    </div>
    """, unsafe_allow_html=True)

    # Stats
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(f'<div class="stat-card"><b>👤 Player</b><br>{name}</div>', unsafe_allow_html=True)
    with c2:
        st.markdown(f'<div class="stat-card"><b>📚 Topic</b><br>{st.session_state.topic}</div>', unsafe_allow_html=True)
    with c3:
        st.markdown(f'<div class="stat-card"><b>⚡ Difficulty</b><br>{st.session_state.difficulty}</div>', unsafe_allow_html=True)
    with c4:
        correct_count = sum(1 for a in st.session_state.answers if a["is_correct"])
        wrong_count = total - correct_count
        st.markdown(f'<div class="stat-card"><b>📊 Detail</b><br>✅ {correct_count} &nbsp; ❌ {wrong_count}</div>', unsafe_allow_html=True)

    # --- DOWNLOAD REPORT (always visible) ---
    st.divider()
    st.markdown("### 📥 Download Test Report")

    report_data = build_report_data(
        name, st.session_state.topic, st.session_state.difficulty,
        score, total, pct, st.session_state.answers,
        st.session_state.questions, st.session_state.ai_report,
    )

    dc1, dc2, dc3 = st.columns(3)
    with dc1:
        pdf_bytes = generate_pdf_report(report_data)
        st.download_button(
            "📄 Download PDF",
            data=pdf_bytes,
            file_name=f"test_report_{sanitize_name(name)}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
            mime="application/pdf",
            use_container_width=True,
        )
    with dc2:
        txt_content = generate_txt_report(report_data)
        st.download_button(
            "📝 Download TXT",
            data=txt_content,
            file_name=f"test_report_{sanitize_name(name)}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
            mime="text/plain",
            use_container_width=True,
        )
    with dc3:
        json_content = json.dumps(report_data, indent=2, ensure_ascii=False)
        st.download_button(
            "📋 Download JSON",
            data=json_content,
            file_name=f"test_report_{sanitize_name(name)}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
            mime="application/json",
            use_container_width=True,
        )

    # --- AI REPORT (optional extra) ---
    st.divider()
    st.markdown("### 🤖 AI Performance Analysis")

    if not st.session_state.ai_report:
        st.caption("Get a personalized AI analysis of your strengths, weaknesses, and study tips.")
        if st.button("📝 Generate AI Analysis", type="primary", use_container_width=True):
            with st.spinner("🤖 AI is analyzing your performance..."):
                try:
                    report = generate_ai_report(
                        name, st.session_state.topic, st.session_state.difficulty,
                        score, total, pct, st.session_state.answers,
                    )
                    st.session_state.ai_report = report
                    report_data_with_ai = build_report_data(
                        name, st.session_state.topic, st.session_state.difficulty,
                        score, total, pct, st.session_state.answers,
                        st.session_state.questions, report,
                    )
                    report_path = os.path.join(get_user_dir(name), f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
                    with open(report_path, "w", encoding="utf-8") as f:
                        json.dump(report_data_with_ai, f, indent=2, ensure_ascii=False)
                    st.rerun()
                except Exception as e:
                    st.error(f"Failed to generate report: {e}")
    else:
        st.markdown(f'<div class="report-box">{st.session_state.ai_report}</div>', unsafe_allow_html=True)
        st.caption("AI analysis is included in downloaded reports above. Re-download for updated version.")

    # Answer review
    st.divider()
    st.markdown("### 📋 Answer Review")
    for i, ans in enumerate(st.session_state.answers):
        q = st.session_state.questions[i]
        status = "✅" if ans["is_correct"] else "❌"
        with st.expander(f"{status} Q{i+1}: {ans['question']}"):
            for opt in q.get("options", []):
                opt_letter = opt[0] if opt else ""
                if opt_letter == ans["correct_answer"] and opt_letter == ans["your_answer"]:
                    st.markdown(f"✅ **{opt}** — Your answer (Correct)")
                elif opt_letter == ans["your_answer"]:
                    st.markdown(f"❌ **{opt}** — Your answer")
                elif opt_letter == ans["correct_answer"]:
                    st.markdown(f"✅ **{opt}** — Correct answer")
                else:
                    st.markdown(f"&nbsp;&nbsp;&nbsp;&nbsp;{opt}")
            st.markdown(f"**Explanation:** {q.get('explanation', 'N/A')}")

    st.divider()
    user_dir = get_user_dir(name)
    st.success(f"Results saved to `{user_dir}/`")

    # Actions
    c1, c2, c3 = st.columns(3)
    with c1:
        if st.button("🔄 Play Again", use_container_width=True):
            st.session_state.page = "setup"
            st.session_state.difficulty = ""
            st.session_state.questions = []
            st.session_state.answers = []
            st.session_state.current_q = 0
            st.session_state.score = 0
            st.session_state.answered = False
            st.session_state.selected = None
            st.session_state.ai_report = ""
            st.rerun()
    with c2:
        if st.button("📊 My History", use_container_width=True):
            st.session_state.page = "history"
            st.rerun()
    with c3:
        if st.button("🏠 Home", use_container_width=True):
            for k, v in defaults.items():
                st.session_state[k] = v
            st.rerun()


# ============================================================
# PAGE: User History
# ============================================================
def page_history():
    name = st.session_state.name
    st.markdown(f'<p class="main-title fade-in">📊 {name}\'s Quiz History</p>', unsafe_allow_html=True)
    st.divider()

    data = load_user_results(name)
    quizzes = data.get("quizzes", [])

    if not quizzes:
        st.info("No quiz history yet. Play a quiz first!")
    else:
        # Stats overview
        total_quizzes = len(quizzes)
        avg_score = sum(q["percentage"] for q in quizzes) / total_quizzes
        best = max(quizzes, key=lambda x: x["percentage"])
        topics_played = len(set(q["topic"] for q in quizzes))

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.markdown(f'<div class="stat-card"><b>🎯 Quizzes</b><br>{total_quizzes}</div>', unsafe_allow_html=True)
        with c2:
            st.markdown(f'<div class="stat-card"><b>📈 Average</b><br>{avg_score:.0f}%</div>', unsafe_allow_html=True)
        with c3:
            st.markdown(f'<div class="stat-card"><b>🏆 Best</b><br>{best["percentage"]}%</div>', unsafe_allow_html=True)
        with c4:
            st.markdown(f'<div class="stat-card"><b>📚 Topics</b><br>{topics_played}</div>', unsafe_allow_html=True)

        st.markdown("")

        for i, q in enumerate(reversed(quizzes)):
            pct = q.get("percentage", 0)
            icon = "🏆" if pct == 100 else "🌟" if pct >= 80 else "👍" if pct >= 60 else "📚" if pct >= 40 else "💪"
            with st.expander(f"{icon} {q['topic']} ({q['difficulty'].upper()}) — {q['score']}/{q['total_questions']} ({pct}%)  |  {q['date']}"):
                for j, a in enumerate(q.get("answers", []), 1):
                    status = "✅" if a["is_correct"] else "❌"
                    st.markdown(f"{status} **Q{j}.** {a['question']} — Your answer: **{a['your_answer']}** | Correct: **{a['correct_answer']}**")

    st.divider()
    c1, c2 = st.columns(2)
    with c1:
        if st.button("🔄 New Quiz", use_container_width=True):
            st.session_state.page = "setup"
            st.rerun()
    with c2:
        if st.button("🏠 Home", use_container_width=True):
            for k, v in defaults.items():
                st.session_state[k] = v
            st.rerun()


# ============================================================
# PAGE: All Users History
# ============================================================
def page_all_history():
    st.markdown('<p class="main-title fade-in">📊 All Players</p>', unsafe_allow_html=True)
    st.divider()

    if not os.path.exists(USERS_DIR):
        st.info("No quiz data yet. Be the first to play!")
    else:
        users = []
        for folder in sorted(os.listdir(USERS_DIR)):
            fp = os.path.join(USERS_DIR, folder, "quiz_history.json")
            if os.path.exists(fp):
                with open(fp, "r", encoding="utf-8") as f:
                    data = json.load(f)
                name = data.get("user", folder)
                quizzes = data.get("quizzes", [])
                if quizzes:
                    avg = sum(q["percentage"] for q in quizzes) / len(quizzes)
                    best = max(q["percentage"] for q in quizzes)
                    users.append({"name": name, "quizzes": len(quizzes), "avg": avg, "best": best})

        if not users:
            st.info("No quiz data yet.")
        else:
            for u in sorted(users, key=lambda x: x["avg"], reverse=True):
                icon = "🏆" if u["avg"] >= 80 else "🌟" if u["avg"] >= 60 else "📚"
                with st.expander(f"{icon} **{u['name']}** — {u['quizzes']} quizzes | Avg: {u['avg']:.0f}% | Best: {u['best']}%"):
                    user_data = load_user_results(u["name"])
                    for q in reversed(user_data.get("quizzes", [])):
                        pct = q.get("percentage", 0)
                        st.markdown(f"- {q['date']} | {q['topic']} ({q['difficulty']}) — **{q['score']}/{q['total_questions']}** ({pct}%)")

    st.divider()
    if st.button("🏠 Home", use_container_width=True):
        for k, v in defaults.items():
            st.session_state[k] = v
        st.rerun()


# ============================================================
# Router
# ============================================================
pages = {
    "welcome": page_welcome,
    "setup": page_setup,
    "quiz": page_quiz,
    "results": page_results,
    "history": page_history,
    "all_history": page_all_history,
}
pages[st.session_state.page]()
