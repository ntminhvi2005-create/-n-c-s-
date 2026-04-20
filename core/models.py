from django.db import models
from django.contrib.auth.models import AbstractUser
from django.conf import settings

# 1. Bảng User tùy chỉnh
class CustomUser(AbstractUser):
    UI_CHOICES = (
        ('basic', 'Cơ bản (Low-Tech)'),
        ('advanced', 'Chuyên sâu (High-Tech)'),
    )
    ui_preference = models.CharField(max_length=10, choices=UI_CHOICES, default='basic')

    def __str__(self):
        return self.username

# 2. Bảng Sản phẩm
class Product(models.Model):
    name = models.CharField(max_length=255)
    # ĐÃ SỬA: Nâng giới hạn lên 15 chữ số để chứa được tiền VNĐ
    price = models.DecimalField(max_digits=15, decimal_places=2)
    image = models.ImageField(upload_to='products/', null=True, blank=True)
    image_url = models.URLField(max_length=500, null=True, blank=True)
    basic_desc = models.TextField(help_text="Mô tả dân dã cho người Low-tech")
    specs_json = models.JSONField(help_text="Lưu thông số kỹ thuật (RAM, CPU...) dạng JSON", null=True, blank=True)
    category = models.ForeignKey('Category', on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return self.name

# 3. Bảng Tương tác (AI)
class UserInteraction(models.Model):
    ACTION_CHOICES = (
        ('view', 'Xem sản phẩm'),
        ('add_to_cart', 'Thêm vào giỏ'),
        ('purchase', 'Mua hàng'),
    )
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    action_type = models.CharField(max_length=20, choices=ACTION_CHOICES)
    weight = models.IntegerField(default=1) 
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.action_type} - {self.product.name}"

# 4. Bảng Danh mục
class Category(models.Model):
    name = models.CharField(max_length=100)
    
    def __str__(self):
        return self.name

# 5. Bảng Đơn hàng
class Order(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    # ĐÃ SỬA: Nâng giới hạn lên 15 chữ số
    total_price = models.DecimalField(max_digits=15, decimal_places=2, default=0)

class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.IntegerField(default=1)
    # ĐÃ SỬA: Nâng giới hạn lên 15 chữ số
    price = models.DecimalField(max_digits=15, decimal_places=2)