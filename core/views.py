from .models import Product
from django.contrib import messages
from .forms import CustomUserCreationForm
from django.contrib.auth.decorators import login_required
import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .models import Product, UserInteraction
from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Q
from .models import Product, UserInteraction, Category, Order, OrderItem
from .recommender import train_and_get_recommendations
from django.contrib.admin.views.decorators import staff_member_required
from .recommender import evaluate_model_rmse
from django.contrib.auth import get_user_model
from django.core.paginator import Paginator

def home(request):
    products = Product.objects.all()
    categories = Category.objects.all()
    
    # 1. Xử lý Tìm kiếm và Lọc
    query = request.GET.get('q')
    if query:
        products = products.filter(name__icontains=query)
        
    cat_id = request.GET.get('category')
    if cat_id:
        products = products.filter(category_id=cat_id)

    # ==========================================
    # CẮT TRANG (PAGINATION) - 12 SẢN PHẨM/TRANG
    # ==========================================
    paginator = Paginator(products, 12) 
    page_number = request.GET.get('page')
    products_page = paginator.get_page(page_number)
    # ==========================================

    # 2. XÁC ĐỊNH CHÍNH XÁC CHẾ ĐỘ GIAO DIỆN
    # Nếu đã đăng nhập -> Lấy từ Database của User. Nếu chưa -> Lấy từ Session
    if request.user.is_authenticated:
        ui_mode = request.user.ui_preference
    else:
        ui_mode = request.session.get('ui_preference', 'basic')

    # 3. KÍCH HOẠT TRÍ TUỆ NHÂN TẠO (AI RECOMMENDER)
    recommended_products = []
    if request.user.is_authenticated:
        # Lấy top 4 ID sản phẩm gợi ý từ AI
        rec_ids = train_and_get_recommendations(request.user.id, top_n=4)
        
        # Lấy sản phẩm thực tế từ Database theo đúng thứ tự AI gợi ý
        for p_id in rec_ids:
            try:
                recommended_products.append(Product.objects.get(id=p_id))
            except Product.DoesNotExist:
                pass   
            
    return render(request, 'core/home.html', {
        'products': products_page,  # <-- Đã đổi thành biến products_page (bản đã cắt trang)
        'categories': categories,
        'current_cat': cat_id,
        'search_query': query,
        'ui_mode': ui_mode,
        'recommended_products': recommended_products  # <-- TRUYỀN AI RA NGOÀI HTML
    })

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
        try:
            data = json.loads(request.body)
            new_mode = data.get('ui_preference', 'basic')
            
            # Nếu đã đăng nhập: Lưu vĩnh viễn vào Database
            if request.user.is_authenticated:
                request.user.ui_preference = new_mode
                request.user.save()
            # Nếu khách vãng lai: Lưu tạm vào Session
            else:
                request.session['ui_preference'] = new_mode
                request.session.modified = True
                
            return JsonResponse({'status': 'success', 'mode': new_mode})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    return JsonResponse({'status': 'invalid request'}, status=400)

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
    if not cart:
        return redirect('home')

    # Tạo một đơn hàng mới
    order = Order.objects.create(user=request.user, total_price=0)
    total = 0

    for product_id_str, quantity in cart.items():
        try:
            product = Product.objects.get(id=int(product_id_str))
            
            # Ghi nhận điểm 5 cho AI
            UserInteraction.objects.create(
                user=request.user, product=product, action_type='purchase', weight=5
            )
            
            # Lưu chi tiết món hàng vào Lịch sử đơn hàng
            OrderItem.objects.create(
                order=order, product=product, quantity=quantity, price=product.price
            )
            total += product.price * quantity
        except Product.DoesNotExist:
            continue

    # Chốt tổng tiền và xóa giỏ
    order.total_price = total
    order.save()
    request.session['cart'] = {}
    request.session.modified = True
    
    messages.success(request, '🎉 Đặt hàng thành công! Xem lại trong Lịch sử đơn hàng.')
    return redirect('profile')

def product_detail(request, product_id):
    # 1. Lấy sản phẩm hiện tại
    product = get_object_or_404(Product, id=product_id)
    
    # 2. Xác định giao diện (Advanced hay Basic)
    if request.user.is_authenticated:
        ui_mode = request.user.ui_preference
    else:
        ui_mode = request.session.get('ui_preference', 'basic')
        
    # 3. Ghi nhận hành vi "Xem sản phẩm" cho AI
    if request.user.is_authenticated:
        UserInteraction.objects.create(
            user=request.user,
            product=product,
            action_type='view',
            weight=1
        )
    
    # 4. KÍCH HOẠT AI CROSS-SELLING (BÁN CHÉO)
    recommended_products = []
    if request.user.is_authenticated:
        # Lấy dư ra 5 sản phẩm để phòng hờ trùng với sản phẩm đang xem
        rec_ids = train_and_get_recommendations(request.user.id, top_n=5)
        
        for p_id in rec_ids:
            # Loại bỏ sản phẩm khách ĐANG XEM ra khỏi danh sách gợi ý
            if p_id != product.id: 
                try:
                    recommended_products.append(Product.objects.get(id=p_id))
                except Product.DoesNotExist:
                    pass
                    
        # Chốt lại lấy đúng 4 sản phẩm để hiển thị cho đẹp giao diện
        recommended_products = recommended_products[:4]
        
    return render(request, 'core/product_detail.html', {
        'product': product,
        'ui_mode': ui_mode,
        'recommended_products': recommended_products # Truyền AI ra ngoài HTML
    })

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

@login_required(login_url='/accounts/login/')
def profile(request):
    # Lấy các đơn hàng của user đang đăng nhập, sắp xếp mới nhất lên đầu
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'core/profile.html', {'orders': orders})

@staff_member_required  # Bảo mật: Chỉ Admin (Superuser) mới được truy cập
def ai_dashboard(request):
    User = get_user_model()
    
    # Kích hoạt AI để tính toán sai số RMSE
    rmse_score = evaluate_model_rmse()
    
    # Thống kê quy mô Database để show lên cho hoành tráng
    total_users = User.objects.count()
    total_products = Product.objects.count()
    total_interactions = UserInteraction.objects.count()
    
    return render(request, 'core/dashboard.html', {
        'rmse_score': rmse_score,
        'total_users': total_users,
        'total_products': total_products,
        'total_interactions': total_interactions
    })