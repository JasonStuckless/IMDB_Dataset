import os
import time
import pandas as pd
import requests

# ==========================================================
# Configuration
# ==========================================================

INPUT_CSV = "imdb_top_1000_completed.csv"
OUTPUT_CSV = "imdb_top_1000_completed_updated.csv"

TMDB_API_KEY = os.getenv("TMDB_API_KEY")

if not TMDB_API_KEY:
    raise ValueError(
        "TMDB_API_KEY environment variable not found.\n"
        "Windows PowerShell:\n"
        "  $env:TMDB_API_KEY='YOUR_API_KEY'\n"
    )

SEARCH_URL = "https://api.themoviedb.org/3/search/movie"
DETAILS_URL = "https://api.themoviedb.org/3/movie/{movie_id}"


# ==========================================================
# Helper Functions
# ==========================================================

def clean_year(year):
    try:
        return int(year)
    except:
        return None


def search_movie(title, year):
    params = {
        "api_key": TMDB_API_KEY,
        "query": title,
        "include_adult": False
    }

    response = requests.get(SEARCH_URL, params=params, timeout=20)
    response.raise_for_status()

    results = response.json().get("results", [])

    if not results:
        return None

    # ------------------------------------------------------
    # Prefer exact release year
    # ------------------------------------------------------

    if year is not None:
        year_matches = []

        for movie in results:
            release = movie.get("release_date", "")

            if len(release) >= 4:
                try:
                    release_year = int(release[:4])

                    if release_year == year:
                        year_matches.append(movie)

                except:
                    pass

        if year_matches:
            results = year_matches

    # ------------------------------------------------------
    # Prefer exact title
    # ------------------------------------------------------

    exact_matches = [
        movie for movie in results
        if movie["title"].strip().lower() == title.strip().lower()
    ]

    if exact_matches:
        results = exact_matches

    # ------------------------------------------------------
    # Otherwise choose most popular
    # ------------------------------------------------------

    results.sort(key=lambda x: x.get("popularity", 0), reverse=True)

    return results[0]


def get_movie_details(movie_id):

    params = {
        "api_key": TMDB_API_KEY
    }

    response = requests.get(
        DETAILS_URL.format(movie_id=movie_id),
        params=params,
        timeout=20
    )

    response.raise_for_status()

    return response.json()


# ==========================================================
# Main Processing
# ==========================================================

df = pd.read_csv(INPUT_CSV)

updated = 0
not_found = 0

for index, row in df.iterrows():

    title = row["Series_Title"]
    year = clean_year(row["Released_Year"])

    print(f"[{index + 1}/{len(df)}] {title}")

    try:

        movie = search_movie(title, year)

        if movie is None:
            print("    No TMDb match found.")
            not_found += 1
            continue

        details = get_movie_details(movie["id"])

        # --------------------------------------------
        # Budget
        # --------------------------------------------

        budget = details.get("budget")

        if budget and budget > 0:
            df.at[index, "budget_x"] = budget

        # --------------------------------------------
        # Revenue
        # --------------------------------------------

        revenue = details.get("revenue")

        if revenue and revenue > 0:
            df.at[index, "revenue"] = revenue

        # --------------------------------------------
        # Country (ISO country codes)
        # --------------------------------------------

        countries = details.get("production_countries", [])

        country_codes = [
            c["iso_3166_1"]
            for c in countries
            if c.get("iso_3166_1")
        ]

        if country_codes:
            df.at[index, "country"] = ", ".join(country_codes)

        # --------------------------------------------
        # Language (ISO language code)
        # --------------------------------------------

        language = details.get("original_language")

        if language:
            df.at[index, "language"] = language

        updated += 1

        time.sleep(0.25)

    except Exception as e:
        print("    ERROR:", e)

# ==========================================================
# Save
# ==========================================================

df.to_csv(OUTPUT_CSV, index=False)

print("\n===================================")
print("Finished")
print("===================================")
print(f"Movies processed : {len(df)}")
print(f"Movies updated   : {updated}")
print(f"Movies not found : {not_found}")
print(f"\nSaved to: {OUTPUT_CSV}")
