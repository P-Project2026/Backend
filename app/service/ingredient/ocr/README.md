# 영수증 OCR API

## 요청

- POST /service/ingredient/ocr
- Authorization: Bearer <로그인 토큰>
- multipart/form-data, 파일 필드 image
- JPEG, PNG, WebP / 최대 10MB, 최대 2천만 픽셀

## 응답

```json
{"items":[{"id":null,"name":"스팸","type":"식재료","quantity":"600","unit":"g","expires_on":null}]}
```

DB에 매칭된 식재료만 반환합니다. name은 DB 정식 이름입니다.
quantity는 보관 수량입니다. 포장당 300g을 2개 구입하면 600g을 반환합니다. 수량은 등록 응답과 동일하게 JSON 문자열입니다. 등록 전에는 id와 expires_on이 null입니다.
용량이 확인되지 않은 g/ml 식재료의 quantity는 null입니다. DB 단위가 개이면 확인된 구매 개수를 사용합니다.
일치 항목이 없으면 items는 빈 배열입니다.
원문, 금액, 사진, 좌표, 표시 번호, 처리시간, 보정 메타데이터는 반환하지 않습니다.

## 서버 설정

Backend/.env 또는 환경변수의 GOOGLE_VISION_API_KEY를 사용합니다.
Google Vision API 활성화와 결제 계정 연결이 필요합니다. 실제 호출마다 외부 사용량이 발생합니다.
이미지는 별도 보관하지 않으며 UploadFile 내부 임시 자원은 읽은 뒤 닫습니다.
DB 조회만 수행하며 식재료를 자동 등록하지 않습니다.
