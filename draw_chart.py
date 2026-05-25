import matplotlib.pyplot as plt

# Dữ liệu thực tế bóc tách từ 2 bức ảnh log Terminal của em
attempts = [1, 2, 3, 5, 7, 29, 44, 45, 73, 123]
rmse_values = [1.3148, 1.2943, 1.3060, 1.2792, 1.2736, 1.2730, 1.2641, 1.2583, 1.2454, 1.2013]

plt.figure(figsize=(10, 6))

# Vẽ đường cong nối các điểm kỷ lục
plt.plot(attempts, rmse_values, marker='o', linestyle='-', color='#0d6efd', 
         linewidth=2.5, markersize=7, label='Đường cập nhật kỷ lục RMSE')

# Làm nổi bật điểm Kỷ lục tuyệt đối ở lần 123
plt.scatter(123, 1.2013, color='red', s=150, zorder=5, label='Kỷ lục: RMSE = 1.2013')
plt.annotate('Cấu hình tối ưu nhất\n(RMSE = 1.2013 tại lần 123)', 
             xy=(123, 1.2013), xytext=(65, 1.28),
             arrowprops=dict(facecolor='red', shrink=0.05, width=1.5, headwidth=8),
             fontsize=12, color='red', weight='bold')

# Trang trí biểu đồ chuẩn báo cáo khoa học
plt.title('Đồ thị lịch sử hội tụ giảm thiểu sai số RMSE (Thuật toán SVD)', fontsize=15, weight='bold', pad=15)
plt.xlabel('Số lần thử nghiệm siêu tham số (Attempt)', fontsize=12, weight='bold')
plt.ylabel('Chỉ số sai số dự đoán RMSE (Càng thấp càng tốt)', fontsize=12, weight='bold')

plt.grid(True, linestyle='--', alpha=0.7)
plt.legend(loc='upper right', fontsize=11)

# Lưu ảnh chất lượng cao
plt.tight_layout()
plt.savefig('rmse_chart.png', dpi=300)
print("✅ Đã cập nhật xong biểu đồ với số liệu mới nhất! Hãy kiểm tra file 'rmse_chart.png'.")

plt.show()