import os
import django
import random

# Thiết lập môi trường Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'smartecommerce.settings')
django.setup()

import pandas as pd
from surprise import Dataset, Reader, SVD
from surprise.model_selection import cross_validate
from core.models import UserInteraction

def auto_train_until_target(target_rmse=0.9000, max_attempts=100):
    print("📥 Đang nạp dữ liệu từ Database...")
    interactions = UserInteraction.objects.all().values('user_id', 'product_id', 'weight')
    
    if not interactions:
        print("❌ Không có dữ liệu để train!")
        return

    df = pd.DataFrame.from_records(interactions)
    reader = Reader(rating_scale=(1, 5))
    data = Dataset.load_from_df(df[['user_id', 'product_id', 'weight']], reader)

    print(f"🎯 MỤC TIÊU: Tìm cấu hình SVD có RMSE <= {target_rmse}")
    print(f"🛡️ CHỐT AN TOÀN: Dừng sau tối đa {max_attempts} lần thử.\n")

    best_rmse = float('inf')
    best_params = {}

    for attempt in range(1, max_attempts + 1):
        # 1. Sinh ngẫu nhiên một cấu hình mới
        current_params = {
            'n_factors': random.randint(30, 60),             # Số đặc trưng ẩn 
            'n_epochs': random.randint(35, 50),               # Số vòng lặp 
            'lr_all': round(random.uniform(0.007, 0.013), 4),  # Tốc độ học 
            'reg_all': round(random.uniform(0.08, 0.12), 4)   # Hệ số phạt 
        }

        # 2. Khởi tạo mô hình với cấu hình vừa sinh
        algo = SVD(
            n_factors=current_params['n_factors'],
            n_epochs=current_params['n_epochs'],
            lr_all=current_params['lr_all'],
            reg_all=current_params['reg_all'],
            random_state=42 # Giữ nguyên gốc để test công bằng
        )

        # 3. Chạy kiểm thử (cv=3 để chạy cho nhanh trong vòng lặp)
        results = cross_validate(algo, data, measures=['RMSE'], cv=3, verbose=False, n_jobs=-1)
        mean_rmse = results['test_rmse'].mean()

        print(f"🔄 Lần thử {attempt}/{max_attempts} | RMSE: {mean_rmse:.4f} | Cấu hình: {current_params}")

        # 4. Cập nhật Kỷ lục mới
        if mean_rmse < best_rmse:
            best_rmse = mean_rmse
            best_params = current_params
            print(f"   => 🏆 KỶ LỤC MỚI: {best_rmse:.4f}!\n")

        # 5. KIỂM TRA MỤC TIÊU VÀ DỪNG SỚM (EARLY STOPPING)
        if best_rmse <= target_rmse:
            print("\n" + "🔥"*20)
            print(f"🎉 ĐÃ ĐẠT MỤC TIÊU RMSE <= {target_rmse} Ở LẦN THỬ SỐ {attempt}!")
            break

    # KẾT LUẬN CUỐI CÙNG
    print("\n" + "="*50)
    print(f"✅ RMSE TỐT NHẤT TÌM ĐƯỢC: {best_rmse:.4f}")
    print("⚙️ HÃY COPY CẤU HÌNH NÀY VÀO FILE recommender.py:")
    print("algo = SVD(")
    for key, value in best_params.items():
        print(f"    {key}={value},")
    print("    random_state=42\n)")
    print("="*50)

if __name__ == '__main__':
    # Em có thể sửa số 0.9 thành số em muốn ở đây
    auto_train_until_target(target_rmse=0.9000, max_attempts=100)