import os
import json
from datetime import datetime
import pandas as pd
from config import CSV_PATH, CSV_COLUMNS, OUTPUT_DIR

def save(dishes: list[dict]) -> dict:
    if not dishes:
        print("  [CSV] Nothing to save.")
        return {"saved": 0, "skipped": 0, "total": 0}

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    new_df = pd.DataFrame(dishes)

    # Add missing columns
    for col in CSV_COLUMNS:
        if col not in new_df.columns:
            new_df[col] = None
    new_df = new_df[CSV_COLUMNS]

    # Load existing
    if os.path.exists(CSV_PATH):
        try:
            existing = pd.read_csv(CSV_PATH, low_memory=False)
        except Exception:
            existing = pd.DataFrame(columns=CSV_COLUMNS)
    else:
        existing = pd.DataFrame(columns=CSV_COLUMNS)

    # Dedup
    keys = ["restaurant_name", "dish_name", "city"]
    if not existing.empty:
        ex_keys = set(
            existing[keys].fillna("").apply(
                lambda r: "_".join(r.astype(str).str.lower()), axis=1
            )
        )
        new_df["_k"] = new_df[keys].fillna("").apply(
            lambda r: "_".join(r.astype(str).str.lower()), axis=1
        )
        new_only = new_df[~new_df["_k"].isin(ex_keys)].drop(columns=["_k"])
    else:
        new_only = new_df

    skipped = len(new_df) - len(new_only)

    if not new_only.empty:
        combined = pd.concat([existing, new_only], ignore_index=True)
        combined.to_csv(CSV_PATH, index=False)

    total = len(existing) + len(new_only)
    
    # Generate timestamped filenames
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    timestamped_csv = os.path.join(OUTPUT_DIR, f"hidden_gems_{timestamp}.csv")
    timestamped_json = os.path.join(OUTPUT_DIR, f"hidden_gems_{timestamp}.json")
    
    # Save timestamped CSV with new data only
    if not new_only.empty:
        new_only.to_csv(timestamped_csv, index=False)
        print(f"  [CSV] ✅ Created: hidden_gems_{timestamp}.csv")
    
    # Save timestamped JSON with new data only
    if not new_only.empty:
        json_data = new_only.to_dict(orient='records')
        with open(timestamped_json, 'w', encoding='utf-8') as f:
            json.dump(json_data, f, ensure_ascii=False, indent=2)
        print(f"  [JSON] ✅ Created: hidden_gems_{timestamp}.json")
    
    print(f"  [SUMMARY] Saved:{len(new_only)}  Skipped:{skipped}  Total:{total}")
    return {"saved": len(new_only), "skipped": skipped, "total": total}


def show_top_gems(n: int = 15):
    if not os.path.exists(CSV_PATH):
        print("  No CSV yet.")
        return
    df = pd.read_csv(CSV_PATH)
    gems = df[df["is_hidden_gem"] == True].sort_values("gem_score", ascending=False)
    print(f"\n{'='*65}")
    print(f"  TOP {n} HIDDEN GEMS  (total: {len(gems)})")
    print(f"{'='*65}")
    cols = ["dish_name", "restaurant_name", "dish_rating",
            "restaurant_rating", "dish_price", "gem_score", "area"]
    avail = [c for c in cols if c in gems.columns]
    print(gems[avail].head(n).to_string(index=False))
    print(f"{'='*65}\n")
