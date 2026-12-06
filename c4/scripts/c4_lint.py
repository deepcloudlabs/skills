#!/usr/bin/env python3
"""
c4_lint.py - lint C4 model diagrams written in Structurizr DSL, Mermaid C4 or C4-PlantUML.

Usage:
    python c4_lint.py PATH [PATH ...] [--strict] [--json] [--max-elements N] [--quiet]

Supported inputs:
    *.dsl                              Structurizr DSL workspace
    *.mmd, *.mermaid                   Mermaid C4 diagram (C4Context, C4Container, ...)
    *.puml, *.plantuml, *.pu, *.iuml   C4-PlantUML (one or more @startuml ... @enduml blocks)
    *.md, *.markdown                   fenced ```mermaid / ```plantuml / ```puml blocks are extracted
    directories                        searched recursively for the above

Checks (codes):
    E001 undefined reference            E002 duplicate identifier / view key
    E003 relationship without label     W101 missing title
    W102 missing legend/key             W103 element without description
    W104 container/component without technology
    W105 vague relationship label       W106 relationship without technology/protocol
    W107 bidirectional relationship     W108 orphan element (no relationships)
    W109 too many elements in a diagram W110 abstraction levels mixed in one diagram
    W111 duplicate relationship         W112 self-relationship
    W113 technology looks like a description (arguments swapped?)
    W114 dynamic step without matching model relationship
    W115 no views defined               W116 missing C4-PlantUML include
    I201 description repeats the name   I202 tag used but not styled
    I203 external system not marked     I204 deprecated syntax
    I205 view without a stable key      I206 references unresolved because of !include

Exit codes: 0 = no errors (warnings allowed), 1 = errors (or warnings with --strict), 2 = usage error.
Only the Python standard library is used.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import asdict, dataclass, field

# --------------------------------------------------------------------------- model


@dataclass
class Finding:
    severity: str  # ERROR | WARN | INFO
    file: str
    line: int
    code: str
    message: str


@dataclass
class Element:
    alias: str
    kind: str  # person|system|container|component|boundary|deployment_node|infra_node|instance|environment
    name: str = ""
    description: str = ""
    technology: str = ""
    external: bool = False
    line: int = 0
    parent: str | None = None
    tags: list = field(default_factory=list)
    ref: str = ""  # for container/system instances: referenced element


@dataclass
class Relationship:
    source: str
    target: str
    description: str = ""
    technology: str = ""
    line: int = 0
    bidirectional: bool = False


C4_KINDS = ("person", "system", "container", "component")

VAGUE_LABELS = {
    "uses", "use", "using", "used by", "calls", "call", "invokes", "data", "connects", "connects to",
    "connected to", "talks to", "communicates with", "interacts with", "sends", "send", "receives",
    "reads", "writes", "read", "write", "read/write", "reads/writes", "r/w", "rw", "http", "https",
    "rest", "api", "api call", "api calls", "request", "requests", "depends on", "dependency", "link",
    "access", "accesses", "gets", "get", "post", "fetch", "integration", "integrates with", "sync",
    "async", "->", "-", "?", "tbd", "todo",
}


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").strip().lower()).rstrip(".")


class Report:
    def __init__(self) -> None:
        self.findings: list[Finding] = []

    def add(self, severity: str, file: str, line: int, code: str, message: str) -> None:
        self.findings.append(Finding(severity, file, line, code, message))


# --------------------------------------------------------------------------- shared checks


def check_elements(rep: Report, file: str, elements: dict, soft: bool = False) -> None:
    """Description/technology checks. soft=True downgrades to INFO (e.g. dynamic diagrams)."""
    sev = "INFO" if soft else "WARN"
    for e in elements.values():
        if e.kind not in C4_KINDS:
            continue
        label = f"{e.kind} '{e.name or e.alias}'"
        if not e.description.strip():
            rep.add(sev, file, e.line, "W103", f"{label} has no description of its responsibility")
        elif norm(e.description) == norm(e.name):
            rep.add("INFO", file, e.line, "I201", f"{label}: description just repeats the name")
        if e.kind in ("container", "component"):
            if not e.technology.strip():
                rep.add(sev, file, e.line, "W104", f"{label} has no technology (e.g. 'Python, FastAPI')")
            elif len(e.technology.split()) > 6 or e.technology.strip().endswith("."):
                rep.add("WARN", file, e.line, "W113",
                        f"{label}: technology '{e.technology}' reads like a description - "
                        "are the description and technology arguments swapped?")


def check_relationships(rep: Report, file: str, rels: list, needs_tech, what: str = "relationship") -> None:
    seen: dict = {}
    for r in rels:
        arrow = f"{r.source} -> {r.target}"
        if not r.description.strip():
            rep.add("ERROR", file, r.line, "E003", f"{what} {arrow} has no label; describe its purpose")
        elif norm(r.description) in VAGUE_LABELS:
            rep.add("WARN", file, r.line, "W105",
                    f"{what} {arrow} label '{r.description}' is vague; say what and why "
                    "(e.g. 'Reads order data from')")
        if r.source == r.target:
            rep.add("WARN", file, r.line, "W112", f"{what} {arrow} points at itself")
        if r.bidirectional:
            rep.add("WARN", file, r.line, "W107",
                    f"{what} {arrow} is bidirectional; draw two unidirectional relationships "
                    "so the initiator is clear")
        if not r.technology.strip() and needs_tech(r):
            rep.add("WARN", file, r.line, "W106", f"{what} {arrow} has no technology/protocol (e.g. 'JSON/HTTPS')")
        key = (r.source, r.target, norm(r.description))
        if key in seen:
            rep.add("WARN", file, r.line, "W111", f"{what} {arrow} duplicates the one on line {seen[key]}")
        else:
            seen[key] = r.line


def descendants_or_self(elements: dict, alias: str) -> set:
    out = {alias}
    changed = True
    while changed:
        changed = False
        for e in elements.values():
            if e.parent in out and e.alias not in out:
                out.add(e.alias)
                changed = True
    return out


def check_orphans(rep: Report, file: str, elements: dict, rels: list) -> None:
    endpoints = set()
    for r in rels:
        endpoints.add(r.source)
        endpoints.add(r.target)
    for e in elements.values():
        if e.kind not in C4_KINDS:
            continue
        if not (descendants_or_self(elements, e.alias) & endpoints):
            rep.add("WARN", file, e.line, "W108",
                    f"{e.kind} '{e.name or e.alias}' has no relationships; connect it or remove it")


# --------------------------------------------------------------------------- Mermaid / PlantUML

MACRO_RE = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*\((.*)\)\s*(\{)?\s*$")
REL_RE = re.compile(r"^(Bi)?Rel(Index)?(?:_(U|D|L|R|Up|Down|Left|Right|Back|Neighbor|Back_Neighbor))?$")


def split_args(s: str) -> tuple[list, dict]:
    """Split macro arguments on top-level commas; returns (positional, named)."""
    parts, buf, depth, quote = [], [], 0, False
    for ch in s:
        if ch == '"':
            quote = not quote
        if not quote:
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
            elif ch == "," and depth == 0:
                parts.append("".join(buf))
                buf = []
                continue
        buf.append(ch)
    if buf or parts:
        parts.append("".join(buf))
    pos, named = [], {}
    for p in parts:
        p = p.strip()
        m = re.match(r"^\$(\w+)\s*=\s*(.*)$", p, re.S)
        if m:
            named[m.group(1)] = unquote(m.group(2))
        else:
            pos.append(unquote(p))
    return pos, named


def unquote(s: str) -> str:
    s = s.strip()
    if len(s) >= 2 and s[0] == s[-1] == '"':
        s = s[1:-1]
    return s.strip()


def classify_macro(name: str):
    external = "_Ext" in name
    n = name.replace("_Ext", "")
    if n == "Person":
        return "person", external, ["alias", "label", "descr"]
    if n in ("System", "SystemDb", "SystemQueue"):
        return "system", external, ["alias", "label", "descr"]
    if n in ("Container", "ContainerDb", "ContainerQueue"):
        return "container", external, ["alias", "label", "techn", "descr"]
    if n in ("Component", "ComponentDb", "ComponentQueue"):
        return "component", external, ["alias", "label", "techn", "descr"]
    if n in ("Deployment_Node", "Deployment_Node_L", "Deployment_Node_R", "Node", "Node_L", "Node_R"):
        return "deployment_node", external, ["alias", "label", "type", "descr"]
    if n in ("Boundary", "System_Boundary", "Container_Boundary", "Enterprise_Boundary"):
        return "boundary", external, ["alias", "label", "type"]
    return None


LEVEL_RANK = {"landscape": 0, "context": 0, "container": 1, "component": 2, "dynamic": 3, "deployment": 3}


def lint_macro_diagram(rep: Report, file: str, lines: list, base_line: int, fmt: str, level: str,
                       has_title: bool, has_legend: bool | None, max_elements: int,
                       legend_hint: str) -> None:
    elements: dict = {}
    rels: list = []
    stack: list = []
    for i, raw in enumerate(lines):
        ln = base_line + i
        line = raw.strip()
        if not line:
            continue
        if line.startswith("}"):
            if stack:
                stack.pop()
            line = line[1:].strip()
            if not line:
                continue
        m = MACRO_RE.match(line)
        if not m:
            continue
        name, argstr, opens = m.group(1), m.group(2), m.group(3)
        pos, named = split_args(argstr)
        rm = REL_RE.match(name)
        if rm:
            fields = (["index"] if rm.group(2) else []) + ["from", "to", "label", "techn", "descr"]
            vals = dict(zip(fields, pos))
            vals.update({k: v for k, v in named.items() if k in ("label", "techn", "descr")})
            src, dst = vals.get("from", ""), vals.get("to", "")
            if rm.group(3) in ("Back", "Back_Neighbor"):
                src, dst = dst, src
            rels.append(Relationship(src, dst, vals.get("label", ""), vals.get("techn", ""), ln,
                                     bidirectional=bool(rm.group(1))))
            continue
        cls = classify_macro(name)
        if not cls:
            continue
        kind, external, fields = cls
        vals = dict(zip(fields, pos))
        vals.update(named)
        alias = vals.get("alias", "")
        if not alias:
            continue
        if alias in elements:
            rep.add("ERROR", file, ln, "E002", f"alias '{alias}' is defined twice (first on line {elements[alias].line})")
        elements[alias] = Element(alias, kind, vals.get("label", ""), vals.get("descr", ""),
                                  vals.get("techn", ""), external, ln, stack[-1] if stack else None)
        if opens:
            stack.append(alias)

    first = base_line
    if not has_title:
        rep.add("WARN", file, first, "W101", "diagram has no title (e.g. 'title Container diagram for X')")
    if has_legend is False:
        rep.add("WARN", file, first, "W102", f"diagram has no legend/key; {legend_hint}")
    elif has_legend is None:
        rep.add("INFO", file, first, "W102", legend_hint)

    for r in rels:
        for end in (r.source, r.target):
            if end and end not in elements:
                rep.add("ERROR", file, r.line, "E001", f"relationship refers to undefined alias '{end}'")

    soft = level in ("dynamic",)
    check_elements(rep, file, elements, soft=soft)

    def needs_tech(r: Relationship) -> bool:
        if level in ("context", "landscape"):
            return False
        kinds = {elements[a].kind for a in (r.source, r.target) if a in elements}
        if "system" in kinds or kinds == {"person"}:
            return False
        if kinds == {"component"}:
            return False  # in-process call inside one container
        return True

    check_relationships(rep, file, rels, needs_tech)
    if level != "dynamic":
        check_orphans(rep, file, elements, rels)

    count = sum(1 for e in elements.values() if e.kind in C4_KINDS)
    if count > max_elements:
        rep.add("WARN", file, first, "W109",
                f"diagram has {count} elements (> {max_elements}); split it or zoom out a level")

    kinds_used = {e.kind for e in elements.values()}
    if level in ("context", "landscape") and kinds_used & {"container", "component"}:
        rep.add("WARN", file, first, "W110",
                "System Context diagram contains containers/components; move them to a Container diagram")
    if level == "container" and "component" in kinds_used:
        rep.add("WARN", file, first, "W110",
                "Container diagram contains components; move them to a Component diagram")


MERMAID_TYPES = {"C4Context": "context", "C4Container": "container", "C4Component": "component",
                 "C4Dynamic": "dynamic", "C4Deployment": "deployment"}


def lint_mermaid(rep: Report, file: str, text: str, base_line: int, max_elements: int,
                 has_key_nearby: bool | None) -> bool:
    lines = text.splitlines()
    cleaned = [re.sub(r"%%.*$", "", l) for l in lines]
    level = None
    for l in cleaned:
        s = l.strip()
        if s:
            level = MERMAID_TYPES.get(s.split()[0])
            break
    if level is None:
        return False  # not a C4 Mermaid diagram
    has_title = any(re.match(r"^\s*title\s+\S", l) for l in cleaned)
    hint = ("Mermaid draws none, so add a 'Key:' line below the diagram "
            "(colours, shapes, line styles, acronyms)")
    lint_macro_diagram(rep, file, cleaned, base_line, "mermaid", level, has_title,
                       has_key_nearby, max_elements, hint)
    return True


PLANTUML_MACRO_HINT = re.compile(r"^\s*(Person|System|Container|Component|Rel|BiRel|Deployment_Node)\w*\s*\(", re.M)


def lint_plantuml(rep: Report, file: str, text: str, base_line: int, max_elements: int) -> int:
    """Lint every @startuml block in text; returns number of C4 diagrams found."""
    lines = text.splitlines()
    blocks, cur, start = [], None, 0
    for i, l in enumerate(lines):
        if re.match(r"^\s*@startuml", l):
            cur, start = [], i + 1
        elif re.match(r"^\s*@enduml", l):
            if cur is not None:
                blocks.append((start, cur))
            cur = None
        elif cur is not None:
            cur.append(l)
    if not blocks and lines:
        blocks = [(0, lines)]  # fenced block without @startuml
    found = 0
    for start, blk in blocks:
        cleaned = []
        in_block_comment = False
        for l in blk:
            s = l.strip()
            if in_block_comment:
                cleaned.append("")
                if "'/" in s:
                    in_block_comment = False
                continue
            if s.startswith("/'"):
                in_block_comment = "'/" not in s[2:]
                cleaned.append("")
                continue
            cleaned.append("" if s.startswith("'") else l)
        body = "\n".join(cleaned)
        includes = re.findall(r"C4_(Context|Container|Component|Dynamic|Deployment)", body)
        if not includes and not PLANTUML_MACRO_HINT.search(body):
            continue
        found += 1
        bl = base_line + start
        if not includes:
            rep.add("WARN", file, bl, "W116",
                    "C4 macros used without a C4-PlantUML include (e.g. '!include <C4/C4_Container>')")
            level = "container"
        else:
            order = ["Context", "Container", "Component", "Dynamic", "Deployment"]
            level = max(includes, key=order.index).lower()
        has_title = any(re.match(r"^\s*title\s+\S", l) for l in cleaned)
        has_legend = bool(re.search(r"SHOW_LEGEND|LAYOUT_WITH_LEGEND|SHOW_FLOATING_LEGEND|^\s*legend\b",
                                    body, re.M | re.I))
        lint_macro_diagram(rep, file, cleaned, bl, "plantuml", level, has_title, has_legend,
                           max_elements, "add SHOW_LEGEND() before @enduml")
    return found


# --------------------------------------------------------------------------- Markdown

FENCE_RE = re.compile(r"^(\s*)(`{3,}|~{3,})\s*([\w+-]*)")


def lint_markdown(rep: Report, file: str, text: str, max_elements: int) -> int:
    lines = text.splitlines()
    i, found = 0, 0
    while i < len(lines):
        m = FENCE_RE.match(lines[i])
        if not m:
            i += 1
            continue
        fence, lang = m.group(2), m.group(3).lower()
        j = i + 1
        while j < len(lines):
            c = re.match(r"^\s*(`{3,}|~{3,})\s*$", lines[j])
            if c and c.group(1)[0] == fence[0] and len(c.group(1)) >= len(fence):
                break
            j += 1
        content = "\n".join(lines[i + 1:j])
        if lang == "mermaid":
            after = "\n".join(lines[j + 1:j + 10])
            key = bool(re.search(r"\b(key|legend)\b", after, re.I))
            if lint_mermaid(rep, file, content, i + 2, max_elements, key):
                found += 1
        elif lang in ("plantuml", "puml", "c4plantuml"):
            found += lint_plantuml(rep, file, content, i + 2, max_elements)
        i = j + 1
    return found


# --------------------------------------------------------------------------- Structurizr DSL

DSL_TOKEN_RE = re.compile(r'"((?:[^"\\]|\\.)*)"|(->)|([{}=])|((?:(?!->)[^\s"{}=])+)')
VIEW_KINDS = {"systemlandscape", "systemcontext", "container", "component", "filtered", "dynamic",
              "deployment", "image", "custom"}
OTHER_BLOCKS = {"properties", "perspectives", "animation", "theme", "themes", "branding", "terminology",
                "users", "docs", "adrs", "plugin", "script", "instances", "healthcheck"}
BUILTIN_TAGS = {"element", "person", "software system", "container", "component", "relationship",
                "deployment node", "infrastructure node", "container instance", "software system instance",
                "group", "boundary"}


class DslParser:
    def __init__(self, rep: Report, file: str) -> None:
        self.rep, self.file = rep, file
        self.elements: dict = {}
        self.rels: list = []
        self.dyn_steps: list = []  # (view_key, Relationship, scope_parent)
        self.views: list = []  # dicts
        self.styled_tags: set = set()
        self.stack: list = []
        self.hierarchical = False
        self.has_include = False
        self.pending_refs: list = []  # (ref, line, scope, what)
        self.anon = 0

    # -- helpers
    def current(self):
        for f in reversed(self.stack):
            if f.get("type") in ("element", "deployment_node", "deployment_env") and f.get("id"):
                return f["id"]
        return None

    def in_frame(self, t: str) -> bool:
        return any(f.get("type") == t for f in self.stack)

    def top(self) -> str:
        return self.stack[-1].get("type") if self.stack else ""

    def resolve(self, ref: str, scope: str | None):
        if ref in ("this",) and scope:
            return scope
        if ref in self.elements:
            return ref
        s = scope
        while s:
            cand = f"{s}.{ref}"
            if cand in self.elements:
                return cand
            s = self.elements[s].parent if s in self.elements else None
        matches = [k for k in self.elements if k.endswith("." + ref)]
        if len(matches) == 1:
            return matches[0]
        return None

    def register(self, ident, kind, name, desc="", tech="", tags="", line=0, ref=""):
        parent = self.current()
        if not ident:
            self.anon += 1
            ident = f"__anonymous_{self.anon}"
        full = f"{parent}.{ident}" if (self.hierarchical and parent and not ident.startswith("__")) else ident
        if full in self.elements:
            self.rep.add("ERROR", self.file, line, "E002",
                         f"identifier '{full}' is defined twice (first on line {self.elements[full].line})")
        e = Element(full, kind, name, desc, tech, False, line, parent,
                    [t.strip() for t in tags.split(",") if t.strip()], ref)
        self.elements[full] = e
        return e

    # -- parsing
    def parse(self, text: str) -> None:
        in_comment = False
        for idx, raw in enumerate(text.splitlines()):
            ln = idx + 1
            s = raw.strip()
            if in_comment:
                if "*/" in s:
                    in_comment = False
                continue
            if s.startswith("/*"):
                in_comment = "*/" not in s[2:]
                continue
            if not s or s.startswith("#") or s.startswith("//"):
                continue
            toks = []
            for m in DSL_TOKEN_RE.finditer(s):
                if m.group(1) is not None:
                    toks.append(("str", m.group(1)))
                elif m.group(2):
                    toks.append(("arrow", "->"))
                elif m.group(3):
                    toks.append((m.group(3), m.group(3)))
                else:
                    toks.append(("word", m.group(4)))
            seg: list = []
            for t in toks:
                if t[0] == "{":
                    frame = self.interpret(seg, ln) if seg else None
                    seg = []
                    self.stack.append(frame or {"type": "other"})
                elif t[0] == "}":
                    if seg:
                        self.interpret(seg, ln)
                        seg = []
                    if self.stack:
                        self.stack.pop()
                else:
                    seg.append(t)
            if seg:
                self.interpret(seg, ln)

    def interpret(self, seg: list, ln: int):
        vals = [v for _, v in seg]
        first = vals[0]
        low = first.lower()
        top = self.top()

        if first.startswith("!"):
            d = low
            if d == "!identifiers" and len(vals) > 1 and vals[1].lower() == "hierarchical":
                self.hierarchical = True
            elif d in ("!include", "!extend", "!ref", "!element", "!relationship", "!script", "!plugin"):
                self.has_include = self.has_include or d == "!include"
                if d in ("!ref", "!extend", "!element") and len(vals) > 1:
                    target = self.resolve(vals[1], self.current())
                    if target:
                        return {"type": "element", "id": target}
            return {"type": "other"}

        if low == "workspace":
            if len(vals) > 1 and vals[1].lower() == "extends":
                self.has_include = True
            return {"type": "workspace"}
        if low in ("model", "views", "styles", "configuration") and len(vals) == 1:
            return {"type": low}

        # relationships
        if "->" in vals:
            a = vals.index("->")
            scope = self.current()
            src = vals[0] if a > 0 else "this"
            if a + 1 >= len(vals):
                return {"type": "other"}
            dst = vals[a + 1]
            strs = [v for t, v in seg[a + 2:] if t == "str" or t == "word"]
            r = Relationship(src, dst, strs[0] if len(strs) > 0 else "", strs[1] if len(strs) > 1 else "", ln)
            if top == "dynamic_view":
                self.dyn_steps.append((self.stack[-1].get("key", ""), r, scope))
            else:
                r._scope = scope  # type: ignore[attr-defined]
                self.rels.append(r)
            return {"type": "relationship", "rel": r}

        if top == "styles" and low in ("element", "relationship") and len(vals) > 1:
            self.styled_tags.add(vals[1].strip().lower())
            return {"type": "other"}

        if top == "views" and low in VIEW_KINDS:
            args = vals[1:]
            v = {"kind": low, "line": ln, "scope": None, "env": None, "key": None, "include_all": False}
            if low in ("systemcontext", "container", "component", "dynamic", "image"):
                v["scope"] = args[0] if args else None
                v["key"] = args[1] if len(args) > 1 else None
            elif low == "deployment":
                v["scope"] = args[0] if args else None
                v["env"] = args[1] if len(args) > 1 else None
                v["key"] = args[2] if len(args) > 2 else None
            elif low in ("systemlandscape", "custom"):
                v["key"] = args[0] if args else None
            elif low == "filtered":
                v["key"] = args[3] if len(args) > 3 else None
            self.views.append(v)
            return {"type": "dynamic_view" if low == "dynamic" else "view", "view": v,
                    "key": v["key"] or f"dynamic@{ln}"}

        if top in ("view", "dynamic_view") and low == "include" and "*" in vals[1:]:
            self.stack[-1]["view"]["include_all"] = True
            return None

        # element definitions
        ident, kw, args = None, low, seg[1:]
        if len(seg) >= 3 and seg[1][0] == "=":
            ident, kw, args = first, vals[2].lower(), seg[3:]
        a = [v for _, v in args]

        def arg(i):
            return a[i] if len(a) > i else ""

        if self.in_frame("model") and not self.in_frame("views"):
            if kw == "person":
                e = self.register(ident, "person", arg(0), arg(1), "", arg(2), ln)
                return {"type": "element", "id": e.alias}
            if kw == "softwaresystem":
                e = self.register(ident, "system", arg(0), arg(1), "", arg(2), ln)
                return {"type": "element", "id": e.alias}
            if kw in ("container", "component"):
                e = self.register(ident, kw, arg(0), arg(1), arg(2), arg(3), ln)
                return {"type": "element", "id": e.alias}
            if kw == "deploymentenvironment":
                e = self.register(ident, "environment", arg(0), line=ln)
                return {"type": "deployment_env", "id": e.alias}
            if kw == "deploymentnode":
                e = self.register(ident, "deployment_node", arg(0), arg(1), arg(2), arg(4), ln)
                return {"type": "deployment_node", "id": e.alias}
            if kw == "infrastructurenode":
                e = self.register(ident, "infra_node", arg(0), arg(1), arg(2), arg(3), ln)
                return {"type": "element", "id": e.alias}
            if kw in ("containerinstance", "softwaresysteminstance"):
                e = self.register(ident, "instance", arg(0), line=ln, ref=arg(0))
                self.pending_refs.append((arg(0), ln, None, kw))
                return {"type": "element", "id": e.alias}
            if kw == "group":
                return {"type": "group"}
            if kw == "enterprise":
                self.rep.add("INFO", self.file, ln, "I204", "'enterprise' is deprecated; use 'group' instead")
                return {"type": "group"}
            if top in ("element",) and self.current():
                el = self.elements.get(self.current())
                if el is not None:
                    if kw == "tags":
                        el.tags += [t.strip() for v in a for t in v.split(",") if t.strip()]
                    elif kw == "description":
                        el.description = arg(0)
                    elif kw == "technology":
                        el.technology = arg(0)
                    elif kw == "location":
                        self.rep.add("INFO", self.file, ln, "I204",
                                     "'location' is deprecated; tag external elements and use groups")
                        if arg(0).lower() == "external":
                            el.external = True
            if top == "relationship":
                r = self.stack[-1]["rel"]
                if kw == "description":
                    r.description = arg(0)
                elif kw == "technology":
                    r.technology = arg(0)
        if low in OTHER_BLOCKS:
            return {"type": "other"}
        return None

    # -- checks
    def check(self, max_elements: int) -> None:
        rep, f = self.rep, self.file
        miss_sev, miss_code = ("INFO", "I206") if self.has_include else ("ERROR", "E001")
        suffix = " (may be defined in an !include / extended workspace)" if self.has_include else ""

        resolved: list = []
        for r in self.rels:
            scope = getattr(r, "_scope", None)
            s, d = self.resolve(r.source, scope), self.resolve(r.target, scope)
            ok = True
            for ref, res in ((r.source, s), (r.target, d)):
                if res is None:
                    if ref == "this":
                        rep.add("ERROR", f, r.line, "E001", "implicit-source relationship outside an element block")
                    else:
                        rep.add(miss_sev, f, r.line, miss_code, f"relationship refers to undefined identifier '{ref}'{suffix}")
                    ok = False
            r.source, r.target = (s or r.source), (d or r.target)
            if ok:
                resolved.append(r)

        for ref, ln, scope, kw in self.pending_refs:
            if self.resolve(ref, scope) is None:
                rep.add(miss_sev, f, ln, miss_code, f"{kw} refers to undefined identifier '{ref}'{suffix}")

        # element checks
        check_elements(rep, f, self.elements)

        def kind(a):
            e = self.elements.get(a)
            return e.kind if e else ""

        def container_of(a):
            e = self.elements.get(a)
            return e.parent if e else None

        def needs_tech(r: Relationship) -> bool:
            ks = {kind(r.source), kind(r.target)}
            if "system" in ks or ks == {"person"} or "environment" in ks:
                return False
            if ks == {"component"} and container_of(r.source) == container_of(r.target):
                return False
            return True

        check_relationships(rep, f, resolved, needs_tech)
        check_orphans(rep, f, self.elements, resolved)

        # views
        if not self.views:
            rep.add("WARN", f, 1, "W115", "workspace defines no views; add at least systemContext and container views")
        keys: dict = {}
        envs = {norm(e.name) for e in self.elements.values() if e.kind == "environment"} | \
               {norm(e.alias) for e in self.elements.values() if e.kind == "environment"}
        for v in self.views:
            if v["key"]:
                if v["key"] in keys:
                    rep.add("ERROR", f, v["line"], "E002", f"view key '{v['key']}' already used on line {keys[v['key']]}")
                keys.setdefault(v["key"], v["line"])
            else:
                rep.add("INFO", f, v["line"], "I205",
                        f"{v['kind']} view has no key; auto-generated keys change when the model changes")
            sc = v["scope"]
            if sc and sc != "*" and v["kind"] in ("systemcontext", "container", "component", "dynamic", "deployment"):
                res = self.resolve(sc, None)
                if res is None:
                    rep.add(miss_sev, f, v["line"], miss_code, f"{v['kind']} view scope '{sc}' is undefined{suffix}")
                else:
                    v["scope"] = res
                    expect = {"systemcontext": "system", "container": "system", "component": "container",
                              "deployment": "system"}.get(v["kind"])
                    if expect and kind(res) != expect:
                        rep.add("ERROR", f, v["line"], "E001",
                                f"{v['kind']} view scope '{sc}' must be a {expect}, not a {kind(res)}")
            if v["kind"] == "deployment" and v["env"] and norm(v["env"]) not in envs:
                rep.add(miss_sev, f, v["line"], miss_code,
                        f"deployment view refers to unknown environment '{v['env']}'{suffix}")
            if v["include_all"] and v["scope"] in self.elements:
                n = self.approx_view_size(v["kind"], v["scope"], resolved)
                if n is not None and n > max_elements:
                    rep.add("WARN", f, v["line"], "W109",
                            f"{v['kind']} view '{v['key'] or v['scope']}' shows about {n} elements "
                            f"(> {max_elements}); split it or exclude elements")

        # dynamic steps must match model relationships (direct or implied)
        for key, r, scope in self.dyn_steps:
            s, d = self.resolve(r.source, scope), self.resolve(r.target, scope)
            if s is None or d is None:
                bad = r.source if s is None else r.target
                rep.add(miss_sev, f, r.line, miss_code, f"dynamic view step refers to undefined identifier '{bad}'{suffix}")
                continue
            if not r.description.strip():
                rep.add("WARN", f, r.line, "W105", f"dynamic step {r.source} -> {r.target} has no description")
            S, D = descendants_or_self(self.elements, s), descendants_or_self(self.elements, d)
            if not any(x.source in S and x.target in D for x in resolved) and not self.has_include:
                rep.add("WARN", f, r.line, "W114",
                        f"dynamic step {r.source} -> {r.target} has no matching relationship in the model; "
                        "Structurizr will reject it")

        # styling hints
        used = {}
        for e in self.elements.values():
            for t in e.tags:
                used.setdefault(t.lower(), e.line)
        for t, ln in used.items():
            if t not in BUILTIN_TAGS and t not in self.styled_tags:
                rep.add("INFO", f, ln, "I202", f"tag '{t}' is used but has no style in views/styles")
        systems = [e for e in self.elements.values() if e.kind == "system"]
        with_children = {e.parent for e in self.elements.values() if e.kind == "container"}
        if any(s.alias in with_children for s in systems):
            for s in systems:
                if s.alias not in with_children and not s.external and \
                        not any("extern" in t.lower() for t in s.tags):
                    rep.add("INFO", f, s.line, "I203",
                            f"software system '{s.name}' looks external; tag it \"External\" and style it grey")

    def system_of(self, a):
        while a and a in self.elements:
            e = self.elements[a]
            if e.kind in ("system", "person"):
                return a
            a = e.parent
        return None

    def container_of_el(self, a):
        while a and a in self.elements:
            e = self.elements[a]
            if e.kind in ("container", "system", "person"):
                return a
            a = e.parent
        return None

    def approx_view_size(self, kind, scope, rels):
        if kind == "systemcontext":
            others = set()
            for r in rels:
                s, d = self.system_of(r.source), self.system_of(r.target)
                if s == scope and d and d != scope:
                    others.add(d)
                if d == scope and s and s != scope:
                    others.add(s)
            return 1 + len(others)
        if kind == "container":
            inside = {e.alias for e in self.elements.values() if e.kind == "container" and e.parent == scope}
            others = set()
            for r in rels:
                for a, b in ((r.source, r.target), (r.target, r.source)):
                    ca = self.container_of_el(a)
                    if ca in inside:
                        sb = self.system_of(b)
                        if sb and sb != scope:
                            others.add(sb)
            return len(inside) + len(others)
        if kind == "component":
            inside = {e.alias for e in self.elements.values() if e.kind == "component" and e.parent == scope}
            others = set()
            for r in rels:
                for a, b in ((r.source, r.target), (r.target, r.source)):
                    if a in inside and b not in inside:
                        cb = self.container_of_el(b)
                        if cb and cb != scope:
                            others.add(cb)
            return len(inside) + len(others)
        return None


def lint_dsl(rep: Report, file: str, text: str, max_elements: int) -> None:
    p = DslParser(rep, file)
    p.parse(text)
    if p.stack:
        rep.add("ERROR", file, len(text.splitlines()), "E004", f"{len(p.stack)} unclosed '{{' block(s)")
    p.check(max_elements)


# --------------------------------------------------------------------------- driver

EXTS = {".dsl": "dsl", ".mmd": "mermaid", ".mermaid": "mermaid", ".puml": "plantuml", ".plantuml": "plantuml",
        ".pu": "plantuml", ".iuml": "plantuml", ".md": "markdown", ".markdown": "markdown"}


def collect(paths: list) -> list:
    out = []
    for p in paths:
        if os.path.isdir(p):
            for root, dirs, files in os.walk(p):
                dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("node_modules", "target", "build")]
                for fn in sorted(files):
                    if os.path.splitext(fn)[1].lower() in EXTS:
                        out.append(os.path.join(root, fn))
        else:
            out.append(p)
    return out


def lint_file(rep: Report, path: str, max_elements: int) -> int:
    ext = os.path.splitext(path)[1].lower()
    fmt = EXTS.get(ext)
    if fmt is None:
        rep.add("ERROR", path, 0, "E000", f"unsupported file type '{ext}'")
        return 0
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    except OSError as exc:
        rep.add("ERROR", path, 0, "E000", f"cannot read file: {exc}")
        return 0
    if fmt == "dsl":
        lint_dsl(rep, path, text, max_elements)
        return 1
    if fmt == "mermaid":
        return 1 if lint_mermaid(rep, path, text, 1, max_elements, None) else 0
    if fmt == "plantuml":
        return lint_plantuml(rep, path, text, 1, max_elements)
    return lint_markdown(rep, path, text, max_elements)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Lint C4 diagrams (Structurizr DSL, Mermaid C4, C4-PlantUML).")
    ap.add_argument("paths", nargs="+", help="files or directories")
    ap.add_argument("--strict", action="store_true", help="exit 1 on warnings too")
    ap.add_argument("--json", action="store_true", help="print findings as JSON")
    ap.add_argument("--quiet", action="store_true", help="hide INFO findings")
    ap.add_argument("--max-elements", type=int, default=20, help="element limit per diagram (default 20)")
    args = ap.parse_args(argv)

    rep = Report()
    diagrams = 0
    files = collect(args.paths)
    if not files:
        print("no supported files found", file=sys.stderr)
        return 2
    for path in files:
        diagrams += lint_file(rep, path, args.max_elements)

    findings = [f for f in rep.findings if not (args.quiet and f.severity == "INFO")]
    findings.sort(key=lambda f: (f.file, f.line, {"ERROR": 0, "WARN": 1, "INFO": 2}[f.severity]))
    errors = sum(1 for f in findings if f.severity == "ERROR")
    warns = sum(1 for f in findings if f.severity == "WARN")
    infos = sum(1 for f in findings if f.severity == "INFO")

    if args.json:
        print(json.dumps({"files": len(files), "diagrams": diagrams, "errors": errors, "warnings": warns,
                          "infos": infos, "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        for f in findings:
            print(f"{f.file}:{f.line}: {f.severity:<5} [{f.code}] {f.message}")
        print(f"\n{len(files)} file(s), {diagrams} diagram/workspace(s): "
              f"{errors} error(s), {warns} warning(s), {infos} info")
        if diagrams == 0:
            print("note: no C4 diagrams were recognised in the given files")
    if errors or (args.strict and warns):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
