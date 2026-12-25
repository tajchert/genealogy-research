#!/usr/bin/env python3
"""Check every skills/*/SKILL.md: frontmatter limits, the shared routing table, and that files it names exist."""
import argparse
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
MAX_DESCRIPTION = 1024  # documented limit of the description field
ROUTING = re.compile(r"<!-- routing.*?<!-- /routing -->", re.S)


def problems(root=ROOT):
    out, routing = [], {}
    for f in sorted((root / "skills").glob("*/SKILL.md")):
        name, text = f.parent.name, f.read_text(encoding="utf-8")
        front = re.match(r"---\n(.*?)\n---\n", text, re.S)
        meta = dict(re.findall(r"^(\w+): (.*)$", front.group(1), re.M)) if front else {}
        desc = meta.get("description", "")
        if meta.get("name") != name:
            out.append(f"{name}: frontmatter name is {meta.get('name')!r}")
        if not 0 < len(desc) <= MAX_DESCRIPTION:
            out.append(f"{name}: description has {len(desc)} characters (1-{MAX_DESCRIPTION} allowed)")
        if desc[:1] in "|>":
            out.append(f"{name}: write the description on one line")
        if ": " in desc or " #" in desc:
            out.append(f"{name}: description holds ': ' or ' #', which breaks unquoted YAML")
        block = ROUTING.search(text)
        routing[name] = block.group(0) if block else None
        for doc in [f, *sorted((f.parent / "references").glob("*.md"))]:
            body = ROUTING.sub("", doc.read_text(encoding="utf-8"))
            for ref in sorted(set(re.findall(r"`(references/[\w.-]+\.(?:md|json))`", body))):
                here = (f.parent / ref).exists()
                other = any((root / "skills" / s / ref).exists() for s in re.findall(r"`?([a-z]+(?:-[a-z]+)+)`?", body)
                            if (root / "skills" / s).is_dir())
                if not here and not other:
                    out.append(f"{name}: {doc.name} names {ref}, which does not exist")
            for ref in sorted(set(re.findall(r"`([a-z0-9-]+-[a-z0-9-]+\.md|methodology\.md|deliverables\.md)`", body))):
                if not list((root / "skills").glob(f"*/references/{ref}")):
                    out.append(f"{name}: {doc.name} names {ref}, which does not exist")
            for ref, title in re.findall(r"`(?:references/)?([\w-]+\.md)` → (When a fact is Proven)", body):
                if not any(f"# {title}" in p.read_text(encoding="utf-8") for p in (root / "skills").glob(f"*/references/{ref}")):
                    out.append(f"{name}: {doc.name} points to '{title}' in {ref}, which has no such heading")
    if None in routing.values() or len(set(routing.values())) > 1:
        common = max(routing.values(), key=list(routing.values()).count)
        out.append("routing table missing or different in: " + ", ".join(
            n for n, b in routing.items() if b is None or b != common))
    return out


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    bad = problems()
    print("\n".join(bad) if bad else "skills ok")
    sys.exit(1 if bad else 0)
