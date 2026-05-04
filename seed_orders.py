import os
import django
import random
from decimal import Decimal

# Cấu hình môi trường Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'smartecommerce.settings')
django.setup()

from core.models import CustomUser, Product, Order, OrderItem

def generate_fake_orders():
    # Lấy tất cả user (trừ Admin) và tất cả sản phẩm
    users = CustomUser.objects.exclude(is_superuser=True)
    products = list(Product.objects.all())
    
    # Các trạng thái đơn hàng có thể có
    statuses = ['pending', 'processing', 'shipped', 'delivered', 'canceled']

    if not users or not products:
        print("Lỗi: Không tìm thấy User hoặc Sản phẩm. Hãy chạy python seed_db.py trước!")
        return

    print("Đang tạo đơn hàng giả cho các tài khoản ảo... Vui lòng đợi...")
    
    orders_created = 0
    for user in users:
        # Mỗi user ảo sẽ ngẫu nhiên có từ 1 đến 4 đơn hàng
        num_orders = random.randint(1, 4) 
        
        for _ in range(num_orders):
            # Chọn ngẫu nhiên 1 trạng thái
            status = random.choice(statuses)
            
            # Tạo vỏ đơn hàng
            order = Order.objects.create(
                user=user,
                status=status,
                total_price=0
            )
            
            # Mỗi đơn hàng ngẫu nhiên mua từ 1 đến 3 sản phẩm khác nhau
            num_items = random.randint(1, 3)
            order_items = random.sample(products, num_items)
            
            total_price = Decimal(0)
            for prod in order_items:
                qty = random.randint(1, 2) # Mua 1 hoặc 2 cái
                price = prod.price * qty
                total_price += price
                
                # Lưu chi tiết đơn hàng
                OrderItem.objects.create(
                    order=order,
                    product=prod,
                    quantity=qty,
                    price=prod.price
                )
            
            # Cập nhật tổng tiền cho đơn hàng
            order.total_price = total_price
            order.save()
            orders_created += 1

    print(f"✅ Đã tạo thành công {orders_created} đơn hàng với các trạng thái phong phú!")

if __name__ == '__main__':
    generate_fake_orders()