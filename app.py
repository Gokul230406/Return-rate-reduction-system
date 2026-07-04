from flask import Flask, request, jsonify, send_from_directory, send_file
import os
import sys
import base64

# Add src to path to import LocalDatabaseManager
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))
from local_db import LocalDatabaseManager

app = Flask(__name__, static_folder='ui design')
db = LocalDatabaseManager()

# ── API ROUTES ──────────────────────────────────────────────────────────────

@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    email = data.get('email')
    if not email:
        return jsonify({"status": "error", "message": "Email is required"}), 400
    
    user = db.get_user(email)
    if not user:
        user = {"email": email, "name": email.split('@')[0]}
        db.save_user(user)
    
    return jsonify({"status": "success", "message": "Login successful", "user": user}), 200

@app.route('/api/add-to-cart', methods=['POST'])
def add_to_cart():
    data = request.json
    email = data.get('email', 'Anonymous')
    item = data.get('item')
    if not item:
        return jsonify({"status": "error", "message": "Item details required"}), 400
    
    db.add_to_cart(email, item)
    return jsonify({"status": "success", "message": "Item added to cart"}), 200

@app.route('/api/get-cart/<email>', methods=['GET'])
def get_cart(email):
    cart = db.get_cart(email)
    return jsonify(cart), 200

@app.route('/api/create-order', methods=['POST'])
def create_order():
    data = request.json
    db.create_order(data)
    # Clear cart if email provided
    email = data.get('email')
    if email and email != 'Anonymous':
        db.clear_cart(email)
    return jsonify({"status": "success", "message": "Order created"}), 200

@app.route('/api/measurements/sync', methods=['POST'])
def sync_measurements():
    data = request.json
    email = data.get('email')
    if not email:
        return jsonify({"status": "error", "message": "Email is required"}), 400
        
    try:
        import json
        with open('db.json', 'r') as f:
            db_data = json.load(f)
            
        meas = db_data.get("latest_measurement")
        if not meas:
            return jsonify({"status": "error", "message": "No AI scans found. Please run BodyScan first."}), 400
            
        success = db.update_user_measurement(email, meas)
        if success:
            return jsonify({"status": "success", "message": "Measurements synced to account!", "data": meas}), 200
        else:
            return jsonify({"status": "error", "message": "User not found"}), 404
            
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/reviews/<int:product_id>', methods=['GET'])
def get_reviews(product_id):
    reviews = db.get_reviews(product_id)
    return jsonify(reviews), 200

@app.route('/api/reviews', methods=['POST'])
def add_review():
    data = request.json
    product_id = data.get('product_id')
    review_data = {
        "user": data.get('user', 'Anonymous'),
        "text": data.get('text', ''),
        "rating": data.get('rating', 5)
    }
    if not product_id or not review_data["text"]:
        return jsonify({"status": "error", "message": "Missing product_id or text"}), 400
    
    db.add_review(product_id, review_data)
    return jsonify({"status": "success", "message": "Review added"}), 200

# AI / Chat support (Shopping & Translation Guide)
import requests
import json

@app.route('/api/chat', methods=['POST'])
def ai_chat():
    try:
        data = request.json
        user_message = data.get('message', '')
        if not user_message:
            return jsonify({"status": "error", "message": "No message provided"}), 400

        print(f"Chat request: {user_message}", flush=True)

        api_key = "AIzaSyDiYQ5JUnci1Erac6oxzPI9O4I8rBH0YIc"
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={api_key}"
        headers = {'Content-Type': 'application/json'}
        payload = {
            "systemInstruction": {
                "parts": [{
                    "text": "You are a helpful AI Shopping & Translation assistant for ShopWave. "
                            "1. Answer product and shopping queries. "
                            "2. Act as a professional translator if the user asks to translate something. "
                            "Reply concisely and use the same language as the user unless asked otherwise."
                }]
            },
            "contents": [{"role": "user", "parts": [{"text": user_message}]}]
        }

        import time
        # Try up to 2 times with a short delay for rate limit errors
        for attempt in range(2):
            response = requests.post(url, headers=headers, json=payload, timeout=15)
            response_data = response.json()

            if response.status_code == 200 and 'candidates' in response_data:
                reply = response_data['candidates'][0]['content']['parts'][0]['text']
                return jsonify({"status": "success", "reply": reply}), 200

            elif response.status_code == 429:
                # Quota/rate limit - wait and retry once
                if attempt == 0:
                    time.sleep(5)
                    continue
                else:
                    print("Quota exhausted after retry")
                    return jsonify({
                        "status": "success",
                        "reply": "⚠️ The AI is temporarily unavailable due to API quota limits. Please wait a minute and try again, or contact support to upgrade the plan."
                    }), 200
            else:
                err_msg = response_data.get('error', {}).get('message', 'Unknown error')
                print(f"API Error {response.status_code}: {err_msg}")
                return jsonify({"status": "error", "message": "AI currently unavailable"}), 503

    except Exception as e:
        print(f"CHAT ERROR: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/virtual-tryon', methods=['POST'])
def virtual_tryon():
    try:
        data = request.json
        person_b64 = data.get('person_image', '')
        garment_b64 = data.get('garment_image', '')
        category = data.get('category', 'top')

        if not person_b64 or not garment_b64:
            return jsonify({"status": "error", "message": "Both images are required"}), 400

        # Clean base64 data URL headers if present
        if ',' in person_b64:
            person_mime = person_b64.split(';')[0].replace('data:', '')
            person_b64 = person_b64.split(',')[1]
        else:
            person_mime = "image/jpeg"

        if ',' in garment_b64:
            garment_mime = garment_b64.split(';')[0].replace('data:', '')
            garment_b64 = garment_b64.split(',')[1]
        else:
            garment_mime = "image/jpeg"

        api_key = "AIzaSyDiYQ5JUnci1Erac6oxzPI9O4I8rBH0YIc"
        # Use the image generation capable model
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash-preview-image-generation:generateContent?key={api_key}"

        headers = {'Content-Type': 'application/json'}
        payload = {
            "contents": [{
                "parts": [
                    {"text": (
                        f"You are a professional virtual try-on AI. "
                        f"The first image is a person. The second image is a {category} garment. "
                        f"Generate a realistic photo of the person wearing that exact garment. "
                        f"Preserve the person's face, skin tone, pose, and body shape. "
                        f"The garment should fit naturally on the body with realistic shadows and folds."
                    )},
                    {"inline_data": {"mime_type": person_mime, "data": person_b64}},
                    {"inline_data": {"mime_type": garment_mime, "data": garment_b64}}
                ]
            }],
            "generationConfig": {
                "responseModalities": ["IMAGE", "TEXT"]
            }
        }

        import time
        response = requests.post(url, headers=headers, json=payload, timeout=60)
        print(f"TRY-ON STATUS: {response.status_code}", flush=True)
        
        try:
            res_data = response.json()
        except Exception:
            print(f"TRY-ON RAW RESPONSE: {response.text[:500]}", flush=True)
            return jsonify({"status": "error", "message": f"Server returned invalid response (status {response.status_code})"}), 500

        if response.status_code == 200 and 'candidates' in res_data:
            # Look for image part in response
            parts = res_data['candidates'][0]['content']['parts']
            for part in parts:
                if 'inlineData' in part:
                    img_data = part['inlineData']['data']
                    mime = part['inlineData'].get('mimeType', 'image/png')
                    image_url = f"data:{mime};base64,{img_data}"
                    return jsonify({"status": "success", "image_url": image_url}), 200
            # No image found — return description text instead
            text = parts[0].get('text', 'No image generated') if parts else 'Empty response'
            print(f"TRY-ON NO IMAGE PART: {text[:200]}", flush=True)
            return jsonify({"status": "error", "message": "AI returned text instead of image. Try a different image."}), 500
        else:
            err = res_data.get('error', {})
            err_msg = err.get('message', 'Unknown API error')
            err_code = err.get('code', response.status_code)
            print(f"TRY-ON API ERROR {err_code}: {err_msg}", flush=True)
            return jsonify({"status": "error", "message": f"API Error {err_code}: {err_msg}"}), 500

    except Exception as e:
        print(f"TRY-ON ERROR: {str(e)}", flush=True)
        return jsonify({"status": "error", "message": str(e)}), 500


# ── ADMIN DATA ROUTE ──────────────────────────────────────────────────────────

@app.route('/api/admin/users', methods=['GET'])
def admin_get_users():
    try:
        import json
        db_path = 'db.json'
        if os.path.exists(db_path):
            with open(db_path, 'r') as f:
                data = json.load(f)
            return jsonify({
                "status": "success",
                "users": list(data.get("users", {}).values()),
                "orders": data.get("orders", []),
                "carts": data.get("carts", {})
            }), 200
        return jsonify({"status": "error", "message": "Database not found"}), 404
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/')
def index():
    return send_from_directory(app.static_folder, 'index.html')

@app.route('/<path:path>')
def serve_static(path):
    return send_from_directory(app.static_folder, path)

@app.route('/api/admin/download-db', methods=['GET'])
def admin_download_db():
    try:
        return send_file('db.json', as_attachment=True)
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5001)

