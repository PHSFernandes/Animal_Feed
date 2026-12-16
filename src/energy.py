from __future__ import annotations


def calculate_rer(weight_kg: float) -> float:
    if weight_kg <= 0:
        raise ValueError("Weight must be > 0.")
    return 70.0 * (weight_kg ** 0.75)


def calculate_mer(rer: float, factor: float) -> float:
    if rer <= 0 or factor <= 0:
        raise ValueError("Invalid RER or MER factor.")
    return rer * factor


def default_mer_factor(
    species: str,
    neutered: bool,
    obesity_prone: bool = False,
    growth: bool = False,
    age_months: int | None = None,
) -> float:
    species = species.lower()
    if species == "dog":
        if growth and age_months is not None:
            return 3.0 if age_months < 4 else 2.0
        if obesity_prone:
            return 1.4
        return 1.6 if neutered else 1.8
    if species == "cat":
        if growth:
            return 2.5
        if obesity_prone:
            return 1.0
        return 1.2 if neutered else 1.4
    raise ValueError("Species must be 'dog' or 'cat'.")
