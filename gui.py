import json
import os
import random
import copy
import tkinter as tk
from tkinter import messagebox

from questions import questions

HISTORY_FILE = "quiz_history.json"

# Color scheme
BG_COLOR = "#0f172a"          # Main dark navy background
PANEL_COLOR = "#111c33"       # Large panels
CARD_COLOR = "#172554"        # Cards
CARD_DARK = "#101b31"         # Dark card fill
FG_COLOR = "#ffffff"
MUTED_COLOR = "#94a3b8"
ACCENT_COLOR = "#38bdf8"
BUTTON_COLOR = "#2563eb"
BUTTON_HOVER = "#1d4ed8"
SUCCESS_COLOR = "#22c55e"
WARNING_COLOR = "#f59e0b"
DANGER_COLOR = "#ef4444"
BORDER_COLOR = "#263857"


def load_history():
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return []
    return []


def save_history(history):
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2)


def compute_summary(history):
    if not history:
        return None

    total_correct = sum(item["correct"] for item in history)
    total_questions = sum(item["total"] for item in history)
    if total_questions == 0:
        return None
    overall_percentage = (total_correct / total_questions) * 100
    return total_correct, total_questions, overall_percentage


def score_color(percentage):
    if percentage >= 80:
        return SUCCESS_COLOR
    if percentage >= 60:
        return ACCENT_COLOR
    return DANGER_COLOR


def clean_choice_text(choice_text):
    if not choice_text:
        return "No answer selected"
    parts = choice_text.split(")", 1)
    return parts[1].strip() if len(parts) > 1 else choice_text.strip()


def build_wrong_answer_explanation(question, selected_text, correct_text):
    prompt = question.get("prompt", "").lower()
    selected_clean = clean_choice_text(selected_text)
    correct_clean = clean_choice_text(correct_text)

    if not selected_text or selected_text.startswith("No answer selected"):
        return f"You did not select an answer, so the system counted it as incorrect. The best answer is {correct_clean} because it directly matches what the scenario is asking for."

    topic_hints = [
        (("confidentiality", "cannot be read", "unauthorized users"), "The scenario is focused on preventing unauthorized disclosure, which maps to confidentiality."),
        (("integrity", "changed without approval", "altered"), "The scenario is about preventing or detecting unauthorized changes, which maps to integrity."),
        (("availability", "remain reachable", "high demand"), "The scenario is about keeping systems usable and reachable, which maps to availability."),
        (("authentication", "prove who they are", "identity"), "The scenario is asking how a user proves identity, which is authentication."),
        (("authorization", "granted access", "access level", "allowed"), "The scenario is asking what the user is permitted to access, which is authorization."),
        (("accounting", "records who", "logged", "commands"), "The scenario is about logging and tracking actions, which is accounting."),
        (("phishing", "email", "clicking a link"), "The scenario describes a deceptive message trying to make the user click or give credentials, which is phishing."),
        (("vishing", "caller", "phone", "voice"), "The attack is being performed over a phone/voice interaction, which makes it vishing."),
        (("smishing", "text message", "sms"), "The attack arrives through text messaging, which makes it smishing."),
        (("whaling", "ceo", "executive"), "The scenario targets or impersonates a high-value executive, which is whaling."),
        (("tailgating", "secure door", "hold the door", "follows"), "The scenario involves entering a restricted area by following someone through a controlled door, which is tailgating."),
        (("pretexting", "fake", "story", "scenario"), "The attacker uses a made-up situation to gain trust, which is pretexting."),
        (("zero trust", "verify every", "every access request", "device health", "risk score"), "The scenario requires continual verification instead of trusting internal network location, which is Zero Trust."),
        (("saml", "signed assertion", "identity provider"), "A signed assertion from an identity provider is a key clue for SAML-based federation."),
        (("crl", "ocsp", "revoked"), "The scenario asks how to check whether a certificate was revoked, which is done with a CRL or OCSP."),
        (("certificate authority", "trusted issuer", "issued the certificate"), "The trusted issuer that signs certificates is the Certificate Authority."),
        (("rto", "restored within"), "The scenario gives the maximum acceptable restore time, which defines RTO."),
        (("rpo", "losing no more", "data"), "The scenario describes acceptable data loss, which defines RPO."),
        (("mitigation", "reduce", "web application firewall"), "The scenario lowers the likelihood or impact of a risk, which is mitigation."),
        (("transference", "insurance"), "Buying insurance shifts financial risk to another party, which is risk transference."),
        (("avoidance", "stops processing", "stop"), "The company eliminates the risky activity entirely, which is risk avoidance."),
        (("acceptance", "takes no further action", "risk threshold"), "Management is choosing to live with the risk, which is risk acceptance."),
    ]

    for keywords, explanation in topic_hints:
        if any(keyword in prompt for keyword in keywords):
            return f"Your choice, {selected_clean}, does not match the key clue in the scenario. {explanation}"

    return f"Your choice, {selected_clean}, does not best match the main clue in the question. The correct answer is {correct_clean} because it is the option that directly fits the described Security+ concept or control."

class SecurityPlusQuizGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("CompTIA Security+ Exam Prep")
        self.geometry("980x740")
        self.minsize(980, 740)
        self.resizable(True, True)
        self.config(bg=BG_COLOR)
        self.after(0, self.open_maximized)

        self.history = load_history()
        self.quiz_questions = []
        self.current_index = 0
        self.correct_count = 0
        self.answer_var = tk.StringVar()
        self.count_var = tk.StringVar(value="10")
        self.quiz_mode = "Practice"
        self.time_remaining = 0
        self.timer_job = None
        self.timer_label = None
        self.missed_questions = []

        self.main_frame = tk.Frame(self, bg=BG_COLOR)
        self.main_frame.pack(fill="both", expand=True)
        self.show_main_menu()

    def open_maximized(self):
        # Opens the app maximized while keeping the normal title bar controls.
        # Do not use attributes("-fullscreen", True), because that hides minimize/maximize/close.
        try:
            self.state("zoomed")
        except tk.TclError:
            screen_width = self.winfo_screenwidth()
            screen_height = self.winfo_screenheight()
            self.geometry(f"{screen_width}x{screen_height}+0+0")

    def clear_frame(self):
        for widget in self.main_frame.winfo_children():
            widget.destroy()

    def create_scrollable_frame(self, padx=0, pady=0):
        container = tk.Frame(self.main_frame, bg=BG_COLOR)
        container.pack(fill="both", expand=True, padx=padx, pady=pady)

        canvas = tk.Canvas(container, bg=BG_COLOR, highlightthickness=0, bd=0)
        scrollbar = tk.Scrollbar(container, orient="vertical", command=canvas.yview, bg=BG_COLOR, troughcolor=CARD_DARK)
        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        content_frame = tk.Frame(canvas, bg=BG_COLOR)
        window_id = canvas.create_window((0, 0), window=content_frame, anchor="nw")

        def on_content_configure(event):
            canvas.configure(scrollregion=canvas.bbox("all"))
        content_frame.bind("<Configure>", on_content_configure)

        def on_canvas_configure(event):
            canvas.itemconfig(window_id, width=event.width)
        canvas.bind("<Configure>", on_canvas_configure)

        def on_mouse_wheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        canvas.bind_all("<MouseWheel>", on_mouse_wheel)

        return content_frame

    def create_styled_button(self, parent, text, command, width=22, height=2, bg=BUTTON_COLOR):
        btn = tk.Button(
            parent,
            text=text,
            command=command,
            width=width,
            height=height,
            font=("Segoe UI", 11, "bold"),
            bg=bg,
            fg=FG_COLOR,
            activebackground=BUTTON_HOVER,
            activeforeground=FG_COLOR,
            bd=0,
            padx=18,
            pady=8,
            cursor="hand2",
            relief="flat"
        )
        return btn

    def create_header(self, title, subtitle=None):
        header_frame = tk.Frame(self.main_frame, bg=PANEL_COLOR)
        header_frame.pack(fill="x")

        inner = tk.Frame(header_frame, bg=PANEL_COLOR)
        inner.pack(fill="x", padx=36, pady=22)

        tk.Label(
            inner,
            text=title,
            font=("Segoe UI", 28, "bold"),
            bg=PANEL_COLOR,
            fg=ACCENT_COLOR
        ).pack(anchor="w")

        if subtitle:
            tk.Label(
                inner,
                text=subtitle,
                font=("Segoe UI", 11),
                bg=PANEL_COLOR,
                fg=MUTED_COLOR
            ).pack(anchor="w", pady=(5, 0))

    def create_card(self, parent, bg=CARD_COLOR, padx=20, pady=18):
        outer = tk.Frame(parent, bg=BORDER_COLOR)
        inner = tk.Frame(outer, bg=bg)
        inner.pack(fill="both", expand=True, padx=1, pady=1)
        pad = tk.Frame(inner, bg=bg)
        pad.pack(fill="both", expand=True, padx=padx, pady=pady)
        return outer, pad

    def create_stat_card(self, parent, label, value, value_color=ACCENT_COLOR, subtitle=None):
        outer, card = self.create_card(parent, bg=CARD_DARK, padx=16, pady=14)
        tk.Label(
            card,
            text=label.upper(),
            font=("Segoe UI", 9, "bold"),
            bg=CARD_DARK,
            fg=MUTED_COLOR
        ).pack(anchor="w")
        tk.Label(
            card,
            text=value,
            font=("Segoe UI", 24, "bold"),
            bg=CARD_DARK,
            fg=value_color
        ).pack(anchor="w", pady=(4, 0))
        if subtitle:
            tk.Label(
                card,
                text=subtitle,
                font=("Segoe UI", 9),
                bg=CARD_DARK,
                fg=MUTED_COLOR
            ).pack(anchor="w", pady=(2, 0))
        return outer

    def show_main_menu(self):
        self.clear_frame()
        self.create_header(
            "CompTIA Security+ Exam Prep",
            "Practice mode, official-style timed exams, and score tracking."
        )

        content_frame = tk.Frame(self.main_frame, bg=BG_COLOR)
        content_frame.pack(fill="both", expand=True, padx=42, pady=42)

        hero_outer, hero = self.create_card(content_frame, bg=CARD_COLOR, padx=30, pady=28)
        hero_outer.pack(fill="x")

        tk.Label(
            hero,
            text="Ready to train?",
            font=("Segoe UI", 22, "bold"),
            bg=CARD_COLOR,
            fg=FG_COLOR
        ).pack(anchor="w")
        tk.Label(
            hero,
            text="Choose a quiz length, answer Security+ questions, then review your progress in the score dashboard.",
            font=("Segoe UI", 11),
            bg=CARD_COLOR,
            fg=MUTED_COLOR,
            wraplength=820,
            justify="left"
        ).pack(anchor="w", pady=(8, 0))

        button_frame = tk.Frame(content_frame, bg=BG_COLOR)
        button_frame.pack(pady=34)

        self.create_styled_button(button_frame, "📝  Practice Quiz", self.show_quiz_setup, width=28).grid(row=0, column=0, padx=10, pady=10)
        self.create_styled_button(button_frame, "⏱️  Official Exam Mode", self.start_official_exam, width=28, bg="#0f766e").grid(row=0, column=1, padx=10, pady=10)
        self.create_styled_button(button_frame, "📊  Score History", self.view_history_summary, width=28).grid(row=1, column=0, padx=10, pady=10)
        self.create_styled_button(button_frame, "❌  Exit", self.destroy, width=28, bg="#334155").grid(row=1, column=1, padx=10, pady=10)

    def show_quiz_setup(self):
        self.clear_frame()
        self.create_header("Practice Quiz Setup", "Pick how many questions you want in this untimed practice attempt.")

        content_frame = tk.Frame(self.main_frame, bg=BG_COLOR)
        content_frame.pack(fill="both", expand=True, padx=42, pady=42)

        setup_outer, setup = self.create_card(content_frame, bg=CARD_COLOR, padx=28, pady=28)
        setup_outer.pack(fill="x")

        tk.Label(
            setup,
            text="Number of questions",
            font=("Segoe UI", 14, "bold"),
            bg=CARD_COLOR,
            fg=FG_COLOR
        ).pack(anchor="w")
        tk.Label(
            setup,
            text=f"Available question bank: {len(questions)} questions",
            font=("Segoe UI", 10),
            bg=CARD_COLOR,
            fg=MUTED_COLOR
        ).pack(anchor="w", pady=(4, 14))

        entry = tk.Entry(
            setup,
            textvariable=self.count_var,
            font=("Segoe UI", 20, "bold"),
            width=10,
            bg=BG_COLOR,
            fg=ACCENT_COLOR,
            bd=0,
            justify="center",
            insertbackground=ACCENT_COLOR
        )
        entry.pack(anchor="w", ipady=8)
        entry.focus_set()

        btn_frame = tk.Frame(content_frame, bg=BG_COLOR)
        btn_frame.pack(pady=34)
        self.create_styled_button(btn_frame, "Start Quiz", self.start_quiz, width=24).grid(row=0, column=0, padx=10)
        self.create_styled_button(btn_frame, "Back to Menu", self.show_main_menu, width=24, bg="#334155").grid(row=0, column=1, padx=10)

    def start_quiz(self):
        self.cancel_timer()
        self.quiz_mode = "Practice"
        self.time_remaining = 0
        self.missed_questions = []
        count_str = self.count_var.get().strip()
        if not count_str.isdigit():
            messagebox.showerror("Invalid Entry", "Please enter a valid number of questions.")
            return

        num_questions = int(count_str)
        if num_questions < 1 or num_questions > len(questions):
            messagebox.showerror("Invalid Entry", f"Enter a number between 1 and {len(questions)}.")
            return

        self.quiz_questions = [copy.deepcopy(q) for q in random.sample(questions, num_questions)]
        self.current_index = 0
        self.correct_count = 0
        self.show_question()

    def start_official_exam(self):
        self.cancel_timer()
        self.quiz_mode = "Official Exam Mode"
        self.time_remaining = 90 * 60
        self.missed_questions = []

        exam_question_count = min(90, len(questions))
        self.quiz_questions = [copy.deepcopy(q) for q in random.sample(questions, exam_question_count)]
        self.current_index = 0
        self.correct_count = 0
        self.show_question()
        self.schedule_timer_tick()

    def cancel_timer(self):
        if self.timer_job is not None:
            try:
                self.after_cancel(self.timer_job)
            except tk.TclError:
                pass
            self.timer_job = None

    def format_time(self, seconds):
        minutes, seconds = divmod(max(0, seconds), 60)
        return f"{minutes:02d}:{seconds:02d}"

    def schedule_timer_tick(self):
        self.cancel_timer()
        self.timer_job = self.after(1000, self.timer_tick)

    def timer_tick(self):
        if self.quiz_mode != "Official Exam Mode":
            self.cancel_timer()
            return

        self.time_remaining -= 1
        if self.timer_label is not None and self.timer_label.winfo_exists():
            self.timer_label.config(text=f"Official Exam Timer: {self.format_time(self.time_remaining)}")

        if self.time_remaining <= 0:
            self.cancel_timer()
            messagebox.showinfo("Time Expired", "The 90-minute exam timer has expired. Your exam will now be scored.")
            self.show_results(timed_out=True)
            return

        self.schedule_timer_tick()

    def shuffle_question_choices(self, question):
        if question.get("_shuffled"):
            return
        answer_texts = [choice[3:] for choice in question["choices"]]
        correct_answer_text = answer_texts[ord(question["answer"]) - ord("a")]
        random.shuffle(answer_texts)
        question["choices"] = [f"{chr(ord('a') + i)}) {text}" for i, text in enumerate(answer_texts)]
        for i, text in enumerate(answer_texts):
            if text == correct_answer_text:
                question["answer"] = chr(ord("a") + i)
                break
        question["_shuffled"] = True

    def get_choice_text(self, question, letter):
        for choice in question["choices"]:
            if choice.split(")")[0].strip().lower() == letter:
                return choice
        return "No answer selected"

    def show_question(self):
        self.clear_frame()
        question = self.quiz_questions[self.current_index]

        self.shuffle_question_choices(question)

        header_subtitle = "Select the best answer, then submit."
        if self.quiz_mode == "Official Exam Mode":
            header_subtitle = "Official-style timed exam: 90 minutes total."

        self.create_header(
            f"Question {self.current_index + 1} of {len(self.quiz_questions)}",
            header_subtitle
        )

        if self.quiz_mode == "Official Exam Mode":
            timer_frame = tk.Frame(self.main_frame, bg=BG_COLOR)
            timer_frame.pack(fill="x", padx=42, pady=(12, 0))
            self.timer_label = tk.Label(
                timer_frame,
                text=f"Official Exam Timer: {self.format_time(self.time_remaining)}",
                font=("Segoe UI", 16, "bold"),
                bg=BG_COLOR,
                fg=WARNING_COLOR if self.time_remaining <= 600 else ACCENT_COLOR
            )
            self.timer_label.pack(anchor="e")

        progress_frame = tk.Frame(self.main_frame, bg=BG_COLOR)
        progress_frame.pack(fill="x", padx=42, pady=(18, 0))
        progress_percentage = ((self.current_index + 1) / len(self.quiz_questions)) * 100
        progress_canvas = tk.Canvas(progress_frame, height=10, bg="#1e293b", highlightthickness=0, bd=0)
        progress_canvas.pack(fill="x")
        self.update_idletasks()
        progress_canvas.update_idletasks()
        progress_width = max(1, int(progress_canvas.winfo_width() * (progress_percentage / 100)))
        progress_canvas.create_rectangle(0, 0, progress_width, 10, fill=ACCENT_COLOR, outline=ACCENT_COLOR)

        content_frame = tk.Frame(self.main_frame, bg=BG_COLOR)
        content_frame.pack(fill="both", expand=True, padx=42, pady=28)

        question_outer, question_card = self.create_card(content_frame, bg=CARD_COLOR, padx=24, pady=22)
        question_outer.pack(fill="x")

        tk.Label(
            question_card,
            text=question["prompt"],
            font=("Segoe UI", 13),
            bg=CARD_COLOR,
            fg=FG_COLOR,
            wraplength=850,
            justify="left"
        ).pack(anchor="w")

        self.answer_var.set("")

        options_frame = tk.Frame(content_frame, bg=BG_COLOR)
        options_frame.pack(fill="x", pady=(18, 0))

        for choice_text in question["choices"]:
            value = choice_text.split(")")[0].strip().lower()
            option_outer, option_card = self.create_card(options_frame, bg=CARD_DARK, padx=14, pady=10)
            option_outer.pack(fill="x", pady=6)

            rb = tk.Radiobutton(
                option_card,
                text=choice_text,
                variable=self.answer_var,
                value=value,
                font=("Segoe UI", 11),
                bg=CARD_DARK,
                fg=FG_COLOR,
                activebackground=CARD_DARK,
                activeforeground=ACCENT_COLOR,
                selectcolor=BG_COLOR,
                highlightthickness=0,
                bd=0,
                padx=8,
                pady=4,
                cursor="hand2"
            )
            rb.pack(anchor="w")

        button_frame = tk.Frame(content_frame, bg=BG_COLOR)
        button_frame.pack(side="bottom", fill="x", pady=(18, 0))
        self.create_styled_button(button_frame, "Submit Answer", self.submit_answer, width=20).pack(side="left", padx=(0, 10))
        self.create_styled_button(button_frame, "Cancel Quiz", self.cancel_quiz, width=20, bg="#334155").pack(side="left")

    def cancel_quiz(self):
        self.cancel_timer()
        self.quiz_mode = "Practice"
        self.show_main_menu()

    def submit_answer(self):
        selected = self.answer_var.get()
        if not selected:
            messagebox.showwarning("No Answer", "Please select an answer before continuing.")
            return

        question = self.quiz_questions[self.current_index]
        if selected == question["answer"]:
            self.correct_count += 1
        else:
            self.missed_questions.append({
                "prompt": question["prompt"],
                "choices": question["choices"],
                "selected": selected,
                "selected_text": self.get_choice_text(question, selected),
                "correct": question["answer"],
                "correct_text": self.get_choice_text(question, question["answer"]),
                "explanation": build_wrong_answer_explanation(
                    question,
                    self.get_choice_text(question, selected),
                    self.get_choice_text(question, question["answer"])
                ),
            })

        self.current_index += 1
        if self.current_index < len(self.quiz_questions):
            self.show_question()
        else:
            self.show_results()

    def show_results(self, timed_out=False):
        self.cancel_timer()
        self.clear_frame()

        total_questions = len(self.quiz_questions)

        # If official exam mode runs out of time, save every unanswered question
        # as missed so it can be reviewed from Score History.
        if timed_out and self.current_index < total_questions:
            for question in self.quiz_questions[self.current_index:]:
                self.missed_questions.append({
                    "prompt": question["prompt"],
                    "choices": question["choices"],
                    "selected": "",
                    "selected_text": "No answer selected before time expired.",
                    "correct": question["answer"],
                    "correct_text": self.get_choice_text(question, question["answer"]),
                    "explanation": build_wrong_answer_explanation(
                        question,
                        "No answer selected before time expired.",
                        self.get_choice_text(question, question["answer"])
                    ),
                })

        percentage = (self.correct_count / total_questions) * 100
        self.history.append({
            "correct": self.correct_count,
            "total": total_questions,
            "mode": self.quiz_mode,
            "timed_out": timed_out,
            "missed_questions": self.missed_questions,
        })
        save_history(self.history)

        if percentage >= 80:
            performance = "Excellent work"
        elif percentage >= 60:
            performance = "Solid progress"
        else:
            performance = "Keep practicing"

        result_subtitle = "Review this attempt, then keep training."
        if self.quiz_mode == "Official Exam Mode":
            result_subtitle = "Official-style exam completed." if not timed_out else "Time expired. Your official-style exam was scored."
        self.create_header("Quiz Complete", result_subtitle)

        content_frame = tk.Frame(self.main_frame, bg=BG_COLOR)
        content_frame.pack(fill="both", expand=True, padx=42, pady=38)

        result_outer, result = self.create_card(content_frame, bg=CARD_COLOR, padx=30, pady=28)
        result_outer.pack(fill="x")

        tk.Label(
            result,
            text=performance,
            font=("Segoe UI", 16, "bold"),
            bg=CARD_COLOR,
            fg=score_color(percentage)
        ).pack(anchor="w")
        tk.Label(
            result,
            text=f"{self.correct_count} / {total_questions}",
            font=("Segoe UI", 44, "bold"),
            bg=CARD_COLOR,
            fg=score_color(percentage)
        ).pack(anchor="w", pady=(6, 0))
        tk.Label(
            result,
            text=f"{percentage:.1f}% on this quiz",
            font=("Segoe UI", 13),
            bg=CARD_COLOR,
            fg=MUTED_COLOR
        ).pack(anchor="w")

        summary = compute_summary(self.history)
        if summary:
            total_correct, total_questions_all, overall_percentage = summary
            stats_row = tk.Frame(content_frame, bg=BG_COLOR)
            stats_row.pack(fill="x", pady=22)
            for col in range(3):
                stats_row.columnconfigure(col, weight=1, uniform="stats")

            self.create_stat_card(stats_row, "All-Time Accuracy", f"{overall_percentage:.1f}%", score_color(overall_percentage)).grid(row=0, column=0, sticky="nsew", padx=(0, 10))
            self.create_stat_card(stats_row, "Total Correct", f"{total_correct}", SUCCESS_COLOR).grid(row=0, column=1, sticky="nsew", padx=10)
            self.create_stat_card(stats_row, "Questions Tried", f"{total_questions_all}", ACCENT_COLOR, f"{len(self.history)} quizzes taken").grid(row=0, column=2, sticky="nsew", padx=(10, 0))

        button_frame = tk.Frame(content_frame, bg=BG_COLOR)
        button_frame.pack(pady=18)
        self.create_styled_button(button_frame, "Practice Quiz", self.show_quiz_setup, width=24).grid(row=0, column=0, padx=10)
        self.create_styled_button(button_frame, "Official Exam Mode", self.start_official_exam, width=24, bg="#0f766e").grid(row=0, column=1, padx=10)
        self.create_styled_button(button_frame, "Score History", self.view_history_summary, width=24).grid(row=0, column=2, padx=10)
        self.create_styled_button(button_frame, "Back to Menu", self.show_main_menu, width=24, bg="#334155").grid(row=0, column=3, padx=10)

    def draw_history_graph(self, parent, percentages):
        canvas_width = 620
        canvas_height = 260
        margin = 40
        graph_width = canvas_width - margin * 2
        graph_height = canvas_height - margin * 2

        canvas = tk.Canvas(parent, width=canvas_width, height=canvas_height, bg=CARD_DARK, highlightthickness=0, bd=0)
        canvas.pack(fill="x", pady=(10, 0))

        # Background grid lines
        for i in range(6):
            y = margin + (graph_height / 5) * i
            canvas.create_line(margin, y, margin + graph_width, y, fill="#1f2937", dash=(3, 5))

        # Axes
        canvas.create_line(margin, margin, margin, margin + graph_height, fill=MUTED_COLOR)
        canvas.create_line(margin, margin + graph_height, margin + graph_width, margin + graph_height, fill=MUTED_COLOR)

        # Passing target line at 80%
        pass_y = margin + graph_height - (80 / 100) * graph_height
        canvas.create_line(margin, pass_y, margin + graph_width, pass_y, fill=SUCCESS_COLOR, dash=(4, 4))
        canvas.create_text(margin + 10, pass_y - 10, anchor="w", text="80% target", fill=SUCCESS_COLOR, font=("Segoe UI", 8, "italic"))

        if len(percentages) > 1:
            max_points = max(percentages + [100])
            min_points = min(percentages + [0])
            x_step = graph_width / (len(percentages) - 1)

            points = []
            for idx, pct in enumerate(percentages):
                x = margin + idx * x_step
                y = margin + graph_height - (pct / 100) * graph_height
                points.append((x, y))

            for i in range(len(points) - 1):
                x1, y1 = points[i]
                x2, y2 = points[i + 1]
                canvas.create_line(x1, y1, x2, y2, fill=ACCENT_COLOR, width=2)

            for idx, (x, y) in enumerate(points, start=1):
                canvas.create_oval(x - 5, y - 5, x + 5, y + 5, fill=ACCENT_COLOR, outline=ACCENT_COLOR)
                canvas.create_text(x, margin + graph_height + 16, text=str(idx), fill=FG_COLOR, font=("Segoe UI", 8))
                canvas.create_text(x, y - 12, text=f"{percentages[idx-1]:.0f}%", fill=FG_COLOR, font=("Segoe UI", 8))
        else:
            canvas.create_text(canvas_width / 2, canvas_height / 2, text="Complete more quizzes to see a trend.", fill=MUTED_COLOR, font=("Segoe UI", 11))

        return canvas

    def view_history_summary(self):
        self.clear_frame()
        summary = compute_summary(self.history)

        self.create_header(
            "Score History",
            "Your progress dashboard. Track accuracy, attempts, and recent scores."
        )

        top_button_frame = tk.Frame(self.main_frame, bg=BG_COLOR)
        top_button_frame.pack(fill="x", padx=42, pady=(8, 0))
        self.create_styled_button(top_button_frame, "← Main Menu", self.show_main_menu, width=14, bg="#334155").pack(side="left")
        self.create_styled_button(top_button_frame, "Reset Scores", self.reset_scores, width=14, bg=DANGER_COLOR).pack(side="right")

        # Keep the Score History screen fixed. Only the Recent Attempts panel scrolls.
        content_frame = tk.Frame(self.main_frame, bg=BG_COLOR)
        content_frame.pack(fill="both", expand=True, padx=42, pady=20)

        if not summary:
            empty_outer, empty = self.create_card(content_frame, bg=CARD_COLOR, padx=30, pady=40)
            empty_outer.pack(fill="both", expand=True)
            tk.Label(
                empty,
                text="No score history yet",
                font=("Segoe UI", 22, "bold"),
                bg=CARD_COLOR,
                fg=FG_COLOR
            ).pack(pady=(80, 8))
            tk.Label(
                empty,
                text="Take a quiz first, then your results will appear here.",
                font=("Segoe UI", 11),
                bg=CARD_COLOR,
                fg=MUTED_COLOR
            ).pack()
            return

        total_correct, total_questions, overall_percentage = summary
        percentages = [(q["correct"] / q["total"] * 100) for q in self.history]
        best_score = max(percentages)
        latest_score = percentages[-1]

        stats_row = tk.Frame(content_frame, bg=BG_COLOR)
        stats_row.pack(fill="x", pady=(0, 12))
        for col in range(4):
            stats_row.columnconfigure(col, weight=1, uniform="history_stats")

        self.create_stat_card(stats_row, "Overall Accuracy", f"{overall_percentage:.1f}%", score_color(overall_percentage)).grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        self.create_stat_card(stats_row, "Latest Quiz", f"{latest_score:.1f}%", score_color(latest_score)).grid(row=0, column=1, sticky="nsew", padx=8)
        self.create_stat_card(stats_row, "Best Score", f"{best_score:.1f}%", score_color(best_score)).grid(row=0, column=2, sticky="nsew", padx=8)
        self.create_stat_card(stats_row, "Attempts", f"{len(self.history)}", ACCENT_COLOR, f"{total_correct}/{total_questions} total").grid(row=0, column=3, sticky="nsew", padx=(8, 0))

        dashboard = tk.Frame(content_frame, bg=BG_COLOR)
        dashboard.pack(fill="both", expand=True)
        dashboard.columnconfigure(0, weight=3)
        dashboard.columnconfigure(1, weight=1)
        dashboard.rowconfigure(0, weight=1)

        graph_outer, graph_card = self.create_card(dashboard, bg=CARD_COLOR, padx=18, pady=16)
        graph_outer.grid(row=0, column=0, sticky="nsew", padx=(0, 12))

        tk.Label(
            graph_card,
            text="Progress Over Time",
            font=("Segoe UI", 14, "bold"),
            bg=CARD_COLOR,
            fg=FG_COLOR
        ).pack(anchor="w")
        tk.Label(
            graph_card,
            text="Each point is one completed quiz attempt.",
            font=("Segoe UI", 9),
            bg=CARD_COLOR,
            fg=MUTED_COLOR
        ).pack(anchor="w", pady=(2, 10))

        # Keep the graph readable and fixed on the page.
        self.draw_history_graph(graph_card, percentages[-12:])

        recent_outer, recent_card = self.create_card(dashboard, bg=CARD_COLOR, padx=16, pady=16)
        recent_outer.grid(row=0, column=1, sticky="nsew", padx=(12, 0))

        tk.Label(
            recent_card,
            text="Recent Attempts",
            font=("Segoe UI", 14, "bold"),
            bg=CARD_COLOR,
            fg=FG_COLOR
        ).pack(anchor="w")
        tk.Label(
            recent_card,
            text="Scroll this box to view older quizzes.",
            font=("Segoe UI", 9),
            bg=CARD_COLOR,
            fg=MUTED_COLOR
        ).pack(anchor="w", pady=(2, 12))

        attempts_container = tk.Frame(recent_card, bg=CARD_COLOR)
        attempts_container.pack(fill="both", expand=True)

        attempts_canvas = tk.Canvas(attempts_container, bg=CARD_COLOR, highlightthickness=0, bd=0)
        attempts_scrollbar = tk.Scrollbar(
            attempts_container,
            orient="vertical",
            command=attempts_canvas.yview,
            bg=BG_COLOR,
            troughcolor=CARD_DARK
        )
        attempts_canvas.configure(yscrollcommand=attempts_scrollbar.set)

        attempts_scrollbar.pack(side="right", fill="y")
        attempts_canvas.pack(side="left", fill="both", expand=True)

        attempts_list = tk.Frame(attempts_canvas, bg=CARD_COLOR)
        attempts_window = attempts_canvas.create_window((0, 0), window=attempts_list, anchor="nw")

        def update_attempts_scrollregion(event=None):
            attempts_canvas.configure(scrollregion=attempts_canvas.bbox("all"))

        def resize_attempts_window(event):
            attempts_canvas.itemconfig(attempts_window, width=event.width)

        def enable_attempts_mousewheel(event):
            attempts_canvas.bind_all("<MouseWheel>", scroll_attempts)

        def disable_attempts_mousewheel(event):
            attempts_canvas.unbind_all("<MouseWheel>")

        def scroll_attempts(event):
            attempts_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        attempts_list.bind("<Configure>", update_attempts_scrollregion)
        attempts_canvas.bind("<Configure>", resize_attempts_window)
        attempts_canvas.bind("<Enter>", enable_attempts_mousewheel)
        attempts_canvas.bind("<Leave>", disable_attempts_mousewheel)

        recent_items = list(enumerate(self.history, start=1))[::-1]
        for quiz_number, item in recent_items:
            pct = (item["correct"] / item["total"]) * 100
            row = tk.Frame(attempts_list, bg=CARD_DARK)
            row.pack(fill="x", pady=4, padx=(0, 4))
            tk.Label(
                row,
                text=f"Quiz {quiz_number}",
                font=("Segoe UI", 10, "bold"),
                bg=CARD_DARK,
                fg=FG_COLOR
            ).pack(anchor="w", padx=10, pady=(8, 0))
            mode_text = item.get("mode", "Practice")
            if item.get("timed_out"):
                mode_text += " • Time expired"
            tk.Label(
                row,
                text=f"{item['correct']} / {item['total']}  •  {pct:.1f}%  •  {mode_text}",
                font=("Segoe UI", 10),
                bg=CARD_DARK,
                fg=score_color(pct)
            ).pack(anchor="w", padx=10, pady=(0, 4))

            missed = item.get("missed_questions", [])
            if missed:
                review_button = tk.Button(
                    row,
                    text=f"Review Wrong Answers ({len(missed)})",
                    command=lambda idx=quiz_number - 1: self.review_missed_questions(idx),
                    font=("Segoe UI", 9, "bold"),
                    bg="#475569",
                    fg=FG_COLOR,
                    activebackground=BUTTON_HOVER,
                    activeforeground=FG_COLOR,
                    bd=0,
                    padx=8,
                    pady=5,
                    cursor="hand2",
                    relief="flat"
                )
                review_button.pack(fill="x", padx=10, pady=(2, 8))
            else:
                if item.get("correct") == item.get("total"):
                    review_note = "Perfect score — nothing to review"
                else:
                    review_note = "Wrong-answer review unavailable for this older attempt"
                tk.Label(
                    row,
                    text=review_note,
                    font=("Segoe UI", 8),
                    bg=CARD_DARK,
                    fg=MUTED_COLOR,
                    wraplength=220,
                    justify="left"
                ).pack(anchor="w", padx=10, pady=(0, 8))

    def reset_scores(self):
        if not self.history:
            messagebox.showinfo("No Scores", "There are no saved scores to reset.")
            return
        confirm = messagebox.askyesno(
            "Reset Scores",
            "Are you sure you want to delete all saved score history? This cannot be undone."
        )
        if confirm:
            self.history = []
            save_history(self.history)
            self.view_history_summary()

    def review_missed_questions(self, attempt_index):
        if attempt_index < 0 or attempt_index >= len(self.history):
            messagebox.showerror("Review Error", "That quiz attempt could not be found.")
            return

        missed = self.history[attempt_index].get("missed_questions", [])
        self.clear_frame()
        self.create_header(
            f"Missed Questions - Quiz {attempt_index + 1}",
            "Review what you missed, the correct answer, and why your answer was wrong."
        )

        top_button_frame = tk.Frame(self.main_frame, bg=BG_COLOR)
        top_button_frame.pack(fill="x", padx=42, pady=(8, 0))
        self.create_styled_button(top_button_frame, "← Score History", self.view_history_summary, width=18, bg="#334155").pack(side="left")

        if not missed:
            content_frame = tk.Frame(self.main_frame, bg=BG_COLOR)
            content_frame.pack(fill="both", expand=True, padx=42, pady=28)
            empty_outer, empty = self.create_card(content_frame, bg=CARD_COLOR, padx=30, pady=40)
            empty_outer.pack(fill="both", expand=True)
            tk.Label(
                empty,
                text="No missed questions were saved for this attempt.",
                font=("Segoe UI", 16, "bold"),
                bg=CARD_COLOR,
                fg=FG_COLOR
            ).pack(pady=80)
            return

        review_frame = self.create_scrollable_frame(padx=42, pady=20)
        for idx, item in enumerate(missed, start=1):
            outer, card = self.create_card(review_frame, bg=CARD_COLOR, padx=18, pady=16)
            outer.pack(fill="x", pady=8)

            tk.Label(
                card,
                text=f"Missed Question {idx}",
                font=("Segoe UI", 12, "bold"),
                bg=CARD_COLOR,
                fg=ACCENT_COLOR
            ).pack(anchor="w")
            tk.Label(
                card,
                text=item.get("prompt", ""),
                font=("Segoe UI", 11),
                bg=CARD_COLOR,
                fg=FG_COLOR,
                wraplength=820,
                justify="left"
            ).pack(anchor="w", pady=(6, 10))

            for choice in item.get("choices", []):
                choice_letter = choice.split(")")[0].strip().lower()
                color = FG_COLOR
                prefix = ""
                if choice_letter == item.get("correct"):
                    color = SUCCESS_COLOR
                    prefix = "Correct: "
                elif choice_letter == item.get("selected"):
                    color = DANGER_COLOR
                    prefix = "Your answer: "
                tk.Label(
                    card,
                    text=f"{prefix}{choice}",
                    font=("Segoe UI", 10),
                    bg=CARD_COLOR,
                    fg=color,
                    wraplength=800,
                    justify="left"
                ).pack(anchor="w", pady=2)

            explanation = item.get("explanation")
            if not explanation:
                explanation = build_wrong_answer_explanation(
                    {"prompt": item.get("prompt", "")},
                    item.get("selected_text", ""),
                    item.get("correct_text", "")
                )

            explanation_outer, explanation_card = self.create_card(card, bg=CARD_DARK, padx=12, pady=10)
            explanation_outer.pack(fill="x", pady=(10, 0))
            tk.Label(
                explanation_card,
                text="Why your answer was wrong",
                font=("Segoe UI", 10, "bold"),
                bg=CARD_DARK,
                fg=WARNING_COLOR
            ).pack(anchor="w")
            tk.Label(
                explanation_card,
                text=explanation,
                font=("Segoe UI", 10),
                bg=CARD_DARK,
                fg=FG_COLOR,
                wraplength=780,
                justify="left"
            ).pack(anchor="w", pady=(4, 0))


if __name__ == "__main__":
    app = SecurityPlusQuizGUI()
    app.mainloop()
