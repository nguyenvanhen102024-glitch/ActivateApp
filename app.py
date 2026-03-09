from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from datetime import date, timedelta
import secrets

app = Flask(__name__)

# mýql local

# app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
import os#railway là sài như vậy
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get("DATABASE_URL")
db = SQLAlchemy(app)

# =========================
# DATABASE MODEL
# =========================
class Device(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    device_id = db.Column(db.String(100), unique=True, nullable=False)
    first_install = db.Column(db.Date, nullable=False)
    expire_date = db.Column(db.Date)
    activated = db.Column(db.Boolean, default=False)
    token = db.Column(db.String(200))

@app.route("/")
def home():
    return "Server OK 8000"
# =========================
# CHECK DEVICE
# =========================
@app.route("/check-device", methods=["POST"])
def check_device():

    data = request.get_json() #data = request.get_json() là dòng dùng để lấy dữ liệu JSON mà app Android gửi lên server đó Hên 👌
    if not data:
        return jsonify({"error": "Invalid JSON"}), 400

    device_id = data.get("device_id")
    if not device_id:
        return jsonify({"error": "Missing device_id"}), 400
# lấy db ra by id device:
    device = Device.query.filter_by(device_id=device_id).first()

    today = date.today()

    # 1️⃣ Nếu chưa tồn tại → tạo trial
    if not device:
        expire = today + timedelta(days=1)

        device = Device(
            device_id=device_id,
            first_install=today,
            expire_date=expire,
            activated=False
        )

        db.session.add(device)
        db.session.commit()

        return jsonify({
            "status": "trial",
            "expire_date": expire.isoformat(),
            "token": None
        })

    # 2️⃣ Nếu đã kích hoạt
    if device.activated:
        return jsonify({
            "status": "activated",
            "expire_date": device.expire_date.isoformat() if device.expire_date else None,
            "token": device.token
        })

    # 3️⃣ Nếu hết hạn
    if device.expire_date and today > device.expire_date:
        return jsonify({
            "status": "expired",
            "expire_date": device.expire_date.isoformat(),
            "token": None
        })

    # 4️⃣ Còn lại là trial
    return jsonify({
        "status": "trial",
        "expire_date": device.expire_date.isoformat() if device.expire_date else None,
        "token": None
    })
# =========================
# ACTIVATE DEVICE
# =========================
@app.route("/activate", methods=["POST"])
def activate_device():

    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Invalid JSON"}), 400

    device_id = data.get("device_id")
    key = data.get("key")

    if not device_id or not key:
        return jsonify({"error": "Missing data"}), 400

    # key mẫu (sau này Hên có thể tạo động theo device_id)
    MASTER_KEY = "HEN-2026-PRO"

    if key != MASTER_KEY:
        return jsonify({"status": "invalid_key"}), 401

    device = Device.query.filter_by(device_id=device_id).first()

    if not device:
        return jsonify({"error": "Device not found"}), 404

    # Nếu đã kích hoạt rồi
    if device.activated:
        return jsonify({
            "status": "already_activated",
            "token": device.token
        })

    # Tạo token bí mật
    token = secrets.token_hex(32)

    device.activated = True
    device.token = token
    device.expire_date = None  # bán đứt vĩnh viễn
    db.session.commit()

    return jsonify({
        "status": "activated",
        "token": token
    })
# =========================
# VALIDATE TOKEN
# =========================
@app.route("/validate-token", methods=["POST"])
def validate_token():

    data = request.json
    token = data.get("token")

    if not token:
        return jsonify({"valid": False}), 401

    device = Device.query.filter_by(token=token).first()

    if not device:
        return jsonify({"valid": False}), 401

    return jsonify({"valid": True})


# =========================
# RUN SERVER
# =========================
# if __name__ == "__main__":
#     with app.app_context():
#         db.create_all()
#
#     app.run(host="0.0.0.0", port=8000)
if __name__ == "__main__": # railway
    with app.app_context():
        db.create_all()