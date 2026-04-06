from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('api/track/', views.track_interaction, name='track_interaction'),
    path('cart/', views.cart_detail, name='cart_detail'),
    path('api/update-ui/', views.update_ui_preference, name='update_ui'), 
    path('register/', views.register, name='register'),
    path('checkout/', views.checkout, name='checkout'),
    path('product/<int:product_id>/', views.product_detail, name='product_detail'),
    path('add-to-cart/<int:product_id>/', views.add_to_cart, name='add_to_cart'),
    path('remove-from-cart/<int:product_id>/', views.remove_from_cart, name='remove_from_cart'),
    path('profile/', views.profile, name='profile'),
    path('dashboard/', views.ai_dashboard, name='ai_dashboard'),
]