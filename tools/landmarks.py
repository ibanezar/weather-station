#!/usr/bin/env python3
"""Oznaka <main> in povezava »Preskoči na vsebino« za podstrani (WCAG 1.3.1, 2.4.1).

Generatorji pokličejo add_landmarks(html) na izhodu; `--write` popravi že objavljene strani.
Članek dobi role="main" na <article> (stranski stolpec v blog.css rabi `.wrap > article`),
ostale strani dobijo <main> med glavo (.site-head) in nogo (.site-foot). Idempotentno."""
import re
import subprocess
import sys
from html.parser import HTMLParser

ID = "main-content"
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


class _Marks(HTMLParser):
    def __init__(self, src):
        super().__init__(convert_charrefs=False)
        self.stack, self.marks, self.uid = [], {}, 0
        self.offsets = [0]
        for line in src.split("\n"):
            self.offsets.append(self.offsets[-1] + len(line) + 1)
        self.feed(src)

    def _pos(self):
        line, col = self.getpos()
        return self.offsets[line - 1] + col

    def handle_starttag(self, tag, attrs):
        cls = (dict(attrs).get("class") or "").split()
        parent = self.stack[-1][1] if self.stack else 0
        self.uid += 1
        if tag == "header" and {"site-head", "sola-head"} & set(cls):
            self.marks.setdefault("head", [parent, None, self.uid])
        if tag == "footer" and {"site-foot", "sola-foot"} & set(cls):
            self.marks.setdefault("foot", [parent, self._pos()])
        if tag == "article" and self.stack and "wrap" in self.stack[-1][2]:
            self.marks.setdefault("article", self._pos())
        if tag == "body":
            self.marks["body"] = self._pos() + len(self.get_starttag_text())
        if tag not in VOID:
            self.stack.append((tag, self.uid, cls))

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                head = self.marks.get("head")
                if head and self.stack[i][1] == head[2]:
                    head[1] = self._pos() + len("</header>")
                del self.stack[i:]
                return


def _skip_link(src, target):
    # Slog .skip-link je v blog.css in sola.css; brez njega bi bila povezava ves čas vidna.
    if "skip-link" in src or not re.search(r'href="[^"]*(?:blog|sola)\.css', src):
        return src
    link = f'\n<a class="skip-link" href="#{target}">Preskoči na vsebino</a>'
    return re.sub(r"<body\b[^>]*>", lambda m: m.group(0) + link, src, count=1)


def add_landmarks(src):
    if 'http-equiv="refresh"' in src.lower():
        return src
    main = re.search(r'<main\b[^>]*>|<[a-z]+\b[^>]*\srole="main"[^>]*>', src)
    if main:
        found = re.search(r'\sid="([^"]+)"', main.group(0))
        if found:
            return _skip_link(src, found.group(1))
        tag = main.group(0)
        name = re.match(r"<[a-z]+", tag).group(0)
        return _skip_link(src.replace(tag, f'{name} id="{ID}"{tag[len(name):]}', 1), ID)
    marks = _Marks(src).marks
    if "article" in marks:
        at = marks["article"]
        tag = re.compile(r"<article[^>]*>").match(src, at).group(0)
        if " id=" in tag:
            return src
        src = src[:at] + f'<article id="{ID}" role="main"' + tag[len("<article"):] + src[at + len(tag):]
    else:
        head, foot = marks.get("head"), marks.get("foot")
        if not (head and foot and head[1] and head[0] == foot[0]):
            return src
        foot_line = src.rfind("\n", 0, foot[1]) + 1
        src = (src[:head[1]] + f'\n  <main id="{ID}">' + src[head[1]:foot_line]
               + "  </main>\n" + src[foot_line:])
    return _skip_link(src, ID)


def main():
    files = subprocess.check_output(["git", "ls-files", "-z", "*.html"]).decode().split("\0")
    skip = ("jezkov", "izakov", "docs/", "tools/", "365-0", "widget/", "og/")
    changed = 0
    for path in files:
        if not path or path.startswith(skip):
            continue
        with open(path, encoding="utf-8", newline="") as f:
            old = f.read()
        new = add_landmarks(old)
        if new != old:
            changed += 1
            if "--write" in sys.argv:
                with open(path, "w", encoding="utf-8", newline="") as f:
                    f.write(new)
    print(f"{'popravljenih' if '--write' in sys.argv else 'za popravek'}: {changed}")


if __name__ == "__main__":
    main()
