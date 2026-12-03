#!/usr/bin/env bash
set -eo pipefail
export LC_ALL=C

usage() {
    cat <<'USAGE'
Usage: bash install-skills.sh [--destination PATH] [--skill NAME]... [--dry-run]

Copy tool skill folders from this repository into .agents/skills in the
current directory, or into PATH. An existing identical skill is skipped.
USAGE
}

fail() {
    printf '%s\n' "$*" >&2
    exit 1
}

source_root="$(cd -P -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/skills"
destination="$PWD/.agents/skills"
requested=()
dry_run=false

while (( $# > 0 )); do
    case "$1" in
        --destination)
            (( $# > 1 )) && [[ -n "$2" && "$2" != --* ]] || fail "Missing destination path."
            destination="$2"
            shift 2
            ;;
        --skill)
            (( $# > 1 )) && [[ -n "$2" && "$2" != --* ]] || fail "Missing skill name."
            requested+=("$2")
            shift 2
            ;;
        --dry-run) dry_run=true; shift ;;
        -h|--help) usage; exit 0 ;;
        *) fail "Unknown option: $1" ;;
    esac
done

[[ -d "$source_root" && ! -L "$source_root" ]] || fail "Invalid source: $source_root"
[[ "$destination" == /* ]] || destination="$PWD/$destination"
while [[ "$destination" != / && "$destination" == */ ]]; do destination="${destination%/}"; done
[[ ! -L "$destination" ]] || fail "Linked destination: $destination"

# Resolve existing ancestors and normalize the missing suffix without writes.
parent="$destination"
suffix=()
while [[ ! -d "$parent" ]]; do
    [[ ! -e "$parent" && ! -L "$parent" ]] || fail "Destination is not a directory: $parent"
    suffix+=("$(basename -- "$parent")")
    parent="$(dirname -- "$parent")"
done
destination="$(cd -P -- "$parent" && pwd)"
for (( index=${#suffix[@]}-1; index>=0; index-- )); do
    part="${suffix[index]}"
    case "$part" in
        .) ;;
        ..) destination="$(dirname -- "$destination")" ;;
        *) destination="${destination%/}/$part" ;;
    esac
done
case "$destination/" in
    "$source_root/"*) fail "Destination must be outside the source skills directory: $destination" ;;
esac

selected=()
if (( ${#requested[@]} == 0 )); then
    shopt -s nullglob
    for source in "$source_root"/*/; do
        source="${source%/}"
        requested+=("${source##*/}")
    done
fi
(( ${#requested[@]} > 0 )) || fail "No skills selected."

# Check every selection and collision before copying any files.
for name in "${requested[@]}"; do
    [[ "$name" =~ ^[a-z0-9]+(-[a-z0-9]+)*$ ]] || fail "Invalid skill name: $name"
    duplicate=false
    for prior in "${selected[@]}"; do
        if [[ "$name" == "$prior" ]]; then duplicate=true; break; fi
    done
    "$duplicate" && continue
    selected+=("$name")

    source="$source_root/$name"
    target="${destination%/}/$name"
    [[ -d "$source" && ! -L "$source" && -f "$source/SKILL.md" ]] || fail "Unknown skill: $name"
    special="$(find "$source" ! -type d ! -type f -print)" || fail "Could not read: $source"
    [[ -z "$special" ]] || fail "Source contains a link or special file: $source"
    if [[ -e "$target" || -L "$target" ]]; then
        [[ -d "$target" && ! -L "$target" ]] || fail "Existing destination differs: $target"
        special="$(find "$target" ! -type d ! -type f -print)" || fail "Could not read: $target"
        [[ -z "$special" ]] || fail "Destination contains a link or special file: $target"
        diff -qr "$source" "$target" >/dev/null || fail "Existing destination differs: $target"
    fi
done

for name in "${selected[@]}"; do
    source="$source_root/$name"
    target="${destination%/}/$name"
    if [[ -e "$target" || -L "$target" ]]; then
        if [[ -d "$target" && ! -L "$target" ]] && diff -qr "$source" "$target" >/dev/null; then
            printf 'Skip (identical): %s\n' "$target"
            continue
        fi
        fail "Destination changed during copy: $target"
    fi
    if "$dry_run"; then
        printf 'Would copy: %s\n' "$target"
        continue
    fi

    mkdir -p "$destination"
    mkdir "$target" || fail "Could not reserve destination: $target"
    # Publish the entry point after its references are in place.
    shopt -s dotglob nullglob
    for item in "$source"/*; do
        [[ "$item" == "$source/SKILL.md" ]] && continue
        cp -Rn "$item" "$target/" || fail "Copy failed for $name. Partial folder: $target"
    done
    (set -C; cat "$source/SKILL.md" > "$target/SKILL.md") ||
        fail "Copy failed for $name. Partial folder: $target"
    diff -qr "$source" "$target" >/dev/null || fail "Copied contents differ: $target"
    printf 'Copied: %s\n' "$target"
done
