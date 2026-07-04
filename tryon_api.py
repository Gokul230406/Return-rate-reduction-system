"""
tryon_api.py
───────────────────────────────────────────────────────────────────────────────
FastAPI server for the AI Virtual Try-On system.

Endpoints:
  POST /api/tryon/generate          — generate try-on result via Gemini
  POST /api/admin/upload-tryon      — upload reference image for a product
  GET  /api/admin/products          — list products + reference image status
  GET  /api/tryon/status            — health check
  GET  /                            — serves the try-on UI (tryon.html)

Run with:
  uvicorn tryon_api:app --reload --port 8000
───────────────────────────────────────────────────────────────────────────────
"""

import os
import sys
import json
import logging
from pathlib import Path

from fastapi import FastAPI, File, Form, UploadFile, HTTPException
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

# Add src to path
sys.path.append(str(Path(__file__).parent / "src"))
from gemini_tryon import generate_tryon

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ── Paths ──────────────────────────────────────────────────────────────────────
BASE_DIR        = Path(__file__).parent
UI_DIR          = BASE_DIR / "ui design"
REF_DIR         = BASE_DIR / "tryon_references"
PRODUCTS_DB     = BASE_DIR / "tryon_products.json"

# Ensure the reference directory exists
REF_DIR.mkdir(exist_ok=True)

# ── Product catalogue (mirrors data.js) ────────────────────────────────────────
DEFAULT_PRODUCTS = [
    {"id": 1, "name": "George Men's Classic Pique Polo Shirt, S-3XL", "color": "Blue",   "material": "cotton"},
    {"id": 2, "name": "Louis Philippe Men's Formal Solid Shirt",       "color": "Light Blue", "material": "cotton"},
    {"id": 3, "name": "Time and Tru Women's Flutter Sleeve Summer Dress", "color": "Floral", "material": "cotton"},
    {"id": 4, "name": "Athletic Works Men's Fleece Pullover Hoodie",   "color": "Grey",   "material": "polyester"},
    {"id": 5, "name": "George Men's Unstructured Suit Separates Blazer", "color": "Navy", "material": "linen"},
]

def load_products() -> list:
    if PRODUCTS_DB.exists():
        with open(PRODUCTS_DB) as f:
            return json.load(f)
    return DEFAULT_PRODUCTS

def save_products(data: list):
    with open(PRODUCTS_DB, "w") as f:
        json.dump(data, f, indent=2)

# ── App ────────────────────────────────────────────────────────────────────────
app = FastAPI(title="Walmart Virtual Try-On API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve the UI static files
app.mount("/ui", StaticFiles(directory=str(UI_DIR)), name="ui")

# ── Routes ─────────────────────────────────────────────────────────────────────

@app.get("/")
async def serve_tryon_page():
    return FileResponse(str(UI_DIR / "tryon.html"))

@app.get("/admin-tryon")
async def serve_admin_page():
    return FileResponse(str(UI_DIR / "admin_tryon.html"))

@app.get("/api/tryon/status")
async def status():
    api_key_set = bool(os.environ.get("GOOGLE_API_KEY"))
    products = load_products()
    refs_present = {
        p["id"]: (REF_DIR / f"product_{p['id']}.png").exists()
        for p in products
    }
    return {
        "status": "running",
        "gemini_api_key_configured": api_key_set,
        "reference_images": refs_present,
    }

@app.get("/api/admin/products")
async def get_products():
    products = load_products()
    for p in products:
        ref_path = REF_DIR / f"product_{p['id']}.png"
        p["has_tryon_image"] = ref_path.exists()
        p["tryon_image_url"] = f"/api/admin/tryon-image/{p['id']}" if ref_path.exists() else None
    return {"products": products}

@app.get("/api/admin/tryon-image/{product_id}")
async def get_tryon_image(product_id: int):
    path = REF_DIR / f"product_{product_id}.png"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Reference image not found.")
    return FileResponse(str(path), media_type="image/png")

@app.post("/api/admin/upload-tryon")
async def upload_tryon_reference(
    product_id: int = Form(...),
    file: UploadFile = File(...),
):
    """Admin endpoint to upload a garment reference image for a specific product."""
    allowed_types = ["image/jpeg", "image/png", "image/webp"]
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="Only JPEG, PNG, and WEBP images are allowed.")

    contents = await file.read()
    if len(contents) > 10 * 1024 * 1024:   # 10 MB limit
        raise HTTPException(status_code=413, detail="File too large. Maximum size is 10 MB.")

    save_path = REF_DIR / f"product_{product_id}.png"
    with open(save_path, "wb") as f:
        f.write(contents)

    logger.info(f"Saved try-on reference for product {product_id} → {save_path}")
    return {"success": True, "message": f"Reference image saved for product {product_id}."}

@app.post("/api/tryon/generate")
async def generate_virtual_tryon(
    product_id: int = Form(...),
    user_image: UploadFile = File(...),
):
    """
    Generate a virtual try-on result.
    Accepts the user's photo and the selected product ID.
    Returns a base64-encoded JPEG of the generated result.
    """
    # Validate input
    allowed_types = ["image/jpeg", "image/png", "image/webp"]
    if user_image.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="User image must be JPEG, PNG, or WEBP.")

    user_bytes = await user_image.read()
    if len(user_bytes) > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="User image too large. Max 10 MB.")

    # Find the product
    products = load_products()
    product = next((p for p in products if p["id"] == product_id), None)
    if not product:
        raise HTTPException(status_code=404, detail=f"Product {product_id} not found.")

    # Find the reference image
    ref_path = str(REF_DIR / f"product_{product_id}.png")
    if not Path(ref_path).exists():
        # Fall back to the product catalog image
        fallback = UI_DIR / "assets" / "images" / {
            1: "polo.png",
            2: "louisphilippe.png",
            3: "dress.png",
            4: "hoodie.png",
            5: "blazer.png",
        }.get(product_id, "polo.png")
        ref_path = str(fallback)
        logger.info(f"No admin reference image for product {product_id}, using catalog fallback.")

    # Run the Gemini pipeline
    logger.info(f"Generating try-on for product_id={product_id} — {product['name']}")
    result = generate_tryon(
        user_image_bytes=user_bytes,
        garment_image_path=ref_path,
        product_name=product["name"],
        product_color=product.get("color", ""),
    )

    if result["success"]:
        return JSONResponse({
            "success": True,
            "result_base64": result["result_base64"],
            "message": result["message"],
            "product_name": product["name"],
        })
    else:
        return JSONResponse(status_code=503, content={
            "success": False,
            "message": result["message"],
        })
