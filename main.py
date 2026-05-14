import copy
import datetime
import hashlib
import json
import os
import random
import time

from questions import questions

STATE_FILE = "quiz_history.json"
CONFIDENCE_LEVELS = {
    "1": "Guessed",
    "2": "Somewhat sure",
    "3": "Confident",
}
DOMAIN_KEYWORDS = {
    "Network security": [
        "port", "traffic", "firewall", "network", "vpn", "snmp", "ldap", "ntp", "tcp", "udp",
        "acl", "access control", "routing", "switch", "router", "subnet",
    ],
    "IAM": [
        "authentication", "authorization", "identity", "single sign-on", "sso", "password", "mfa",
        "multi-factor", "least privilege", "account", "credential", "access control", "iam",
    ],
    "Threats/vulnerabilities": [
        "phishing", "malware", "ransomware", "social engineering", "vishing", "smishing", "tailgating",
        "attack", "vulnerability", "breach", "exploit", "baiting", "whaling", "threat",
    ],
    "Cryptography": [
        "certificate", "digital signature", "encryption", "pki", "hash", "ssl", "tls", "public key",
        "private key", "crypto", "cryptography", "certification authority", "key",
    ],
    "Governance/risk/compliance": [
        "policy", "training", "risk", "compliance", "governance", "rto", "rpo", "audit", "controls",
        "regulation", "security culture", "standard", "framework",
    ],
    "Security operations": [
        "incident", "logging", "monitoring", "siem", "response", "security operations", "detection",
        "patch", "security team", "forensics", "event", "operations", "security operations center",
    ],
}


def make_question_id(question):
    digest = hashlib.sha256(question["prompt"].encode("utf-8")).hexdigest()
    return digest[:10]


def infer_domain(question):
    if question.get("domain"):
        return question["domain"]

    normalized_text = (question.get("prompt", "") + " " + " ".join(question.get("choices", []))).lower()
    for domain, keywords in DOMAIN_KEYWORDS.items():
        if any(keyword in normalized_text for keyword in keywords):
            return domain
    return "General security"


def now_iso():
    return datetime.datetime.now().isoformat(timespec="seconds")


def load_state():
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    return {
                        "attempts": data,
                        "missed_questions": {},
                        "known_knowledge": {},
                    }
                data.setdefault("attempts", [])
                data.setdefault("missed_questions", {})
                data.setdefault("known_knowledge", {})
                return data
        except (json.JSONDecodeError, OSError):
            return {
                "attempts": [],
                "missed_questions": {},
                "known_knowledge": {},
            }
    return {
        "attempts": [],
        "missed_questions": {},
        "known_knowledge": {},
    }


def save_state(state):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)


def format_duration(seconds):
    return f"{seconds:.1f}s"


def choose_integer(prompt, minimum, maximum):
    while True:
        value = input(prompt).strip()
        if value.isdigit():
            integer = int(value)
            if minimum <= integer <= maximum:
                return integer
        print(f"Please enter a valid number between {minimum} and {maximum}.")


def ask_confidence():
    print("How confident are you about your answer?")
    print("1. Guessed")
    print("2. Somewhat sure")
    print("3. Confident")
    while True:
        choice = input("Choose 1, 2, or 3: ").strip()
        if choice in CONFIDENCE_LEVELS:
            return CONFIDENCE_LEVELS[choice]
        print("Please choose 1, 2, or 3.")


def decorate_questions(question_list):
    decorated = []
    for question in question_list:
        q = copy.deepcopy(question)
        q["id"] = make_question_id(q)
        q["domain"] = infer_domain(q)
        decorated.append(q)
    return decorated


def report_weakness(state):
    if not state["missed_questions"]:
        print("No current weak areas. You have no tracked missed questions.")
        return

    domain_summary = {}
    for item in state["missed_questions"].values():
        domain = item.get("domain", "General security")
        summary = domain_summary.setdefault(domain, {
            "questions": 0,
            "total_level": 0,
            "missed_count": 0,
        })
        summary["questions"] += 1
        summary["total_level"] += item.get("level", 0)
        summary["missed_count"] += item.get("missed_count", 0)

    sorted_domains = sorted(
        domain_summary.items(),
        key=lambda kv: (kv[1]["questions"], kv[1]["total_level"]),
        reverse=True,
    )

    print("\nWeakness report by Security+ domain:")
    for domain, summary in sorted_domains:
        avg_level = summary["total_level"] / summary["questions"]
        print(
            f"- {domain}: {summary['questions']} weak question(s), average level {avg_level:.1f}, "
            f"missed {summary['missed_count']} time(s)"
        )
    print()


def print_current_percentage(state):
    attempts = state.get("attempts", [])
    if not attempts:
        print("No past quiz attempts found.")
        return
    total_correct = sum(item["correct"] for item in attempts)
    total_questions = sum(item["total"] for item in attempts)
    overall_percentage = (total_correct / total_questions) * 100
    print(f"Grand total: {total_correct} out of {total_questions} correct across {len(attempts)} attempts.")
    print(f"All-time score: {overall_percentage:.1f}%\n")


def print_known_archive(state):
    known = state.get("known_knowledge", {})
    if not known:
        print("No known knowledge yet. Master missed questions first.")
        return
    print("\nKnown Knowledge Archive:")
    for item in known.values():
        print(
            f"- [{item.get('domain', 'General security')}] {item['prompt']} "
            f"(mastered on {item.get('mastered_date', 'unknown')})"
        )
    print()


def get_question_by_id(question_list, question_id):
    for question in question_list:
        if question.get("id") == question_id:
            return question
    return None


def print_missed_questions(state):
    missed = state.get("missed_questions", {})
    if not missed:
        print("No missed questions are currently tracked.")
        return
    print("\nCurrent missed questions:")
    for item in missed.values():
        print(
            f"- [{item.get('domain', 'General security')}] {item['prompt']} "
            f"(level {item.get('level', 0)}, missed {item.get('missed_count', 0)} time(s))"
        )
    print()


def move_to_known(state, question_record):
    question_id = question_record["id"]
    question_record["mastered_date"] = now_iso()
    question_record["known"] = True
    state["known_knowledge"][question_id] = question_record
    state["missed_questions"].pop(question_id, None)


def add_or_update_missed_question(state, question, correct, confidence, duration):
    question_id = question["id"]
    now = now_iso()
    if question_id in state["known_knowledge"] and not correct:
        previous_known = state["known_knowledge"].pop(question_id)
        state["missed_questions"][question_id] = {
            "id": question_id,
            "prompt": question["prompt"],
            "choices": question["choices"],
            "answer": question["answer"],
            "domain": question["domain"],
            "level": 5,
            "missed_count": 1,
            "first_missed": now,
            "last_missed": now,
            "history": [
                {
                    "timestamp": now,
                    "correct": False,
                    "confidence": confidence,
                    "duration": duration,
                }
            ],
        }
        return

    record = state["missed_questions"].get(question_id)
    if record is None:
        if correct:
            return
        state["missed_questions"][question_id] = {
            "id": question_id,
            "prompt": question["prompt"],
            "choices": question["choices"],
            "answer": question["answer"],
            "domain": question["domain"],
            "level": 5,
            "missed_count": 1,
            "first_missed": now,
            "last_missed": now,
            "history": [
                {
                    "timestamp": now,
                    "correct": False,
                    "confidence": confidence,
                    "duration": duration,
                }
            ],
        }
        return

    record["history"].append(
        {
            "timestamp": now,
            "correct": correct,
            "confidence": confidence,
            "duration": duration,
        }
    )
    record["last_missed"] = now
    if correct:
        record["level"] = max(0, record.get("level", 5) - 1)
        if record["level"] == 0:
            move_to_known(state, record)
    else:
        record["missed_count"] = record.get("missed_count", 0) + 1
        record["level"] = 5


def build_quiz_questions(count):
    available = decorate_questions(questions)
    return random.sample(available, count)


def run_quiz(quiz_questions, state, mode="Practice quiz"):
    print(f"\nStarting {mode}. Answer each question and provide your confidence rating.")
    correct_count = 0
    start_time = time.time()
    total_durations = []
    question_results = []
    for index, question in enumerate(quiz_questions, start=1):
        print(f"\nQuestion {index} of {len(quiz_questions)}")
        print(question["prompt"])
        for choice in question["choices"]:
            print(choice)
        answer = input("Your answer (a, b, c, or d): ").strip().lower()
        while answer not in {"a", "b", "c", "d"}:
            print("Please enter a, b, c, or d.")
            answer = input("Your answer: ").strip().lower()

        was_correct = answer == question["answer"]
        if was_correct:
            print("Correct!")
            correct_count += 1
        else:
            correct_choice = next((choice for choice in question["choices"] if choice.startswith(question["answer"] + ")")), None)
            correct_desc = correct_choice if correct_choice else question["answer"]
            print(f"Incorrect. The correct answer is {correct_desc}.")

        confidence = ask_confidence()
        elapsed = time.time() - start_time
        total_durations.append(elapsed)
        add_or_update_missed_question(state, question, was_correct, confidence, elapsed)
        question_results.append((question, was_correct))
        start_time = time.time()

    total_questions = len(quiz_questions)
    avg_time = sum(total_durations) / total_questions if total_questions else 0
    percentage = (correct_count / total_questions) * 100 if total_questions else 0
    attempt_record = {
        "timestamp": now_iso(),
        "mode": mode,
        "correct": correct_count,
        "total": total_questions,
        "percentage": percentage,
        "avg_time": avg_time,
        "domain_breakdown": {},
    }
    for question, was_correct in question_results:
        domain = question.get("domain", "General security")
        breakdown = attempt_record["domain_breakdown"].setdefault(domain, {"correct": 0, "total": 0})
        breakdown["total"] += 1
        if was_correct:
            breakdown["correct"] += 1
    state["attempts"].append(attempt_record)
    save_state(state)

    print(f"\nQuiz complete: {correct_count} / {total_questions} correct ({percentage:.1f}%).")
    print(f"Average time per question: {format_duration(avg_time)}")
    missed_count = len(state["missed_questions"])
    known_count = len(state["known_knowledge"])
    print(f"Tracked missed questions: {missed_count}")
    print(f"Known knowledge questions: {known_count}\n")


def filter_missed_questions(state):
    missed = list(state.get("missed_questions", {}).values())
    if not missed:
        print("No missed questions available for review.")
        return []

    print("\nMissed question review modes:")
    print("1. Review all missed questions")
    print("2. Review only level 5 questions")
    print("3. Review by domain")
    print("4. Review questions missed more than once")
    print("5. Review questions missed today")
    print("6. Back to main menu")
    choice = input("Choose 1-6: ").strip()

    if choice == "1":
        return missed
    if choice == "2":
        return [item for item in missed if item.get("level", 0) == 5]
    if choice == "3":
        domain_set = sorted({item.get("domain", "General security") for item in missed})
        print("Available domains:")
        for idx, domain in enumerate(domain_set, start=1):
            print(f"{idx}. {domain}")
        domain_choice = choose_integer("Choose a domain number: ", 1, len(domain_set))
        selected_domain = domain_set[domain_choice - 1]
        return [item for item in missed if item.get("domain") == selected_domain]
    if choice == "4":
        return [item for item in missed if item.get("missed_count", 0) > 1]
    if choice == "5":
        today = datetime.date.today()
        return [
            item
            for item in missed
            if datetime.date.fromisoformat(item.get("last_missed", "1970-01-01")).date() == today
        ]
    return []


def compute_exam_readiness(state):
    attempts = state.get("attempts", [])
    if not attempts:
        return 0, "No quiz history yet. Take a quiz to get a readiness score."

    recent = attempts[-5:]
    avg_percentage = sum(item["percentage"] for item in recent) / len(recent)
    avg_time = sum(item["avg_time"] for item in recent) / len(recent)
    high_weak = sum(1 for item in state.get("missed_questions", {}).values() if item.get("level", 0) >= 4)
    known_count = len(state.get("known_knowledge", {}))
    missed_count = len(state.get("missed_questions", {}))

    domain_weakness = {}
    for item in state.get("missed_questions", {}).values():
        domain = item.get("domain", "General security")
        domain_weakness[domain] = domain_weakness.get(domain, 0) + item.get("level", 0)
    top_domain_penalty = max(domain_weakness.values()) if domain_weakness else 0

    score = 50
    score += (avg_percentage - 70) * 0.4
    score += min(known_count, 20) * 1
    score -= min(high_weak, 10) * 1.5
    score += max(0, 45 - avg_time) * 0.5
    score -= min(top_domain_penalty, 25) * 0.6

    score = max(0, min(100, score))
    status = "Ready for exam practice." if score >= 80 else "Good progress; keep reviewing missed questions." if score >= 60 else "Focus on weak areas and retest missed questions."
    details = [
        f"Recent average score: {avg_percentage:.1f}%",
        f"Average time/question: {format_duration(avg_time)}",
        f"Level 4-5 weak questions left: {high_weak}",
        f"Known knowledge archive size: {known_count}",
        f"Current missed questions: {missed_count}",
    ]
    return score, status + " " + " ".join(details)


def main():
    state = load_state()
    name = "CompTIA Security+ Exam Prep"

    while True:
        print("\n" + name)
        print("1. Take a new quiz")
        print("2. Retest missed questions")
        print("   Practice only questions you missed before. Correct answers lower the question level until it reaches 0 and moves to known knowledge.")
        print("3. Show missed question summary")
        print("4. View known knowledge archive")
        print("5. Show weakness report")
        print("6. Show exam readiness score")
        print("7. View current percentage")
        print("8. Exit")

        choice = input("Please enter your choice (1-8): ").strip()

        if choice == "1":
            print("\nStarting a new quiz...")
            max_questions = len(questions)
            num_questions = choose_integer(f"How many questions would you like to answer? (1-{max_questions}): ", 1, max_questions)
            quiz_questions = build_quiz_questions(num_questions)
            run_quiz(quiz_questions, state, mode="Full quiz")
        elif choice == "2":
            filtered = filter_missed_questions(state)
            if filtered:
                quiz_questions = decorate_questions(filtered)
                run_quiz(quiz_questions, state, mode="Missed question review")
        elif choice == "3":
            print_missed_questions(state)
        elif choice == "4":
            print_known_archive(state)
        elif choice == "5":
            report_weakness(state)
        elif choice == "6":
            score, message = compute_exam_readiness(state)
            print(f"\nExam readiness score: {score:.0f}/100")
            print(message)
        elif choice == "7":
            print_current_percentage(state)
        elif choice == "8":
            print("Exiting the program. Goodbye!")
            break
        else:
            print("Invalid choice. Please enter a number from 1 to 8.")


if __name__ == "__main__":
    main()
