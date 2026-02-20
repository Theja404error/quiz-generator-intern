import json
import os
import time
from datetime import datetime
from groq import Groq

API_KEY = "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"
RESULTS_FILE = "quiz_results.json"

GENERAL_TOPICS = [
    "Science",
    "History",
    "Geography",
    "Mathematics",
    "Literature",
    "Technology",
    "Sports",
    "Movies & TV",
    "Music",
    "General Knowledge",
]

DIFFICULTY_LEVELS = ["easy", "medium", "hard"]
QUESTIONS_COUNT = {"easy": 5, "medium": 7, "hard": 10}


def load_results():
    if os.path.exists(RESULTS_FILE):
        with open(RESULTS_FILE, "r") as f:
            return json.load(f)
    return {"quizzes": []}


def save_results(data):
    with open(RESULTS_FILE, "w") as f:
        json.dump(data, f, indent=2)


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
    # Strip markdown code fences if present
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1]
        raw = raw.rsplit("```", 1)[0]
    return json.loads(raw)


def get_name():
    print("\n" + "=" * 50)
    print("        WELCOME TO BIMBO QUIZ")
    print("=" * 50)
    while True:
        name = input("\nEnter your name: ").strip()
        if name:
            return name
        print("Name cannot be empty. Try again.")


def get_difficulty():
    print("\nSelect difficulty level:")
    for i, level in enumerate(DIFFICULTY_LEVELS, 1):
        count = QUESTIONS_COUNT[level]
        print(f"  {i}. {level.upper()} ({count} questions)")

    while True:
        choice = input("\nYour choice (1-3): ").strip()
        if choice in ("1", "2", "3"):
            return DIFFICULTY_LEVELS[int(choice) - 1]
        print("Invalid choice. Enter 1, 2, or 3.")


def get_topic():
    print("\nChoose a topic:")
    print("  0. Type your own topic")
    for i, topic in enumerate(GENERAL_TOPICS, 1):
        print(f"  {i}. {topic}")

    while True:
        choice = input(f"\nYour choice (0-{len(GENERAL_TOPICS)}): ").strip()
        if choice == "0":
            while True:
                custom = input("Enter your topic: ").strip()
                if custom:
                    return custom
                print("Topic cannot be empty.")
        elif choice.isdigit() and 1 <= int(choice) <= len(GENERAL_TOPICS):
            return GENERAL_TOPICS[int(choice) - 1]
        else:
            print(f"Invalid choice. Enter 0-{len(GENERAL_TOPICS)}.")


def run_quiz(questions):
    score = 0
    answers = []

    for i, q in enumerate(questions, 1):
        print(f"\n--- Question {i}/{len(questions)} ---")
        print(f"\n{q['question']}\n")
        for opt in q["options"]:
            print(f"  {opt}")

        while True:
            answer = input("\nYour answer (A/B/C/D): ").strip().upper()
            if answer in ("A", "B", "C", "D"):
                break
            print("Invalid input. Enter A, B, C, or D.")

        correct = q["correct"].upper()
        is_correct = answer == correct

        if is_correct:
            print("  Correct!")
            score += 1
        else:
            print(f"  Wrong! The correct answer was {correct}.")
        print(f"  Explanation: {q.get('explanation', 'N/A')}")

        answers.append({
            "question": q["question"],
            "your_answer": answer,
            "correct_answer": correct,
            "is_correct": is_correct,
        })

    return score, answers


def show_summary(name, topic, difficulty, score, total):
    pct = (score / total) * 100 if total > 0 else 0
    print("\n" + "=" * 50)
    print("             QUIZ RESULTS")
    print("=" * 50)
    print(f"  Name:       {name}")
    print(f"  Topic:      {topic}")
    print(f"  Difficulty: {difficulty.upper()}")
    print(f"  Score:      {score}/{total} ({pct:.0f}%)")

    if pct == 100:
        print("  Rating:     PERFECT!")
    elif pct >= 80:
        print("  Rating:     Excellent!")
    elif pct >= 60:
        print("  Rating:     Good job!")
    elif pct >= 40:
        print("  Rating:     Keep practicing!")
    else:
        print("  Rating:     Better luck next time!")
    print("=" * 50)


def main():
    name = get_name()
    print(f"\nHello, {name}! Let's start your quiz.\n")

    while True:
        difficulty = get_difficulty()
        topic = get_topic()
        num_questions = QUESTIONS_COUNT[difficulty]

        print(f"\nGenerating {num_questions} {difficulty} questions on \"{topic}\"...")
        print("Please wait...\n")

        try:
            data = generate_quiz(topic, difficulty, num_questions)
            questions = data["questions"]
        except Exception as e:
            print(f"\nError generating quiz: {e}")
            print("Please try again.\n")
            continue

        score, answers = run_quiz(questions)
        show_summary(name, topic, difficulty, score, len(questions))

        # Save to JSON
        results = load_results()
        quiz_record = {
            "name": name,
            "topic": topic,
            "difficulty": difficulty,
            "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "score": score,
            "total_questions": len(questions),
            "percentage": round((score / len(questions)) * 100, 1) if questions else 0,
            "answers": answers,
        }
        results["quizzes"].append(quiz_record)
        save_results(results)
        print("\nResults saved to quiz_results.json")

        # Play again?
        again = input("\nPlay another quiz? (y/n): ").strip().lower()
        if again != "y":
            print(f"\nThanks for playing, {name}! Goodbye.\n")
            break


if __name__ == "__main__":
    main()
