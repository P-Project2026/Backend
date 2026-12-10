"""시중 육류 상품명/부위명을 기존 식재료 DB로 연결하는 규칙입니다.

DB에 정확한 부위가 있으면 그 식재료를 우선합니다.
DB에 부위가 없으면 소고기/돼지고기/닭으로 연결합니다.
등심·안심·갈비·앞다리 등은 축종 없이 특정 고기로 추측하지 않습니다.
"""

# 긴 이름부터 확인해 '차돌박이'를 '갈비' 등보다 구체적으로 판단합니다.
BEEF_CUTS = (
    '앞다리살', '앞다리', '꾸리살', '부채살', '갈비덧살', '살치살', '안창살',
    '토시살', '치마살', '업진안살', '업진살', '제비추리', '차돌박이',
    '채끝살', '채끝', '등심', '안심', '목심', '목살', '우둔살', '우둔',
    '홍두깨살', '홍두깨', '설깃살', '설도', '보섭살', '도가니살',
    '양지머리', '양지', '사태', '아롱사태', '갈비살', '갈비', '등심덧살',
    '다짐육', '다진고기', '국거리', '불고기용', '장조림용', '구이용',
    '스테이크용', '샤브샤브용',
)
PORK_CUTS = (
    '대패삼겹살', '삼겹살', '삼겹', '오겹살', '목살', '목심', '목전지',
    '앞다리살', '앞다리', '뒷다리살', '뒷다리', '전지', '후지',
    '항정살', '가브리살', '갈매기살', '등갈비', '갈비살', '갈비',
    '등심', '안심', '돈마호크', '사태', '다짐육', '다진고기',
    '불고기용', '찌개용', '수육용', '보쌈용', '구이용', '돈가스용', '돈까스용',
)
CHICKEN_CUTS = (
    '닭가슴살', '닭다리살', '닭안심', '닭봉', '닭날개', '닭윙', '닭다리',
    '닭정육', '닭목살', '닭근위', '닭모래집', '닭발', '통닭', '생닭',
    '가슴살', '다리살', '안심', '날개', '윙', '봉', '정육',
    '볶음탕용', '백숙용', '삼계탕용',
)

# 이 이름들은 축종이 없어도 일반적인 고기 종류를 식별할 수 있습니다.
# '등심', '안심', '갈비', '앞다리' 같은 공통 부위는 여기에 넣지 않습니다.
DISTINCT_BEEF = ('채끝', '우둔', '홍두깨', '설도', '양지', '아롱사태', '차돌박이',
                 '부채살', '살치살', '치마살', '업진살', '토시살', '안창살', '제비추리')
DISTINCT_PORK = ('삼겹', '오겹', '목전지', '항정살', '가브리살', '갈매기살', '돈마호크', '전지', '후지')

# 같은 DB 부위로 취급할 수 있는 표기만 연결합니다.
SPECIFIC = {
    'beef': {'차돌박이': '차돌박이', '우삼겹': '우삼겹'},
    'pork': {'대패삼겹살': '대패삼겹살', '삼겹살': '삼겹살', '삼겹': '삼겹살',
             '목살': '목살', '목심': '목살', '앞다리살': '앞다리살', '앞다리': '앞다리살',
             '전지': '앞다리살', '등갈비': '등갈비', '다짐육': '돼지고기다짐육',
             '다진고기': '돼지고기다짐육'},
    'chicken': {'닭가슴살': '닭가슴살', '가슴살': '닭가슴살',
                '닭다리살': '닭다리살', '다리살': '닭다리살', '정육': '닭다리살',
                '닭안심': '닭안심', '안심': '닭안심', '닭봉': '닭봉', '봉': '닭봉'},
}


def match_meat(value: str, by_name: dict):
    """반환: (식재료 또는 None, 보정 설명 목록, 육류 문맥 여부)."""
    notes = []
    # '한무' 단독 오인식은 보정하지 않습니다. 소고기 부위명 동반 시에만 적용.
    if '한무' in value and any(cut in value for cut in BEEF_CUTS):
        if not any(word in value for word in ('돼지', '한돈', '돈육', '닭', '치킨', '오리')):
            value = value.replace('한무', '한우')
            notes.append('한무 → 한우: 부위명 문맥으로 보정 · 확인 필요')

    kinds = set()
    if any(word in value for word in ('한우', '소고기', '쇠고기', '우육', '육우', '수입우', '앵거스', '와규')):
        kinds.add('beef')
    if any(word in value for word in ('돼지', '한돈', '돈육', '포크')):
        kinds.add('pork')
    if any(word in value for word in ('닭', '치킨')):
        kinds.add('chicken')
    if not kinds:
        if any(cut in value for cut in DISTINCT_BEEF):
            kinds.add('beef')
        if any(cut in value for cut in DISTINCT_PORK):
            kinds.add('pork')
    if len(kinds) > 1:
        return None, [], True
    if not kinds:
        return None, [], False
    kind = next(iter(kinds))

    # 완제품을 고기 원재료로 취급하지 않습니다.
    if any(word in value for word in ('과자', '라면', '쌀국수', '볶음밥', '샐러드', '소스', '맛분말', '육수', '레토르트', '밀키트')):
        return None, [], True
    default = {'beef': '소고기', 'pork': '돼지고기', 'chicken': '닭'}[kind]
    target = default
    for cut in sorted(SPECIFIC[kind], key=len, reverse=True):
        if cut in value and SPECIFIC[kind][cut] in by_name:
            target = SPECIFIC[kind][cut]
            break
    # 등록되지 않은 표준 식재료를 새로 만들지 않습니다.
    entry = by_name.get(target)
    if entry and notes:
        return entry, notes, True
    return entry, [], True
