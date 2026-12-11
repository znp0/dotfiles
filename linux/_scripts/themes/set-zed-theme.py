"""Change only Zed's top-level theme setting, preserving JSONC formatting."""

import json
import re
import sys
from pathlib import Path

# Treat strings and comments as whole tokens so nested settings, quoted braces, URLs and commented-out theme keys cannot affect the root-property search.
TOKENS = re.compile(r'"(?:\\.|[^"\\])*"|//[^\n]*|/\*.*?\*/|[{}\[\]:,]', re.DOTALL)


def replace_theme(text, theme):
    tokens = [token for token in TOKENS.finditer(text) if not token[0].startswith("/")]
    depth = 0
    spans = []

    for index, token in enumerate(tokens):
        value = token[0]

        if depth == 1 and value == '"theme"' and tokens[index + 1][0] == ":":
            start = tokens[index + 1].end()
            end_index = index + 2
            nested = 0

            while end_index < len(tokens):
                end_token = tokens[end_index][0]

                if nested == 0 and end_token in (",", "}"):
                    break
                if end_token in ("{", "["):
                    nested += 1
                elif end_token in ("}", "]"):
                    nested -= 1

                end_index += 1

            spans.append((start, tokens[end_index].start()))

        if value in ("{", "["):
            depth += 1
        elif value in ("}", "]"):
            depth -= 1

    if len(spans) != 1:
        raise ValueError(
            "expected exactly one top-level theme setting in Zed settings.json"
        )

    start, end = spans[0]
    # Keep comments and whitespace around the old value intact.
    old_value = text[start:end]
    value_tokens = [
        token for token in TOKENS.finditer(old_value) if not token[0].startswith("/")
    ]

    if not value_tokens:
        raise ValueError("expected a theme name or theme object in Zed settings.json")

    return (
        text[: start + value_tokens[0].start()]
        + json.dumps(theme)
        + text[start + value_tokens[-1].end() :]
    )


def main():
    selection = json.loads(Path(sys.argv[1]).read_text())
    theme = selection["theme"]

    if not isinstance(theme, str) or not theme:
        raise ValueError("zed.json must contain a nonempty theme name")

    # Prepare every settings edit before writing, including a separately managed local Zed config. Deduplicate files when deployment uses a symlink.
    updates = {}

    for filename in sys.argv[2:]:
        settings = Path(filename).resolve(strict=True)

        if settings in updates:
            continue

        original = settings.read_text()
        updates[settings] = (original, replace_theme(original, theme))

    for settings, (original, updated) in updates.items():
        if updated != original:
            settings.write_text(updated)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, IndexError) as error:
        sys.exit(f"Error: Could not update Zed theme: {error}")
