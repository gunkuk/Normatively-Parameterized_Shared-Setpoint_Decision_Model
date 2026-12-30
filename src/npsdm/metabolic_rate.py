"""Convert the retained cohort's demographics to the corrected PMV input."""
import numpy as np


def normalized_met(sex_code, mass_kg, bmi, age_years):
    """Apply Mifflin et al. (1990), Eqs. 7–8; normalize before clipping."""
    sex_code = np.asarray(sex_code)
    if not np.isin(sex_code, (0, 1)).all():
        raise ValueError("Expected sex code 0 (female) or 1 (male)")
    mass_kg = np.asarray(mass_kg, dtype=float)
    height_cm = 100 * np.sqrt(mass_kg / np.asarray(bmi, dtype=float))
    resting_kcal_day = 10 * mass_kg + 6.25 * height_cm - 5 * np.asarray(age_years)
    resting_kcal_day += np.where(sex_code == 0, -161, 5)
    area_m2 = .007184 * mass_kg**.425 * height_cm**.725
    raw_met = resting_kcal_day * 4184 / 86400 / area_m2 / 58.15
    return np.clip(raw_met * (1.1 / raw_met.mean()), .8, 2)
