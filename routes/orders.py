from flask import Blueprint, jsonify, request
from config.firebase import db
from firebase_admin import firestore

# Создаем блюпринт для маршрутизации заказов
orders_bp = Blueprint('orders', __name__)

# Путь для создания нового заказа на сервере
@orders_bp.route("/orders", methods=["POST"])
def create_order():
    if db is None:
        return jsonify({"error": "База данных недоступна"}), 500
    
    # Считываем переданный JSON-объект с клиента
    data = request.json
    if not data or "customer" not in data or "items" not in data:
        return jsonify({"error": "Неполные данные заказа."}), 400

    try:
        # Формируем структуру заказа для сохранения в Firebase Firestore
        new_order = {
            "customer": data["customer"],
            "items": data["items"],
            "total": data.get("total", 0),
            "userId": data.get("userId"),
            "status": "Новый",
            "created_at": firestore.SERVER_TIMESTAMP
        }
        # Добавляем документ в коллекцию orders
        _, doc_ref = db.collection("orders").add(new_order)
        print(f"Получен новый заказ! ID в Firebase: {doc_ref.id}")
        return jsonify({"success": True, "order_id": doc_ref.id}), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# Путь для получения истории заказов
@orders_bp.route("/orders", methods=["GET"])
def get_orders():
    if db is None:
        return jsonify({"error": "База данных недоступна"}), 500

    try:
        # Проверяем, передан ли фильтр по индификатору пользователя userId
        user_id = request.args.get("userId")
        orders_ref = db.collection("orders")

        if user_id:
            # Получаем только заказы соответствующего пользователя
            query = orders_ref.where(filter=firestore.FieldFilter("userId", "==", user_id))
            docs = query.stream()
        else:
            # Иначе отдаем все заказы, если фильтр пуст
            docs = orders_ref.stream()

        orders_list = []
        for doc in docs:
            order_data = doc.to_dict()
            order_data["id"] = doc.id
            # Безопасно преобразуем серверное время Firestore к строковому формату ISO для JSON-сериализации
            if "created_at" in order_data and order_data["created_at"]:
                try:
                    order_data["created_at"] = order_data["created_at"].isoformat()
                except AttributeError:
                    order_data["created_at"] = str(order_data["created_at"])
            orders_list.append(order_data)

        return jsonify(orders_list), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
