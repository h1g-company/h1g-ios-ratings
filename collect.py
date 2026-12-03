import json, time, urllib.request, urllib.parse
from datetime import datetime, timezone
from pathlib import Path

def get(url):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent":"H1G-Ratings/1.0"}), timeout=30) as r:
                return json.load(r)
        except Exception:
            if attempt == 2: raise
            time.sleep(10 * (attempt + 1))

def save(rows, errors):
    Path("output").mkdir(exist_ok=True)
    Path("output/latest.json").write_text(json.dumps({"updated_at":datetime.now(timezone.utc).isoformat(),"games":rows,"errors":errors},ensure_ascii=False,indent=2),encoding="utf-8")
    print(f"Collected {len(rows)} wiki entries; {len(errors)} errors")
    if not rows: raise SystemExit(1)

source=get("https://raw.githubusercontent.com/h1g-company/h1g-ios-salesrank/main/mapping.json")
rows, errors = {}, {}
for appid, wikis in source.items():
    try:
        q=get("https://itunes.apple.com/lookup?"+urllib.parse.urlencode({"id":appid,"country":"jp","entity":"software"}))
        matches=[x for x in q.get("results",[]) if str(x.get("trackId"))==appid]
        if not matches: raise ValueError("Not found in JP store")
        s=matches[0]
        count=s.get("userRatingCount")
        for count_key, rating_key in [("userRatingCount","averageUserRating"),("userRatingCountForCurrentVersion","averageUserRatingForCurrentVersion")]:
            number, rating = s.get(count_key), s.get(rating_key)
            if number is not None and (not isinstance(number,int) or number < 0):
                raise ValueError("Invalid rating count")
            if number and (not isinstance(rating,(int,float)) or not 0 <= rating <= 5):
                raise ValueError("Invalid average rating")
        item={"appid":int(appid),"country":"jp","rating":s.get("averageUserRating") if count else None,"count":count,"current_rating":s.get("averageUserRatingForCurrentVersion") if s.get("userRatingCountForCurrentVersion") else None,"current_count":s.get("userRatingCountForCurrentVersion"),"version":s.get("version")}
        for wiki in ([wikis] if isinstance(wikis,str) else wikis):
            rows.setdefault(wiki,[]).append(item)
    except Exception as e:
        errors[appid]=str(e)
        print(f'ERROR {appid}: {e}', flush=True)
    time.sleep(4)
save(rows,errors)
