# Giai đoạn 3 — Feedback Loop & Analytics Dashboard ✅

## Tóm tắt

Giai đoạn 3 đã hoàn thành và tập trung vào việc thu thập phản hồi, tính toán online metrics, và retrain mô hình dựa trên dữ liệu người dùng thật.

### Những tính năng mới đã được thêm:

#### 1. Hệ cơ sở dữ liệu Feedback (SQLite)
- `recommendations.db` được tạo tự động với các bảng:
  - `user_interactions`: Lưu trữ hành động `click` và `rate` của user.
  - `request_logs`: Lưu trữ mỗi request gợi ý được gửi đi và danh sách trả về để tính CTR.
  - `user_ratings`: Phân tách "rating mới" từ feedback người dùng thật và "rating gốc" từ tập dữ liệu.
  - `model_metadata`: Lưu trữ metadata sau mỗi lần retrain.

#### 2. Backend API Endpoint
- `POST /feedback`: Nhận sự kiện click và đánh giá sao (1-10) từ frontend.
- `GET /analytics/stats`: Tính toán thống kê real-time như CTR (Click-Through Rate), tổng lượng request.
- `GET /analytics/metrics-comparison`: So sánh metrics Offline (F1/Recall của Giai đoạn 1) với metrics Online (CTR hiện tại).
- `POST /admin/retrain`: Kích hoạt script `retrain_models.py` dưới dạng background process.

#### 3. Frontend Analytics Dashboard
- Thêm đường dẫn `/analytics` ở thẻ điều hướng (Navbar).
- **Trang Analytics** gồm:
  - Bảng điểu khiển thông minh: hiển thị CTR, Requests, User Type.
  - Trực quan hóa so sánh: Offline Metrics (Từ КНИР 1) vs Online Metrics (Giai đoạn 3).
  - Nút **Trigger SVD Retraining**: Cập nhật lại mô hình dựa trên rating mới thu thập được.

#### 4. Model Retraining (`retrain_models.py`)
- Kéo toàn bộ dữ liệu training cũ, kết hợp cùng các rating mới từ `user_ratings` (với source = 'feedback').
- Xóa trùng lặp (giữ rating mới nhất nếu người dùng đổi điểm).
- Train lại Collaborative Filtering (SVD).
- Ghi đè file `models/svd_model.pkl`.

---

## Kiểm tra luồng hoạt động (End-to-End)

1. Mở trang chủ (http://localhost:5173).
2. Nhập `User ID` và nhận các gợi ý. (Lúc này request_log đã được tạo dưới backend).
3. Bấm vào một Anime Card. Sự kiện `/feedback` (`action: click`) được gửi đi.
4. Ở trang chi tiết Anime, thực hiện chọn điểm số (vd: 9/10) và bấm "Save Rating".
5. Vào thanh điều hướng bấm "Analytics".
6. Giao diện Analytics cho thấy CTR được cập nhật.
7. Bấm **Trigger SVD Retraining**. Đợi tiến trình background báo thành công.

---

## 🚀 Kế hoạch Giai đoạn 4 (Tiếp theo)

Với việc Giai đoạn 3 đã khép kín vòng phản hồi (Feedback Loop) và có Online Metrics, hệ thống đã là một cỗ máy hoàn chỉnh từ Front tới Back.

Giai đoạn 4 (Báo cáo tổng kết) sẽ tập trung vào:
1. Viết báo cáo đánh giá kiến trúc hệ thống thực tế.
2. So sánh chuyên sâu giữa Offline Metrics và Online Metrics.
3. Chuẩn bị file tài liệu và kịch bản demo bảo vệ.

**Status**: ✅ **GIAI ĐOẠN 3 COMPLETE & VERIFIED**
