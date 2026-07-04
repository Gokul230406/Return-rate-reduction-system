import json
import os
from datetime import datetime

class DatabaseManager:
    """
    Manages data operations for the 3D Body Measurement app.
    Saves directly to the local db.json file to integrate with ShopWave.
    """
    def __init__(self):
        self.file_path = "db.json"

    def connect(self):
        """Mock connection for compatibility."""
        return True

    def save_measurement(self, measurement_data: dict, size_suggestion: str):
        """
        Saves the measurement data to db.json as the latest_measurement.
        """
        try:
            if os.path.exists(self.file_path):
                with open(self.file_path, 'r') as f:
                    data = json.load(f)
            else:
                data = {"users": {}, "carts": {}, "orders": [], "reviews": {}}
                
            data["latest_measurement"] = {
                "timestamp": datetime.now().isoformat(),
                "measurements_cm": measurement_data,
                "size_suggestion": size_suggestion
            }
            
            with open(self.file_path, 'w') as f:
                json.dump(data, f, indent=2)
                
            print("Measurement successfully saved to local database!")
            return True
        except Exception as e:
            print(f"Error saving measurement: {e}")
            return False
