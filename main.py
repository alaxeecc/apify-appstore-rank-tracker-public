# -*- coding: utf-8 -*-
"""App Store Keyword Rank Tracker — Apify Actor entry point."""
from __future__ import annotations

import asyncio

from apify import Actor

from src.appstore import make_session, rank_matrix

MAX_ROWS_DEFAULT = 2000


async def main() -> None:
    async with Actor:
        actor_input = await Actor.get_input() or {}

        keywords = [k for k in (actor_input.get("keywords") or []) if str(k).strip()]
        countries = [c for c in (actor_input.get("countries") or ["us"]) if str(c).strip()]
        top_n = int(actor_input.get("topN") or 50)
        tracked = [str(a).strip() for a in (actor_input.get("appIds") or []) if str(a).strip()]
        include_description = bool(actor_input.get("includeDescription", False))
        max_rows = int(actor_input.get("maxRows") or MAX_ROWS_DEFAULT)

        if not keywords:
            Actor.log.warning("No keywords provided — nothing to do.")
            await Actor.set_status_message("No keywords provided")
            return

        top_n = max(1, min(top_n, 200))
        tracked_ids = set(tracked) if tracked else None

        Actor.log.info(f"{len(keywords)} keyword(s) × {len(countries)} country(ies), top {top_n}")

        session = make_session()
        rows = await asyncio.to_thread(
            rank_matrix, session, keywords, countries, top_n, tracked_ids, include_description, 3.0, None
        )

        if len(rows) > max_rows:
            Actor.log.warning(f"Truncating {len(rows)} rows to maxRows={max_rows}")
            rows = rows[:max_rows]

        charged = 0
        for row in rows:
            await Actor.push_data(row)
            try:
                await Actor.charge(event_name="result-row")
                charged += 1
            except Exception as e:
                Actor.log.debug(f"charge skipped: {e}")

        msg = f"Saved {len(rows)} rows ({charged} charged) for {len(keywords)} keywords × {len(countries)} countries"
        Actor.log.info(msg)
        await Actor.set_status_message(msg)


if __name__ == "__main__":
    asyncio.run(main())
