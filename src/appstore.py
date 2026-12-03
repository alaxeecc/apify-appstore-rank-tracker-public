# -*- coding: utf-8 -*-
"""App Store 关键词排名 —— 核心逻辑（不依赖 Apify SDK，方便本机测试）。

数据源：Apple 官方 iTunes Search API（公开、免 key、免登录）
  https://itunes.apple.com/search?term=<kw>&country=<cc>&entity=software&limit=<n>
  https://itunes.apple.com/lookup?id=<appId>&country=<cc>
官方限流约 20 次/分钟，这里默认每请求间隔 3 秒，遇 403/429 退避重试。
"""
from __future__ import annotations

import time
from typing import Any, Dict, Iterable, List, Optional

import requests

SEARCH_URL = "https://itunes.apple.com/search"
LOOKUP_URL = "https://itunes.apple.com/lookup"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json",
}


def make_session() -> requests.Session:
    s = requests.Session()
    s.headers.update(HEADERS)
    return s


def _get_json(session: requests.Session, url: str, params: Dict[str, Any],
              retries: int = 4, base_sleep: float = 4.0) -> Optional[Dict[str, Any]]:
    """带退避的 GET。200 返回 json；404 返回 None；403/429/5xx 退避重试；最终失败抛异常。"""
    last_err = None
    for attempt in range(retries):
        try:
            r = session.get(url, params=params, timeout=30)
        except requests.RequestException as e:
            last_err = e
            time.sleep(base_sleep * (attempt + 1))
            continue
        if r.status_code == 200:
            try:
                return r.json()
            except ValueError:
                last_err = ValueError("non-json response")
                time.sleep(base_sleep * (attempt + 1))
                continue
        if r.status_code == 404:
            return None
        if r.status_code in (403, 429) or r.status_code >= 500:
            last_err = RuntimeError(f"HTTP {r.status_code}")
            time.sleep(base_sleep * (attempt + 1))
            continue
        r.raise_for_status()
    raise RuntimeError(f"request failed after {retries} tries: {url} {params} -> {last_err}")


def search_keyword(session: requests.Session, keyword: str, country: str,
                   limit: int = 50, pause: float = 3.0) -> List[Dict[str, Any]]:
    """返回该关键词在该 storefront 的搜索排名结果（顺序即排名）。"""
    params = {
        "term": keyword,
        "country": country.lower(),
        "entity": "software",
        "media": "software",
        "limit": max(1, min(int(limit), 200)),
    }
    data = _get_json(session, SEARCH_URL, params)
    time.sleep(pause)
    if not data:
        return []
    return data.get("results") or []


def lookup_apps(session: requests.Session, app_ids: Iterable[str], country: str,
                pause: float = 3.0) -> List[Dict[str, Any]]:
    ids = [str(a).strip() for a in app_ids if str(a).strip()]
    if not ids:
        return []
    data = _get_json(session, LOOKUP_URL, {"id": ",".join(ids), "country": country.lower()})
    time.sleep(pause)
    return (data or {}).get("results") or []


def _num(v: Any) -> Optional[float]:
    try:
        if v is None:
            return None
        return float(v)
    except (TypeError, ValueError):
        return None


def build_row(app: Dict[str, Any], keyword: str, country: str, rank: int,
              tracked_ids: Optional[set] = None, include_description: bool = False) -> Dict[str, Any]:
    app_id = str(app.get("trackId") or "")
    row: Dict[str, Any] = {
        "keyword": keyword,
        "country": country.lower(),
        "rank": rank,
        "appId": app_id,
        "name": app.get("trackName"),
        "bundleId": app.get("bundleId"),
        "developer": app.get("sellerName") or app.get("artistName"),
        "developerId": str(app.get("artistId") or ""),
        "genre": app.get("primaryGenreName"),
        "genres": app.get("genres"),
        "price": _num(app.get("price")),
        "priceLabel": app.get("formattedPrice"),
        "averageRating": _num(app.get("averageUserRating")),
        "ratingCount": app.get("userRatingCount"),
        "currentVersionRatingCount": app.get("userRatingCountForCurrentVersion"),
        "version": app.get("version"),
        "releasedAt": app.get("releaseDate"),
        "updatedAt": app.get("currentVersionReleaseDate"),
        "minimumOsVersion": app.get("minimumOsVersion"),
        "contentRating": app.get("contentAdvisoryRating"),
        "url": app.get("trackViewUrl"),
        "iconUrl": app.get("artworkUrl512") or app.get("artworkUrl100"),
        "screenshotCount": len(app.get("screenshotUrls") or []),
        "languages": app.get("languageCodesISO2A"),
        "isTracked": bool(tracked_ids and app_id in tracked_ids),
        "scrapedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    if include_description:
        row["description"] = app.get("description")
    return row


def rank_matrix(session: requests.Session, keywords: List[str], countries: List[str],
                top_n: int = 50, tracked_ids: Optional[set] = None,
                include_description: bool = False, pause: float = 3.0,
                on_row=None) -> List[Dict[str, Any]]:
    """关键词 × 国家 矩阵，返回全部行；on_row 回调用于逐条推送（Apify 计费）。"""
    rows: List[Dict[str, Any]] = []
    for kw in keywords:
        kw = (kw or "").strip()
        if not kw:
            continue
        for cc in countries:
            cc = (cc or "").strip().lower()
            if not cc:
                continue
            results = search_keyword(session, kw, cc, limit=top_n, pause=pause)
            for i, app in enumerate(results, start=1):
                row = build_row(app, kw, cc, i, tracked_ids, include_description)
                rows.append(row)
                if on_row:
                    on_row(row)
    return rows
