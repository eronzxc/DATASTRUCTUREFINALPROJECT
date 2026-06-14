# FINAL PROJECT IN DATA STRUCTURE 
# Submitted by: Aaron Ludwig A. Altar and Ronald William D. Geron

import pandas as pd

# ----- CONFIG: match these to your CSV -----
CSV_PATH   = "collisions.csv"
DATE_COL   = "CRASH DATE"
STREET_COL = "ON STREET NAME"
BOROUGH_COL = "BOROUGH"
VEHICLE_COL = "VEHICLE TYPE CODE 1"
FACTOR_COL  = "CONTRIBUTING FACTOR VEHICLE 1"

TOT_INJ_COL = "NUMBER OF PERSONS INJURED"
TOT_KIL_COL = "NUMBER OF PERSONS KILLED"


# ----- LOAD ONLY 2024 USING CHUNKS -----

def load_2024(path=CSV_PATH, chunksize=100_000):
    print(f"Loading 2024 data from {path} ...")
    chunks = []
    for chunk in pd.read_csv(path, low_memory=False, chunksize=chunksize):
        if DATE_COL not in chunk.columns:
            raise KeyError(f"Missing date column '{DATE_COL}'. Columns: {list(chunk.columns)}")
        chunk[DATE_COL] = pd.to_datetime(chunk[DATE_COL], errors="coerce")
        mask = (chunk[DATE_COL] >= "2024-01-01") & (chunk[DATE_COL] <= "2024-12-31")
        c24 = chunk[mask]
        if not c24.empty:
            chunks.append(c24)
    if not chunks:
        print("No 2024 rows found."); return pd.DataFrame()
    df = pd.concat(chunks, ignore_index=True)
    df["crash_date"] = pd.to_datetime(df[DATE_COL], errors="coerce")
    print("Rows in 2024:", len(df))
    return df


# ----- SUMMARY HELPERS -----

def injury_killed(df):
    # use only total columns to avoid double counting
    df[TOT_INJ_COL] = pd.to_numeric(df[TOT_INJ_COL], errors="coerce")
    df[TOT_KIL_COL] = pd.to_numeric(df[TOT_KIL_COL], errors="coerce")

    total_injured = int(df[TOT_INJ_COL].sum())
    total_killed  = int(df[TOT_KIL_COL].sum())

    print("\n--- Injury & Fatality (2024) ---")
    print("Total injured persons :", total_injured)
    print("Total killed persons  :", total_killed, "\n")

    return pd.DataFrame(
        [
            {"Metric": "Total Injured 2024", "Value": total_injured},
            {"Metric": "Total Killed 2024", "Value": total_killed},
        ]
    )


def top_counts(df, col, title, top_n=5, drop_unspecified=False):
    if col not in df.columns:
        print(f"\n--- {title} ---\nMissing column '{col}'.\n")
        return pd.Series(dtype="int64")
    s = df[col].dropna().astype(str).str.upper()
    if drop_unspecified:
        s = s.replace("UNSPECIFIED", pd.NA).dropna()
    counts = s.value_counts()
    print(f"\n--- {title} (top {top_n}) ---")
    print(counts.head(top_n), "\n")
    return counts.head(top_n)


def month_counts(df):
    df["month_name"] = df["crash_date"].dt.month_name()
    counts = df["month_name"].value_counts()
    print("\n--- Month Summary (names) ---")
    print(counts, "\n")
    order = ["January","February","March","April","May","June",
             "July","August","September","October","November","December"]
    return counts.reindex(order).dropna()


# ----- FULL SUMMARY + EXPORT -----

def full_summary(df):
    parts = [injury_killed(df)]

    for title, col, label in [
        ("Street Summary",   STREET_COL,  "Top Street"),
        ("City/Borough",     BOROUGH_COL, "Top City"),
        ("Vehicle Types",    VEHICLE_COL, "Top Vehicle"),
    ]:
        top = top_counts(df, col, title, top_n=5)
        parts.append(pd.DataFrame(
            [{"Metric": f"{label} {i+1}", "Value": f"{name} ({cnt} crashes)"}
             for i, (name, cnt) in enumerate(top.items())]
        ))

    top_factors = top_counts(df, FACTOR_COL, "Contributing Factors",
                             top_n=5, drop_unspecified=True)
    parts.append(pd.DataFrame(
        [{"Metric": f"Top Factor {i+1}", "Value": f"{name} ({cnt} crashes)"}
         for i, (name, cnt) in enumerate(top_factors.items())]
    ))

    months = month_counts(df)
    parts.append(pd.DataFrame(
        [{"Metric": f"Month {name}", "Value": f"{int(cnt)} crashes"}
         for name, cnt in months.items()]
    ))

    full_df = pd.concat(parts, ignore_index=True)
    full_df.to_csv("nyc_2024_full_summary.csv", index=False)
    print("Saved nyc_2024_full_summary.csv\n")
    return full_df


# ----- MAIN -----

def main():
    df_2024 = load_2024(CSV_PATH)
    if df_2024.empty:
        print("Warning: no 2024 data.\n"); return
    full_summary(df_2024)


if __name__ == "__main__":
    main()
