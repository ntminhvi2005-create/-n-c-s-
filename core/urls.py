from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('api/track/', views.track_interaction, name='track_interaction'),
    path('cart/', views.cart_detail, name='cart_detail'),
    path('api/update-ui/', views.update_ui_preference, name='update_ui'), 
    
    # Thêm đường dẫn trang đăng ký:
    path('register/', views.register, name='register'),
]