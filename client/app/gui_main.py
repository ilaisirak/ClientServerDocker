# Trivia Game - Tkinter GUI Client
# ---------------------------------
# Connects to the trivia server via HTTP on the Docker Compose network.
# Win by answering 3 in a row!

import sys
import time
import threading
import tkinter as tk
from tkinter import font as tkfont
import requests


# Configuration

SERVER_URL = "http://server:5000"

# Color palette
BG           = "#1e1e2e"
FG           = "#cdd6f4"
ACCENT       = "#89b4fa"
CORRECT_CLR  = "#a6e3a1"
WRONG_CLR    = "#f38ba8"
BTN_BG       = "#313244"
BTN_ACTIVE   = "#45475a"
WIN_CLR      = "#f9e2af"


# Networking helpers (with retries for startup ordering)

def _server_get(path: str, retries: int = 30, delay: float = 2.0):
    url = f"{SERVER_URL}{path}"
    for attempt in range(1, retries + 1):
        try:
            print(f"[client] GET {url}  (attempt {attempt})")
            resp = requests.get(url, timeout=5)
            resp.raise_for_status()
            print(f"[client] Response {resp.status_code}: {resp.text[:200]}")
            return resp.json()
        except Exception as exc:
            print(f"[client] GET {url} failed: {exc}")
            if attempt == retries:
                raise
            time.sleep(delay)


def _server_post(path: str, payload: dict):
    url = f"{SERVER_URL}{path}"
    print(f"[client] POST {url}  payload={payload}")
    resp = requests.post(url, json=payload, timeout=5)
    resp.raise_for_status()
    print(f"[client] Response {resp.status_code}: {resp.text[:200]}")
    return resp.json()



# GUI Application

class TriviaApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Trivia Challenge")
        self.configure(bg=BG)
        # Fill the entire virtual display
        self.attributes("-fullscreen", True)

        # Fonts (scaled up for larger display)
        self.title_font    = tkfont.Font(family="Helvetica", size=28, weight="bold")
        self.question_font = tkfont.Font(family="Helvetica", size=18)
        self.btn_font      = tkfont.Font(family="Helvetica", size=16)
        self.streak_font   = tkfont.Font(family="Helvetica", size=15, weight="bold")
        self.feedback_font = tkfont.Font(family="Helvetica", size=15, weight="bold")
        self.win_font      = tkfont.Font(family="Helvetica", size=36, weight="bold")

        # State
        self.current_question: dict | None = None
        self.selected_option = tk.StringVar(value="")

        self._build_ui()
        # Fetch the first question in a background thread to avoid blocking the UI
        threading.Thread(target=self._fetch_question, daemon=True).start()

    # ---- UI Construction ---------------------------------------------------
    def _build_ui(self):
        # Central content frame (keeps everything vertically centered)
        self.content = tk.Frame(self, bg=BG)
        self.content.place(relx=0.5, rely=0.5, anchor="center")

        # Title
        tk.Label(
            self.content, text="Trivia Challenge", font=self.title_font,
            bg=BG, fg=ACCENT,
        ).pack(pady=(0, 6))

        # Streak
        self.streak_label = tk.Label(
            self.content, text="Streak: 0 / 3", font=self.streak_font,
            bg=BG, fg=FG,
        )
        self.streak_label.pack(pady=(0, 10))

        # Question text
        self.question_label = tk.Label(
            self.content, text="Loading...", font=self.question_font,
            bg=BG, fg=FG, wraplength=900, justify="center",
        )
        self.question_label.pack(pady=(20, 16))

        # Option buttons (radio-style)
        self.option_frame = tk.Frame(self.content, bg=BG)
        self.option_frame.pack(pady=8)
        self.option_buttons: list[tk.Radiobutton] = []
        for _ in range(4):
            rb = tk.Radiobutton(
                self.option_frame,
                text="", variable=self.selected_option, value="",
                font=self.btn_font, bg=BTN_BG, fg=FG,
                selectcolor=BTN_ACTIVE, activebackground=BTN_ACTIVE,
                activeforeground=FG, indicatoron=0,
                width=52, pady=10, relief="flat", bd=0,
                anchor="w", padx=20,
            )
            rb.pack(pady=4)
            self.option_buttons.append(rb)

        # Submit button
        self.submit_btn = tk.Button(
            self.content, text="Submit Answer", font=self.btn_font,
            bg=ACCENT, fg="#1e1e2e", activebackground="#74c7ec",
            relief="flat", bd=0, padx=30, pady=12,
            command=self._on_submit,
        )
        self.submit_btn.pack(pady=(20, 6))

        # Feedback label
        self.feedback_label = tk.Label(
            self.content, text="", font=self.feedback_font,
            bg=BG, fg=FG,
        )
        self.feedback_label.pack(pady=(4, 0))

        # Win overlay (hidden by default)
        self.win_frame = tk.Frame(self.content, bg=BG)
        tk.Label(
            self.win_frame, text="You Win!",
            font=self.win_font, bg=BG, fg=WIN_CLR,
        ).pack(pady=(20, 10))
        tk.Label(
            self.win_frame, text="3 correct answers in a row!",
            font=self.question_font, bg=BG, fg=FG,
        ).pack()
        tk.Button(
            self.win_frame, text="Play Again", font=self.btn_font,
            bg=ACCENT, fg="#1e1e2e", relief="flat", bd=0,
            padx=30, pady=12, command=self._play_again,
        ).pack(pady=24)

    # ---- Actions -----------------------------------------------------------
    def _fetch_question(self):
        # Fetch a new question from the server (runs in background thread).
        try:
            data = _server_get("/question")
            self.current_question = data
            self.after(0, self._display_question, data)
        except Exception as exc:
            self.after(0, self._show_error, str(exc))

    def _display_question(self, data: dict):
        self.question_label.config(text=data["question"])
        self.selected_option.set("")
        for i, opt in enumerate(data["options"]):
            self.option_buttons[i].config(text=f"  {opt}", value=opt, state="normal")
        self.submit_btn.config(state="normal")
        self.feedback_label.config(text="")

    def _on_submit(self):
        answer = self.selected_option.get()
        if not answer or self.current_question is None:
            self.feedback_label.config(text="Please select an answer.", fg=WRONG_CLR)
            return

        self.submit_btn.config(state="disabled")
        for rb in self.option_buttons:
            rb.config(state="disabled")

        threading.Thread(
            target=self._submit_answer,
            args=(self.current_question["id"], answer),
            daemon=True,
        ).start()

    def _submit_answer(self, qid: int, answer: str):
        try:
            result = _server_post("/answer", {"question_id": qid, "answer": answer})
            self.after(0, self._handle_result, result)
        except Exception as exc:
            self.after(0, self._show_error, str(exc))

    def _handle_result(self, result: dict):
        streak = result["streak"]
        self.streak_label.config(text=f"Streak: {streak} / {3}")

        if result["correct"]:
            self.feedback_label.config(text="Correct!", fg=CORRECT_CLR)
        else:
            self.feedback_label.config(
                text=f"Wrong! The answer was: {result['correct_answer']}",
                fg=WRONG_CLR,
            )

        if result["won"]:
            self.after(1200, self._show_win)
        else:
            self.after(1500, self._next_question)

    def _next_question(self):
        threading.Thread(target=self._fetch_question, daemon=True).start()

    def _show_win(self):
        # Hide gameplay widgets and show win banner
        self.question_label.pack_forget()
        self.option_frame.pack_forget()
        self.submit_btn.pack_forget()
        self.feedback_label.pack_forget()
        self.win_frame.pack(pady=40)

    def _play_again(self):
        self.win_frame.pack_forget()
        self.question_label.pack(pady=(20, 10))
        self.option_frame.pack(pady=5)
        self.submit_btn.pack(pady=(16, 4))
        self.feedback_label.pack(pady=(2, 0))

        self.streak_label.config(text="Streak: 0 / 3")
        self.feedback_label.config(text="")
        self.question_label.config(text="Loading...")

        def _reset_and_fetch():
            try:
                _server_post("/reset", {})
                self._fetch_question()
            except Exception as exc:
                self.after(0, self._show_error, str(exc))

        threading.Thread(target=_reset_and_fetch, daemon=True).start()

    def _show_error(self, msg: str):
        self.feedback_label.config(text=f"Error: {msg}", fg=WRONG_CLR)

# Entry point

if __name__ == "__main__":
    print(f"[client] Trivia GUI starting – server at {SERVER_URL}")
    app = TriviaApp()
    app.mainloop()
