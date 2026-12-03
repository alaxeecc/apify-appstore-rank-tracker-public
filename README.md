# App Store Keyword Rank Tracker

Track where apps rank in App Store search — for any keyword, in any storefront, in one run.

Give it a list of keywords and a list of storefronts. It returns **one row per keyword × country × ranking position**, so you can see the whole search result page, not just one app.

Built on Apple's official iTunes Search API: no login, no cookies, no captcha, no proxy needed. Runs in seconds and doesn't break when Apple redesigns a page.

## What you get

For every row:

| Field | Example |
|---|---|
| `keyword` | `meditation app` |
| `country` | `us` |
| `rank` | `3` |
| `appId` | `571800810` |
| `name` | `Calm` |
| `developer` | `Calm.com, Inc.` |
| `averageRating` / `ratingCount` | `4.77` / `1997734` |
| `price` / `priceLabel` | `0` / `Free` |
| `genre`, `version`, `releasedAt`, `updatedAt` | |
| `url`, `iconUrl`, `screenshotCount`, `languages` | |
| `isTracked` | `true` if the app is one of your `appIds` |

## Typical uses

- **ASO tracking** — see your rank for a keyword in 10 countries in one run, and watch it change day by day
- **Competitor research** — who sits above you for each keyword, with rating counts and price
- **Market entry** — compare how crowded a keyword is in `us` vs `de` vs `jp` before localizing
- **App ideas** — pull the top apps for a niche keyword and check their review volume

## Input example

```json
{
  "keywords": ["meditation app", "habit tracker", "sleep sounds"],
  "countries": ["us", "gb", "de", "jp"],
  "topN": 50,
  "appIds": ["571800810"]
}
```

That is 3 keywords × 4 storefronts = 12 searches, up to 600 rows.

## Output example

```json
{
  "keyword": "meditation app",
  "country": "us",
  "rank": 3,
  "appId": "571800810",
  "name": "Calm",
  "developer": "Calm.com, Inc.",
  "genre": "Health & Fitness",
  "price": 0,
  "priceLabel": "Free",
  "averageRating": 4.77161,
  "ratingCount": 1997734,
  "version": "6.40",
  "url": "https://apps.apple.com/us/app/calm/id571800810",
  "iconUrl": "https://.../512x512bb.jpg",
  "isTracked": true,
  "scrapedAt": "2026-12-02T01:23:45Z"
}
```

## Good to know

- **How deep the ranking goes.** Apple returns roughly 15–50 results per search (it caps at 200). If an app isn't in the returned results, it's outside the visible ranking for that keyword — the actor won't invent a position.
- **Rate limits.** Apple allows about 20 requests per minute. The actor paces itself (3 s between searches), so a 3 × 4 matrix takes ~40 s.
- **Storefronts.** Any two-letter code Apple supports: `us`, `gb`, `de`, `fr`, `jp`, `cn`, `br`, `in`, `kr`, `ru`, `au`, `ca`, …
- **Cost control.** `maxRows` stops a run at a fixed number of rows, so a large matrix can't run away with your budget.
- **Freshness.** Every run hits Apple live. No cached or stale rankings.

## Pricing

Pay per result row — you're only charged for rows actually saved to the dataset. A 12-search matrix with 50 results each costs about 600 rows.
