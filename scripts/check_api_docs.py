"""Checks that the class diagrams of the API docs still show how the classes depend on each other.

Doxygen draws a line only for a member with a type annotation that names an imported class.
Without the annotation the build passes and the line is gone.
"""

import re
import sys
from pathlib import Path

# Each class and the classes that its diagram must link to. Doxygen draws no line for a list of a class.
RELATIONS = {
    "ReversiPlay": {"Reversi", "ReversiSetting"},
    "ReversiHistory": {"ReversiPoint"},
}


def page(name):
    """Returns the page that Doxygen makes for a class of reversi/model."""
    escaped = re.sub("([A-Z])", lambda match: "_" + match[1].lower(), name)
    return f"classreversi_1_1model_1_1{escaped}_1_1{escaped}.html"


def missing_relations(html):
    """Returns "class -> class" for every expected line that the diagrams do not show."""
    missing = []
    for owner, parts in RELATIONS.items():
        text = (Path(html) / page(owner)).read_text(encoding="utf-8")
        found = re.search(r'<map [^>]*_coll__map"[^>]*>(.*?)</map>', text, re.S)
        targets = set(re.findall(r'href="([^"#]+)"', found[1])) if found else set()
        missing += [f"{owner} -> {part}" for part in sorted(parts) if page(part) not in targets]
    return missing


if __name__ == "__main__":
    absent = missing_relations(sys.argv[1])
    for relation in absent:
        print(f"The class diagram does not show {relation}.", file=sys.stderr)
    sys.exit(1 if absent else 0)
