#!/usr/bin/env bash
set -eo pipefail
export LC_ALL=C

usage() {
    cat <<'USAGE'
Usage: bash install-skills.sh [--destination PATH] [--skill NAME]... [--update] [--dry-run]

Copy tool skill folders from this repository into .agents/skills in the
current directory, or into PATH. An existing identical skill is skipped.
An existing skill with different contents stops the run before any copy,
unless --update is given, which replaces that skill folder with this
repository's version.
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
update=false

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
        --update) update=true; shift ;;
        -h|--help) usage; exit 0 ;;
        *) fail "Unknown option: $1" ;;
    esac
done

[[ -d "$source_root" && ! -L "$source_root" ]] || fail "Invalid source: $source_root"
# A Windows path such as C:/x or C:\x would otherwise be treated as relative.
if [[ "$destination" =~ ^[A-Za-z]: || "$destination" == *\\* ]]; then
    command -v cygpath >/dev/null 2>&1 || fail "Use a POSIX destination path: $destination"
    # cygpath needs a UTF-8 locale to keep non-ASCII folder names intact.
    converted="$(LC_ALL=C.UTF-8 cygpath -u -- "$destination")" && [[ -n "$converted" ]] ||
        fail "Could not convert destination: $destination"
    destination="$converted"
fi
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

is_plain_dir() {
    [[ -d "$1" && ! -L "$1" ]] || return 1
    local special
    special="$(find "$1" ! -type d ! -type f -print)" || return 1
    [[ -z "$special" ]]
}

# Never replace what could not be read: read every file before an update deletes it.
is_readable_tree() {
    find "$1" -type f -exec cat -- {} + >/dev/null 2>&1
}

# Check every selection and collision before copying any files.
actions=()
blocked=()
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
    # A target that is, or contains, this repository must never be replaced.
    case "$source_root/" in
        "$target/"*) fail "Destination would replace the folder that contains this repository: $target" ;;
    esac
    # Paths can alias one folder (bind mounts, links), so also compare device and inode
    # of the target with the source and each of its ancestors.
    if [[ -e "$target" ]]; then
        ancestor="$source_root"
        while :; do
            [[ ! "$target" -ef "$ancestor" ]] ||
                fail "Destination would replace the folder that contains this repository: $target"
            [[ "$ancestor" != / ]] || break
            ancestor="$(dirname -- "$ancestor")"
        done
    fi
    [[ -d "$source" && ! -L "$source" && -f "$source/SKILL.md" ]] || fail "Unknown skill: $name"
    special="$(find "$source" ! -type d ! -type f -print)" || fail "Could not read: $source"
    [[ -z "$special" ]] || fail "Source contains a link or special file: $source"
    if [[ ! -e "$target" && ! -L "$target" ]]; then
        actions+=(copy)
        continue
    fi
    if ! is_plain_dir "$target"; then
        # Links, files and special entries are never replaced, even with --update.
        actions+=(blocked)
        blocked+=("Not a plain skill folder: $target")
        continue
    fi
    compared=0
    diff -qr "$source" "$target" >/dev/null 2>&1 || compared=$?
    if (( compared == 0 )); then
        actions+=(skip)
    elif (( compared != 1 )); then
        actions+=(blocked)
        blocked+=("Could not compare the existing folder: $target")
    elif "$update" && ! is_readable_tree "$target"; then
        actions+=(blocked)
        blocked+=("Could not read every file in the existing folder: $target")
    elif "$update"; then
        actions+=(update)
    else
        actions+=(blocked)
        blocked+=("Existing destination differs: $target")
    fi
done

if (( ${#blocked[@]} > 0 )); then
    printf '%s\n' "${blocked[@]}" >&2
    "$update" || fail "No skills were copied. Rerun with --update to replace differing skill folders."
    fail "No skills were copied."
fi

for index in "${!selected[@]}"; do
    name="${selected[index]}"
    action="${actions[index]}"
    source="$source_root/$name"
    target="${destination%/}/$name"
    case "$action" in
        skip)
            is_plain_dir "$target" && diff -qr "$source" "$target" >/dev/null ||
                fail "Destination changed during copy: $target"
            printf 'Skip (identical): %s\n' "$target"
            continue
            ;;
        update)
            is_plain_dir "$target" || fail "Destination changed during copy: $target"
            if "$dry_run"; then
                printf 'Would update: %s\n' "$target"
                continue
            fi
            # Build the new version beside the old one, then swap the folders.
            stage="$(mktemp -d "${destination%/}/.skill-stage-XXXXXX")" ||
                fail "Could not create a staging folder in: $destination"
            cp -R "$source/." "$stage/" && diff -qr "$source" "$stage" >/dev/null ||
                fail "Copy failed for $name. Staging folder: $stage"
            old="${destination%/}/.skill-old-$name-$$"
            [[ ! -e "$old" && ! -L "$old" ]] || fail "Backup path already exists: $old"
            if ! mv "$target" "$old"; then
                rm -rf "$stage"
                fail "Update failed for $name. The old version was left in place: $target"
            fi
            # If the source vanished with the old folder, that folder held this repository,
            # perhaps through a link. Put it back before anything is deleted.
            if [[ ! -d "$source" ]]; then
                mv "$old" "$target" || fail "The destination held this repository. Move it back from: $old"
                rm -rf "$stage"
                fail "Destination would replace the folder that contains this repository: $target"
            fi
            # mv into an existing folder would nest, so never move onto a path that reappeared.
            if [[ -e "$target" || -L "$target" ]]; then
                fail "Destination changed during update: $target. Old version: $old. New version: $stage"
            fi
            if ! mv "$stage" "$target"; then
                if [[ ! -e "$target" && ! -L "$target" ]] && mv "$old" "$target"; then
                    rm -rf "$stage"
                    fail "Update failed for $name. The old version was restored."
                fi
                fail "Update failed for $name. Old version: $old. New version: $stage"
            fi
            diff -qr "$source" "$target" >/dev/null ||
                fail "Copied contents differ: $target. Old version: $old"
            rm -rf "$old" || printf 'Could not remove the old version: %s\n' "$old" >&2
            printf 'Updated: %s\n' "$target"
            continue
            ;;
    esac
    [[ ! -e "$target" && ! -L "$target" ]] || fail "Destination changed during copy: $target"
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
