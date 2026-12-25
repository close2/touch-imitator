"""Minimal S-expression reader/writer for KiCad files."""


class Sym(str):
    """An unquoted atom (symbol or number as written)."""


def parse(text):
    pos = 0
    n = len(text)
    stack = [[]]
    while pos < n:
        c = text[pos]
        if c in " \t\r\n":
            pos += 1
        elif c == "(":
            new = []
            stack[-1].append(new)
            stack.append(new)
            pos += 1
        elif c == ")":
            stack.pop()
            pos += 1
        elif c == '"':
            pos += 1
            out = []
            while text[pos] != '"':
                if text[pos] == "\\":
                    pos += 1
                    esc = text[pos]
                    out.append({"n": "\n", "t": "\t"}.get(esc, esc))
                else:
                    out.append(text[pos])
                pos += 1
            pos += 1
            stack[-1].append("".join(out))
        else:
            start = pos
            while pos < n and text[pos] not in " \t\r\n()":
                pos += 1
            stack[-1].append(Sym(text[start:pos]))
    return stack[0][0]


def _atom(a):
    if isinstance(a, Sym):
        return str(a)
    if isinstance(a, str):
        return '"' + a.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'
    if isinstance(a, float):
        s = ("%.6f" % a).rstrip("0").rstrip(".")
        return "0" if s in ("-0", "") else s
    return str(a)


def dump(node, indent=0):
    if not isinstance(node, list):
        return _atom(node)
    flat = "(" + " ".join(dump(x) for x in node) + ")"
    if len(flat) <= 100 and not any(isinstance(x, list) and any(isinstance(y, list) for y in x) for x in node):
        return flat
    pad = "\t" * (indent + 1)
    parts = ["(" + _atom(node[0])]
    i = 1
    while i < len(node) and not isinstance(node[i], list):
        parts[0] += " " + _atom(node[i])
        i += 1
    for x in node[i:]:
        parts.append(pad + dump(x, indent + 1))
    return "\n".join(parts) + "\n" + "\t" * indent + ")"


def S(*items):
    """Build a list node; bare strings in position 0 become symbols."""
    return [Sym(items[0])] + list(items[1:])


def find(node, name):
    return [x for x in node[1:] if isinstance(x, list) and x and x[0] == name]


def first(node, name):
    r = find(node, name)
    return r[0] if r else None
