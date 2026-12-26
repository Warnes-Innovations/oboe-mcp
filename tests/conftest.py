# Copyright (C) 2026 Gregory R. Warnes
# SPDX-License-Identifier: AGPL-3.0-or-later
#
# This file is part of Oboe MCP.
# For commercial licensing, contact greg@warnes-innovations.com

import pytest


@pytest.fixture(autouse=True)
def _no_inherited_sessions_dir(monkeypatch):
    """Keep a developer's OBOE_SESSIONS_DIR from redirecting test sessions."""
    monkeypatch.delenv("OBOE_SESSIONS_DIR", raising=False)
