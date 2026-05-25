import pandas as pd
from surprise import Dataset, Reader, SVD
from surprise.model_selection import cross_validate
from core.models import UserInteraction, Product

def train_and_get_recommendations(user_id, top_n=4):
    """
    Hàm này sẽ đọc dữ liệu, huấn luyện AI và trả về danh sách ID sản phẩm gợi ý cho user.
    """
    # 1. Lấy toàn bộ lịch sử tương tác từ Database
    interactions = UserInteraction.objects.all().values('user_id', 'product_id', 'weight')
    df = pd.DataFrame(interactions)

    if df.empty:
        return [] # Nếu chưa có dữ liệu thì không gợi ý gì cả

    # 2. Định dạng dữ liệu cho thư viện Surprise
    # Bảng UserInteraction của em có weight: view=1, cart=3, purchase=5 -> Thang điểm 1-5
    reader = Reader(rating_scale=(1, 5))
    
    # Bắt buộc phải sắp xếp theo thứ tự: user, item, rating
    data = Dataset.load_from_df(df[['user_id', 'product_id', 'weight']], reader)

    # 3. Huấn luyện mô hình bằng thuật toán SVD
    trainset = data.build_full_trainset()
    algo = SVD()
    algo.fit(trainset) # Bước này là AI đang "học"

    # 4. Dự đoán điểm số cho các sản phẩm mà User NÀY CHƯA TƯƠNG TÁC
    # Lấy danh sách ID tất cả sản phẩm
    all_product_ids = Product.objects.values_list('id', flat=True)
    
    # Lấy danh sách ID sản phẩm user này đã từng xem/mua
    interacted_product_ids = df[df['user_id'] == user_id]['product_id'].tolist()
    
    predictions = []
    for p_id in all_product_ids:
        if p_id not in interacted_product_ids:
            # Thuật toán dự đoán xem user này sẽ cho sản phẩm này bao nhiêu điểm
            pred = algo.predict(uid=user_id, iid=p_id)
            predictions.append((p_id, pred.est))

    # 5. Sắp xếp các sản phẩm có điểm dự đoán cao nhất lên đầu
    predictions.sort(key=lambda x: x[1], reverse=True)
    
    # Trả về ID của `top_n` sản phẩm gợi ý tốt nhất
    recommended_product_ids = [p[0] for p in predictions[:top_n]]
    
    return recommended_product_ids

def evaluate_model_rmse():
    """
    Hàm này chạy 5 vòng lặp kiểm tra chéo (5-fold cross-validation) 
    để tính toán chỉ số sai số RMSE của mô hình.
    """
    interactions = UserInteraction.objects.all().values('user_id', 'product_id', 'weight')
    df = pd.DataFrame(interactions)
    
    if df.empty:
        return "Chưa có dữ liệu để đánh giá"

    reader = Reader(rating_scale=(1, 5))
    data = Dataset.load_from_df(df[['user_id', 'product_id', 'weight']], reader)
    
    algo = SVD(
    n_factors=36,
    n_epochs=80,
    lr_all=0.0154,
    reg_all=0.1382,
    random_state=42
)
    
    # ĐÃ SỬA: Thêm dòng chạy cross_validate để tạo ra biến 'results'
    results = cross_validate(algo, data, measures=['RMSE'], cv=5, verbose=False)
    
    # Lấy điểm trung bình của 5 vòng lặp
    mean_rmse = results['test_rmse'].mean()
    return round(mean_rmse, 4)