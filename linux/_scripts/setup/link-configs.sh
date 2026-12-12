#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
DOTFILES_ROOT="$(realpath -- "$SCRIPT_DIR/../../..")"
CONFIG_HOME="${XDG_CONFIG_HOME:-$HOME/.config}"

source "$SCRIPT_DIR/_deploy.sh"

usage() {
    echo "Usage: dot sync-config [app_or_source_path ...]"
    echo "       dot sync-config --list"
    echo "Without arguments, deploys all configs in linux/configs.toml."
    echo "Examples: dot sync-config bat; dot sync-config kitty zed; dot sync-config linux/zsh/home"
}

LIST_ONLY=false
if [[ $# -eq 1 ]]; then
    case "$1" in
        -h|--help) usage; exit 0 ;;
        --list) LIST_ONLY=true; shift ;;
    esac
fi

for selector in "$@"; do
    if [[ -z $selector || $selector == -* ]]; then
        usage >&2
        exit 2
    fi
done

# Validate every entry before deploying any config.
manifest_entries=$(python3 "$SCRIPT_DIR/_read-configs.py" "$SCRIPT_DIR/../../configs.toml")
sources=() destinations=() methods=() entries=() app_names=()

while IFS='|' read -r source_path destination method extra || [[ -n $source_path ]]; do
    [[ $source_path =~ ^[[:space:]]*(#|$) ]] && continue

    entry=$source_path
    app_name=${source_path#*/}
    app_name=${app_name%%/*}
    method=${method:-symlink}
    source_path="$DOTFILES_ROOT/$source_path"
    if [[ ! -e $source_path || -n $extra ]]; then
        echo "Error: Invalid config source or manifest entry: $source_path" >&2
        exit 1
    fi
    source_path=$(realpath -- "$source_path")

    if [[ -z $destination ]]; then
        destination="$CONFIG_HOME/$(basename -- "$source_path")"
    elif [[ $destination == '~/'* ]]; then
        destination="$HOME/${destination:2}"
    fi

    if [[ $destination != /* ]]; then
        echo "Error: Config destination must be absolute: $destination" >&2
        exit 1
    fi

    # Normalize dot segments and the parent without following the final symlink.
    destination=$(realpath -ms -- "$destination")
    if [[ $destination == / ]]; then
        echo "Error: Refusing unsafe config destination: $destination" >&2
        exit 1
    fi

    destination="$(realpath -m -- "$(dirname -- "$destination")")/$(basename -- "$destination")"
    if [[ $destination == "$HOME" ||
          $DOTFILES_ROOT == "$destination" || $DOTFILES_ROOT == "$destination/"* ||
          $destination == "$DOTFILES_ROOT/"* || $HOME == "$destination/"* ]]; then
        echo "Error: Refusing unsafe config destination: $destination" >&2
        exit 1
    fi

    case "$method" in
        symlink|copy) ;;
        merge)
            if [[ ! -d $source_path || -L $destination ]]; then
                echo "Error: Merge requires a source directory and a destination without a symlink: $destination" >&2
                exit 1
            fi ;;
        *) echo "Error: Unknown deployment method: $method" >&2; exit 1 ;;
    esac

    for previous in "${destinations[@]}"; do
        if [[ $destination == "$previous" || $destination == "$previous/"* || $previous == "$destination/"* ]]; then
            echo "Error: Overlapping config destinations: $previous and $destination" >&2
            exit 1
        fi
    done

    sources+=("$source_path") destinations+=("$destination") methods+=("$method")
    entries+=("$entry") app_names+=("$app_name")
done <<< "$manifest_entries"

if [[ $LIST_ONLY == true ]]; then
    printf '%s\n' "${app_names[@]}" | sort -u
    exit 0
fi

# Resolve every selector before deploying, so a typo cannot cause a partial sync.
selected=()
if [[ $# -eq 0 ]]; then
    selected=("${!sources[@]}")
else
    for selector in "$@"; do
        matched=false
        for index in "${!sources[@]}"; do
            if [[ $selector == "${app_names[index]}" || $selector == "${entries[index]}" ]]; then
                selected[index]=$index
                matched=true
            fi
        done

        if [[ $matched == false ]]; then
            echo "Error: Unknown config '$selector'. Run dot sync-config --list to list apps." >&2
            exit 2
        fi
    done
fi

for index in "${selected[@]}"; do
    destination=${destinations[index]}
    DEPLOY_PRIVILEGED=false

    case "$destination" in
        /etc/*|/usr/*|/boot/*|/var/*) DEPLOY_PRIVILEGED=true ;;
    esac

    if [[ ${methods[index]} == symlink ]]; then
        deploy_link "${sources[index]}" "$destination"
    else
        deploy_copy "${sources[index]}" "$destination" "${methods[index]}"
    fi
done
