"""A small C# reader. It knows types, members and names, not meaning. Good enough to ask "does anything live mention this?"."""
import re
from dataclasses import dataclass, field

TOKEN = re.compile(r'''//[^\n]*|/\*.*?\*/|(?P<s>\$?@"(?:[^"]|"")*"|@?\$"(?:\\.|[^"\\\n])*"|"(?:\\.|[^"\\\n])*")|(?P<c>'(?:\\.|[^'\\])+')'''
                   r'''|(?P<i>@?[A-Za-z_]\w*)|(?P<n>\d[\w.]*)|(?P<p>=>|\?\.|\?\?=|\?\?|\+=|-=|\*=|/=|\|=|&=|==|!=|<=|>=|\+\+|--|&&|\|\||::|\S)''', re.S)
KINDS = {"class", "struct", "interface", "enum", "record"}
MODIFIERS = {"public", "private", "protected", "internal", "static", "sealed", "abstract", "partial", "readonly", "virtual", "override",
             "async", "const", "event", "extern", "unsafe", "new", "volatile", "ref"}


@dataclass
class Member:
    owner: str
    name: str
    kind: str                      # method, field, property, event
    line: int
    file: str
    mods: frozenset = frozenset()
    attrs: frozenset = frozenset()
    type: str = ""
    body: list = field(default_factory=list)

    @property
    def key(self):
        return self.owner, self.name


@dataclass
class Type:
    name: str
    kind: str
    file: str
    line: int
    bases: list
    mods: frozenset
    outer: str = ""
    attrs: frozenset = frozenset()
    members: list = field(default_factory=list)


def drop_editor_blocks(text, defines=frozenset()):
    """Remove #if branches a player build does not compile. An unknown symbol keeps both branches."""
    out, stack = [], []
    for line in text.split("\n"):
        s = line.strip()
        if s.startswith("#"):
            word = re.match(r"#\s*(\w+)\s*(.*)", s)
            kind, expr = (word.group(1), word.group(2).split("//")[0].strip()) if word else ("", "")
            known = {"UNITY_EDITOR": False, **{d: True for d in defines}}
            val = known.get(expr) if not expr.startswith("!") else (not known[expr[1:]] if expr[1:] in known else None)
            if kind == "if":
                stack.append([val, val is not False])
            elif kind == "elif" and stack:
                stack[-1] = [None if stack[-1][0] is None else stack[-1][0] or val, stack[-1][0] is not True]
            elif kind == "else" and stack:
                stack[-1][1] = stack[-1][0] is not True
            elif kind == "endif" and stack:
                stack.pop()
            out.append("")
        else:
            out.append(line if all(on for _, on in stack) else "")
    return "\n".join(out)


def tokens(text):
    out, line, last = [], 1, 0
    for m in TOKEN.finditer(text):
        line += text.count("\n", last, m.start())
        last = m.start()
        if m.lastgroup:
            out.append((m.lastgroup, m.group(), line))
    return out


OPEN, CLOSE = {"(": ")", "[": "]", "{": "}"}, {")", "]", "}"}


def match(t, i):
    """Index just past the bracket that closes the one at i."""
    depth = 0
    while i < len(t):
        if t[i][0] == "p":
            if t[i][1] in OPEN:
                depth += 1
            elif t[i][1] in CLOSE:
                depth -= 1
                if not depth:
                    return i + 1
        i += 1
    return i


def parse(text, file, defines=frozenset(), editor=False):
    t = tokens(text if editor else drop_editor_blocks(text, defines))
    types = []
    _scope(t, 0, len(t), None, file, types)
    return types


def _scope(t, i, end, owner, file, types):
    while i < end:
        attrs = set()
        while i < end and t[i][1] == "[":
            j = match(t, i)
            attrs |= {x[1] for x in t[i:j] if x[0] == "i"}
            i = j
        start, eq = i, None
        while i < end:
            k, v, _ = t[i]
            if v in ("(", "["):
                i = match(t, i)
                continue
            if v in ("=", "=>") and eq is None:
                eq = i
            if v == ";" or v == "}" or (v == "{" and (eq is None)):
                break
            if v == "{":
                i = match(t, i)
                continue
            i += 1
        if i >= end:
            return
        head = t[start:eq or i]
        words = [x[1] for x in head if x[0] == "i"]
        if t[i][1] == "}":
            i += 1
            continue
        kind = next((w for n, w in enumerate(words) if w in KINDS and all(x in MODIFIERS for x in words[:n])), None)
        if t[i][1] == "{" and "namespace" in words[:1]:
            i += 1                       # look inside; the closing brace is skipped above
            continue
        if t[i][1] == "{" and kind:
            j = match(t, i)
            name = words[words.index(kind) + 1]
            colon = next((n for n, x in enumerate(head) if x[1] == ":"), None)
            bases, depth = [], 0
            for x in head[colon + 1:] if colon is not None else ():
                if x[1] == "where":
                    break
                depth += (x[1] == "<") - (x[1] == ">")
                if x[0] == "i" and not depth:
                    bases.append(x[1])
            ty = Type(name, kind, file, t[start][2], bases, frozenset(words[:words.index(kind)]), owner.name if owner else "", frozenset(attrs))
            types.append(ty)
            if kind == "enum":
                ty.members = [Member(name, x[1], "enum", x[2], file) for n, x in enumerate(t[i:j]) if x[0] == "i" and t[i + n - 1][1] in "{,"]
            else:
                _scope(t, i + 1, j - 1, ty, file, types)
            i = j
            continue
        if owner is None:
            i = match(t, i) if t[i][1] == "{" else i + 1
            continue
        block = t[i][1] == "{"
        stop = match(t, i) if block else i + 1
        if block and stop < end and t[stop][1] == "=":       # auto-property with an initial value
            while stop < end and t[stop][1] != ";":
                stop = match(t, stop) if t[stop][1] in OPEN else stop + 1
            stop += 1
        _member(t, start, eq, i, stop, owner, attrs, file)
        i = stop


def _member(t, start, eq, brk, stop, owner, attrs, file):
    head = t[start:eq if eq is not None else brk]
    par = next((n for n, x in enumerate(head) if x[1] == "("), None)
    while par is not None and (not par or head[par - 1][1] in MODIFIERS):       # a tuple type, not a parameter list
        after = match(head, par)
        par = next((n for n in range(after, len(head)) if head[n][1] == "("), None)
    mods = frozenset(x[1] for x in head if x[1] in MODIFIERS)
    if par is not None and par:
        n = par - 1
        if head[n][1] == ">":            # generic method
            depth = 0
            while n >= 0:
                depth += (head[n][1] == ">") - (head[n][1] == "<")
                n -= 1
                if not depth:
                    break
        if n >= 0 and head[n][0] == "i":
            owner.members.append(Member(owner.name, head[n][1], "method", head[n][2], file, mods, frozenset(attrs), "", t[start:stop]))
        return
    names, depth = [], 0                 # field, property or event; several fields may share one line
    seq = t[start:stop]
    for n, x in enumerate(seq):
        if x[1] in ("(", "[", "{"):
            depth += 1
        elif x[1] in CLOSE:
            depth -= 1
        nxt = seq[n + 1][1] if n + 1 < len(seq) else ""
        if x[0] == "i" and not depth and x[1] not in MODIFIERS and nxt in ("=", ";", ",", "{", "=>") and (n and (seq[n - 1][0] == "i" or seq[n - 1][1] in (">", "]", "?", ","))):
            if seq[n - 1][1] == "," and any(y[1] in ("<",) for y in seq[:n]) and not names:
                continue
            names.append(x)
            if nxt in ("=>", "{"):
                break
    prop = t[brk][1] == "{" or (eq is not None and t[eq][1] == "=>")
    kind = "event" if "event" in mods else "property" if prop else "field"
    ty = next((x[1] for x in head if x[0] == "i" and x[1] not in MODIFIERS), "")
    for x in names:
        owner.members.append(Member(owner.name, x[1], kind, x[2], file, mods, frozenset(attrs), ty, seq))
