from django.shortcuts import render

class RestrictAdminMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Kiểm tra nếu khách đang cố tình truy cập vào khu vực admin
        if request.path.startswith('/admin/'):
            # Nếu chưa đăng nhập HOẶC đã đăng nhập nhưng không phải nhân viên quản trị
            if not request.user.is_authenticated or not request.user.is_staff:
                # Trả về trang báo lỗi 403 (Cấm truy cập)
                return render(request, 'core/403_admin.html', status=403)
                
        # Nếu hợp lệ, cho phép đi tiếp bình thường
        return self.get_response(request)