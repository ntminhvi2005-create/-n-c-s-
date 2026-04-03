import random
from django.contrib.auth import get_user_model
from core.models import Product, UserInteraction, Category

User = get_user_model()

def run_seed():
    print("🚀 Đang dọn dẹp dữ liệu cũ...")
    UserInteraction.objects.all().delete()
    Product.objects.all().delete()
    Category.objects.all().delete()
    # Chỉ xóa user thường, giữ lại superuser (admin) của em
    User.objects.filter(is_superuser=False).delete()

    print("📦 Đang tạo Danh mục...")
    cat_phone = Category.objects.create(name="Điện thoại")
    cat_laptop = Category.objects.create(name="Laptop")
    cat_acc = Category.objects.create(name="Phụ kiện")

    print("💻 Đang tạo Sản phẩm...")
    products_data = [
        # Nhóm Apple
        {"name": "iPhone 15 Pro Max", "price": 29990000, "basic": "Điện thoại xịn nhất của Apple, chụp ảnh siêu nét.", "specs": {"CPU": "A17 Pro", "RAM": "8GB", "Storage": "256GB"}},
        {"name": "MacBook Pro M3 14-inch", "price": 39990000, "basic": "Laptop siêu mượt, pin trâu, hợp làm đồ họa.", "specs": {"CPU": "Apple M3", "RAM": "16GB", "Storage": "512GB"}},
        {"name": "AirPods Pro 2", "price": 5990000, "basic": "Tai nghe chống ồn đỉnh cao của Apple.", "specs": {"Type": "In-ear", "ANC": "Yes", "Chip": "H2"}},
        
        # Nhóm Windows/Android
        {"name": "Samsung Galaxy S24 Ultra", "price": 31990000, "basic": "Điện thoại Android đỉnh cao, có bút S-Pen tiện lợi.", "specs": {"CPU": "Snapdragon 8 Gen 3", "RAM": "12GB", "Camera": "200MP"}},
        {"name": "Dell XPS 15 9530", "price": 42000000, "basic": "Màn hình đẹp xuất sắc, thiết kế mỏng nhẹ sang trọng.", "specs": {"CPU": "Core i7-13700H", "RAM": "16GB", "Screen": "15.6 inch OLED"}},
        
        # Nhóm Phụ kiện chung
        {"name": "Chuột Logitech MX Master 3S", "price": 2500000, "basic": "Chuột làm việc êm ái, ôm tay, cuộn siêu nhanh.", "specs": {"DPI": "8000", "Sensor": "Darkfield", "Battery": "70 days"}},
        {"name": "Tai nghe Sony WH-1000XM5", "price": 7500000, "basic": "Chùm tai chống ồn, nghe nhạc cực hay.", "specs": {"Type": "Over-ear", "ANC": "Yes", "Battery": "30 hours"}},
    ]

    db_products = []
    for p in products_data:
        prod = Product.objects.create(
            name=p["name"],
            price=p["price"],
            basic_desc=p["basic"],
            specs_json=p["specs"]
        )
        db_products.append(prod)

    # Tách nhóm sản phẩm để lát nữa cho User tương tác
    apple_products = db_products[0:3]
    win_android_products = db_products[3:5]
    accessory_products = db_products[5:7]

    print("👥 Đang tạo 15 Người dùng giả lập (Persona)...")
    users = []
    for i in range(1, 16):
        user = User.objects.create_user(username=f'khachhang_{i}', email=f'kh{i}@test.com', password='123')
        users.append(user)

    print("🤖 Đang tạo Lịch sử hành vi (Dữ liệu cho AI học)...")
    actions = [('view', 1), ('add_to_cart', 3), ('purchase', 5)]

    for index, user in enumerate(users):
        # Chia phe: 5 ông đầu cuồng Apple, 5 ông giữa cuồng Win/Android, 5 ông cuối cuồng Phụ kiện
        if index < 5:
            target_products = apple_products + random.sample(accessory_products, 1)
        elif index < 10:
            target_products = win_android_products + random.sample(accessory_products, 1)
        else:
            target_products = accessory_products + random.sample(db_products, 1)

        # Bơm tương tác ngẫu nhiên vào các sản phẩm mục tiêu
        for prod in target_products:
            # Tạo 2-5 tương tác ngẫu nhiên cho mỗi sản phẩm
            num_interactions = random.randint(2, 5)
            for _ in range(num_interactions):
                action = random.choice(actions)
                UserInteraction.objects.create(
                    user=user,
                    product=prod,
                    action_type=action[0],
                    weight=action[1]
                )

    print(f"✅ Hoàn tất! Đã tạo xong {len(db_products)} sản phẩm và {UserInteraction.objects.count()} lượt tương tác.")

# Khởi chạy
run_seed()