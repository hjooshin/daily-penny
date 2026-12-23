
from datetime import date


def validate_date(value: str) -> str:
    try:
        parsed = date.fromisoformat(value)

        if parsed.isoformat() != value:
            raise ValueError

        return value

    except ValueError:
        raise ValueError(
            "날짜 형식이 올바르지 않습니다. 예: 2026-12-23"
        )


def validate_type(value: str) -> str:
    if value not in ("income", "expense"):
        raise ValueError(
            "거래 유형은 income 또는 expense여야 합니다."
        )

    return value


def validate_amount(value: str) -> int:
    try:
        amount = int(value)

        if amount <= 0:
            raise ValueError

        return amount

    except ValueError:
        raise ValueError("금액은 양의 정수여야 합니다.")


def validate_month(value: str) -> str:
    try:
        validate_date(value + "-01")
        return value

    except ValueError:
        raise ValueError(
            "월 형식이 올바르지 않습니다. 예: 2026-12"
        )

