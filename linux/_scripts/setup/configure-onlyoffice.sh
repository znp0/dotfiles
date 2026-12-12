#!/usr/bin/env bash

set -euo pipefail

if [[ $# -ne 0 ]]; then
    echo "Usage: $0" >&2
    exit 2
fi

config_dir="${XDG_CONFIG_HOME:-$HOME/.config}/onlyoffice"
config_file="$config_dir/DesktopEditors.conf"

mkdir -p -- "$config_dir"
temp_file=$(mktemp -- "$config_dir/.DesktopEditors.conf.XXXXXX")
trap 'rm -f -- "$temp_file"' EXIT

if [[ -f $config_file ]]; then
    input_file=$config_file
    chmod --reference="$config_file" "$temp_file"
else
    input_file=/dev/null
fi

awk '
    /^\[.*\][[:space:]]*$/ {
        if (in_general && !written) {
            print "titlebar=system"
            written = 1
        }

        in_general = ($0 ~ /^\[General\][[:space:]]*$/)
        if (in_general) found_general = 1
    }

    in_general && /^[[:space:]]*titlebar[[:space:]]*=/ {
        if (!written) print "titlebar=system"
        written = 1
        next
    }

    { print }

    END {
        if (!found_general) print "[General]"
        if (!written) print "titlebar=system"
    }
' "$input_file" > "$temp_file"

if [[ -f $config_file ]] && cmp -s -- "$temp_file" "$config_file"; then
    echo "ONLYOFFICE system title bar already configured."
else
    mv -f -- "$temp_file" "$config_file"
    echo "Configured ONLYOFFICE system title bar."
fi
