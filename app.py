import base64
import os
from io import BytesIO

from flask import Flask, render_template, request
from PIL import Image, ImageOps

from vision import PROVIDER_NAMES, VisionError, analyze

app = Flask(__name__)
MAX_IMAGE_BYTES = 5 * 1024 * 1024
MAX_IMAGE_PIXELS = 16_000_000
app.config.update(MAX_CONTENT_LENGTH=6 * 1024 * 1024, MAX_FORM_PARTS=4)


def prepare_image(data):
    with Image.open(BytesIO(data), formats=("JPEG", "PNG")) as source:
        if min(source.size) < 5 or source.width * source.height > MAX_IMAGE_PIXELS:
            raise ValueError("Размеры изображения выходят за допустимые пределы.")
        photo = ImageOps.exif_transpose(source)
        photo.thumbnail((1600, 1600))
        output = BytesIO()
        photo.convert("RGB").save(output, format="JPEG", quality=88)
    return output.getvalue()


def render_page(**context):
    provider = os.environ.get("VISION_PROVIDER", "vk").strip().lower()
    return render_template(
        "index.html", provider=PROVIDER_NAMES.get(provider, "Провайдер не выбран"), **context
    )


@app.get("/healthz")
def health():
    return {"status": "ok"}


@app.errorhandler(413)
def upload_too_large(_error):
    return render_page(error="Максимальный размер файла — 5 МБ."), 413


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "GET":
        return render_page()

    upload = request.files.get("image")
    data = upload.read(MAX_IMAGE_BYTES + 1) if upload else b""
    if not data:
        return render_page(error="Выбери непустое изображение."), 400
    if len(data) > MAX_IMAGE_BYTES:
        return upload_too_large(None)

    try:
        jpeg = prepare_image(data)
    except (OSError, ValueError, Image.DecompressionBombError):
        return render_page(error="Выбери исправный JPEG или PNG от 5 × 5 пикселей до 16 Мп."), 400

    photo_url = "data:image/jpeg;base64," + base64.b64encode(jpeg).decode("ascii")
    provider = os.environ.get("VISION_PROVIDER", "vk").strip().lower()
    try:
        objects = analyze(provider, jpeg, photo_url)
    except VisionError as error:
        return render_page(photo=photo_url, error=str(error)), error.status

    return render_page(photo=photo_url, objects=objects)
