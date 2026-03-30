from django.shortcuts import render
from .models import Product
from django.shortcuts import redirect
from django.contrib import messages
from .forms import CustomUserCreationForm
from django.contrib.auth.decorators import login_required
from django.contrib import messages
import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .models import Product, UserInteraction
from django.shortcuts import render, redirect, get_object_or_404
from django.shortcuts import redirect, get_object_or_404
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
@login_required(login_url='/accounts/login/')
def checkout(request):
    cart = request.session.get('cart', {})
    
    # Nếu giỏ hàng trống thì không cho thanh toán
    if not cart:
        return redirect('home')

    # Duyệt qua từng món trong giỏ để ghi nhận dữ liệu cho AI
    for product_id, quantity in cart.items():
        try:
            product = Product.objects.get(id=product_id)
            
            # TẠO DỮ LIỆU ĐIỂM 5 (PURCHASE) CHO MACHINE LEARNING
            UserInteraction.objects.create(
                user=request.user,
                product=product,
                action_type='purchase',
                weight=5
            )
        except Product.DoesNotExist:
            continue

    # Xóa sạch giỏ hàng sau khi chốt đơn xong
    request.session['cart'] = {}
    request.session.modified = True

    # Chuyển hướng đến trang báo thành công
    return render(request, 'core/checkout_success.html')
def product_detail(request, product_id):
    # Tìm sản phẩm theo ID, nếu không thấy sẽ báo lỗi 404
    product = get_object_or_404(Product, id=product_id)
    
    # GHI NHẬN HÀNH VI CHO MACHINE LEARNING
    # Chỉ ghi nhận nếu khách đã đăng nhập
    if request.user.is_authenticated:
        UserInteraction.objects.create(
            user=request.user,
            product=product,
            action_type='view',
            weight=1  # Xem sản phẩm được tính 1 điểm
        )
        
    return render(request, 'core/product_detail.html', {'product': product})
def add_to_cart(request, product_id):
    if request.method == 'POST':
        product = get_object_or_404(Product, id=product_id)
        
        cart = request.session.get('cart', {})
        product_id_str = str(product_id)
        
        if product_id_str in cart:
            cart[product_id_str] += 1
        else:
            cart[product_id_str] = 1
            
        request.session['cart'] = cart
        request.session.modified = True
        
        if request.user.is_authenticated:
            UserInteraction.objects.create(
                user=request.user,
                product=product,
                action_type='add_to_cart',
                weight=3
            )
        messages.success(request, f'Đã thêm "{product.name}" vào giỏ hàng thành công!')
            
    return redirect('home')
def remove_from_cart(request, product_id):
    if request.method == 'POST':
        # Lấy giỏ hàng hiện tại từ Session
        cart = request.session.get('cart', {})
        product_id_str = str(product_id)
        
        # Nếu sản phẩm có trong giỏ, tiến hành xóa
        if product_id_str in cart:
            del cart[product_id_str]
            # Cập nhật lại Session
            request.session['cart'] = cart
            request.session.modified = True
            
            # Báo cáo thành công (sẽ hiển thị bằng thanh thông báo xanh lúc nãy)
            messages.success(request, 'Đã bỏ sản phẩm khỏi giỏ hàng.')
            
    # Xóa xong thì load lại trang Giỏ hàng
    return redirect('cart_detail')