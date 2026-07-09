import os
import time
import pandas as pd
import requests

INPUT_CSV = "imdb_top_1000_combined(1).csv"
OUTPUT_CSV = "imdb_top_1000_completed.csv"

TMDB_API_KEY = os.getenv("TMDB_API_KEY")

if not TMDB_API_KEY:
    raise ValueError(
        "Missing TMDB_API_KEY. Set it first:\n"
        "Windows PowerShell: $env:TMDB_API_KEY='your_key_here'\n"
        "macOS/Linux: export TMDB_API_KEY='your_key_here'"
    )

SEARCH_URL = "https://api.themoviedb.org/3/search/movie"
DETAILS_URL = "https://api.themoviedb.org/3/movie/{movie_id}"


def is_missing(value):
    return pd.isna(value) or str(value).strip() == ""


def clean_year(value):
    try:
        return int(str(value).strip())
    except Exception:
        return None


def search_movie(title, year=None):
    params = {
        "api_key": TMDB_API_KEY,
        "query": title,
        "include_adult": "false"
    }

    if year:
        params["year"] = year

    response = requests.get(SEARCH_URL, params=params, timeout=15)
    response.raise_for_status()

    results = response.json().get("results", [])
    if not results:
        return None

    return results[0]


def get_movie_details(movie_id):
    params = {
        "api_key": TMDB_API_KEY
    }

    response = requests.get(DETAILS_URL.format(movie_id=movie_id), params=params, timeout=15)
    response.raise_for_status()

    return response.json()


def fill_row(row):
    title = row["Series_Title"]
    year = clean_year(row.get("Released_Year"))

    needs_fill = any(
        is_missing(row.get(col))
        for col in ["budget_x", "revenue", "country", "language"]
    )

    if not needs_fill:
        return row

    match = search_movie(title, year)

    # Fallback: try without year if year-specific search fails
    if match is None and year:
        match = search_movie(title)

    if match is None:
        print(f"No TMDb match found: {title} ({year})")
        return row

    details = get_movie_details(match["id"])

    if is_missing(row.get("budget_x")):
        budget = details.get("budget")
        if budget and budget > 0:
            row["budget_x"] = budget

    if is_missing(row.get("revenue")):
        revenue = details.get("revenue")
        if revenue and revenue > 0:
            row["revenue"] = revenue

    if is_missing(row.get("country")):
        countries = details.get("production_countries", [])
        country_names = [c.get("name") for c in countries if c.get("name")]
        if country_names:
            row["country"] = ", ".join(country_names)

    if is_missing(row.get("language")):
        language = details.get("original_language")
        if language:
            row["language"] = language

    print(f"Filled: {title} ({year})")
    return row


def main():
    df = pd.read_csv(INPUT_CSV)

    required_columns = [
        "Series_Title",
        "Released_Year",
        "budget_x",
        "revenue",
        "country",
        "language"
    ]

    missing_columns = [col for col in required_columns if col not in df.columns]
    if missing_columns:
        raise ValueError(f"Missing required columns: {missing_columns}")

    before_missing = df[["budget_x", "revenue", "country", "language"]].isna().sum()
    print("Missing values before:")
    print(before_missing)

    filled_rows = []

    for _, row in df.iterrows():
        try:
            filled_rows.append(fill_row(row))
            time.sleep(0.25)
        except Exception as e:
            print(f"Error processing {row.get('Series_Title')}: {e}")
            filled_rows.append(row)

    completed = pd.DataFrame(filled_rows)

    after_missing = completed[["budget_x", "revenue", "country", "language"]].isna().sum()
    print("\nMissing values after:")
    print(after_missing)

    completed.to_csv(OUTPUT_CSV, index=False)
    print(f"\nSaved completed dataset to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()