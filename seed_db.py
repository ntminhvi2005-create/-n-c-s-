import os
import django
import random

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

    # KHO ẢNH THẬT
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

    print("💻 Đang tự động sinh 50 Sản phẩm...")
    products_data = []
    
    # 1. Sinh Điện thoại
    brands_phone = ['Apple iPhone', 'Samsung Galaxy', 'Xiaomi', 'Oppo']
    for i in range(1, 21):
        brand = random.choice(brands_phone)
        products_data.append({
            "name": f"{brand} Model {i} Pro", "price": random.randint(10, 30) * 1000000,
            "category": cats['Phone'], "basic": f"Điện thoại {brand} thế hệ mới.",
            "specs": {"CPU": "Octa-core", "RAM": "8GB"}, "image_url": random.choice(phone_links)
        })

    # 2. Sinh Laptop
    brands_laptop = ['MacBook Pro', 'Dell XPS', 'Asus ROG', 'ThinkPad']
    for i in range(1, 16):
        brand = random.choice(brands_laptop)
        products_data.append({
            "name": f"{brand} Gen {i}", "price": random.randint(15, 50) * 1000000,
            "category": cats['Laptop'], "basic": f"Laptop {brand} siêu mạnh.",
            "specs": {"CPU": "Core i7", "RAM": "16GB"}, "image_url": random.choice(laptop_links)
        })

    # 3. Sinh Phụ kiện
    brands_acc = ['Tai nghe Sony', 'Chuột Logitech', 'Bàn phím cơ Keychron', 'AirPods']
    for i in range(1, 16):
        brand = random.choice(brands_acc)
        products_data.append({
            "name": f"{brand} Series {i}", "price": random.randint(1, 5) * 1000000,
            "category": cats['Accessory'], "basic": f"Phụ kiện {brand} chính hãng.",
            "specs": {"Type": "Wireless"}, "image_url": random.choice(acc_links)
        })

    db_products = []
    for p in products_data:
        prod = Product.objects.create(
            name=p["name"], price=p["price"], category=p["category"],
            basic_desc=p["basic"], specs_json=p["specs"], image_url=p["image_url"]
        )
        db_products.append(prod)

    print("👥 Đang tạo 60 Users (Chia làm 3 phân khúc sở thích rõ rệt)...")
    users = []
    for i in range(1, 61):
        user, created = User.objects.get_or_create(username=f'khachhang_{i}', defaults={'email': f'user{i}@test.com'})
        if created:
            user.set_password('123')
            user.save()
        users.append(user)

    print("🧠 Đang nhồi dữ liệu CÓ TÍNH QUY LUẬT CAO để giảm RMSE...")
    
    # CHIA CỤM SẢN PHẨM
    apple_prods = [p for p in db_products if any(x in p.name.lower() for x in ['apple', 'iphone', 'macbook', 'airpods'])]
    android_pc_prods = [p for p in db_products if any(x in p.name.lower() for x in ['samsung', 'xiaomi', 'oppo', 'dell', 'asus', 'thinkpad'])]
    audio_prods = [p for p in db_products if any(x in p.name.lower() for x in ['sony', 'logitech', 'keychron'])]

    # ĐẢM BẢO KHÔNG CÓ LIST NÀO RỖNG ĐỂ TRÁNH LỖI RANDOM
    if not apple_prods: apple_prods = db_products[:10]
    if not android_pc_prods: android_pc_prods = db_products[10:20]
    if not audio_prods: audio_prods = db_products[20:30]

    # TRỌNG SỐ
    high_intent = [('add_to_cart', 3), ('purchase', 5), ('purchase', 5)] # Thích thì mua luôn
    low_intent = [('view', 1), ('view', 1)] # Không thích thì chỉ xem

    interactions_count = 0
    for i, user in enumerate(users):
        # GẮN MÁC PERSONA CHO TỪNG USER
        if i < 20: # Nhóm 1: iFan
            pref_pool, non_pref_pool = apple_prods, android_pc_prods + audio_prods
        elif i < 40: # Nhóm 2: Android/PC
            pref_pool, non_pref_pool = android_pc_prods, apple_prods + audio_prods
        else: # Nhóm 3: Dân chơi phụ kiện
            pref_pool, non_pref_pool = audio_prods, apple_prods + android_pc_prods

        # Mỗi user tạo khoảng 40-50 tương tác (Tổng ~ 2500 - 3000 tương tác)
        num_interactions = random.randint(40, 50)
        
        for _ in range(num_interactions):
            # 90% HÀNH VI LÀ CÓ CHỦ ĐÍCH (MUA ĐỒ ĐÚNG SỞ THÍCH)
            if random.random() < 0.9:
                prod = random.choice(pref_pool)
                action, weight = random.choice(high_intent)
            # 10% LÀ NHIỄU (CHỈ XEM LƯỚT QUA ĐỒ KHÁC)
            else:
                prod = random.choice(non_pref_pool)
                action, weight = random.choice(low_intent)
                
            UserInteraction.objects.create(user=user, product=prod, action_type=action, weight=weight)
            interactions_count += 1

    print(f"✅ HOÀN TẤT! Đã tạo xong {interactions_count} lượt tương tác chuẩn AI.")

if __name__ == '__main__':
    run_seed()