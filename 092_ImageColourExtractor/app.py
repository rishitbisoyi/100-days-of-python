import base64
import io
from flask import Flask, jsonify, render_template, request
import numpy as np
from PIL import Image

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB max upload

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp", "bmp"}


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def extract_top_colors(image_bytes: bytes, num_colors: int = 10, quantize_colors: int = 64) -> dict:
    """Extract the top N most common colors from an image using Pillow and NumPy."""
    img = Image.open(io.BytesIO(image_bytes))
    if img.mode != "RGB":
        img = img.convert("RGB")

    # Create a thumbnail for fast processing while preserving color distribution
    img_small = img.copy()
    img_small.thumbnail((250, 250))

    # Quantize to reduce JPEG/gradient noise into representative colors
    if quantize_colors > 0:
        quantized = img_small.quantize(colors=quantize_colors, method=Image.Quantize.MEDIANCUT)
        img_for_np = quantized.convert("RGB")
    else:
        img_for_np = img_small

    pixels = np.array(img_for_np).reshape(-1, 3)
    total_pixels = len(pixels)

    unique_colors, counts = np.unique(pixels, axis=0, return_counts=True)
    sorted_indices = np.argsort(-counts)

    top_colors = []
    for idx in sorted_indices[:num_colors]:
        r, g, b = (int(c) for c in unique_colors[idx])
        count = int(counts[idx])
        percentage = round((count / total_pixels) * 100, 2)
        hex_code = f"#{r:02X}{g:02X}{b:02X}"
        # Perceived luminance for readable text contrast on the swatch
        luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255
        text_color = "#1E293B" if luminance > 0.6 else "#FFFFFF"

        top_colors.append({
            "hex": hex_code,
            "rgb": f"rgb({r}, {g}, {b})",
            "r": r,
            "g": g,
            "b": b,
            "count": count,
            "percentage": percentage,
            "text_color": text_color,
        })

    # Encode a preview image as base64
    preview_buf = io.BytesIO()
    img.thumbnail((800, 800))
    img.save(preview_buf, format="PNG")
    preview_b64 = base64.b64encode(preview_buf.getvalue()).decode("utf-8")

    return {
        "colors": top_colors,
        "preview": f"data:image/png;base64,{preview_b64}",
        "total_pixels_sampled": total_pixels,
    }


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/extract", methods=["POST"])
def api_extract():
    if "image" not in request.files:
        return jsonify({"error": "No image file provided."}), 400

    file = request.files["image"]
    if file.filename == "":
        return jsonify({"error": "No file selected."}), 400

    if not allowed_file(file.filename):
        return jsonify({"error": "Unsupported file type. Please upload PNG, JPG, GIF, WEBP, or BMP."}), 400

    try:
        image_bytes = file.read()
        result = extract_top_colors(image_bytes, num_colors=10)
        return jsonify(result)
    except Exception as exc:
        return jsonify({"error": f"Failed to process image: {exc}"}), 500


if __name__ == "__main__":
    app.run(debug=True, port=5000)
