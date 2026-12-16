from __future__ import annotations
import numpy as np
import pandas as pd
from scipy.optimize import linprog


def optimise_recipe(
    candidate_foods: pd.DataFrame,
    target_kcal: float,
    nutrient_bounds_per_1000kcal: dict[str, tuple[float | None, float | None]],
) -> pd.DataFrame:
    n = len(candidate_foods)
    if n == 0:
        raise ValueError("Nenhum ingrediente seleccionado.")

    c = np.ones(n)
    energy_per_g = pd.to_numeric(candidate_foods["energy_kcal"], errors="coerce").fillna(0.0).to_numpy() / 100.0

    A_ub = [energy_per_g, -energy_per_g]
    b_ub = [target_kcal * 1.02, -target_kcal * 0.98]

    scale = target_kcal / 1000.0

    for nutrient, (min_val, max_val) in nutrient_bounds_per_1000kcal.items():
        if nutrient not in candidate_foods.columns:
            continue
        nutr_per_g = pd.to_numeric(candidate_foods[nutrient], errors="coerce").fillna(0.0).to_numpy() / 100.0
        if max_val is not None:
            A_ub.append(nutr_per_g)
            b_ub.append(max_val * scale)
        if min_val is not None:
            A_ub.append(-nutr_per_g)
            b_ub.append(-min_val * scale)

    bounds = [(5.0, 1000.0) for _ in range(n)]

    res = linprog(c=c, A_ub=np.array(A_ub), b_ub=np.array(b_ub), bounds=bounds, method="highs")

    if not res.success:
        res_energy = linprog(
            c=c,
            A_ub=np.array([energy_per_g, -energy_per_g]),
            b_ub=np.array([target_kcal * 1.02, -target_kcal * 0.98]),
            bounds=bounds,
            method="highs",
        )
        if not res_energy.success:
            raise RuntimeError(f"Optimização falhou: {res.message}")
        grams = res_energy.x
    else:
        grams = res.x

    out = candidate_foods[["food_id", "food_name"]].copy()
    out["grams"] = np.round(grams, 1)
    return out.reset_index(drop=True)
