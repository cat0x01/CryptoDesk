"""Run with: python3 main.py"""
import secrets
import tkinter as tk
from tkinter import ttk

from transforms import parse_caesar_shift, transform

BG, SURFACE, EDITOR = "#242623", "#2d302c", "#1c1e1b"
TEXT, MUTED, LINE = "#f0eee6", "#c0c1b6", "#777c72"
ACCENT, HOVER, INK = "#d8b681", "#ebcc9e", "#231b12"
ERROR, SUCCESS = "#ffc0b5", "#b9d5a8"

TOOLS = {
    "Caesar": ("Classic cipher", "Caesar Cipher", "Encrypt moves letters forward. Decrypt moves them backward. With shift 3: HELLO → KHOOR → NKRRU if you encrypt twice.", "HELLO", "Shift (0–25)", "3"),
    "ROT13": ("Classic cipher", "ROT13", "Move each English letter 13 places. Run it twice and you get your original text back.", "HELLO", "", ""),
    "Vigenère": ("Classic cipher", "Vigenère Cipher", "A keyword tells the app how far to move each letter. The keyword repeats when it reaches the end.", "ATTACK AT DAWN", "Keyword", "LEMON"),
    "XOR": ("Classic cipher", "XOR", "Mix every byte with a one-byte key. Use the same key to undo it. This example is for learning, not for protecting data.", "Hello", "Hex key", "2A"),
    "AES-GCM": ("Modern encryption", "AES-GCM", "Encrypt text with a secret key. You need the same key to decrypt it. AES-GCM also checks whether the encrypted text was changed.", "A small secret.", "256-bit hex key", ""),
    "Base64": ("Encoding", "Base64", "Turn bytes into text that is easy to copy. Anyone can decode it. No password is needed.", "Hello", "", ""),
    "Base32": ("Encoding", "Base32", "Represent bytes using A–Z and 2–7, with = as padding. This changes how data looks, not who can read it.", "Hello", "", ""),
    "Hex": ("Encoding", "Hex / Base16", "Write each byte as two hex digits. For example, A becomes 41. Hex and Base16 are the same thing.", "AB", "", ""),
    "ASCII": ("Encoding", "ASCII Codes", "Match English characters to numbers from 0 to 127. For example, A is 65. Try decoding 72 73.", "HI", "", ""),
    "URL": ("Encoding", "URL Encoding", "Make text safe for use inside a URL. A space becomes %20. This does not hide the text.", "hello world & Python", "", ""),
}


class CryptoDesk:
    def __init__(self, root):
        self.root = root
        self.mode = ""
        self.pages = {}
        self.compact = None
        root.title("CryptoDesk")
        root.geometry("960x620")
        root.minsize(450, 595)
        root.resizable(True, True)
        root.configure(bg=BG)
        root.columnconfigure(0, weight=1)
        root.rowconfigure(2, weight=1)

        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure("Desk.Vertical.TScrollbar", background=SURFACE, troughcolor=EDITOR,
                        bordercolor=LINE, arrowcolor=TEXT, relief="flat")
        self.build_navbar()

        self.page = tk.Frame(root, bg=BG)
        self.page.grid(row=2, sticky="nsew", padx=16, pady=(12, 10))
        self.page.columnconfigure(0, weight=1)
        self.page.rowconfigure(4, weight=1, minsize=154)
        self.page.bind("<Configure>", self.reflow)
        root.bind("<Control-Return>", lambda _event: self.run(False))
        root.bind("<Control-Shift-Return>", lambda _event: self.run(True))
        self.open_tool("Caesar")

    def build_navbar(self):
        top = tk.Frame(self.root, bg=SURFACE)
        top.grid(row=0, sticky="ew")
        self.label(top, "CryptoDesk", bg=SURFACE, size=13, bold=True).pack(
            side="left", padx=16, pady=7)
        self.navbar = tk.Frame(self.root, bg=SURFACE, highlightthickness=0)
        self.navbar.grid(row=1, sticky="ew")
        self.nav_buttons = {}
        self.nav_columns = None
        for mode in TOOLS:
            button = self.button(self.navbar, mode, lambda selected=mode: self.open_tool(selected))
            button.configure(padx=5, pady=4, highlightbackground=SURFACE)
            self.nav_buttons[mode] = button
        self.navbar.bind("<Configure>", self.reflow_navbar)
        self.reflow_navbar()

    def reflow_navbar(self, event=None):
        width = event.width if event else self.navbar.winfo_width()
        columns = 10 if width >= 800 else 5
        if self.nav_columns == columns:
            return
        self.nav_columns = columns
        for column in range(10):
            self.navbar.columnconfigure(column, weight=int(column < columns), uniform="")
        for index, button in enumerate(self.nav_buttons.values()):
            row, column = divmod(index, columns)
            button.grid(row=row, column=column, sticky="ew",
                        padx=(10 if column == 0 else 1, 10 if column == columns - 1 else 1),
                        pady=(0, 4))

    def select_nav_button(self, name):
        for mode, button in self.nav_buttons.items():
            active = mode == name
            resting = EDITOR if active else SURFACE
            button.configure(bg=resting, fg=ACCENT if active else TEXT,
                             relief="sunken" if active else "flat",
                             highlightbackground=LINE if active else SURFACE,
                             font=("TkDefaultFont", 10, "bold" if active else "normal"))
            button.bind("<Leave>", lambda _event=None, b=button, color=resting: b.configure(bg=color))

    def label(self, parent, text, *, bg=BG, color=TEXT, size=10, bold=False, **options):
        return tk.Label(parent, text=text, bg=bg, fg=color, anchor="w",
                        font=("TkDefaultFont", size, "bold" if bold else "normal"), **options)

    def button(self, parent, text, callback, *, primary=False):
        bg, fg = (ACCENT, INK) if primary else (SURFACE, TEXT)
        hover = HOVER if primary else "#41463e"
        button = tk.Button(parent, text=text, command=callback, bg=bg, fg=fg,
                           activebackground=hover, activeforeground=fg, relief="flat", bd=0,
                           cursor="hand2", takefocus=True, padx=9, pady=5,
                           highlightbackground=LINE, highlightcolor=ACCENT,
                           highlightthickness=1, font=("TkDefaultFont", 10))
        button.bind("<Enter>", lambda _event: button.configure(bg=hover))
        button.bind("<Leave>", lambda _event: button.configure(bg=bg))
        def activate(_event):
            button.invoke()
            return "break"

        button.bind("<Return>", activate)
        return button

    def editor(self, parent, title, action, callback):
        card = tk.Frame(parent, bg=SURFACE, highlightbackground=LINE, highlightthickness=1)
        bar = tk.Frame(card, bg=SURFACE)
        bar.pack(fill="x", padx=8, pady=5)
        self.label(bar, title, bg=SURFACE, bold=True).pack(side="left")
        self.button(bar, action, callback).pack(side="right")
        area = tk.Frame(card, bg=EDITOR)
        area.pack(fill="both", expand=True)
        text = tk.Text(area, width=10, height=2, wrap="word", undo=title == "Input",
                       bg=EDITOR, fg=TEXT, insertbackground=TEXT,
                       selectbackground=ACCENT, selectforeground=INK,
                       font=("TkFixedFont", 11), padx=9, pady=7, relief="flat",
                       highlightcolor=ACCENT, highlightbackground=EDITOR, highlightthickness=1)
        scroll = ttk.Scrollbar(area, style="Desk.Vertical.TScrollbar", command=text.yview)
        text.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        text.pack(side="left", fill="both", expand=True)
        if title == "Input":
            # Tab moves to the next control instead of inserting a tab character.
            text.bind("<Tab>", lambda _event: self.move_focus(text, forward=True))
            text.bind("<Shift-Tab>", lambda _event: self.move_focus(text, forward=False))
            text.bind("<ISO_Left_Tab>", lambda _event: self.move_focus(text, forward=False))
        return card, text

    @staticmethod
    def move_focus(widget, forward):
        (widget.tk_focusNext() if forward else widget.tk_focusPrev()).focus_set()
        return "break"

    def open_tool(self, name):
        if self.mode == name:
            return
        if self.mode:
            self.pages[self.mode] = (self.input.get("1.0", "end-1c"), self.result(), self.key.get())
        self.mode = name
        self.compact = None
        for widget in self.page.winfo_children():
            widget.destroy()

        group, title, description, _example, key_label, default = TOOLS[name]
        self.select_nav_button(name)
        header = tk.Frame(self.page, bg=BG)
        header.grid(row=0, sticky="ew", pady=(0, 3))
        self.label(header, title, size=21, bold=True).pack(side="left")
        self.label(header, group, color=MUTED, size=9).pack(side="right")
        self.note = self.label(self.page, description, color=MUTED, justify="left", wraplength=390)
        self.note.grid(row=1, sticky="ew", pady=(0, 10))

        saved_input, saved_output, saved_key = self.pages.get(name, ("", "", default))
        self.key = tk.StringVar(self.root, value=saved_key)
        self.key_controls = None
        if key_label:
            keybar = tk.Frame(self.page, bg=BG)
            keybar.grid(row=2, sticky="ew", pady=(0, 8))
            keybar.columnconfigure(1, weight=1)
            self.label(keybar, key_label, bold=True).grid(row=0, column=0, padx=(0, 8))
            entry = tk.Entry(keybar, textvariable=self.key, width=8, bg=EDITOR, fg=TEXT,
                             relief="flat", insertbackground=TEXT, highlightthickness=1,
                             highlightcolor=ACCENT, highlightbackground=LINE,
                             font=("TkFixedFont", 11), show="*" if name == "AES-GCM" else "")
            entry.grid(row=0, column=1, sticky="ew", ipady=4)
            if name == "AES-GCM":
                self.key_controls = tk.Frame(keybar, bg=BG)
                for label, callback in (
                    ("Generate key", self.generate_key),
                    ("Copy key", lambda: self.copy(self.key.get(), "Key copied. Keep it private.")),
                    ("Show", lambda: self.toggle_key(entry, show_button)),
                ):
                    button = self.button(self.key_controls, label, callback)
                    button.pack(side="left", padx=(0, 5))
                show_button = button

        self.actions = tk.Frame(self.page, bg=BG)
        self.actions.grid(row=3, sticky="ew", pady=(0, 8))
        verb = ("Encode", "Decode") if group == "Encoding" else ("Encrypt", "Decrypt")
        self.forward_button = self.button(self.actions, verb[0], lambda: self.run(False), primary=True)
        self.reverse_button = self.button(self.actions, verb[1], lambda: self.run(True))
        self.forward_button.grid(row=0, column=0, padx=(0, 6), sticky="w")
        self.reverse_button.grid(row=0, column=1, padx=(0, 6), sticky="w")
        if name == "Caesar":
            self.key.trace_add("write", self.update_caesar_buttons)
            self.update_caesar_buttons()

        self.move_button = self.button(self.actions, "Output to input", self.move_output)
        self.example_button = self.button(self.actions, "Try example", self.example)

        self.editors = tk.PanedWindow(self.page, orient=tk.HORIZONTAL, bg=BG, bd=0,
                                     sashwidth=8, sashpad=1, sashrelief="flat",
                                     sashcursor="sb_h_double_arrow", opaqueresize=True)
        self.editors.grid(row=4, sticky="nsew")
        input_card, self.input = self.editor(self.editors, "Input", "Clear", self.clear)
        output_card, self.output = self.editor(self.editors, "Output", "Copy", lambda: self.copy(self.result(), "Output copied."))
        for pane in (input_card, output_card):
            self.editors.add(pane, minsize=75, stretch="always")
        self.input.insert("1.0", saved_input)
        self.set_output(saved_output)

        self.status = self.label(self.page, "Enter text or try an example.", color=MUTED, justify="left")
        self.status.grid(row=5, sticky="ew", pady=(8, 0))
        self.reflow()

    def reflow(self, event=None):
        if not hasattr(self, "status") or not self.status.winfo_exists():
            return
        width = event.width if event is not None else self.page.winfo_width()
        if width <= 1:
            width = max(398, self.root.winfo_width() - 32)
        self.note.configure(wraplength=width)
        self.status.configure(wraplength=width)
        small_actions = width < 445
        self.move_button.grid(row=1 if small_actions else 0,
                              column=0 if small_actions else 2, sticky="w",
                              padx=(0, 6), pady=(5, 0) if small_actions else 0)
        self.example_button.grid(row=1 if small_actions else 0,
                                 column=1 if small_actions else 3,
                                 sticky="w", pady=(5, 0) if small_actions else 0)
        compact = width < 610
        if compact == self.compact:
            return
        self.compact = compact
        self.editors.configure(orient=tk.VERTICAL if compact else tk.HORIZONTAL,
                               sashcursor="sb_v_double_arrow" if compact else "sb_h_double_arrow")
        if self.key_controls:
            if compact:
                self.key_controls.grid(row=1, column=0, columnspan=2, sticky="w", pady=(5, 0))
            else:
                self.key_controls.grid(row=0, column=2, sticky="w", padx=(8, 0))
        editor = self.editors
        editor.after_idle(lambda: self.center_sash(editor))

    def center_sash(self, editor):
        if editor.winfo_exists():
            width, height = editor.winfo_width(), editor.winfo_height()
            if width > 20 and height > 20:
                editor.sash_place(0, width // 2, height // 2)

    def update_caesar_buttons(self, *_args):
        try:
            shift = parse_caesar_shift(self.key.get())
        except ValueError:
            shift = "?"
        self.forward_button.configure(text=f"Encrypt (+{shift})")
        self.reverse_button.configure(text=f"Decrypt (−{shift})")

    def set_output(self, text):
        self.output.configure(state="normal")
        self.output.delete("1.0", "end")
        self.output.insert("1.0", text)
        self.output.configure(state="disabled")

    def result(self):
        return self.output.get("1.0", "end-1c")

    def say(self, text, color=MUTED):
        self.status.configure(text=text, fg=color)

    def run(self, reverse):
        try:
            result = transform(self.mode, self.input.get("1.0", "end-1c"), self.key.get(), reverse)
        except ValueError as error:
            self.set_output("")
            self.say(str(error), ERROR)
        else:
            self.set_output(result)
            if self.mode == "Caesar":
                shift = parse_caesar_shift(self.key.get())
                action = f"Decrypted (−{shift})" if reverse else f"Encrypted (+{shift})"
                self.say(f"{action}. The input was not changed.", SUCCESS)
            else:
                self.say("Done. Copy the output or use it as your next input.", SUCCESS)
        return "break"

    def example(self):
        *_, example, _label, default = TOOLS[self.mode]
        self.input.delete("1.0", "end")
        self.input.insert("1.0", example)
        if self.mode != "AES-GCM":
            self.key.set(default)
        elif not self.key.get():
            self.generate_key()
        self.run(False)

    def generate_key(self):
        self.key.set(secrets.token_hex(32))
        self.say("New key generated. Keep it to decrypt your message.", SUCCESS)

    @staticmethod
    def toggle_key(entry, button):
        masked = bool(entry.cget("show"))
        entry.configure(show="" if masked else "*")
        button.configure(text="Hide" if masked else "Show")

    def clear(self):
        self.input.delete("1.0", "end")
        self.set_output("")
        self.input.focus_set()
        self.say("Input and output cleared.")

    def move_output(self):
        result = self.result()
        if not result:
            self.say("Nothing to move yet.", ERROR)
            return
        self.input.delete("1.0", "end")
        self.input.insert("1.0", result)
        self.set_output("")
        self.say("Output moved to Input.")

    def copy(self, value, message):
        if not value:
            self.say("Nothing to copy yet.", ERROR)
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(value)
        self.say(message, SUCCESS)


def main():
    root = tk.Tk()
    CryptoDesk(root)
    root.mainloop()


if __name__ == "__main__":
    main()

