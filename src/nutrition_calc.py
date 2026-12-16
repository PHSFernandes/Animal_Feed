from __future__ import annotations
import pandas as pd

NUTRIENT_COLS = [
    "energy_kcal",
    "water_g",
    "protein_g",
    "fat_g",
    "carbohydrate_g",
    "fiber_g",
    "ash_g",
    "calcium_mg",
    "phosphorus_mg",
    "sodium_mg",
    "potassium_mg",
    "taurine_mg",
]


def calculate_modified_atwater_kcal(protein_g: float, fat_g: float, nfe_g: float) -> float:
    return (3.5 * protein_g) + (8.5 * fat_g) + (3.5 * nfe_g)


def calculate_recipe_nutrients(
    recipe_items: pd.DataFrame,
    foods: pd.DataFrame,
    final_cooked_weight_g: float | None = None,
    use_modified_atwater: bool = False,
) -> tuple[pd.Series, dict[str, list[str]]]:
    merged = recipe_items.merge(foods, on="food_id", how="left")
    totals: dict[str, float] = {}
    missing_report: dict[str, list[str]] = {}

    for nutrient in NUTRIENT_COLS:
        if nutrient not in merged.columns:
            missing_report[nutrient] = merged["food_name"].tolist()
            totals[nutrient] = 0.0
            continue

        numeric_vals = pd.to_numeric(merged[nutrient], errors="coerce")
        na_mask = numeric_vals.isna() & (merged["grams"] > 0)
        if na_mask.any():
            missing_report[nutrient] = merged.loc[na_mask, "food_name"].tolist()

        totals[nutrient] = float((merged["grams"] * numeric_vals.fillna(0.0) / 100.0).sum())

    raw_weight_g = float(merged["grams"].sum())
    totals["raw_weight_g"] = raw_weight_g

    if final_cooked_weight_g is not None and final_cooked_weight_g > 0:
        water_delta = final_cooked_weight_g - raw_weight_g
        totals["total_weight_g"] = final_cooked_weight_g
        totals["water_g"] = max(0.0, totals.get("water_g", 0.0) + water_delta)
    else:
        totals["total_weight_g"] = raw_weight_g

    if use_modified_atwater:
        nfe = max(
            0.0,
            raw_weight_g
            - (
                totals.get("water_g", 0.0)
                - (final_cooked_weight_g - raw_weight_g if final_cooked_weight_g else 0.0)
                + totals.get("protein_g", 0.0)
                + totals.get("fat_g", 0.0)
                + totals.get("fiber_g", 0.0)
                + totals.get("ash_g", 0.0)
            ),
        )
        totals["energy_kcal"] = calculate_modified_atwater_kcal(
            totals.get("protein_g", 0.0),
            totals.get("fat_g", 0.0),
            nfe,
        )

    return pd.Series(totals), missing_report


def nutrients_per_1000_kcal(totals: pd.Series) -> pd.Series:
    energy = totals.get("energy_kcal", 0.0)
    if energy <= 0:
        raise ValueError("Energia total deve ser superior a zero.")
    res = {}
    for k, v in totals.items():
        if k not in {"energy_kcal", "total_weight_g", "raw_weight_g", "water_g"}:
            res[f"{k}_per_1000kcal"] = (v / energy) * 1000.0
    return pd.Series(res)


def nutrients_dry_matter(totals: pd.Series) -> pd.Series:
    dm = totals["total_weight_g"] - totals.get("water_g", 0.0)
    if dm <= 0:
        raise ValueError("Matéria seca inválida.")
    res = {"dry_matter_g": dm}
    for k, v in totals.items():
        if k not in {"energy_kcal", "total_weight_g", "raw_weight_g", "water_g"}:
            val_g = v / 1000.0 if k.endswith("_mg") else v
            res[f"{k}_dm_percent"] = (val_g / dm) * 100.0
    return pd.Series(res)
