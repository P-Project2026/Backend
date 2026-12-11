"""OCR 글자 좌표로 품목 표를 복원합니다. 상호·주문·결제 정보는 품목에서 제외합니다."""
import math
import re
import statistics


def receipt_rows(result: dict) -> list[list[dict]]:
    """문자열의 줄 순서 대신 사진에서 같은 높이에 있는 단어를 묶습니다."""
    words = []
    slopes = []
    for page in result.get('fullTextAnnotation', {}).get('pages', []):
        for block in page.get('blocks', []):
            for paragraph in block.get('paragraphs', []):
                for word in paragraph.get('words', []):
                    text = ''.join(s.get('text', '') for s in word.get('symbols', []))
                    vertices = word.get('boundingBox', {}).get('vertices', [])
                    if not text or len(vertices) != 4:
                        continue
                    xs = [v.get('x', 0) for v in vertices]
                    ys = [v.get('y', 0) for v in vertices]
                    if xs[1] - xs[0] > 5:
                        slopes.append((ys[1] - ys[0]) / (xs[1] - xs[0]))
                    words.append({'text': text, 'x': sum(xs)/4, 'y': sum(ys)/4, 'h': max(1, max(ys)-min(ys)),
                                  'left': min(xs), 'top': min(ys), 'right': max(xs), 'bottom': max(ys)})
    if not words:
        return []
    # 약간 기울어진 사진도 같은 행으로 비교하도록 좌표 기준을 보정합니다.
    slope = statistics.median(slopes) if slopes else 0
    slope = max(-0.4, min(0.4, slope))
    for word in words:
        word['row_y'] = word['y'] - slope * word['x']
    tolerance = max(3, statistics.median(w['h'] for w in words) * .55)
    rows = []
    for word in sorted(words, key=lambda w: w['row_y']):
        if not rows or abs(word['row_y'] - statistics.median(w['row_y'] for w in rows[-1])) > tolerance:
            rows.append([word])
        else:
            rows[-1].append(word)
    return [sorted(row, key=lambda w: w['x']) for row in rows]


def row_text(row):
    return ' '.join(w['text'] for w in row)


def compact(value):
    return re.sub(r'\s+', '', value)


def bounding_box(words):
    """OCR에 사용한 보정 이미지 기준 상품명 사각형입니다."""
    if not words or any('left' not in word for word in words):
        return None
    return {'left': min(w['left'] for w in words), 'top': min(w['top'] for w in words),
            'right': max(w['right'] for w in words), 'bottom': max(w['bottom'] for w in words)}


STOP = re.compile(r'과세물품|과세금액|면세물품|면세금액|부가세|합계|총액|결제|받은금액|거스름돈|승인번호|주문번호|카드번호|사업자|포인트')
META = re.compile(r'주문|일시|시간|날짜|영수증|상품명|단가|수량|금액|대표자|전화|카드|국민|일시불')


def number(words):
    # 천 단위 쉼표, 원화 기호가 별도 단어여도 하나의 숫자로 합칩니다.
    value = ''.join(w['text'] for w in words)
    value = re.sub(r'[,₩￦원\s]', '', value)
    return float(value) if re.fullmatch(r'-?\d+(?:\.\d+)?', value) else None


def parse_receipt_rows(rows: list[list[dict]]) -> list[dict]:
    """상품 표 머리글에서 각 열의 위치를 찾고, 그 아래 품목 행만 반환합니다."""
    headers = {}
    header_end = None
    # OCR이 머리글을 단어 단위로 분리했어도 같은 행에서 찾아 합칩니다.
    for index, row in enumerate(rows):
        for label in ('상품명', '단가', '수량', '금액'):
            for start in range(len(row)):
                for end in range(start + 1, min(start + 4, len(row)) + 1):
                    part = row[start:end]
                    if compact(''.join(w['text'] for w in part)) == label:
                        headers[label] = statistics.mean(w['x'] for w in part)
                        header_end = index
        if len(headers) == 4:
            break
    if len(headers) != 4:
        return []
    labels = ('상품명', '단가', '수량', '금액')
    centers = [headers[label] for label in labels]
    if centers != sorted(centers):
        return []
    boundaries = [(centers[i] + centers[i+1])/2 for i in range(3)]
    items = []
    for row in rows[header_end+1:]:
        raw = row_text(row)
        if STOP.search(compact(raw)):
            break  # 합계 이후 주문번호/카드/상호 등은 더 이상 처리하지 않습니다.
        if META.search(compact(raw)):
            continue
        columns = [[], [], [], []]
        for word in row:
            column = sum(word['x'] > boundary for boundary in boundaries)
            columns[column].append(word)
        name = ' '.join(w['text'] for w in columns[0]).strip()
        # 행 번호가 있으면 상품명 앞에서만 제거합니다.
        name = re.sub(r'^\d{1,3}[.)]?\s+', '', name)
        unit_price, quantity, total = [number(column) for column in columns[1:]]
        if not re.search(r'[가-힣a-zA-Z]', name):
            continue
        if unit_price is None and total is None:
            continue  # 상호/광고 등 가격 없는 문장은 품목으로 넣지 않습니다.
        inferred = []
        # OCR에서 1 등이 빠진 경우, 실제 두 금액의 계산이 맞을 때만 보완합니다.
        if quantity is None and unit_price and total is not None:
            quotient = total / unit_price
            if 0 < quotient <= 999 and math.isclose(quotient, round(quotient)):
                quantity = round(quotient)
                inferred.append('quantity')
        if total is None and unit_price is not None and quantity is not None:
            total = round(unit_price * quantity, 2)
            inferred.append('total_price')
        items.append({'name':name,'unit_price':unit_price,'quantity':quantity,'total_price':total,'unit':None,'raw_line':raw,'inferred_fields':inferred,'needs_confirmation':True,
                      'bounding_box': bounding_box(columns[0])})
    return items


def parse_receipt_text(text: str) -> list[dict]:
    """좌표 표를 찾지 못했을 때 한 줄에 완성된 품목에만 적용하는 보조 규칙."""
    pattern = re.compile(
        r'^(?P<name>.+?)\s+(?P<unit_price>\d[\d,]*)\s+'
        r'(?P<quantity>\d{1,3})\s+(?P<total_price>\d[\d,]*)\s*원?$'
    )
    items = []
    for raw in text.splitlines():
        line = re.sub(r'\s+', ' ', raw).strip()
        if STOP.search(compact(line)):
            break
        if META.search(compact(line)):
            continue
        match = pattern.fullmatch(line)
        if not match:
            continue
        items.append({'name': match['name'].strip(), 'quantity': int(match['quantity']),
                      'unit_price': int(match['unit_price'].replace(',', '')),
                      'total_price': int(match['total_price'].replace(',', '')),
                      'raw_line': raw,
                      'needs_confirmation': True})
    return items
