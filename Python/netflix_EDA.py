import pandas as pd
import numpy as np
import sqlite3

SOURCE_FILE = "netflix_titles.csv"
CURRENT_YEAR = 2026

df = pd.read_csv(SOURCE_FILE)
print(df.shape)
print(df.info())
print(df.describe(include="all"))
print(df.isna().sum())
print("Duplicate rows:", df.duplicated().sum())

df = df.drop_duplicates().copy()
for col in df.select_dtypes(include=["object", "string"]).columns:
    df[col] = df[col].astype("string").str.strip()

runtime_rating_mask = df["duration"].isna() & df["rating"].astype("string").str.contains(r"\b(?:min|Season|Seasons)\b", na=False, regex=True)
df.loc[runtime_rating_mask, "duration"] = df.loc[runtime_rating_mask, "rating"]
df.loc[runtime_rating_mask, "rating"] = pd.NA

rating_mode = df["rating"].mode(dropna=True).iloc[0]
df["director"] = df["director"].fillna("Unknown")
df["cast"] = df["cast"].fillna("Unknown")
df["country"] = df["country"].fillna("Unknown")
df["rating"] = df["rating"].fillna(rating_mode)
df["duration"] = df["duration"].fillna("Unknown")
df["date_added"] = pd.to_datetime(df["date_added"], errors="coerce")
df["release_year"] = pd.to_numeric(df["release_year"], errors="coerce").astype("Int64")

df["year_added"] = df["date_added"].dt.year.astype("Int64")
df["month_added"] = df["date_added"].dt.month_name().fillna("Unknown")
df["content_age"] = CURRENT_YEAR - df["release_year"]
df["release_decade"] = (df["release_year"] // 10 * 10).astype("Int64").astype(str) + "s"
df["genre_count"] = df["listed_in"].apply(lambda x: len([g.strip() for g in str(x).split(",") if g.strip()]))
df["primary_country"] = df["country"].apply(lambda x: str(x).split(",")[0].strip() if str(x).strip() else "Unknown")
df["primary_genre"] = df["listed_in"].apply(lambda x: str(x).split(",")[0].strip() if str(x).strip() else "Unknown")
df["content_category"] = pd.cut(df["content_age"].astype(float), bins=[-1, 5, 15, 30, 200], labels=["Recent", "Modern", "Classic", "Old"])

genres = df[["show_id", "type", "title", "release_year", "year_added", "rating", "listed_in"]].copy()
genres["genre"] = genres["listed_in"].str.split(",")
genres = genres.explode("genre")
genres["genre"] = genres["genre"].str.strip()

countries = df[["show_id", "type", "title", "release_year", "year_added", "rating", "country"]].copy()
countries["country_name"] = countries["country"].str.split(",")
countries = countries.explode("country_name")
countries["country_name"] = countries["country_name"].str.strip()

print(df["type"].value_counts())
print(countries[countries["country_name"] != "Unknown"]["country_name"].value_counts().head(10))
print(genres["genre"].value_counts().head(10))
print(df["rating"].value_counts())
print(df.groupby("year_added").size())

df.to_csv("netflix_cleaned.csv", index=False)
genres.to_csv("netflix_genres_exploded.csv", index=False)
countries.to_csv("netflix_countries_exploded.csv", index=False)
conn = sqlite3.connect("netflix_analysis.db")
df.to_sql("netflix_titles_cleaned", conn, if_exists="replace", index=False)
genres.to_sql("netflix_genres", conn, if_exists="replace", index=False)
countries.to_sql("netflix_countries", conn, if_exists="replace", index=False)
conn.close()
