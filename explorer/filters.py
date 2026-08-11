import re

# 기본 쇼핑/제품 관련 키워드 (제목+설명에 하나라도 포함되면 통과)
DEFAULT_SHOPPING_TERMS = [
    "추천", "리뷰", "언박싱", "꿀템", "신박", "핫딜", "특가", "할인",
    "쿠팡", "쇼핑", "구매", "아이템", "가성비", "실사용", "장바구니",
    "품절", "베스트", "인기템", "역대급", "필수템", "샤오홍슈", "小红书",
]

ISO8601_DURATION_RE = re.compile(
    r"P(?:(?P<days>\d+)D)?T(?:(?P<hours>\d+)H)?(?:(?P<minutes>\d+)M)?(?:(?P<seconds>\d+)S)?"
)


def parse_iso8601_duration(duration: str) -> int:
    match = ISO8601_DURATION_RE.match(duration or "")
    if not match:
        return 0
    parts = match.groupdict()
    days = int(parts["days"] or 0)
    hours = int(parts["hours"] or 0)
    minutes = int(parts["minutes"] or 0)
    seconds = int(parts["seconds"] or 0)
    return days * 86400 + hours * 3600 + minutes * 60 + seconds


def is_shopping_related(title: str, description: str, terms=None) -> bool:
    terms = terms or DEFAULT_SHOPPING_TERMS
    haystack = f"{title}\n{description}".lower()
    return any(term.lower() in haystack for term in terms)
