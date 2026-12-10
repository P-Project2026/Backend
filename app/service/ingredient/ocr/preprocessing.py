"""이미지 파일 저장 없이 메모리에서 방향과 형식을 보정합니다."""
import io
import warnings

from PIL import Image, ImageOps, UnidentifiedImageError

from .errors import OCRError

MAX_IMAGE_BYTES = 10 * 1024 * 1024
MAX_IMAGE_PIXELS = 20_000_000


def preprocess_image(image_bytes: bytes) -> bytes:
    """EXIF 방향 보정 → 투명 배경 흰색 합성 → PNG 바이트 반환.

    촬영 원본을 임의로 축소하거나 강하게 이진화하지 않습니다.
    기울기/원근을 실제 이미지에서 복원하는 기능은 포함하지 않습니다.
    """
    if not image_bytes:
        raise OCRError(400, '이미지가 전달되지 않았습니다.')
    if len(image_bytes) > MAX_IMAGE_BYTES:
        raise OCRError(413, '이미지는 최대 10MB까지 가능합니다.')
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error', Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(image_bytes)) as image:
                if image.format not in {'JPEG', 'PNG', 'WEBP'}:
                    raise OCRError(415, 'JPEG, PNG, WebP 이미지만 지원합니다.')
                if image.width * image.height > MAX_IMAGE_PIXELS:
                    raise OCRError(413, '이미지 해상도는 최대 2천만 픽셀까지 가능합니다.')
                if getattr(image, 'n_frames', 1) > 1:
                    raise OCRError(415, '움직이는 이미지 대신 정지 사진을 첨부해 주세요.')
                corrected = ImageOps.exif_transpose(image).convert('RGBA')
                background = Image.new('RGB', corrected.size, 'white')
                background.paste(corrected, mask=corrected.getchannel('A'))
                output = io.BytesIO()
                background.save(output, format='PNG')
                result = output.getvalue()
                if len(result) > MAX_IMAGE_BYTES:
                    raise OCRError(413, 'PNG 변환 후 이미지가 10MB를 넘습니다. 영역을 줄여 주세요.')
                return result
    except (Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        raise OCRError(413, '이미지 해상도가 너무 큽니다.') from exc
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise OCRError(400, '이미지를 읽을 수 없습니다.') from exc
