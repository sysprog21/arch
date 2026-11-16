#!/usr/bin/env bash
# Mirror pages from the CSIE wiki data repo into Jekyll pages.
# Sync and deploy main through GitHub Actions (requires authenticated gh).
# --update-only mirrors locally without publishing.
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"

usage() {
    echo "Usage: $0 [--update-only]" >&2
    exit 1
}

publish() {
    if ! command -v gh >/dev/null 2>&1; then
        echo 'Install GitHub CLI and run gh auth login before publishing.' >&2
        return 1
    fi
    # The workflow performs the sync; avoid downloading the same pages locally.
    if ! gh workflow run pages.yml --ref main; then
        echo 'Could not confirm deployment. Check GitHub Actions before retrying; verify gh authentication and workflow access.' >&2
        return 1
    fi
    echo 'Sync and Pages deployment queued for main; local changes are not published.'
    echo 'View page changes in the sync step of the GitHub Actions run above.'
}

[[ $# -le 1 ]] || usage
case ${1:-} in
    '') publish; exit ;;
    --update-only) ;;
    *) usage ;;
esac

RAW=https://raw.githubusercontent.com/NCKUCSIE-Wiki/csiewiki-wikidata/refs/heads/main
WIKI=https://wiki.csie.ncku.edu.tw
INTRO='https://docs.google.com/presentation/d/1RwBZQDAgg0DRADH1lk06y4LEMcB1d_uYni_g2hK9mEA/edit?usp=sharing'

staging=$(mktemp -d .sync.XXXXXX)
trap 'rm -rf "$staging"' EXIT

# Download and validate both pages before replacing either existing page.
mirror() {
    local wiki_path=$1 output=$2 permalink=$3

    echo "Fetching $wiki_path.page"
    curl -fsSL --retry 3 --retry-connrefused --retry-max-time 120 \
        --connect-timeout 15 --max-time 120 "$RAW/$wiki_path.page" |
    # The wiki closes its front matter with "..."; Jekyll insists on "---".
    awk -v source="$wiki_path.page" -v wiki="/$wiki_path" -v link="$permalink" '
        NR == 1 && $0 != "---" {
            print source ": missing YAML front-matter opener" > "/dev/stderr"
            exit 1
        }
        NR > 1 && !done && /^\.\.\.$/ {
            print "layout: default"
            print "permalink: " link
            print "wiki: " wiki
            print "---"
            done = 1
            next
        }
        { print }
        END {
            if (!done) {
                print source ": missing YAML front-matter terminator" > "/dev/stderr"
                exit 1
            }
        }' |
    sed \
        -e "s#\(\[Course Introduction\](\)[^)]*#\1$INTRO#" \
        -e 's#](/User/jserv)#]({{ site.baseurl }}/User/jserv)#g' \
        -e 's#](/arch/schedule)#]({{ site.baseurl }}/)#g' \
        -e "s#\](/#]($WIKI/#g" \
        -e 's#\$\\to\$#\&rarr;#g' \
        > "$staging/$output"
}

install_page() {
    local output=$1 previous=$1 status
    if [[ -f $output ]] && cmp -s "$output" "$staging/$output"; then
        echo "Unchanged: $output"
        return
    fi
    [[ -f $output ]] || previous=/dev/null
    if diff -u --label "$output (previous)" --label "$output (updated)" \
        "$previous" "$staging/$output"; then
        :
    else
        status=$?
        [[ $status -eq 1 ]] || return "$status"
    fi
    chmod 644 "$staging/$output"
    mv "$staging/$output" "$output"
}

mkdir -p "$staging/User"
mirror arch/schedule index.md /
mirror User/jserv User/jserv.md /User/jserv/
mkdir -p User
install_page index.md
install_page User/jserv.md
