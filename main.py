import pandas as pd

top_1000_path = "imdb_top_1000.csv"
movies_path = "imdb_movies.csv"
output_path = "imdb_top_1000_combined.csv"

top_1000 = pd.read_csv(top_1000_path)
movies = pd.read_csv(movies_path)

movies_subset = movies[[
    "names",
    "budget_x",
    "revenue",
    "country",
    "orig_lang"
]].copy()

movies_subset = movies_subset.rename(columns={
    "orig_lang": "language"
})

# Keep only one row per movie name before merging
movies_subset = movies_subset.drop_duplicates(
    subset=["names"],
    keep="first"
)

combined = top_1000.merge(
    movies_subset,
    how="left",
    left_on="Series_Title",
    right_on="names",
    validate="many_to_one"
)

combined = combined.drop(columns=["names"])

combined.to_csv(output_path, index=False)

print(f"Saved combined dataset to {output_path}")
print(f"Rows in Top 1000 dataset: {len(top_1000)}")
print(f"Rows in combined dataset: {len(combined)}")
print(f"Unique titles in combined dataset: {combined['Series_Title'].nunique()}")