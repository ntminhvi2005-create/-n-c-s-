import os
import django
import random

# 1. Thiết lập môi trường để chạy độc lập
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'smartecommerce.settings')
django.setup()

from django.contrib.auth import get_user_model
from core.models import Product, UserInteraction, Category

User = get_user_model()

def run_seed():
    print("🚀 Đang dọn dẹp dữ liệu cũ...")
    UserInteraction.objects.all().delete()
    Product.objects.all().delete()
    Category.objects.all().delete()
    User.objects.filter(is_superuser=False).delete()

    print("📦 Đang tạo Danh mục...")
    cats = {
        'Phone': Category.objects.create(name="Điện thoại"),
        'Laptop': Category.objects.create(name="Laptop"),
        'Accessory': Category.objects.create(name="Phụ kiện"),
    }

    # KHO ẢNH THẬT ĐƯỢC LẤY TỪ 7 SẢN PHẨM CỦA EM
    phone_links = [
        'https://tranphumobile.com/wp-content/uploads/2024/11/iphone-15-pro-vs-iphone-15-pro-max-256gb-512gb-1tb-mau-titan-den.jpg',
        'https://viostore.vn/wp-content/uploads/2024/09/1-7.png'
    ]
    laptop_links = [
        'https://qmacstore.com/_next/image?url=https%3A%2F%2Fcdn.qmacstore.com%2Fmbp142023m3silver-1-640x640.webp&w=1920&q=100',
        'https://laptopgiasi.vn/wp-content/uploads/2024/01/Mua-Ban-Laptop-Dell-XPS-15-9530-Gia-Si-Re-Moi-Cu-Core-i7-13800H-Laptopgiasi-vn-Card-Roi-Sang-Trong-Mong-Nhe-5.jpg'
    ]
    acc_links = [
        'https://www.duchuymobile.com/images/detailed/88/airpods-pro-gen-2-magsafe-charge-usb-c-trang.jpg',
        'https://anphat.com.vn/media/product/53888_logitech_master_4_pale_grey__1_.png',
        'https://hdradio.vn/upload/hinhanh/tai-nghe/Sony/WH-1000MX5/Black/sony-wh-1000xm5-black.jpg'
    ]

    print("💻 Đang tự động sinh 50 Sản phẩm với ảnh thật...")
    products_data = []
    
    # 1. Sinh 20 Điện thoại
    brands_phone = ['Apple iPhone', 'Samsung Galaxy', 'Xiaomi', 'Oppo']
    for i in range(1, 21):
        brand = random.choice(brands_phone)
        name = f"{brand} Model {i} Pro"
        products_data.append({
            "name": name,
            "price": random.randint(10, 30) * 1000000,
            "category": cats['Phone'],
            "basic": f"Điện thoại {brand} thế hệ mới, màn hình sắc nét, camera chụp đêm xuất sắc.",
            "specs": {"CPU": "Octa-core 3.2GHz", "RAM": f"{random.choice([8, 12, 16])}GB", "Storage": f"{random.choice([128, 256, 512])}GB"},
            "image_url": random.choice(phone_links)  # Dùng ảnh thật
        })

    # 2. Sinh 15 Laptop
    brands_laptop = ['MacBook Pro', 'Dell XPS', 'Asus ROG', 'ThinkPad']
    for i in range(1, 16):
        brand = random.choice(brands_laptop)
        name = f"{brand} Gen {i}"
        products_data.append({
            "name": name,
            "price": random.randint(15, 50) * 1000000,
            "category": cats['Laptop'],
            "basic": f"Laptop {brand} thiết kế nguyên khối, hiệu năng khủng, tản nhiệt cực tốt.",
            "specs": {"CPU": random.choice(["Core i7 13th Gen", "Core i9 14th Gen", "Apple M3 Pro"]), "RAM": f"{random.choice([16, 32])}GB", "SSD": f"{random.choice([512, 1024])}GB"},
            "image_url": random.choice(laptop_links)  # Dùng ảnh thật
        })

    # 3. Sinh 15 Phụ kiện
    brands_acc = ['Tai nghe Sony', 'Chuột Logitech', 'Bàn phím cơ Keychron', 'Apple AirPods']
    for i in range(1, 16):
        brand = random.choice(brands_acc)
        name = f"{brand} Series {i}"
        products_data.append({
            "name": name,
            "price": random.randint(1, 5) * 1000000,
            "category": cats['Accessory'],
            "basic": f"Phụ kiện {brand} chính hãng, kết nối không dây độ trễ thấp, pin siêu trâu.",
            "specs": {"Type": "Wireless 2.4GHz/Bluetooth", "Battery": f"{random.randint(20, 80)} hours", "Weight": f"{random.randint(50, 200)}g"},
            "image_url": random.choice(acc_links)  # Dùng ảnh thật
        })

    db_products = []
    for p in products_data:
        prod = Product.objects.create(
            name=p["name"], price=p["price"], category=p["category"],
            basic_desc=p["basic"], specs_json=p["specs"], image_url=p["image_url"]
        )
        db_products.append(prod)

    print("👥 Đang tạo 50 Người dùng (Users)...")
    users = []
    for i in range(1, 51):
        user, created = User.objects.get_or_create(username=f'khachhang_{i}', defaults={'email': f'user{i}@test.com'})
        if created:
            user.set_password('123')
            user.save()
        users.append(user)

    print("🤖 Đang tạo 1500 Lịch sử hành vi giả lập cho AI học...")
    phones = [p for p in db_products if p.category == cats['Phone']]
    laptops = [p for p in db_products if p.category == cats['Laptop']]
    accs = [p for p in db_products if p.category == cats['Accessory']]

    actions = [('view', 1), ('view', 1), ('view', 1), ('add_to_cart', 3), ('purchase', 5)]

    for index, user in enumerate(users):
        if index < 20: 
            target_pool = random.sample(phones, 15) + random.sample(accs, 5)
        elif index < 40: 
            target_pool = random.sample(laptops, 12) + random.sample(accs, 5)
        else: 
            target_pool = random.sample(db_products, 20)

        num_interactions = random.randint(20, 40)
        for _ in range(num_interactions):
            prod = random.choice(target_pool)
            action = random.choice(actions)
            UserInteraction.objects.create(
                user=user, product=prod, action_type=action[0], weight=action[1]
            )

    print(f"✅ HOÀN TẤT! Đã tạo xong {len(db_products)} sản phẩm, {len(users)} users và {UserInteraction.objects.count()} lượt tương tác.")

if __name__ == '__main__':
    run_seed()