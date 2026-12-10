#!/usr/bin/env python3
"""Extract the runnable MATLAB examples from a pull request description.

A pull request description can show a change with examples: MATLAB code and
the output it prints, before and after the change. This script finds those
examples so CI can run them and check the pasted output against real output.

Examples are the fenced ``matlab`` code blocks under a level-2 heading named
"Examples" or "How to test". A word after ``matlab`` on the fence line says
where the block runs:

    ```matlab setup       runs on both sides, output not compared
    ```matlab before      runs on the base branch
    ```matlab after       runs on the pull request
    ```matlab             runs on both sides
    ```matlab no-run      is not run

Add ``no-compare`` (``matlab after no-compare``) to run a block and show its
output without comparing it, for output that differs between runs.

The fenced block that follows a code block, with no language or with
``text``, ``output`` or ``console``, is the output the description claims:

- after a ``before`` or ``after`` block, the output of that side;
- after an untagged block, one output block is the output on both sides,
  two are the base branch's and then the pull request's. An output block can
  also name its side: ``text before`` or ``text after``.

Blocks under the same subsection (the nearest heading) share a workspace on
each side, so a ``setup`` block's variables are visible to the blocks after
it.

Usage:
  extract_examples.py --body pr-body.md --output examples.json
"""

import argparse
import json
import re
import sys

FENCE_PATTERN = re.compile(r"^ {0,3}(`{3,}|~{3,})\s*([^`]*)$")
HEADING_PATTERN = re.compile(r"^ {0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
SECTION_PATTERN = re.compile(r"^(examples?|how to test)\b", re.IGNORECASE)
OUTPUT_LANGUAGES = {"", "text", "txt", "output", "console"}
ROLES = {"setup", "before", "after"}


def parse_blocks(body):
    """Yield ("heading", level, title) and ("fence", info, text) in order."""
    lines = body.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    index = 0
    while index < len(lines):
        line = lines[index]
        fence = FENCE_PATTERN.match(line)
        if fence:
            marker, info = fence.group(1), fence.group(2).strip()
            content = []
            index += 1
            while index < len(lines):
                closing = re.match(r"^ {0,3}(`{3,}|~{3,})\s*$", lines[index])
                if closing and closing.group(1)[0] == marker[0] and len(closing.group(1)) >= len(marker):
                    break
                content.append(lines[index])
                index += 1
            yield ("fence", info, "\n".join(content))
        else:
            heading = HEADING_PATTERN.match(line)
            if heading:
                yield ("heading", len(heading.group(1)), heading.group(2))
        index += 1


def extract(body):
    """Return the list of examples in a pull request description."""
    examples = []
    section = None      # Title of the active level-2 section, if it holds examples
    subsection = None   # Title of the nearest deeper heading in it
    scope = 0
    current = None      # The code block that following output blocks belong to
    untagged_outputs = 0

    for block in parse_blocks(body or ""):
        if block[0] == "heading":
            _, level, title = block
            current = None
            if level <= 2:
                section = title if level == 2 and SECTION_PATTERN.match(title) else None
                subsection = None
                scope += 1
            elif section is not None:
                subsection = title
                scope += 1
            continue

        if section is None:
            continue
        _, info, text = block
        words = info.lower().split()
        language = words[0] if words else ""
        flags = set(words[1:])

        if language == "matlab":
            current = None
            if "no-run" in flags or not text.strip():
                continue
            roles = flags & ROLES
            role = roles.pop() if len(roles) == 1 else "both"
            heading = section if subsection is None else f"{section} / {subsection}"
            current = {
                "id": f"E{len(examples) + 1}",
                "scope": scope,
                "heading": heading,
                "role": role,
                "compare": role != "setup" and "no-compare" not in flags,
                "code": text,
                "expected": {"before": None, "after": None},
            }
            untagged_outputs = 0
            examples.append(current)
        elif language in OUTPUT_LANGUAGES and current is not None:
            role = current["role"]
            if role == "setup":
                continue
            if role in ("before", "after"):
                side = role
            elif flags & {"before", "after"}:
                side = (flags & {"before", "after"}).pop()
            else:
                untagged_outputs += 1
                if untagged_outputs == 1:
                    # One output after an untagged block holds on both sides
                    for each_side in ("before", "after"):
                        if current["expected"][each_side] is None:
                            current["expected"][each_side] = text
                    continue
                if untagged_outputs > 2:
                    continue
                # Two outputs: the first was the base's, this one is the
                # pull request's
                current["expected"]["after"] = None
                side = "after"
            if current["expected"][side] is None:
                current["expected"][side] = text
        else:
            current = None

    return examples


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--body", required=True, help="File holding the pull request description")
    parser.add_argument("--output", required=True, help="JSON file to write the examples to")
    args = parser.parse_args(argv)

    with open(args.body, encoding="utf-8", errors="replace") as file:
        examples = extract(file.read())
    with open(args.output, "w", encoding="utf-8") as file:
        json.dump({"examples": examples}, file, indent=1)
    print(f"Found {len(examples)} runnable example blocks")
    return 0


if __name__ == "__main__":
    sys.exit(main())
