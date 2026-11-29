"""Pure utility helpers with no Django model imports."""


def calculate_bmi(weight: float, height_cm: float) -> float:
    if not height_cm or height_cm <= 0:
        raise ValueError("Height must be greater than zero.")
    return round(weight / ((height_cm / 100) ** 2), 2)
