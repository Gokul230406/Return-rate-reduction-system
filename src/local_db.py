import json
import os
from datetime import datetime

class LocalDatabaseManager:
    """
    Manages a local JSON file as a database for simple backend functionality.
    """
    def __init__(self, file_path="db.json"):
        self.file_path = file_path
        if not os.path.exists(self.file_path):
            self._save({"users": {}, "carts": {}, "orders": [], "reviews": {}})

    def _load(self):
        with open(self.file_path, 'r') as f:
            return json.load(f)

    def _save(self, data):
        with open(self.file_path, 'w') as f:
            json.dump(data, f, indent=2)

    def add_to_cart(self, email, item):
        data = self._load()
        if email not in data["carts"]:
            data["carts"][email] = []
        
        # Check if item exists (by id)
        existing = next((i for i in data["carts"][email] if i["id"] == item["id"]), None)
        if existing:
            existing["size"] = item["size"] # Update size
        else:
            data["carts"][email].append(item)
            
        self._save(data)
        return True

    def get_cart(self, email):
        data = self._load()
        return data["carts"].get(email, [])

    def clear_cart(self, email):
        data = self._load()
        data["carts"][email] = []
        self._save(data)
        return True

    def create_order(self, order_data):
        data = self._load()
        order_data["timestamp"] = datetime.now().isoformat()
        data["orders"].append(order_data)
        self._save(data)
        return True

    def save_user(self, user_data):
        data = self._load()
        email = user_data["email"]
        data["users"][email] = user_data
        self._save(data)
        return True

    def get_user(self, email):
        data = self._load()
        return data["users"].get(email)

    def update_user_measurement(self, email, measurement_data):
        data = self._load()
        if email in data["users"]:
            data["users"][email]["measurement"] = measurement_data
            self._save(data)
            return True
        return False

    def add_review(self, product_id, review_data):
        data = self._load()
        pid = str(product_id)
        if pid not in data["reviews"]:
            data["reviews"][pid] = []
        
        review_data["timestamp"] = datetime.now().isoformat()
        data["reviews"][pid].append(review_data)
        self._save(data)
        return True

    def get_reviews(self, product_id):
        data = self._load()
        return data["reviews"].get(str(product_id), [])
