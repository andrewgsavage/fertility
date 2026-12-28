"""Google Trends search interest in height (cosmetic limb-lengthening) surgery, monthly since 2004.

Each request is scaled by Trends so its largest monthly value is 100, as a share of all searches in
that place, so levels are comparable within a request but not between places.

Requests: `terms` compares single phrases; `combined` is their union; `benchmark` puts the union
beside rhinoplasty, for scale.

Responses are cached in data/google_trends/height_surgery/; delete a file to refetch it.
Output: analysis/google_trends/outputs/height_surgery.csv (place, request, month, term, value, partial).
"""

import json
import time

import pandas as pd
import requests

from common.paths import data_dir, outputs_dir

CACHE = data_dir("google_trends") / "height_surgery"
OUTPUT = outputs_dir("google_trends") / "height_surgery.csv"
TIME = "2004-01-01 2026-12-27"
UNION = "limb lengthening + leg lengthening + height surgery + height increase surgery"
REQUESTS = {
    "terms": ["limb lengthening", "leg lengthening", "height surgery", "height increase surgery"],
    "combined": [UNION],
    "benchmark": [UNION, "rhinoplasty"],
}
KOREAN = {"korean": ["키크는수술 + 키 크는 수술 + 사지연장술"]}
PLACES = {"": "Worldwide", "US": "United States", "GB": "United Kingdom", "CA": "Canada",
          "AU": "Australia", "IN": "India", "KR": "South Korea"}


def strip(text):
    return json.loads(text[text.index("{"):])


def fetch(session, geo, terms):
    req = {"comparisonItem": [{"keyword": t, "geo": geo, "time": TIME} for t in terms],
           "category": 0, "property": ""}
    r = session.get("https://trends.google.com/trends/api/explore",
                    params={"hl": "en-US", "tz": 0, "req": json.dumps(req)}, timeout=60)
    r.raise_for_status()
    widget = next(w for w in strip(r.text)["widgets"] if w["id"] == "TIMESERIES")
    r = session.get("https://trends.google.com/trends/api/widgetdata/multiline",
                    params={"hl": "en-US", "tz": 0, "req": json.dumps(widget["request"]),
                            "token": widget["token"]}, timeout=60)
    r.raise_for_status()
    return strip(r.text)["default"]["timelineData"]


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    session.headers["User-Agent"] = "Mozilla/5.0"
    session.get("https://trends.google.com/trends/?geo=US", timeout=60)  # sets the NID cookie
    rows = []
    for geo, place in PLACES.items():
        for name, terms in (KOREAN if geo == "KR" else REQUESTS).items():
            path = CACHE / f"{geo or 'world'}_{name}.json"
            if not path.exists():
                for attempt in range(3):
                    try:
                        path.write_text(json.dumps(fetch(session, geo, terms)), encoding="utf-8")
                        break
                    except requests.HTTPError as e:
                        print(f"{path.stem}: HTTP {e.response.status_code}")
                        time.sleep(20 * (attempt + 1))
                else:
                    continue
                time.sleep(3)
            for p in json.loads(path.read_text(encoding="utf-8")):
                month = pd.Timestamp(int(p["time"]), unit="s").strftime("%Y-%m")
                for term, v in zip(terms, p["value"]):
                    rows.append({"place": place, "request": name, "month": month,
                                 "term": "height surgery terms" if term == UNION else term,
                                 "value": v, "partial": p.get("isPartial", False)})
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(OUTPUT, index=False, encoding="utf-8")
    print(f"wrote {OUTPUT}: {len(rows)} rows")


if __name__ == "__main__":
    main()
