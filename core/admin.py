from django.contrib import admin
from .models import Product, CustomUser, UserInteraction

# Đăng ký bảng Sản phẩm với giao diện tùy chỉnh
@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    # Các cột sẽ hiển thị ngoài danh sách
    list_display = ('name', 'price', 'basic_desc') 
    # Thêm thanh tìm kiếm theo tên sản phẩm
    search_fields = ('name',) 
    # Thêm bộ lọc bên tay phải (tùy chọn)
    list_filter = ('price',)
    # Cần import thêm thư viện quản lý User mặc định của Django
from django.contrib.auth.admin import UserAdmin

# Đăng ký bảng CustomUser
@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    # Cột hiển thị ở ngoài danh sách User
    list_display = ('username', 'email', 'ui_preference', 'is_staff')
    
    # Thêm nhóm "Tùy chỉnh Giao diện" vào trang chỉnh sửa User đã có
    fieldsets = UserAdmin.fieldsets + (
        ('Tùy chỉnh Adaptive UI', {'fields': ('ui_preference',)}),
    )
    
    # Thêm trường này vào cả trang tạo mới User
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Tùy chỉnh Adaptive UI', {'fields': ('ui_preference',)}),
    )
@admin.register(UserInteraction)
class UserInteractionAdmin(admin.ModelAdmin):
    # Các cột hiển thị để dễ nhìn dữ liệu
    list_display = ('user', 'product', 'action_type', 'weight', 'created_at')
    
    # Bộ lọc cực kỳ hữu ích cho Data Scientist để gom nhóm dữ liệu
    list_filter = ('action_type', 'created_at')
    
    # Tìm kiếm xuyên bảng (dùng dấu __ để tìm theo tên user hoặc tên sản phẩm)
    search_fields = ('user__username', 'product__name')
    
    # Không cho phép Admin tự ý sửa lịch sử tương tác để đảm bảo tính toàn vẹn dữ liệu ML
    readonly_fields = ('user', 'product', 'action_type', 'weight', 'created_at')

    def has_add_permission(self, request):
        # Chặn Admin tự thêm tay dữ liệu tương tác (chỉ code tự sinh ra)
        return False