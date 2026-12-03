"""식재료별 JSON 변환 규칙으로 입력 단위를 검증하고 기준 수량을 계산합니다."""

import json
from decimal import Decimal, InvalidOperation, localcontext


# DB의 변환 규칙을 읽고 유효한 단위별 환산값인지 검사합니다.
def _parse_rules(conversion_rule: str) -> dict[str, Decimal]:
    try:
        rules = json.loads(
            conversion_rule,
            parse_float=Decimal,
            parse_constant=lambda value: value,
        )
    except (json.JSONDecodeError, TypeError) as exc:
        raise ValueError("변환 규칙이 올바른 JSON이 아닙니다.") from exc

    if not isinstance(rules, dict) or not rules:
        raise ValueError("변환 규칙은 비어 있지 않은 JSON 객체여야 합니다.")

    parsed = {}
    for unit, factor in rules.items():
        if (
            not unit.strip()
            or unit != unit.strip()
            or isinstance(factor, bool)
            or not isinstance(factor, (int, Decimal))
        ):
            raise ValueError("변환 규칙의 단위 또는 환산값이 올바르지 않습니다.")

        factor = Decimal(factor)
        if not factor.is_finite() or factor < 0:
            raise ValueError("환산값은 유한한 0 이상의 숫자여야 합니다.")
        parsed[unit] = factor

    return parsed


# 입력 단위가 규칙에 있고 환산값이 양수이면 사용 가능한 것으로 판단합니다.
def isEnableUnit(unit: str, conversion_rule: str) -> bool:
    rules = _parse_rules(conversion_rule)
    return rules.get(unit.strip(), Decimal(0)) > 0


# 입력 수량을 기준 단위 수량으로 환산합니다. DB 저장이나 API 응답은 처리하지 않습니다.
# Numeric(10, 2)에 정확하게 저장할 수 없는 결과는 반올림하지 않고 거절합니다.
def convert_quantity(
    quantity: Decimal,
    unit: str,
    base_unit: str,
    conversion_rule: str,
) -> Decimal:
    rules = _parse_rules(conversion_rule)
    if rules.get(base_unit) != Decimal(1):
        raise ValueError("기준 단위의 환산값은 1이어야 합니다.")

    unit = unit.strip()
    factor = rules.get(unit)
    if factor is None or factor <= 0:
        raise ValueError(f"사용할 수 없는 단위입니다: {unit}")

    try:
        quantity = Decimal(str(quantity))
    except InvalidOperation as exc:
        raise ValueError("수량은 숫자여야 합니다.") from exc

    if not quantity.is_finite() or quantity <= 0:
        raise ValueError("수량은 유한한 양수여야 합니다.")

    # 입력값과 환산값의 전체 자릿수를 확보해 곱셈 중 반올림을 방지합니다.
    with localcontext() as context:
        context.prec = max(
            28,
            len(quantity.as_tuple().digits) + len(factor.as_tuple().digits) + 2,
        )
        converted = quantity * factor
        if converted > Decimal("99999999.99"):
            raise ValueError("환산 수량이 저장 가능한 범위를 초과합니다.")

        stored = converted.quantize(Decimal("0.01"))
        if converted != stored:
            raise ValueError("환산 수량은 소수점 둘째 자리까지 정확하게 저장할 수 있어야 합니다.")

    return stored
