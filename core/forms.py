from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import CustomUser

class CustomUserCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = CustomUser
        # Các trường sẽ hiển thị trên form đăng ký
        fields = ('username', 'email', 'ui_preference')
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Sửa lại nhãn cho thân thiện với người Việt
        self.fields['ui_preference'].label = "Phong cách giao diện"