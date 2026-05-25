import os
import django
import random
import json
import pandas as pd
from surprise import Dataset, Reader, SVD
from surprise.model_selection import cross_validate

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'smartecommerce.settings')
django.setup()

from django.contrib.auth import get_user_model
from core.models import Product, UserInteraction, Category, Order, OrderItem

User = get_user_model()

def run_master_seed():
    print("🚀 BƯỚC 1: Dọn dẹp dữ liệu cũ (Giữ lại Admin và Google Login)...")
    Order.objects.all().delete()
    UserInteraction.objects.all().delete()
    Product.objects.all().delete()
    Category.objects.all().delete()
    User.objects.filter(is_superuser=False).delete()

    print("📦 BƯỚC 2: Tạo Danh mục...")
    cats = {
        'Phone': Category.objects.create(name="Điện thoại"),
        'Laptop': Category.objects.create(name="Laptop"),
        'Accessory': Category.objects.create(name="Phụ kiện"),
    }

    phone_links = ['https://tranphumobile.com/wp-content/uploads/2024/11/iphone-15-pro-vs-iphone-15-pro-max-256gb-512gb-1tb-mau-titan-den.jpg', 'https://viostore.vn/wp-content/uploads/2024/09/1-7.png']
    laptop_links = ['https://qmacstore.com/_next/image?url=https%3A%2F%2Fcdn.qmacstore.com%2Fmbp142023m3silver-1-640x640.webp&w=1920&q=100', 'https://laptopgiasi.vn/wp-content/uploads/2024/01/Mua-Ban-Laptop-Dell-XPS-15-9530-Gia-Si-Re-Moi-Cu-Core-i7-13800H-Laptopgiasi-vn-Card-Roi-Sang-Trong-Mong-Nhe-5.jpg']
    
    # TỪ ĐIỂN MAP ẢNH CHÍNH XÁC CHO PHỤ KIỆN
    acc_image_map = {
        'Tai nghe Sony': 'https://images.hdradio.vn/upload/2023/03/20/1679299742-tai-nghe-sony-wh-ch720n-1.jpg',
        'Bàn phím Keychron': 'https://down-vn.img.susercontent.com/file/118402220f434ed43992737537907dde.webp',
        'Chuột Logitech': 'https://anphat.com.vn/media/product/53888_logitech_master_4_pale_grey__1_.png',
        'AirPods Pro': 'https://www.duchuymobile.com/images/detailed/88/airpods-pro-gen-2-magsafe-charge-usb-c-trang.jpg'
    }

    print("💻 BƯỚC 3: Đang sinh 50 Sản phẩm với Thông số kỹ thuật CHUẨN ADAPTIVE UI...")
    db_products = []
    
    phone_desc = "🔥 Siêu phẩm thời thượng với thiết kế mặt kính sang trọng, viền kim loại nguyên khối. Camera AI thế hệ mới chụp đêm cực đỉnh. Viên pin khủng dùng tẹt ga cả ngày dài!"
    brands_phone = ['Apple iPhone', 'Samsung Galaxy', 'Xiaomi', 'Oppo']
    for i in range(1, 21):
        brand = random.choice(brands_phone)
        is_apple = "Apple" in brand
        specs = {
            "Màn hình": f"OLED 6.{random.randint(5,8)} inch, 120Hz, Super Retina XDR",
            "Vi xử lý (CPU)": "Apple A17 Pro Bionic" if is_apple else f"Snapdragon 8 Gen {random.choice(['2', '3'])}",
            "RAM": f"{random.choice([8, 12, 16])} GB",
            "Bộ nhớ trong": f"{random.choice([256, 512, 1024])} GB",
            "Camera sau": f"Chính {random.choice([48, 50, 108])}MP + Phụ 12MP",
            "Pin & Sạc": f"{random.randint(4500, 5500)} mAh, Sạc nhanh {random.choice([27, 45, 67])}W"
        }
        prod = Product.objects.create(
            name=f"{brand} Series {i} Pro Max", price=random.randint(20, 40) * 1000000, category=cats['Phone'],
            basic_desc=phone_desc, specs_json=json.dumps(specs, ensure_ascii=False), image_url=random.choice(phone_links)
        )
        db_products.append(prod)

    laptop_desc = "💼 Dòng máy tính xách tay chuẩn doanh nhân: Mỏng, nhẹ, vỏ nhôm nguyên khối sang trọng. Màn hình bảo vệ mắt, pin trâu đáp ứng trọn vẹn 1 ngày làm việc."
    brands_laptop = ['MacBook Pro', 'Dell XPS', 'Asus ROG', 'ThinkPad']
    for i in range(1, 16):
        brand = random.choice(brands_laptop)
        specs = {
            "Màn hình": "15.6 inch, 2.5K (2560x1600), 165Hz",
            "Vi xử lý (CPU)": "Apple M3 Max" if "MacBook" in brand else "Intel Core i9-13900HX",
            "Card đồ họa": "Tích hợp Apple GPU" if "MacBook" in brand else "NVIDIA GeForce RTX 4070",
            "RAM": f"{random.choice([16, 32])} GB DDR5",
            "Ổ cứng": f"{random.choice([512, 1024])} GB SSD M.2 NVMe",
        }
        prod = Product.objects.create(
            name=f"{brand} Gen {i}", price=random.randint(25, 70) * 1000000, category=cats['Laptop'],
            basic_desc=laptop_desc, specs_json=json.dumps(specs, ensure_ascii=False), image_url=random.choice(laptop_links)
        )
        db_products.append(prod)

    brands_acc = ['Tai nghe Sony', 'Chuột Logitech', 'Bàn phím Keychron', 'AirPods Pro']
    for i in range(1, 16):
        brand = random.choice(brands_acc)
        img_url = acc_image_map[brand] # Gắn chuẩn xác ảnh vào tên hãng
        
        if "Chuột" in brand:
            specs = {"Loại": "Chuột không dây", "Độ phân giải": "25.600 DPI", "Kết nối": "Wireless / Bluetooth", "Pin": "70 giờ"}
            desc = "🖱️ Thiết kế công thái học ôm sát lòng bàn tay, bảo vệ cổ tay. Phím bấm siêu êm."
        elif "Bàn phím" in brand:
            specs = {"Loại": "Bàn phím cơ Custom", "Switch": "Gateron Red", "Kết nối": "Bluetooth / Type-C", "Đèn nền": "LED RGB"}
            desc = "⌨️ Cảm giác gõ mượt mà, âm thanh đanh thét chuẩn game thủ, LED RGB 18 chế độ nháy cực đẹp."
        else:
            specs = {"Loại": "Tai nghe không dây", "Công nghệ": "Chống ồn chủ động (ANC)", "Kết nối": "Bluetooth 5.3", "Pin": "30 giờ (bật ANC)"}
            desc = "🎧 Âm thanh vòm 3D sống động. Công nghệ chống ồn đỉnh cao giúp bạn hoàn toàn tập trung."
        
        prod = Product.objects.create(
            name=f"{brand} Version {i}", price=random.randint(1, 8) * 1000000, category=cats['Accessory'],
            basic_desc=desc, specs_json=json.dumps(specs, ensure_ascii=False), image_url=img_url
        )
        db_products.append(prod)

    print("👥 BƯỚC 4: Tạo 60 Users ảo...")
    users = [User.objects.create_user(username=f'khachhang_{i}', email=f'user{i}@test.com', password='123') for i in range(1, 61)]

    print("🧠 BƯỚC 5: Nhồi dữ liệu AI (Tỉ lệ 95% chuẩn gu) & Tạo Đơn hàng...")
    apple_prods = [p for p in db_products if any(x in p.name.lower() for x in ['apple', 'iphone', 'macbook', 'airpods'])]
    android_pc_prods = [p for p in db_products if any(x in p.name.lower() for x in ['samsung', 'xiaomi', 'oppo', 'dell', 'asus', 'thinkpad'])]
    audio_prods = [p for p in db_products if any(x in p.name.lower() for x in ['sony', 'logitech', 'keychron'])]

    if not apple_prods: apple_prods = db_products[:15]
    if not android_pc_prods: android_pc_prods = db_products[15:30]
    if not audio_prods: audio_prods = db_products[30:45]

    statuses, methods = ['processing', 'shipped', 'delivered', 'delivered'], ['cod', 'transfer']

    for i, user in enumerate(users):
        if i < 20: pref_pool, non_pref_pool = apple_prods, android_pc_prods + audio_prods
        elif i < 40: pref_pool, non_pref_pool = android_pc_prods, apple_prods + audio_prods
        else: pref_pool, non_pref_pool = audio_prods, apple_prods + android_pc_prods

        for _ in range(random.randint(35, 50)):
            if random.random() < 0.95:
                prod, action, weight = random.choice(pref_pool), random.choice(['add_to_cart', 'purchase', 'purchase']), random.choice([3, 5])
            else:
                prod, action, weight = random.choice(non_pref_pool), 'view', 1
                
            obj, created = UserInteraction.objects.get_or_create(user=user, product=prod, defaults={'action_type': action, 'weight': weight})
            if not created and weight > obj.weight:
                obj.action_type, obj.weight = action, weight
                obj.save()
                
            if action == 'purchase' and (created or weight == 5) and random.random() > 0.5:
                qty = random.randint(1, 2)
                order = Order.objects.create(user=user, total_price=prod.price * qty, status=random.choice(statuses), payment_method=random.choice(methods))
                OrderItem.objects.create(order=order, product=prod, quantity=qty, price=prod.price)

    print("\n🎯 BƯỚC 6: Tự động dò tìm siêu cấu hình AI...")
    df = pd.DataFrame.from_records(UserInteraction.objects.all().values('user_id', 'product_id', 'weight'))
    df = df.groupby(['user_id', 'product_id'])['weight'].max().reset_index()
    data = Dataset.load_from_df(df[['user_id', 'product_id', 'weight']], Reader(rating_scale=(1, 5)))

    best_rmse = float('inf')
    best_params = {}

    for attempt in range(1, 201):
        current_params = {
            'n_factors': random.randint(25, 40), 
            'n_epochs': random.randint(45, 90),
            'lr_all': round(random.uniform(0.012, 0.018), 4), 
            'reg_all': round(random.uniform(0.1000, 0.1500), 4)
        }
        
        algo = SVD(**current_params, random_state=42)
        results = cross_validate(algo, data, measures=['RMSE'], cv=3, verbose=False, n_jobs=-1)
        mean_rmse = results['test_rmse'].mean()

        if mean_rmse < best_rmse:
            best_rmse = mean_rmse
            best_params = current_params
            print(f"🔄 Lần {attempt}: Kỷ lục mới RMSE = {best_rmse:.4f}")

        if best_rmse <= 0.9000:
            print("\n" + "🔥"*20)
            print(f"🎉 ĐĐ ĐẠT MỤC TIÊU RMSE <= 0.9 Ở LẦN THỬ SỐ {attempt}!")
            break

    print(f"\n🏆 THÔNG SỐ TỐI ƯU CUỐI CÙNG: {best_params} đạt RMSE = {best_rmse:.4f}")
    print("✅ HOÀN TẤT SEED DỮ LIỆU. GIAO DIỆN PRO VÀ AI ĐÃ ĐƯỢC CẬP NHẬT!")

if __name__ == '__main__':
    run_master_seed()