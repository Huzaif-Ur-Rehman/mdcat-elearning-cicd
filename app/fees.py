"""Fee Management module."""
PLANS = {"basic": 5000, "premium": 12000}
LATE_FEE_PER_WEEK = 0.02
LATE_FEE_CAP = 0.10


def compute_fee(plan, discount_percent=0, late_days=0):
    if plan not in PLANS:
        raise ValueError("Unknown plan")
    if not 0 <= discount_percent <= 50:
        raise ValueError("Discount must be between 0 and 50")
    if late_days < 0:
        raise ValueError("late_days cannot be negative")
    base = PLANS[plan] * (1 - discount_percent / 100)
    late_rate = min((late_days // 7) * LATE_FEE_PER_WEEK, LATE_FEE_CAP)
    return round(base * (1 + late_rate), 2)
# docstring tweak
