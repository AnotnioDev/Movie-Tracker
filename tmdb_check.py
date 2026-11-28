"""Inspect demo/live data without putting credentials in a browser address."""
import argparse
import json
import os
import tmdb
from settings import data_mode

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Check the real service")
    parser.add_argument("--json", action="store_true", help="Print response data only")
    args = parser.parse_args(argv)
    if args.live:
        os.environ["TMDB_MODE"] = "live"
    try:
        data = tmdb._get("/search/movie", query="alien", include_adult=False)
    except tmdb.TmdbError as exc:
        print("Check failed:", exc)
        return 1
    if args.json:
        print(json.dumps(data, indent=2, ensure_ascii=False))
    else:
        print(f"{data_mode().upper()} check OK. Results for 'alien':")
        for item in data["results"][:5]:
            print(" -", item["title"])
        if not data["results"]:
            print("No results were returned. This is a successful empty response.")
        if data_mode() == "demo":
            print("Local fixture only. No network request or credential was checked.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
