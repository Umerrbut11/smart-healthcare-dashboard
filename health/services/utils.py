"""Pure utility helpers with no Django model imports."""


def calculate_bmi(weight: float, height_cm: float) -> float:
    return round(weight / ((height_cm / 100) ** 2), 2)
