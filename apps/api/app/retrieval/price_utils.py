from decimal import Decimal


def rupees_to_paise(amount: Decimal | None) -> int | None:
    if amount is None:
        return None

    return int(amount * 100)
