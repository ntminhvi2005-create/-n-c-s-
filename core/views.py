from django.shortcuts import render
from .models import Product
from django.shortcuts import redirect
from django.contrib import messages
from .forms import CustomUserCreationForm
def home(request):
    products = Product.objects.all()
    
    # Logic xác định UI ưu việt hơn
    if request.user.is_authenticated:
        user_ui = request.user.ui_preference
    else:
        # Nếu là khách, lấy UI từ Session (mặc định là basic)
        user_ui = request.session.get('user_ui', 'basic')
        
    context = {'products': products, 'user_ui': user_ui}
    return render(request, 'core/home.html', context)
import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .models import Product, UserInteraction

# Tạm tắt bảo mật CSRF cho API này để em dễ test qua JavaScript trong giai đoạn phát triển
@csrf_exempt
def track_interaction(request):
    if request.method == 'POST' and request.user.is_authenticated:
        try:
            data = json.loads(request.body)
            product_id = data.get('product_id')
            action_type = data.get('action_type')

            weight_map = {'view': 1, 'add_to_cart': 3, 'purchase': 5}
            weight = weight_map.get(action_type, 1)
            product = Product.objects.get(id=product_id)

            # 1. Lưu dữ liệu cho Machine Learning
            UserInteraction.objects.create(
                user=request.user, product=product,
                action_type=action_type, weight=weight
            )

            # 2. Xử lý logic Giỏ hàng bằng Session
            if action_type == 'add_to_cart':
                cart = request.session.get('cart', {}) # Lấy giỏ hàng cũ (nếu có)
                pid = str(product_id)
                cart[pid] = cart.get(pid, 0) + 1       # Tăng số lượng lên 1
                request.session['cart'] = cart         # Lưu lại vào phiên làm việc
                request.session.modified = True        # Ép Django cập nhật Session

            return JsonResponse({'status': 'success', 'message': 'Đã cập nhật'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    return JsonResponse({'status': 'invalid request'}, status=400)
def cart_detail(request):
    cart = request.session.get('cart', {})
    cart_items = []
    total_price = 0
    
    for product_id, quantity in cart.items():
        try:
            product = Product.objects.get(id=product_id)
            total = product.price * quantity
            total_price += total
            cart_items.append({
                'product': product,
                'quantity': quantity,
                'total': total
            })
        except Product.DoesNotExist:
            pass
            
    return render(request, 'core/cart.html', {'cart_items': cart_items, 'total_price': total_price})
@csrf_exempt
def update_ui_preference(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        ui_type = data.get('ui_type', 'basic')

        if request.user.is_authenticated:
            # Nếu đã có tài khoản, lưu vĩnh viễn vào Database
            request.user.ui_preference = ui_type
            request.user.save()
        else:
            # Nếu là khách lạ, lưu tạm vào Session
            request.session['user_ui'] = ui_type
            
        return JsonResponse({'status': 'success'})
    return JsonResponse({'status': 'error'}, status=400)

# Hàm xử lý đăng ký (Thêm ở dưới cùng)
def register(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            form.save() # Tự động tạo user và băm (hash) mật khẩu an toàn
            # Chuyển hướng người dùng về trang đăng nhập sau khi tạo thành công
            return redirect('login') 
    else:
        # Nếu mới ấn vào nút "Đăng ký", hiện form trống
        form = CustomUserCreationForm()
        
    return render(request, 'registration/register.html', {'form': form})