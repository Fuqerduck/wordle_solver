import tkinter as tk
from tkinter import messagebox
from collections import Counter

WORD_LENGTH = 5
MAX_ROWS = 6

BG_COLOR = "#121213"
EMPTY_BORDER = "#3a3a3c"

TILE_COLORS = {
    0: "#3a3a3c",  # gray (absent)
    1: "#b59f3b",  # yellow (present)
    2: "#538d4e",  # green (correct)
}


# ---------- Solver logic ----------

def load_words(path):
    with open(path, "r", encoding="utf-8") as f:
        return [
            line.strip().lower()
            for line in f
            if line.strip()
            and len(line.strip()) == WORD_LENGTH
            and line.strip().isalpha()
        ]


def score_guess(guess, target):
    result = ["B"] * WORD_LENGTH
    target_counts = Counter(target)

    # Greens
    for i, (g, t) in enumerate(zip(guess, target)):
        if g == t:
            result[i] = "G"
            target_counts[g] -= 1

    # Yellows
    for i, g in enumerate(guess):
        if result[i] == "B" and target_counts[g] > 0:
            result[i] = "Y"
            target_counts[g] -= 1

    return "".join(result)


def filter_candidates(candidates, guess, pattern):
    return [w for w in candidates if score_guess(guess, w) == pattern]


def letter_frequency_score(word, candidates):
    if not candidates:
        return 0

    position_counts = [Counter(w[i] for w in candidates) for i in range(WORD_LENGTH)]
    overall_counts = Counter(c for w in candidates for c in set(w))

    score = 0
    seen = set()
    for i, ch in enumerate(word):
        score += position_counts[i][ch]
        if ch not in seen:
            score += overall_counts[ch]
            seen.add(ch)

    # penalize repeated letters
    score -= 5 * (WORD_LENGTH - len(set(word)))
    return score


def best_guess(candidates, guesses):
    if not candidates:
        return None
    return max(guesses, key=lambda w: letter_frequency_score(w, candidates))


# ---------- GUI ----------

class WordleSolverGUI:
    def __init__(self, root, words):
        self.root = root
        self.root.title("Wordle Solver")
        self.root.configure(bg=BG_COLOR)

        self.all_words = words[:]      # allowed guesses
        self.candidates = words[:]     # remaining possible answers
        self.rows = []                 # list of row dicts

        self._build_layout()

    def _build_layout(self):
        self.root.geometry("420x650")

        # Top spacer
        tk.Frame(self.root, bg=BG_COLOR, height=20).pack(fill="x")

        # Title
        title = tk.Label(
            self.root, text="WORDLE SOLVER",
            font=("Helvetica", 18, "bold"),
            fg="white", bg=BG_COLOR
        )
        title.pack(pady=(0, 10))

        # Board
        self.board_frame = tk.Frame(self.root, bg=BG_COLOR)
        self.board_frame.pack(pady=10)

        # Pre-create empty grid (so it looks clean even before first guess)
        for r in range(MAX_ROWS):
            for c in range(WORD_LENGTH):
                lbl = tk.Label(
                    self.board_frame,
                    text="",
                    width=4, height=2,
                    font=("Helvetica", 24, "bold"),
                    fg="white",
                    bg=BG_COLOR,
                    bd=2,
                    relief="ridge",
                    highlightthickness=0,
                    borderwidth=2
                )
                lbl.grid(row=r, column=c, padx=4, pady=4)

        # Controls
        controls = tk.Frame(self.root, bg=BG_COLOR)
        controls.pack(pady=10)

        tk.Label(
            controls, text="Custom first word:",
            fg="white", bg=BG_COLOR, font=("Helvetica", 11)
        ).grid(row=0, column=0, padx=5)

        self.entry = tk.Entry(
            controls, width=10, font=("Helvetica", 14),
            justify="center"
        )
        self.entry.grid(row=0, column=1, padx=5)

        self.next_btn = tk.Button(
            controls, text="Next guess",
            command=self.on_next_guess,
            font=("Helvetica", 12, "bold"),
            bg="#538d4e", fg="white",
            activebackground="#6aaa64",
            activeforeground="white",
            relief="raised", bd=2
        )
        self.next_btn.grid(row=0, column=2, padx=10)

        self.reset_btn = tk.Button(
            controls, text="Reset",
            command=self.on_reset,
            font=("Helvetica", 11),
            bg="#3a3a3c", fg="white",
            activebackground="#565758",
            activeforeground="white",
            relief="raised", bd=2
        )
        self.reset_btn.grid(row=0, column=3, padx=5)

        # Status text
        self.status = tk.Label(
            self.root, text="", fg="white",
            bg=BG_COLOR, font=("Helvetica", 11)
        )
        self.status.pack(pady=5)
        self._update_status()

    # ---- Core interactions ----

    def on_reset(self):
        for widget in self.board_frame.winfo_children():
            widget.destroy()

        # Recreate empty grid look
        for r in range(MAX_ROWS):
            for c in range(WORD_LENGTH):
                lbl = tk.Label(
                    self.board_frame,
                    text="",
                    width=4, height=2,
                    font=("Helvetica", 24, "bold"),
                    fg="white",
                    bg=BG_COLOR,
                    bd=2,
                    relief="ridge",
                    borderwidth=2
                )
                lbl.grid(row=r, column=c, padx=4, pady=4)

        self.rows.clear()
        self.candidates = self.all_words[:]
        self._update_status()
        self.next_btn.config(state="normal")

    def on_next_guess(self):
        if not self.rows:
            guess = self._get_first_guess()
            if guess is None:
                return
            self._place_guess_row(0, guess)
        else:
            last_row = self.rows[-1]
            guess = last_row["guess"]
            pattern = self._pattern_from_states(last_row["states"])

            if pattern == "GGGGG":
                messagebox.showinfo("Solved", "Already marked as solved (GGGGG).")
                self.next_btn.config(state="disabled")
                return

            self.candidates = filter_candidates(self.candidates, guess, pattern)
            self._update_status()

            if not self.candidates:
                messagebox.showwarning(
                    "No candidates",
                    "No candidates left. Feedback may be inconsistent."
                )
                self.next_btn.config(state="disabled")
                return

            next_guess = best_guess(self.candidates, self.all_words)
            if next_guess is None:
                messagebox.showwarning("Error", "Could not find a next guess.")
                return

            row_index = len(self.rows)
            if row_index >= MAX_ROWS:
                messagebox.showinfo("Limit", "Reached maximum number of rows.")
                self.next_btn.config(state="disabled")
                return

            self._place_guess_row(row_index, next_guess)

    def _get_first_guess(self):
        text = self.entry.get().strip().lower()
        if text:
            if len(text) != WORD_LENGTH or not text.isalpha():
                messagebox.showwarning(
                    "Invalid word",
                    f"Word must be exactly {WORD_LENGTH} letters (A–Z)."
                )
                return None
            if text not in self.all_words:
                use_anyway = messagebox.askyesno(
                    "Not in list",
                    f'"{text}" is not in wordle_words.txt.\nUse it anyway as first guess?'
                )
                if not use_anyway:
                    return None
            return text

        guess = best_guess(self.candidates, self.all_words)
        if guess is None:
            messagebox.showwarning("Error", "No words loaded.")
        return guess

    # ---- Board rendering ----

    def _place_guess_row(self, row_index, guess):
        # Replace that row's labels with interactive buttons
        states = [0] * WORD_LENGTH
        buttons = []

        for c in range(WORD_LENGTH):
            # destroy placeholder label at this grid position
            placeholders = [
                w for w in self.board_frame.grid_slaves(row=row_index, column=c)
            ]
            for p in placeholders:
                p.destroy()

            ch = guess[c].upper()

            btn = tk.Button(
                self.board_frame,
                text="",  # will animate in
                width=4, height=2,
                font=("Helvetica", 24, "bold"),
                fg="white",
                bg=TILE_COLORS[0],
                activebackground=TILE_COLORS[0],
                relief="ridge",
                bd=2,
                borderwidth=2
            )

            def make_cmd(col=c, button=btn):
                return lambda: self._cycle_tile_state(row_index, col, button)

            btn.config(command=make_cmd())
            btn.grid(row=row_index, column=c, padx=4, pady=4)
            buttons.append(btn)

        row_obj = {"guess": guess, "states": states, "buttons": buttons}
        self.rows.append(row_obj)

        self._animate_letters(row_obj)

    def _animate_letters(self, row_obj, delay_ms=70):
        guess = row_obj["guess"]
        buttons = row_obj["buttons"]

        for i, ch in enumerate(guess.upper()):
            def reveal(idx=i, letter=ch):
                buttons[idx].config(text=letter)
            self.root.after(delay_ms * i, reveal)

    def _cycle_tile_state(self, row_index, col_index, button):
        row = self.rows[row_index]
        current = row["states"][col_index]
        new_state = (current + 1) % 3
        row["states"][col_index] = new_state

        button.config(
            bg=TILE_COLORS[new_state],
            activebackground=TILE_COLORS[new_state],
        )

    def _pattern_from_states(self, states):
        mapping = {0: "B", 1: "Y", 2: "G"}
        return "".join(mapping[s] for s in states)

    def _update_status(self):
        self.status.config(
            text=f"Candidates remaining: {len(self.candidates)}"
        )


def main():
    try:
        words = load_words("wordle_words.txt")
    except FileNotFoundError:
        messagebox.showerror(
            "Missing file",
            "wordle_words.txt not found.\nPut it in the same folder as this script."
        )
        return

    if not words:
        messagebox.showerror(
            "Empty list",
            "No valid 5-letter words found in wordle_words.txt."
        )
        return

    root = tk.Tk()
    app = WordleSolverGUI(root, words)
    root.mainloop()


if __name__ == "__main__":
    main()