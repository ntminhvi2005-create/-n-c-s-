import json
import ast
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import get_user_model
from django.core.paginator import Paginator
from django.db.models import Q, Count, Sum
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.csrf import csrf_exempt

from .forms import CustomUserCreationForm
from .recommender import train_and_get_recommendations, evaluate_model_rmse

# ĐÃ SỬA: Gom gọn import và thêm ShippingAddress
from .models import Product, UserInteraction, Category, Order, OrderItem, ShippingAddress


def home(request):
    products = Product.objects.all()
    categories = Category.objects.all()
    
    query = request.GET.get('q')
    if query:
        products = products.filter(name__icontains=query)
        
    cat_id = request.GET.get('category')
    if cat_id:
        products = products.filter(category_id=cat_id)

    paginator = Paginator(products, 12) 
    page_number = request.GET.get('page')
    products_page = paginator.get_page(page_number)

    if request.user.is_authenticated:
        ui_mode = request.user.ui_preference
    else:
        ui_mode = request.session.get('ui_preference', 'basic')

    recommended_products = []
    if request.user.is_authenticated:
        rec_ids = train_and_get_recommendations(request.user.id, top_n=8)
        for p_id in rec_ids:
            try:
                recommended_products.append(Product.objects.get(id=p_id))
            except Product.DoesNotExist:
                pass   
            
    return render(request, 'core/home.html', {
        'products': products_page,
        'categories': categories,
        'current_cat': cat_id,
        'search_query': query,
        'ui_mode': ui_mode,
        'recommended_products': recommended_products
    })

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

            UserInteraction.objects.create(
                user=request.user, product=product,
                action_type=action_type, weight=weight
            )

            if action_type == 'add_to_cart':
                cart = request.session.get('cart', {})
                pid = str(product_id)
                cart[pid] = cart.get(pid, 0) + 1
                request.session['cart'] = cart
                request.session.modified = True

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
            cart_items.append({'product': product, 'quantity': quantity, 'total': total})
        except Product.DoesNotExist:
            pass
    return render(request, 'core/cart.html', {'cart_items': cart_items, 'total_price': total_price})

@csrf_exempt
def update_ui_preference(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            new_mode = data.get('ui_preference', 'basic')
            if request.user.is_authenticated:
                request.user.ui_preference = new_mode
                request.user.save()
            else:
                request.session['ui_preference'] = new_mode
                request.session.modified = True
            return JsonResponse({'status': 'success', 'mode': new_mode})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    return JsonResponse({'status': 'invalid request'}, status=400)

def register(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            form.save() 
            return redirect('login') 
    else:
        form = CustomUserCreationForm()
    return render(request, 'registration/register.html', {'form': form})

# ==============================================================
# ĐÃ SỬA: Hàm checkout mới xử lý Địa chỉ và Trạng thái đơn hàng
# ==============================================================
@login_required(login_url='/accounts/login/')
def checkout(request):
    cart = request.session.get('cart', {})
    if not cart:
        messages.warning(request, "Giỏ hàng của bạn đang trống.")
        return redirect('cart_detail')

    default_address = ShippingAddress.objects.filter(user=request.user, is_default=True).first()

    if request.method == 'POST':
        full_name = request.POST.get('full_name')
        phone_number = request.POST.get('phone_number')
        address_text = request.POST.get('address')
        save_address = request.POST.get('save_address')

        if save_address == 'on' or not default_address:
            shipping_address, created = ShippingAddress.objects.update_or_create(
                user=request.user, is_default=True,
                defaults={'full_name': full_name, 'phone_number': phone_number, 'address': address_text}
            )
        else:
            shipping_address = ShippingAddress.objects.create(
                user=request.user, full_name=full_name, phone_number=phone_number, address=address_text, is_default=False
            )

        total_price = sum(Product.objects.get(id=p_id).price * qty for p_id, qty in cart.items() if Product.objects.filter(id=p_id).exists())
        
        order = Order.objects.create(
            user=request.user,
            total_price=total_price,
            shipping_address=shipping_address,
            status='pending'
        )

        for product_id_str, quantity in cart.items():
            try:
                product = Product.objects.get(id=int(product_id_str))
                UserInteraction.objects.create(user=request.user, product=product, action_type='purchase', weight=5)
                OrderItem.objects.create(order=order, product=product, quantity=quantity, price=product.price)
            except Product.DoesNotExist:
                continue

        request.session['cart'] = {}
        request.session.modified = True
        messages.success(request, '🎉 Đặt hàng thành công! Đơn hàng của bạn đang được xử lý.')
        return redirect('profile')

    cart_items = []
    total_price = 0
    for p_id, quantity in cart.items():
        try:
            product = Product.objects.get(id=p_id)
            total = product.price * quantity
            total_price += total
            cart_items.append({'product': product, 'quantity': quantity, 'total': total})
        except Product.DoesNotExist:
            continue
            
    return render(request, 'core/checkout.html', {
        'cart_items': cart_items,
        'total_price': total_price,
        'default_address': default_address
    })

def product_detail(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    
    if request.user.is_authenticated:
        ui_mode = request.user.ui_preference
        UserInteraction.objects.create(user=request.user, product=product, action_type='view', weight=1)
    else:
        ui_mode = request.session.get('ui_preference', 'basic')
        
    specs_data = product.specs_json
    if isinstance(specs_data, dict):
        specs_dict = specs_data
    else:
        try:
            specs_dict = json.loads(specs_data)
        except:
            try:
                specs_dict = ast.literal_eval(specs_data)
            except:
                specs_dict = {'Thông tin chi tiết': str(specs_data)}
                
    product.specs_dict = specs_dict
        
    recommended_products = []
    if request.user.is_authenticated:
        rec_ids = train_and_get_recommendations(request.user.id, top_n=20)
        valid_categories = [product.category.id] 
        accessory_cat = None
        try:
            accessory_cat = Category.objects.get(name="Phụ kiện")
            valid_categories.append(accessory_cat.id)
        except Category.DoesNotExist:
            pass

        product_cat_name = product.category.name.lower()

        for p_id in rec_ids:
            if p_id != product.id:
                try:
                    ai_prod = Product.objects.get(id=p_id)
                    if ai_prod.category.id in valid_categories:
                        if accessory_cat and ai_prod.category.id == accessory_cat.id:
                            acc_name = ai_prod.name.lower()
                            if product_cat_name == 'điện thoại':
                                if 'chuột' in acc_name or 'bàn phím' in acc_name or 'keyboard' in acc_name or 'mouse' in acc_name:
                                    continue 
                        recommended_products.append(ai_prod)
                except Product.DoesNotExist:
                    pass
            if len(recommended_products) >= 8:
                break
                
        if len(recommended_products) < 8:
            current_rec_ids = [p.id for p in recommended_products]
            filler_query = Product.objects.filter(
                category__id__in=valid_categories
            ).exclude(id=product.id).exclude(id__in=current_rec_ids)
            
            if product_cat_name == 'điện thoại':
                filler_query = filler_query.exclude(name__icontains='chuột').exclude(name__icontains='bàn phím')
                
            fillers = filler_query.order_by('?')[:8 - len(recommended_products)]
            recommended_products.extend(fillers)
            
    return render(request, 'core/product_detail.html', {
        'product': product,
        'ui_mode': ui_mode,
        'recommended_products': recommended_products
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
            UserInteraction.objects.create(user=request.user, product=product, action_type='add_to_cart', weight=3)
        messages.success(request, f'Đã thêm "{product.name}" vào giỏ hàng thành công!')
    return redirect(request.META.get('HTTP_REFERER', 'home'))

def remove_from_cart(request, product_id):
    if request.method == 'POST':
        cart = request.session.get('cart', {})
        product_id_str = str(product_id)
        if product_id_str in cart:
            del cart[product_id_str]
            request.session['cart'] = cart
            request.session.modified = True
            messages.success(request, 'Đã bỏ sản phẩm khỏi giỏ hàng.')
    return redirect('cart_detail')

@login_required(login_url='/accounts/login/')
def profile(request):
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'core/profile.html', {'orders': orders})

@staff_member_required
def ai_dashboard(request):
    User = get_user_model()
    rmse_score = evaluate_model_rmse()
    
    total_users = User.objects.count()
    total_products = Product.objects.count()
    total_interactions = UserInteraction.objects.count()
    total_revenue = Order.objects.aggregate(Sum('total_price'))['total_price__sum'] or 0
    
    category_data = Category.objects.annotate(num_products=Count('product')).values('name', 'num_products')
    cat_labels = [c['name'] for c in category_data]
    cat_values = [c['num_products'] for c in category_data]
    
    order_status_data = Order.objects.values('status').annotate(count=Count('id'))
    status_map = dict(Order.STATUS_CHOICES)
    status_labels = [status_map.get(o['status'], o['status']) for o in order_status_data]
    status_values = [o['count'] for o in order_status_data]
    
    return render(request, 'core/dashboard.html', {
        'rmse_score': rmse_score,
        'total_users': total_users,
        'total_products': total_products,
        'total_interactions': total_interactions,
        'total_revenue': total_revenue,
        'cat_labels': json.dumps(cat_labels),
        'cat_values': json.dumps(cat_values),
        'status_labels': json.dumps(status_labels),
        'status_values': json.dumps(status_values),
    })