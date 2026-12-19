#!/usr/bin/env bash
# Copyright (C) 2026 Gregory R. Warnes
# SPDX-License-Identifier: AGPL-3.0-or-later
#
# This file is part of Oboe MCP.
# For commercial licensing, contact greg@warnes-innovations.com

# Regenerate uv.lock against whatever package index uv is configured to use.
#
# uv resolves the index from (in priority order): command-line flags, UV_*
# environment variables, project-level pyproject.toml/uv.toml, user-level
# ~/.config/uv/uv.toml, system-level /etc/uv/uv.toml, or the default PyPI.
#
# On a machine whose user-level uv config points at an internal package
# mirror, this produces a lock file with internal registry URLs. On a machine
# with no override, it produces a standard PyPI lock.
#
# The script itself is environment-agnostic: it contains no index URL, no
# hostname, and no UV_* export. It just runs `uv lock` and reports which
# registry the first resolved package came from.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

if ! command -v uv >/dev/null 2>&1; then
    echo "error: 'uv' is required but not found on PATH" >&2
    exit 1
fi

cd "$REPO_ROOT"

echo "Regenerating uv.lock..."
uv lock

# Report which registry the first resolved package came from, so the user can
# confirm whether they got their internal index or public PyPI.
registry="$(grep -m1 'source = { registry' uv.lock | sed 's/.*registry = "\([^"]*\)".*/\1/' || true)"
if [ -n "$registry" ]; then
    echo "Lock file resolves against: $registry"
else
    echo "Lock file regenerated (could not parse registry URL)."
fi
