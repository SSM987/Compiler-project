"""The window for phase 3 (dark theme). Run it with:  python ui.py

It shows the output of every phase in its own place:
  * Tokens   tab - phase 2, the lexer output (token table, colours in the editor)
  * AST Tree tab - phase 3, the abstract syntax tree as an expandable tree
  * AST JSON tab - phase 3, the same tree written as JSON by the Visitor
  * Console      - lexical and syntax errors (line, column, what was expected)
  * output/<file>.ast.json is written automatically after every successful analysis

The window only calls NovaParser.parse() and ASTJSONVisitor; the real work is not in this file.
"""

import json
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk

from parser import NovaParser
from visitor import ASTJSONVisitor

BASE = Path(__file__).parent

# ---- colors and fonts ----
# background colors
BG, PANEL, EDITOR, BORDER = "#0e1117", "#161b22", "#0b0f14", "#2a3140"
# text and other colors
FG, MUTED, ACCENT, GOOD, BAD = "#e6edf3", "#8b949e", "#58a6ff", "#3fb950", "#ff7b72"
UI_FONT, CODE_FONT = ("Segoe UI", 10), ("Consolas", 12)

# how deep the AST tree is opened automatically
TREE_OPEN_DEPTH = 4


def token_color(kind):
    """Color of a token kind (used in the editor and in the token table)."""
    if kind in ("KEYWORD_TRUE", "KEYWORD_FALSE", "ID"):
        return "#79c0ff"
    if kind.startswith("KEYWORD_"):
        return "#d2a8ff"
    if kind in ("STRING_LITERAL", "CHAR_LITERAL"):
        return "#a5d6ff"
    if kind.endswith("_LITERAL"):
        return "#ffa657"
    if kind in ("SEMICOLON", "COMMA", "LPAREN", "RPAREN", "LBRACE", "RBRACE", "LBRACKET", "RBRACKET"):
        return "#e3b341"
    return "#7ee787"                     # operators


def column_ids(count):
    """Names for the table columns: c0, c1, c2 ... (plain strings)"""
    return [f"c{i}" for i in range(count)]


class CompilerUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("NovaScript+  ·  Phase 3 Parser and AST")
        self.geometry("1350x800")
        self.minsize(1000, 640)
        self.configure(bg=BG)
        self.parser = NovaParser()    # builds the Yacc tables once
        self.result = None            # the ParseResult of the last analysis
        self.last_json = None         # the AST JSON text of the last analysis (None when there were errors)
        self.current_name = "program"
        self.used_tags = set()        # tags the last analysis added to the editor, so we can remove them next time
        self._apply_style()
        self._build_header()
        self._build_console()         # the console is packed first (at the bottom) so the editor cannot hide it
        self._build_main()
        self._load_file(BASE / "samples" / "basic.ns")

    # ---- style (colors of the widgets) ----
    def _apply_style(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure(".", background=BG, foreground=FG, fieldbackground=PANEL, bordercolor=BORDER,
                    lightcolor=BG, darkcolor=BG, troughcolor=BG, font=UI_FONT)
        s.configure("TButton", background=PANEL, foreground=FG, padding=(16, 8), borderwidth=0,
                    focusthickness=0, focuscolor=PANEL)
        s.map("TButton", background=[("active", "#232b3a")])
        s.configure("Accent.TButton", background=ACCENT, foreground="#0b0f14", font=("Segoe UI", 10, "bold"))
        s.map("Accent.TButton", background=[("active", "#79b8ff")])
        s.configure("TNotebook", background=BG, borderwidth=0)
        s.configure("TNotebook.Tab", background=BG, foreground=MUTED, padding=(18, 9), borderwidth=0)
        s.map("TNotebook.Tab", background=[("selected", PANEL)], foreground=[("selected", FG)])
        s.configure("Treeview", background=PANEL, fieldbackground=PANEL, foreground=FG, rowheight=26, borderwidth=0)
        s.map("Treeview", background=[("selected", "#264f78")], foreground=[("selected", "#ffffff")])
        s.configure("Treeview.Heading", background="#1f2633", foreground=FG, relief="flat",
                    padding=7, font=("Segoe UI", 10, "bold"))
        s.map("Treeview.Heading", background=[("active", "#2a3345")])
        s.configure("TScrollbar", background="#2a3140", troughcolor=PANEL, arrowcolor=MUTED, borderwidth=0)
        s.configure("TPanedwindow", background=BG)

    # ---- building the window ----
    def _build_header(self):
        bar = tk.Frame(self, bg=BG)
        bar.pack(fill="x", padx=20, pady=(16, 4))
        tk.Label(bar, text="NovaScript+", bg=BG, fg=FG, font=("Segoe UI", 20, "bold")).pack(side="left")
        tk.Label(bar, text="Phase 3  ·  Yacc parser, AST and Visitor JSON export", bg=BG, fg=MUTED,
                 font=UI_FONT).pack(side="left", padx=14, pady=(10, 0))
        self.status = tk.Label(bar, bg=PANEL, fg=MUTED, font=("Segoe UI", 10, "bold"), padx=14, pady=6)
        self.status.pack(side="right")

        tools = tk.Frame(self, bg=BG)
        tools.pack(fill="x", padx=20, pady=(8, 6))
        ttk.Button(tools, text="Open file", command=self._open).pack(side="left", padx=(0, 8))
        ttk.Button(tools, text="Analyze  (F5)", style="Accent.TButton", command=self._analyze).pack(side="left", padx=(0, 8))
        ttk.Button(tools, text="Clear", command=self._clear).pack(side="left")
        self.file_label = tk.Label(tools, bg=BG, fg=MUTED, font=UI_FONT)
        self.file_label.pack(side="left", padx=16)
        self.bind("<F5>", lambda event: self._analyze())

    def _build_console(self):
        box = tk.Frame(self, bg=PANEL)
        box.pack(side="bottom", fill="x", padx=20, pady=(6, 18))
        tk.Label(box, text="CONSOLE", bg=PANEL, fg=MUTED, font=("Segoe UI", 9, "bold"),
                 anchor="w").pack(fill="x", padx=14, pady=(10, 2))
        self.console = tk.Text(box, height=7, bg=PANEL, fg=FG, font=("Consolas", 11), bd=0,
                               highlightthickness=0, padx=14, pady=4, state="disabled")
        self.console.pack(fill="x", pady=(0, 8))
        self.console.tag_configure("ok", foreground=GOOD)
        self.console.tag_configure("bad", foreground=BAD)

    def _build_main(self):
        panes = ttk.PanedWindow(self, orient="horizontal")
        panes.pack(fill="both", expand=True, padx=20, pady=6)
        panes.add(self._build_editor(panes), weight=1)
        panes.add(self._build_tabs(panes), weight=1)

    def _build_editor(self, parent):
        card = tk.Frame(parent, bg=PANEL)
        tk.Label(card, text="SOURCE PROGRAM", bg=PANEL, fg=MUTED, font=("Segoe UI", 9, "bold"),
                 anchor="w").pack(fill="x", padx=14, pady=(10, 6))
        body = tk.Frame(card, bg=EDITOR)
        body.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.numbers = tk.Text(body, width=4, bg=EDITOR, fg=MUTED, font=CODE_FONT, bd=0, padx=8, pady=10,
                               highlightthickness=0, state="disabled", takefocus=0, cursor="arrow")
        self.numbers.pack(side="left", fill="y")
        self.scrollbar = ttk.Scrollbar(body, command=self._scroll_both)
        self.scrollbar.pack(side="right", fill="y")
        self.editor = tk.Text(body, bg=EDITOR, fg=FG, insertbackground=FG, selectbackground="#264f78",
                              font=CODE_FONT, bd=0, padx=10, pady=10, highlightthickness=0, wrap="none",
                              undo=True, yscrollcommand=self._on_editor_scroll)
        self.editor.pack(side="left", fill="both", expand=True)
        self.editor.tag_configure("error", background="#5c1f24", foreground="#ffa198", underline=True)
        self.editor.bind("<KeyRelease>", lambda event: self._update_numbers())
        return card

    def _build_tabs(self, parent):
        tabs = ttk.Notebook(parent)
        self.token_table = self._table_tab(tabs, "Tokens", ("#", "Lexeme", "Kind", "Line", "Column"))
        self.ast_tree = self._tree_tab(tabs, "AST Tree")
        self.json_view = self._text_tab(tabs, "AST JSON")
        return tabs

    def _table_tab(self, tabs, title, headings):
        frame = tk.Frame(tabs, bg=PANEL)
        tabs.add(frame, text=title)
        table = ttk.Treeview(frame, columns=column_ids(len(headings)), show="headings")
        for column, name in zip(column_ids(len(headings)), headings):
            table.heading(column, text=name)
            table.column(column, width=64, minwidth=44, anchor="center")
        bar = ttk.Scrollbar(frame, command=table.yview)
        table.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        table.pack(fill="both", expand=True)
        return table

    def _tree_tab(self, tabs, title):
        frame = tk.Frame(tabs, bg=PANEL)
        tabs.add(frame, text=title)
        tree = ttk.Treeview(frame, show="tree")                # one column: the tree itself
        tree.column("#0", width=600, minwidth=1400, stretch=False)
        ybar = ttk.Scrollbar(frame, command=tree.yview)
        xbar = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=ybar.set, xscrollcommand=xbar.set)
        ybar.pack(side="right", fill="y")
        xbar.pack(side="bottom", fill="x")
        tree.pack(fill="both", expand=True)
        return tree

    def _text_tab(self, tabs, title):
        frame = tk.Frame(tabs, bg=EDITOR)
        tabs.add(frame, text=title)
        text = tk.Text(frame, bg=EDITOR, fg=FG, font=("Consolas", 10), bd=0, padx=12, pady=10,
                       highlightthickness=0, wrap="none", state="disabled")
        ybar = ttk.Scrollbar(frame, command=text.yview)
        xbar = ttk.Scrollbar(frame, orient="horizontal", command=text.xview)
        text.configure(yscrollcommand=ybar.set, xscrollcommand=xbar.set)
        ybar.pack(side="right", fill="y")
        xbar.pack(side="bottom", fill="x")
        text.pack(fill="both", expand=True)
        return text

    # ---- line numbers (they scroll together with the editor) ----
    def _scroll_both(self, *args):
        self.editor.yview(*args)
        self.numbers.yview(*args)

    def _on_editor_scroll(self, first, last):
        # move the scrollbar and the line numbers together
        self.scrollbar.set(first, last)
        self.numbers.yview_moveto(first)

    def _update_numbers(self):
        count = int(self.editor.index("end-1c").split(".")[0])
        self.numbers.configure(state="normal")
        self.numbers.delete("1.0", "end")
        self.numbers.insert("1.0", "\n".join(str(i) for i in range(1, count + 1)))
        self.numbers.configure(state="disabled")

    # ---- buttons ----
    def _open(self):
        path = filedialog.askopenfilename(title="Open NovaScript+ source", initialdir=str(BASE / "samples"),
                                          filetypes=[("NovaScript+", "*.ns"), ("All files", "*.*")])
        if path:
            self._load_file(Path(path))

    def _load_file(self, path):
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as error:
            self._write_console([(f"✗ Cannot open {path.name}: {error}", "bad")])
            return
        self.editor.delete("1.0", "end")
        self.editor.insert("1.0", text)
        self.file_label.configure(text=path.name)
        self.current_name = path.stem
        self._update_numbers()
        self._analyze()

    def _clear(self):
        self.editor.delete("1.0", "end")
        self.token_table.delete(*self.token_table.get_children())
        self.ast_tree.delete(*self.ast_tree.get_children())
        self._set_text(self.json_view, "")
        self.result = None
        self.last_json = None
        self.file_label.configure(text="")
        self.status.configure(text="● Ready", fg=MUTED)
        self._write_console([])
        self._update_numbers()

    def _analyze(self):
        # get the text, run the scanner + parser, then show every result in its own place
        self.result = self.parser.parse(self.editor.get("1.0", "end-1c"))
        self._show_tokens(self.result.tokens)
        self._show_ast(self.result)
        self._color_editor(self.result)
        self._show_summary(self.result)

    # ---- showing the results ----
    def _show_tokens(self, tokens):
        self.token_table.delete(*self.token_table.get_children())
        for number, t in enumerate(tokens, start=1):
            self.token_table.tag_configure(t.kind, foreground=token_color(t.kind))
            self.token_table.insert("", "end", values=(number, t.lexeme, t.kind, t.line, t.column), tags=(t.kind,))
        self.token_table.column("c2", width=130)

    def _show_ast(self, result):
        self.ast_tree.delete(*self.ast_tree.get_children())
        if not result.ok:
            self.last_json = None
            self._set_text(self.json_view, "No AST was built because the program has errors.\n"
                                           "Fix the errors listed in the console, then press F5.")
            return
        visitor = ASTJSONVisitor()
        self.last_json = visitor.to_json(result.ast)
        self._set_text(self.json_view, self.last_json)
        self._fill_tree("", None, visitor.to_dict(result.ast), 0)

    def _fill_tree(self, parent, label, value, depth):
        """Add one JSON value (dict = AST node, list, or plain value) to the AST tree."""
        if isinstance(value, dict):
            text = value["type"] if label is None else f"{label}: {value['type']}"
            item = self.ast_tree.insert(parent, "end", text=text, open=depth < TREE_OPEN_DEPTH)
            for key, child in value.items():
                if key != "type":
                    self._fill_tree(item, key, child, depth + 1)
        elif isinstance(value, list):
            item = self.ast_tree.insert(parent, "end", text=f"{label} [{len(value)}]", open=depth < TREE_OPEN_DEPTH)
            for child in value:
                self._fill_tree(item, None, child, depth + 1)
        else:
            self.ast_tree.insert(parent, "end", text=f"{label}: {json.dumps(value, ensure_ascii=False)}")

    def _color_editor(self, result):
        # remove the colors of the last analysis first
        for tag in self.used_tags:
            self.editor.tag_remove(tag, "1.0", "end")
        self.used_tags = {"error"}
        # color every token, then mark every error (lexical and syntax)
        for t in result.tokens:
            self.editor.tag_configure(t.kind, foreground=token_color(t.kind))
            self._tag(t.kind, t.line, t.column, len(t.lexeme))
            self.used_tags.add(t.kind)
        for e in result.lex_errors:
            self._tag("error", e.line, e.column, len(e.char))
        for e in result.syntax_errors:
            self._tag("error", e.line, e.column, e.length)
        self.editor.tag_raise("error")

    def _tag(self, name, line, column, length):
        # our columns start at 1 but tkinter starts at 0, so we use column - 1
        start = f"{line}.{column - 1}"
        self.editor.tag_add(name, start, f"{start}+{length}c")

    def _show_summary(self, result):
        lines = [(f"✗ {error}", "bad") for error in result.errors]
        if result.ok:
            lines.append((f"✓ Syntax is valid: {len(result.tokens)} tokens, AST built.", "ok"))
            lines.append(self._auto_save(result))
            self.status.configure(text="● Syntax valid · AST built", fg=GOOD)
        else:
            count = len(result.errors)
            lines.append((f"✗ {count} error(s) found: {len(result.lex_errors)} lexical, "
                          f"{len(result.syntax_errors)} syntax. No AST was built.", "bad"))
            self.status.configure(text=f"● {count} error(s)", fg=BAD)
        self._write_console(lines)

    def _auto_save(self, result):
        """After every successful analysis write output/<file name>.ast.json. Returns a console line."""
        path = BASE / "output" / f"{self.current_name}.ast.json"
        try:
            path.parent.mkdir(exist_ok=True)
            ASTJSONVisitor().write(result.ast, path)
        except OSError as error:
            return (f"✗ Could not save the AST JSON automatically: {error}", "bad")
        return (f"✓ AST JSON saved: {path.name}", "ok")

    def _set_text(self, widget, text):
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        widget.insert("1.0", text)
        widget.configure(state="disabled")

    def _write_console(self, lines):
        self.console.configure(state="normal")
        self.console.delete("1.0", "end")
        for text, tag in lines:
            self.console.insert("end", text + "\n", tag)
        self.console.configure(state="disabled")


if __name__ == "__main__":
    try:
        CompilerUI().mainloop()
    except (tk.TclError, OSError) as error:
        print(f"UI could not start: {error}")
