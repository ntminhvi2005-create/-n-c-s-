from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('api/track/', views.track_interaction, name='track_interaction'),
    # Thêm dòng này:
    path('cart/', views.cart_detail, name='cart_detail'),
]