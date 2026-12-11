"""이미지에서 DB 식재료를 찾아 이름·종류·수량·단위만 반환합니다."""
from starlette.concurrency import run_in_threadpool
from .client import extract_document
from .errors import OCRError
from .ingredient_match import match_products
from .parser import receipt_rows, parse_receipt_rows, parse_receipt_text, row_text
from .preprocessing import preprocess_image
from .product_size import split_product_size
from .schemas import ReceiptOCRResponse, OCRIngredient


async def recognize_receipt(image_bytes: bytes, catalog: list[tuple[str, dict]]) -> ReceiptOCRResponse:
    prepared = await run_in_threadpool(preprocess_image, image_bytes)
    document = await extract_document(prepared)
    text = document.get('fullTextAnnotation', {}).get('text', '').strip()
    if not text:
        raise OCRError(422, '글자를 찾지 못했습니다. 선명한 사진으로 다시 시도해 주세요.')
    rows = receipt_rows(document)
    items = parse_receipt_rows(rows)
    if not items:
        items = parse_receipt_text('\n'.join(row_text(row) for row in rows) or text)
    matched, _ = match_products([split_product_size(item) for item in items], catalog)
    output = []
    for item in matched:
        # 포장당 300g을 2개 구매한 경우 보관 수량은 600g입니다.
        quantity = item.get('total_quantity')
        unit = item.get('package_unit') or item['ingredient_unit']
        # 포장 용량이 없을 때 구매 개수를 g/ml로 잘못 반환하지 않습니다.
        if quantity is None and item['ingredient_unit'] == '개':
            quantity = item.get('quantity')
            unit = '개'
        output.append(OCRIngredient(
            name=item['name'],
            type='조미료' if item['is_seasoning'] else '식재료',
            quantity=quantity, unit=unit,
        ))
    return ReceiptOCRResponse(items=output)
