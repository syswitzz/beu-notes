import tempfile

import pytest
from fastapi import HTTPException, UploadFile
from PIL import Image

from app.services.files import normalize_uploads


def image_upload(name: str, color: str) -> UploadFile:
    stream = tempfile.SpooledTemporaryFile()
    Image.new("RGB", (32, 32), color).save(stream, format="PNG")
    stream.seek(0)
    return UploadFile(filename=name, file=stream, headers={"content-type": "image/png"})


@pytest.mark.asyncio
async def test_images_are_combined_into_pdf():
    pdf, pages, checksum = await normalize_uploads(
        [image_upload("one.png", "white"), image_upload("two.png", "black")]
    )
    assert pdf.startswith(b"%PDF-")
    assert pages == 2
    assert len(checksum) == 64


@pytest.mark.asyncio
async def test_rejects_unsupported_content():
    upload = UploadFile(
        filename="notes.txt",
        file=tempfile.SpooledTemporaryFile(),
        headers={"content-type": "text/plain"},
    )
    upload.file.write(b"not a pdf")
    upload.file.seek(0)
    with pytest.raises(HTTPException):
        await normalize_uploads([upload])
