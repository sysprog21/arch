#!/usr/bin/env bash
# Refresh the arch2026-progs fork list; same options as homework1.sh.
export REPO=sysprog21/arch2026-progs DATA=homework2 TITLE='Update homework 2 fork list'
exec "$(dirname -- "${BASH_SOURCE[0]}")/homework1.sh" "$@"
