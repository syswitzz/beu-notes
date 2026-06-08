import hashlib
import io

from fastapi import HTTPException, UploadFile, status
from PIL import Image, ImageOps, UnidentifiedImageError
from pypdf import PdfReader

from app.core.config import settings

PDF_MAGIC = b"%PDF-"
IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp", "image/tiff"}


async def read_limited(upload: UploadFile, remaining: int) -> bytes:
    data = await upload.read(remaining + 1)
    if len(data) > remaining:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Combined upload size exceeds 50 MB",
        )
    return data


async def normalize_uploads(files: list[UploadFile]) -> tuple[bytes, int, str]:
    if not files:
        raise HTTPException(status_code=422, detail="At least one file is required")
    if len(files) > 50:
        raise HTTPException(status_code=422, detail="A maximum of 50 images is allowed")

    raw_files: list[tuple[UploadFile, bytes]] = []
    total = 0
    for upload in files:
        data = await read_limited(upload, settings.max_upload_bytes - total)
        total += len(data)
        raw_files.append((upload, data))

    if len(raw_files) == 1 and raw_files[0][1].startswith(PDF_MAGIC):
        pdf = raw_files[0][1]
    else:
        if any(
            upload.content_type not in IMAGE_TYPES
            for upload, _ in raw_files
        ):
            raise HTTPException(status_code=415, detail="Only PDF or supported images are accepted")
        images: list[Image.Image] = []
        try:
            for _, data in raw_files:
                image = Image.open(io.BytesIO(data))
                image.verify()
                image = Image.open(io.BytesIO(data))
                image = ImageOps.exif_transpose(image).convert("RGB")
                images.append(image)
            output = io.BytesIO()
            images[0].save(output, "PDF", save_all=True, append_images=images[1:], resolution=150)
            pdf = output.getvalue()
        except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
            raise HTTPException(status_code=415, detail="Invalid or unsafe image") from exc
        finally:
            for image in images:
                image.close()

    if len(pdf) > settings.max_upload_bytes:
        raise HTTPException(status_code=413, detail="Resulting PDF exceeds 50 MB")
    try:
        reader = PdfReader(io.BytesIO(pdf))
        if reader.is_encrypted:
            raise HTTPException(status_code=422, detail="Encrypted PDFs are not accepted")
        page_count = len(reader.pages)
        if page_count < 1:
            raise HTTPException(status_code=422, detail="PDF has no pages")
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=415, detail="Invalid PDF") from exc

    return pdf, page_count, hashlib.sha256(pdf).hexdigest()
