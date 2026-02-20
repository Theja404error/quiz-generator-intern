# BIMBO QUIZ

An AI-powered quiz platform built with **Streamlit** and **Groq API**. Generate dynamic multiple-choice quizzes on any topic, get instant results, download detailed test reports, and track your progress over time.

---

## Features

- **AI-Generated Quizzes** — Uses Groq's LLaMA 3.3 70B model to generate unique quiz questions every time
- **3 Difficulty Levels** — Easy (5 questions), Medium (7 questions), Hard (10 questions)
- **10+ General Topics** — Science, History, Geography, Mathematics, Literature, Technology, Sports, Movies & TV, Music, General Knowledge
- **Custom Topics** — Type any topic and the AI generates questions for it
- **Per-User Profiles** — Each player gets their own folder with quiz history stored in JSON
- **Downloadable Reports** — Export test reports as PDF, TXT, or JSON with full question details
- **AI Performance Analysis** — Get personalized feedback on strengths, weaknesses, and study tips
- **Modern UI** — Dark theme with animations, gradients, glassmorphism effects
- **Quiz History** — View personal stats and browse all players' results

---

## Project Structure

```
quiz gen/
├── app.py              # Main Streamlit web application (1209 lines)
├── quiz.py             # Standalone CLI version of the quiz
├── requirements.txt    # Python dependencies
├── api.txt             # Groq API key
├── start.bat           # One-click setup & launch script (Windows)
├── README.md           # This file
└── users/              # Auto-created user data directory
    └── <username>/
        ├── quiz_history.json    # All quiz attempts for this user
        └── report_*.json        # AI-generated performance reports
```

---

## Application Workflow

### Step 1: Welcome Screen
The user enters their name on the landing page. Returning players are recognized — their name appears in a list below the input. The user can also view all players' history from here.

### Step 2: Quiz Setup
After entering their name, the user configures the quiz:
1. **Select Difficulty** — Choose Easy, Medium, or Hard (each with a different question count)
2. **Pick a Topic** — Either select from 10 general topics or type a custom topic
3. **Generate Quiz** — The AI generates unique multiple-choice questions in real time

### Step 3: Take the Quiz
Questions are presented one at a time with 4 options (A, B, C, D). After selecting an answer:
- Correct/wrong feedback is shown immediately
- The correct answer is highlighted in green
- An explanation is provided for each question
- A running score is tracked in the sidebar

### Step 4: Results & Reports
After completing all questions, the results page shows:
- **Score card** with percentage and rating (Perfect, Excellent, Good Job, Keep Practicing, Better Luck Next Time)
- **Stat cards** — Player name, topic, difficulty, correct/wrong breakdown
- **Download Reports** — Always-visible buttons for PDF, TXT, and JSON downloads
- **AI Performance Analysis** — Optional AI-generated report with strengths, weaknesses, and study recommendations
- **Answer Review** — Expandable section showing every question with all 4 options, your answer, correct answer, and explanation

### Step 5: History
Users can view their personal quiz history with:
- Total quizzes taken, average score, best score, number of topics played
- Each past quiz expandable with full answer details

---

## Code Architecture

### `app.py` — Main Application

The Streamlit app is organized into clear sections:

| Section | Lines | Description |
|---------|-------|-------------|
| **Config** | 1–23 | API key, user directory, topics list, difficulty settings |
| **User Folder System** | 26–71 | Functions to create/read/write per-user JSON files under `users/` |
| **AI Functions** | 74–153 | `generate_quiz()` — calls Groq API to generate MCQ questions; `generate_ai_report()` — generates personalized performance analysis |
| **Report Generators** | 156–456 | `build_report_data()` — assembles full report data; `generate_txt_report()` — plain text report; `generate_pdf_report()` — PDF with styled header, student info box, questions with marked answers, grades |
| **CSS & Styling** | 459–685 | Custom dark-theme CSS with animations (shimmer, pulse, fadeIn, slideIn, scaleIn), glassmorphism cards, gradient buttons |
| **Session State** | 688–706 | Streamlit session state initialization for page routing and quiz state |
| **Page: Welcome** | 711–753 | Name input, start button, view history button |
| **Page: Setup** | 758–837 | Difficulty selection cards, topic picker (general or custom), generate button |
| **Page: Quiz** | 842–920 | Question display, option buttons, answer feedback, next/finish navigation |
| **Page: Results** | 949–1101 | Score display, download buttons, AI analysis, answer review, navigation |
| **Page: History** | 1107–1154 | Personal quiz history with stats |
| **Page: All History** | 1160–1195 | Leaderboard-style view of all players |
| **Router** | 1201–1209 | Page routing via session state dictionary |

### `quiz.py` — CLI Version

A standalone terminal-based quiz with the same core logic:
- Same Groq API integration
- Text-based UI with formatted output
- Saves results to `quiz_results.json`

### Key Functions

```python
# Generate quiz questions via AI
generate_quiz(topic, difficulty, num_questions) -> dict

# Generate AI performance analysis
generate_ai_report(name, topic, difficulty, score, total, pct, answers) -> str

# Build structured report data with full question details
build_report_data(name, topic, difficulty, score, total, pct, answers, questions, ai_report) -> dict

# Generate downloadable reports
generate_txt_report(data) -> str
generate_pdf_report(data) -> bytes

# User data management
get_user_dir(name) -> str
load_user_results(name) -> dict
save_user_results(name, data) -> None
```

---

## Setup & Installation

### Quick Start (Windows)

Double-click **`start.bat`** — it installs all dependencies and launches the app automatically.

### Manual Setup

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Launch the web app
streamlit run app.py

# Or run the CLI version
python quiz.py
```

### Dependencies

| Package | Purpose |
|---------|---------|
| `streamlit` | Web frontend framework |
| `groq` | Groq API client for AI quiz generation |
| `fpdf2` | PDF report generation |

---

## API

The application uses the **Groq API** with the `llama-3.3-70b-versatile` model. The API key is stored in `api.txt` and configured in `app.py`.

### How Quiz Generation Works

1. A structured prompt is sent to the LLaMA model requesting JSON-formatted MCQ questions
2. The prompt specifies: topic, difficulty, number of questions, exact JSON schema
3. The response is parsed — markdown code fences are stripped if present
4. Questions are validated and loaded into session state

### How AI Reports Work

1. After quiz completion, the user can request an AI analysis
2. The wrong answers are sent to the AI with student context
3. The AI generates a report with: Overall Performance, Strengths, Areas for Improvement, Study Recommendations, and Motivation

---

## Report Formats

### PDF Report
- Styled header banner with "BIMBO QUIZ" branding
- Student info box (name, date, topic, difficulty, score, grade)
- Every question with all 4 options, marked answers (color-coded), explanations, and per-question marks
- AI analysis section (if generated)
- Footer with generation timestamp

### TXT Report
- Plain text formatted report with the same information
- ASCII-art style headers and separators
- Option markers: `<< Your Answer`, `<< Correct Answer`, `<< Your Answer (Correct)`

### JSON Report
- Raw structured data with all fields
- Includes full question details, options, answers, explanations
- Machine-readable format for further analysis

---

## Grading Scale

| Percentage | Grade | Rating |
|-----------|-------|--------|
| 100% | A+ | PERFECT! |
| 80–99% | A | Excellent! |
| 60–79% | B | Good Job! |
| 40–59% | C | Keep Practicing! |
| 0–39% | F | Better Luck Next Time! |

---

## User Data Storage

Each user gets a folder under `users/`:

```
users/
├── john_doe/
│   ├── quiz_history.json      # All quiz attempts
│   └── report_20260220_143022.json  # AI report snapshots
├── jane_smith/
│   ├── quiz_history.json
│   └── ...
```

- Folder names are sanitized (lowercase, special chars removed, spaces replaced with underscores)
- Same name = same folder (data appends to existing history)
- New name = new folder created automatically

---

## Technologies Used

- **Python 3.x**
- **Streamlit** — Interactive web framework
- **Groq API** — AI inference (LLaMA 3.3 70B)
- **fpdf2** — PDF generation
- **JSON** — Data storage and export
