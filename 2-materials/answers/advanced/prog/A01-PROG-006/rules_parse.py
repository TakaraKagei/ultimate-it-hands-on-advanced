"""割引ルールの字句解析と構文解析（A01-PROG-006-H1 の模範解答）。

文法（上ほど弱く結びつく）：
  rules   := rule*
  rule    := "rule" STRING ":" "when" expr "then" expr
  expr    := and ("or" and)*
  and     := not ("and" not)*
  not     := "not" not | cmp
  cmp     := sum (CMP sum)?          CMP は == != < <= > >=（2つ続けて書けない）
  sum     := term (("+" | "-") term)*
  term    := unary (("*" | "/") unary)*
  unary   := "-" unary | primary
  primary := NUMBER | STRING | "true" | "false" | NAME | NAME "(" [expr ("," expr)*] ")" | "(" expr ")"
"""

from dataclasses import dataclass

KEYWORDS = {"rule", "when", "then", "and", "or", "not", "true", "false"}
OPS = ["==", "!=", "<=", ">=", "<", ">", "+", "-", "*", "/", "(", ")", ",", ":"]
CMP = {"==", "!=", "<", "<=", ">", ">="}
MAX_DEPTH = 100


class RuleSyntaxError(Exception):
    def __init__(self, msg, line, col):
        super().__init__(f"{line}行{col}列：{msg}")
        self.msg, self.line, self.col = msg, line, col


@dataclass(frozen=True)
class Token:
    kind: str      # NUMBER STRING NAME KW OP EOF
    value: object
    line: int
    col: int


def tokenize(text):
    toks, i, line, col = [], 0, 1, 1
    n = len(text)

    def adv(k):
        nonlocal i, line, col
        for ch in text[i:i + k]:
            if ch == "\n":
                line, col = line + 1, 1
            else:
                col += 1
        i += k

    while i < n:
        ch = text[i]
        if ch in " \t\r\n":
            adv(1)
        elif ch == "#":
            while i < n and text[i] != "\n":
                adv(1)
        elif ch.isdigit():
            j = i
            while j < n and text[j].isdigit():
                j += 1
            if j < n and text[j] == "." and j + 1 < n and text[j + 1].isdigit():
                j += 1
                while j < n and text[j].isdigit():
                    j += 1
                val = float(text[i:j])
            else:
                val = int(text[i:j])
            toks.append(Token("NUMBER", val, line, col))
            adv(j - i)
        elif ch == '"':
            sl, sc, j, buf = line, col, i + 1, []
            while True:
                if j >= n or text[j] == "\n":
                    raise RuleSyntaxError("文字が閉じていない", sl, sc)
                if text[j] == "\\" and j + 1 < n and text[j + 1] in '"\\':
                    buf.append(text[j + 1])
                    j += 2
                elif text[j] == '"':
                    break
                else:
                    buf.append(text[j])
                    j += 1
            toks.append(Token("STRING", "".join(buf), sl, sc))
            adv(j + 1 - i)
        elif ch.isascii() and (ch.isalpha() or ch == "_"):
            j = i
            while j < n and text[j].isascii() and (text[j].isalnum() or text[j] == "_"):
                j += 1
            word = text[i:j]
            toks.append(Token("KW" if word in KEYWORDS else "NAME", word, line, col))
            adv(j - i)
        else:
            for op in OPS:
                if text.startswith(op, i):
                    toks.append(Token("OP", op, line, col))
                    adv(len(op))
                    break
            else:
                if ch == "=":
                    raise RuleSyntaxError("= は使えない（等しいかは ==）", line, col)
                raise RuleSyntaxError(f"使えない文字 {ch!r}", line, col)
    toks.append(Token("EOF", None, line, col))
    return toks


class _Parser:
    def __init__(self, text):
        self.toks = tokenize(text)
        self.i = 0
        self.depth = 0

    def peek(self):
        return self.toks[self.i]

    def take(self):
        t = self.toks[self.i]
        self.i += 1
        return t

    def is_(self, kind, value=None):
        t = self.peek()
        return t.kind == kind and (value is None or t.value == value)

    def expect(self, kind, value=None, what=None):
        t = self.peek()
        if not self.is_(kind, value):
            raise RuleSyntaxError(f"{what or value or kind} が必要", t.line, t.col)
        return self.take()

    def nest(self):
        self.depth += 1
        if self.depth > MAX_DEPTH:
            t = self.peek()
            raise RuleSyntaxError("入れ子が深すぎる", t.line, t.col)

    def expr(self):
        self.nest()
        node = self.and_()
        while self.is_("KW", "or"):
            self.take()
            node = ("bin", "or", node, self.and_())
        self.depth -= 1
        return node

    def and_(self):
        node = self.not_()
        while self.is_("KW", "and"):
            self.take()
            node = ("bin", "and", node, self.not_())
        return node

    def not_(self):
        if self.is_("KW", "not"):
            self.take()
            self.nest()
            node = ("not", self.not_())
            self.depth -= 1
            return node
        return self.cmp()

    def cmp(self):
        node = self.sum()
        t = self.peek()
        if t.kind == "OP" and t.value in CMP:
            self.take()
            node = ("bin", t.value, node, self.sum())
            u = self.peek()
            if u.kind == "OP" and u.value in CMP:
                raise RuleSyntaxError("比べる記号は2つ続けて書けない", u.line, u.col)
        return node

    def sum(self):
        node = self.term()
        while self.peek().kind == "OP" and self.peek().value in ("+", "-"):
            op = self.take().value
            node = ("bin", op, node, self.term())
        return node

    def term(self):
        node = self.unary()
        while self.peek().kind == "OP" and self.peek().value in ("*", "/"):
            op = self.take().value
            node = ("bin", op, node, self.unary())
        return node

    def unary(self):
        if self.is_("OP", "-"):
            self.take()
            self.nest()
            node = ("neg", self.unary())
            self.depth -= 1
            return node
        return self.primary()

    def primary(self):
        t = self.peek()
        if t.kind == "NUMBER":
            self.take()
            return ("num", t.value)
        if t.kind == "STRING":
            self.take()
            return ("str", t.value)
        if t.kind == "KW" and t.value in ("true", "false"):
            self.take()
            return ("bool", t.value == "true")
        if t.kind == "NAME":
            self.take()
            if self.is_("OP", "("):
                self.take()
                args = []
                if not self.is_("OP", ")"):
                    args.append(self.expr())
                    while self.is_("OP", ","):
                        self.take()
                        args.append(self.expr())
                self.expect("OP", ")")
                return ("call", t.value, args)
            return ("name", t.value)
        if self.is_("OP", "("):
            self.take()
            node = self.expr()
            self.expect("OP", ")")
            return node
        shown = "終わり" if t.kind == "EOF" else repr(t.value)
        raise RuleSyntaxError(f"式が必要（{shown} がある）", t.line, t.col)

    def rule(self):
        self.expect("KW", "rule")
        title = self.expect("STRING", what="ルールの名前（\"...\"）").value
        self.expect("OP", ":")
        self.expect("KW", "when")
        cond = self.expr()
        self.expect("KW", "then")
        return ("rule", title, cond, self.expr())


def _depth(node):
    """木の深さ（再帰を使わずに数える）。"""
    best, stack = 0, [(node, 1)]
    while stack:
        n, d = stack.pop()
        best = max(best, d)
        for part in n[1:]:
            if isinstance(part, tuple):
                stack.append((part, d + 1))
            elif isinstance(part, list):
                stack += [(x, d + 1) for x in part]
    return best


def _limit(node, tok):
    if _depth(node) > MAX_DEPTH:
        raise RuleSyntaxError(f"式が長すぎる（深さは {MAX_DEPTH} まで）", tok.line, tok.col)
    return node


def parse_expr(text):
    p = _Parser(text)
    start = p.peek()
    node = p.expr()
    p.expect("EOF", what="式の終わり")
    return _limit(node, start)


def parse_rules(text):
    p = _Parser(text)
    rules = []
    while not p.is_("EOF"):
        start = p.peek()
        rules.append(_limit(p.rule(), start))
    return rules
