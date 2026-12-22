"""الآلة الحاسبة - نسخة بايثون (tkinter) بنفس تصميم نسخة الويب.

التشغيل:  python calculator.py
مفيش مكتبات خارجية، tkinter جاهزة مع بايثون على ويندوز وماك.
"""
import re
import tkinter as tk

OPS = "+−×÷"
TOKEN = re.compile(r"\d+\.?\d*|\.\d+|[+−×÷()%]")

# الألوان (نفس لوحة نسخة الويب الفاتحة)
GROUND = "#DCE6E4"
PANEL = "#F6F9F8"
SCREEN = "#12303A"
SCREEN_TEXT = "#F1F7F6"
SCREEN_DIM = "#9CB8BC"
KEY = "#FFFFFF"
KEY_TEXT = "#16262B"
FN = "#C9D8D6"
OP = "#264653"
EQ = "#E9A23B"
EQ_TEXT = "#2A1B00"
ERR = "#FF9C8A"
MUTED = "#4B6168"
LINE = "#C3D2D0"

FONT = "Segoe UI"


class CalcError(Exception):
    pass


def evaluate(src):
    """يحسب العملية بمحلل بسيط (من غير eval) ويحترم أولوية العمليات."""
    s = re.sub(r"[+−×÷]+$", "", src)
    s += ")" * (s.count("(") - s.count(")"))
    if not s:
        raise CalcError("empty")
    toks = TOKEN.findall(s)
    pos = [0]

    def peek():
        return toks[pos[0]] if pos[0] < len(toks) else None

    def take():
        t = peek()
        pos[0] += 1
        return t

    def expression():
        v = term()
        while peek() in ("+", "−"):
            o = take()
            t = term()
            v = v + t if o == "+" else v - t
        return v

    def term():
        v = unary()
        while peek() in ("×", "÷"):
            o = take()
            t = unary()
            if o == "÷":
                if t == 0:
                    raise CalcError("div0")
                v = v / t
            else:
                v = v * t
        return v

    def unary():
        if peek() == "−":
            take()
            return -unary()
        if peek() == "+":
            take()
            return unary()
        p = primary()
        while peek() == "%":
            take()
            p = p / 100
        return p

    def primary():
        t = take()
        if t is None:
            raise CalcError("syntax")
        if t == "(":
            v = expression()
            if take() != ")":
                raise CalcError("syntax")
            return v
        try:
            return float(t)
        except ValueError:
            raise CalcError("syntax")

    result = expression()
    if pos[0] < len(toks):
        raise CalcError("syntax")
    if result in (float("inf"), float("-inf")) or result != result:
        raise CalcError("range")
    return result


def fmt(n):
    r = float(f"{n:.12g}")
    if abs(r) >= 1e15 or (r != 0 and abs(r) < 1e-9):
        return f"{r:.6e}"
    s = f"{r:,.10f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


class Key(tk.Label):
    """زرار مبني على Label عشان الألوان تظهر زي بعض على كل الأنظمة."""

    def __init__(self, master, text, bg, fg, command, size=17, **kw):
        super().__init__(master, text=text, bg=bg, fg=fg, font=(FONT, size, "bold"),
                         cursor="hand2", **kw)
        self._bg = bg
        self._command = command
        self.bind("<Button-1>", lambda e: self.configure(relief="sunken"))
        self.bind("<ButtonRelease-1>", self._release)

    def _release(self, event):
        self.configure(relief="flat")
        if 0 <= event.x < self.winfo_width() and 0 <= event.y < self.winfo_height():
            self._command()


class Calculator:
    def __init__(self, root):
        self.root = root
        self.expr = ""
        self.done = False
        self.history = []

        root.title("الآلة الحاسبة")
        root.configure(bg=GROUND)
        root.resizable(False, False)

        outer = tk.Frame(root, bg=GROUND, padx=16, pady=14)
        outer.pack()

        tk.Label(outer, text="الآلة الحاسبة", bg=GROUND, fg=KEY_TEXT,
                 font=(FONT, 14, "bold")).pack(anchor="e", pady=(0, 8))

        calc = tk.Frame(outer, bg=PANEL, padx=12, pady=12)
        calc.pack()

        # الشاشة
        screen = tk.Frame(calc, bg=SCREEN, padx=14, pady=10)
        screen.pack(fill="x")
        self.expr_lbl = tk.Label(screen, bg=SCREEN, fg=SCREEN_TEXT, anchor="e",
                                 font=(FONT, 15, "bold"), width=22, height=1)
        self.expr_lbl.pack(fill="x")
        self.live_lbl = tk.Label(screen, bg=SCREEN, fg=SCREEN_DIM, anchor="e",
                                 font=(FONT, 22, "bold"), width=14, height=1)
        self.live_lbl.pack(fill="x", pady=(6, 0))

        # الزراير
        grid = tk.Frame(calc, bg=PANEL)
        grid.pack(pady=(12, 0))
        layout = [
            [("C", FN, KEY_TEXT), ("(", FN, KEY_TEXT), (")", FN, KEY_TEXT), ("÷", OP, "white")],
            [("7", KEY, KEY_TEXT), ("8", KEY, KEY_TEXT), ("9", KEY, KEY_TEXT), ("×", OP, "white")],
            [("4", KEY, KEY_TEXT), ("5", KEY, KEY_TEXT), ("6", KEY, KEY_TEXT), ("−", OP, "white")],
            [("1", KEY, KEY_TEXT), ("2", KEY, KEY_TEXT), ("3", KEY, KEY_TEXT), ("+", OP, "white")],
            [("⌫", FN, KEY_TEXT), ("0", KEY, KEY_TEXT), (".", KEY, KEY_TEXT), ("%", FN, KEY_TEXT)],
        ]
        for r, row in enumerate(layout):
            for c, (label, bg, fg) in enumerate(row):
                k = Key(grid, label, bg, fg, lambda l=label: self.on_key(l))
                k.grid(row=r, column=c, padx=4, pady=4, ipadx=14, ipady=10, sticky="nsew")
        eq = Key(grid, "=", EQ, EQ_TEXT, self.equals, size=20)
        eq.grid(row=len(layout), column=0, columnspan=4, padx=4, pady=4, ipady=8, sticky="nsew")
        for c in range(4):
            grid.columnconfigure(c, weight=1, uniform="k")

        # السجل
        head = tk.Frame(outer, bg=GROUND)
        head.pack(fill="x", pady=(14, 4))
        clear = tk.Label(head, text="مسح السجل", bg=GROUND, fg=MUTED, cursor="hand2",
                         font=(FONT, 9, "underline"))
        clear.pack(side="left")
        clear.bind("<Button-1>", lambda e: self.clear_history())
        tk.Label(head, text="آخر العمليات", bg=GROUND, fg=MUTED,
                 font=(FONT, 10)).pack(side="right")
        self.hist_frame = tk.Frame(outer, bg=GROUND)
        self.hist_frame.pack(fill="x")

        root.bind("<Key>", self.on_keyboard)
        self.render()
        self.render_history()

    # ---------- العرض ----------
    def render(self, final=None):
        self.expr_lbl.configure(text=self.expr)
        self.live_lbl.configure(text="", fg=SCREEN_DIM, font=(FONT, 22, "bold"))
        if final is not None:
            self.live_lbl.configure(text=final, fg=EQ)
            return
        if re.search(r"[+−×÷%]", re.sub(r"^−", "", self.expr)):
            try:
                self.live_lbl.configure(text="= " + fmt(evaluate(self.expr)))
            except CalcError:
                pass

    def render_history(self):
        for w in self.hist_frame.winfo_children():
            w.destroy()
        if not self.history:
            tk.Label(self.hist_frame, text="مفيش عمليات لسه. اكتب عملية واضغط يساوي.",
                     bg=GROUND, fg=MUTED, font=(FONT, 9)).pack(anchor="e")
            return
        for e, r in self.history:
            row = tk.Frame(self.hist_frame, bg=PANEL, cursor="hand2", padx=10, pady=5)
            row.pack(fill="x", pady=2)
            left = tk.Label(row, text=e, bg=PANEL, fg=KEY_TEXT, font=(FONT, 10))
            left.pack(side="left")
            right = tk.Label(row, text="= " + r, bg=PANEL, fg=KEY_TEXT, font=(FONT, 10, "bold"))
            right.pack(side="right")
            for w in (row, left, right):
                w.bind("<Button-1>", lambda ev, ex=e: self.load(ex))

    def load(self, e):
        self.expr = e
        self.done = False
        self.render()

    def clear_history(self):
        self.history = []
        self.render_history()

    # ---------- الإدخال ----------
    def on_key(self, ch):
        if ch == "C":
            self.expr, self.done = "", False
            self.render()
        elif ch == "⌫":
            self.backspace()
        else:
            self.press(ch)

    def press(self, ch):
        if self.done:
            if ch.isdigit() or ch in ".(":
                self.expr = ""
            self.done = False
        last = self.expr[-1:]
        if ch.isdigit():
            if last in (")", "%"):
                self.expr += "×"
            self.expr += ch
        elif ch == ".":
            cur = re.search(r"[0-9.]*$", self.expr).group(0)
            if "." in cur:
                return
            if last in (")", "%"):
                self.expr += "×"
            self.expr += "0." if cur == "" else "."
        elif ch in OPS:
            if self.expr == "":
                if ch == "−":
                    self.expr = "−"
            elif last == "(":
                if ch == "−":
                    self.expr += ch
            elif last in OPS:
                if not (len(self.expr) == 1 and last == "−"):
                    self.expr = self.expr[:-1] + ch
            else:
                self.expr += ch
        elif ch == "(":
            if last and (last.isdigit() or last in ".)%"):
                self.expr += "×"
            self.expr += "("
        elif ch == ")":
            if self.expr.count("(") > self.expr.count(")") and last and (last.isdigit() or last in ")%"):
                self.expr += ")"
        elif ch == "%":
            if last and (last.isdigit() or last in ")%"):
                self.expr += "%"
        self.render()

    def backspace(self):
        if self.done:
            self.expr, self.done = "", False
        else:
            self.expr = self.expr[:-1]
        self.render()

    def equals(self):
        if not self.expr or self.done:
            return
        try:
            v = evaluate(self.expr)
        except CalcError as err:
            msg = ("مينفعش القسمة على صفر" if str(err) == "div0"
                   else "العملية مش مكتملة، راجع الأرقام والأقواس")
            self.live_lbl.configure(text=msg, fg=ERR, font=(FONT, 11, "bold"))
            return
        shown = fmt(v)
        clean = re.sub(r"[+−×÷]+$", "", self.expr)
        self.history = ([(clean, shown)] + self.history)[:6]
        self.render_history()
        raw = str(float(f"{v:.12g}"))
        if raw.endswith(".0"):
            raw = raw[:-2]
        self.expr = "" if "e" in raw else raw.replace("-", "−")
        self.done = True
        self.expr_lbl.configure(text=clean + " =")
        self.live_lbl.configure(text=shown, fg=EQ, font=(FONT, 22, "bold"))

    def on_keyboard(self, ev):
        k, ch = ev.keysym, ev.char
        if ch.isdigit() or ch in ".()%+":
            self.press(ch)
        elif ch == ",":
            self.press(".")
        elif ch == "-":
            self.press("−")
        elif ch in ("*", "x", "X"):
            self.press("×")
        elif ch == "/":
            self.press("÷")
        elif k in ("Return", "KP_Enter") or ch == "=":
            self.equals()
        elif k == "BackSpace":
            self.backspace()
        elif k == "Escape":
            self.on_key("C")


if __name__ == "__main__":
    root = tk.Tk()
    Calculator(root)
    root.mainloop()
