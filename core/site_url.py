"""The public website address, for links the bot posts."""

from __future__ import annotations

import os

# FRONTEND_URL is the CORS list, so it can hold several origins. The first is the site.
SITE_URL = (
    os.getenv("FRONTEND_URL", "https://ironfoundry.cc")
    .split(",")[0]
    .strip()
    .rstrip("/")
)
