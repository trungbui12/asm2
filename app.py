from flask import Flask, render_template, request, redirect, url_for
from pymongo import MongoClient
from datetime import datetime

app = Flask(__name__)

# ==== Kết nối MongoDB ====
client = MongoClient("mongodb+srv://admin:admin123@cluster0.t5alqb9.mongodb.net/?retryWrites=true&w=majority&appName=Cluster0")
db = client["ecommerce"]
orders = db["orders"]

# ==== Trang chủ - danh sách đơn hàng ====
@app.route('/')
def index():
    data = list(orders.find().sort("created_at", -1))
    return render_template('index.html', orders=data)

# ==== Form thêm đơn hàng ====
@app.route('/add', methods=['GET', 'POST'])
def add_order():
    if request.method == 'POST':
        order_id = request.form['order_id']
        customer_name = request.form['customer_name']
        items_raw = request.form['items']
        items = []
        total = 0
        for line in items_raw.split('\n'):
            parts = line.split(',')
            if len(parts) == 3:
                name, qty, price = parts
                qty, price = int(qty), int(price)
                items.append({"product_name": name.strip(), "quantity": qty, "price": price})
                total += qty * price
        order = {
            "order_id": order_id,
            "customer_name": customer_name,
            "items": items,
            "total_amount": total,
            "status": "Pending",
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }
        orders.insert_one(order)
        return redirect(url_for('index'))
    return render_template('add_order.html')

# ==== Cập nhật trạng thái đơn ====
@app.route('/edit/<order_id>', methods=['GET', 'POST'])
def edit_order(order_id):
    order = orders.find_one({"order_id": order_id})
    if not order:
        return "Không tìm thấy đơn hàng", 404
    if request.method == 'POST':
        status = request.form['status']
        orders.update_one(
            {"order_id": order_id},
            {"$set": {"status": status, "updated_at": datetime.utcnow()}}
        )
        return redirect(url_for('index'))
    return render_template('edit_order.html', order=order)

# ==== Thống kê đơn hàng ====
@app.route('/stats')
def stats():
    # Thống kê theo trạng thái
    status_stats = list(orders.aggregate([
        {"$group": {"_id": "$status", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}}
    ]))
    # Doanh thu theo ngày
    daily_stats = list(orders.aggregate([
        {"$group": {
            "_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$created_at"}},
            "daily_revenue": {"$sum": "$total_amount"},
            "orders_count": {"$sum": 1}
        }},
        {"$sort": {"_id": -1}},
        {"$limit": 10}
    ]))
    return render_template('stats.html', status_stats=status_stats, daily_stats=daily_stats)

if __name__ == '__main__':
    app.run(debug=True, port=5000)
