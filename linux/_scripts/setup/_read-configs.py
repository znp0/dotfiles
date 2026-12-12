"""Expand configs.toml into source|destination|method records for link-configs.sh."""

import os
import sys
import tomllib
from pathlib import Path, PurePosixPath


def path_string(value, label, *, relative=False):
    if not isinstance(value, str) or not value or any(c in value for c in "|\n\r\0"):
        raise ValueError(f"{label} must be a nonempty path without | or line breaks")
    if relative and (PurePosixPath(value).is_absolute() or ".." in value.split("/")):
        raise ValueError(f"{label} must be a relative path without '..'")
    return value


def app_name(value):
    name = path_string(value, "app name", relative=True)
    if name == "." or "/" in name or name.startswith("-"):
        raise ValueError(f"app name must be a single directory name: {name!r}")
    return name


def find_source(root, name):
    candidates = [f"{directory}/{name}" for directory in ("linux", "shared")]
    matches = [source for source in candidates if (root / source).is_dir()]

    if not matches:
        raise ValueError(
            f"{name}: no source directory found; checked {', '.join(candidates)}"
        )
    if len(matches) > 1:
        raise ValueError(
            f"{name}: ambiguous source ({', '.join(matches)}); set source explicitly"
        )

    return matches[0]


def read_entries(manifest):
    manifest = manifest.resolve()
    root = manifest.parent.parent
    with manifest.open("rb") as stream:
        data = tomllib.load(stream)

    defaults = data.pop("defaults", [])
    if not isinstance(defaults, list):
        raise TypeError("defaults must be a list of app names")

    apps = []
    default_names = set()

    for name in defaults:
        name = app_name(name)

        if name in default_names or name in data:
            raise ValueError(
                f"{name}: define an app only once, in defaults or a named table"
            )

        default_names.add(name)
        apps.append((name, name, {}))

    for name, configs in data.items():
        app_name(name)

        if isinstance(configs, dict):
            apps.append((name, name, configs))
        elif isinstance(configs, list) and configs:
            apps.extend(
                (name, f"{name} entry {index}", app)
                for index, app in enumerate(configs, start=1)
            )
        else:
            raise ValueError(
                f"{name} must be an app table or a nonempty array of app tables"
            )

    if not apps:
        raise ValueError("expected defaults or named app tables such as [zed]")

    config_home = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    entries = []

    for name, label, app in apps:
        if not isinstance(app, dict) or set(app) - {
            "source",
            "destination",
            "method",
            "files",
        }:
            raise ValueError(f"{label} contains unsupported fields")

        if "source" in app:
            source = path_string(app["source"], f"{label} source", relative=True)
        else:
            source = find_source(root, name)

        destination = path_string(
            app.get("destination", f"{config_home}/{PurePosixPath(source).name}"),
            f"{label} destination",
        )
        method = app.get("method", "symlink")

        if method not in ("symlink", "copy", "merge"):
            raise ValueError(f"{label} has an unknown deployment method: {method!r}")

        if "files" not in app:
            entries.append((source, destination, method))
            continue

        files = app["files"]

        if not isinstance(files, list) or not files:
            raise ValueError(f"{label} files must be a nonempty list of relative paths")
        if not (root / source).is_dir():
            raise ValueError(f"{label} files requires a source directory: {source}")

        for file in files:
            file = path_string(file, f"{label} file", relative=True)

            if str(PurePosixPath(file)) == ".":
                raise ValueError(
                    f"{label} file must name a path inside the source directory"
                )

            entries.append((f"{source}/{file}", f"{destination}/{file}", method))

    return entries


if __name__ == "__main__":
    try:
        entries = read_entries(Path(sys.argv[1]).resolve())
    except (OSError, TypeError, ValueError) as error:
        sys.exit(f"Error: Invalid config manifest: {error}")

    for entry in entries:
        print("|".join(entry))
