# Tài Liệu Đặc Tả Yêu Cầu & Agile User Stories: AI Fitness Multi-Tracker

> **Dự án:** Hệ thống theo dõi và đánh giá tư thế tập thể dục bằng Trí tuệ nhân tạo (AI Fitness Multi-Tracker)  
> **Phương pháp tiếp cận:** Agile Software Development (Scrum & Extreme Programming - XP).

---

## 1. Cấu trúc Product Backlog (Theme -> Epic -> User Stories -> Tasks)

Theo mô hình phân rã yêu cầu của Agile, toàn bộ chức năng của hệ thống được tổ chức từ **Theme** tổng quát xuống các **Epic**, **User Stories** (theo chuẩn *"As a <role>, I want to <goal>, so that <benefit>"*) và các **Implementation Tasks** (nhiệm vụ lập trình cụ thể).

```mermaid
flowchart LR
    T["THEME: AI Fitness Multi-Tracker"] --> E1["EPIC 1: Nhận diện Tư thế & Xử lý Hình ảnh"]
    T --> E2["EPIC 2: Theo dõi & Đánh giá Bài tập"]
    T --> E3["EPIC 3: Giao diện HUD & Tương tác Người dùng"]
    
    E1 --> US1["US-01: Khung xương thời gian thực"]
    E1 --> US2["US-02: Tự động chọn bên cơ thể rõ nhất"]
    
    E2 --> US3["US-03: Đếm rep & bắt lỗi Hít đất (Push-up)"]
    E2 --> US4["US-04: Đếm rep & bắt lỗi Ngồi xổm (Squat)"]
    E2 --> US5["US-05: Bấm giờ & bắt lỗi giữ Plank"]
    
    E3 --> US6["US-06: Bảng thông số HUD & Thanh tiến trình"]
    E3 --> US7["US-07: Chuyển đổi bài tập & Đặt lại bộ đếm"]
    E3 --> US8["US-08: Huấn luyện viên âm thanh (Audio Coach)"]
    E3 --> US9["US-09: Giao diện Desktop GUI & Theo dõi Mục tiêu"]
    E3 --> US10["US-10: Lưu lịch sử & Thống kê (SQLite)"]
```

### Bảng tổng hợp Product Backlog

| Epic | Mã US | User Story (Câu chuyện người dùng) | Tasks (Nhiệm vụ triển khai kỹ thuật) | Độ ưu tiên |
| :--- | :---: | :--- | :--- | :---: |
| **Epic 1: Nhận diện Tư thế & Xử lý Hình ảnh (Core Vision)** | **US-01** | **As a** người tập thể dục (user), **I want to** nhìn thấy khung xương 33 điểm khớp cơ thể được vẽ trực tiếp lên hình ảnh webcam theo thời gian thực, **so that** tôi biết hệ thống đang nhận diện đúng vị trí cơ thể mình trước khi tập. | - **Task 1.1:** Khởi tạo luồng thu hình OpenCV (`cv2.VideoCapture`) từ webcam.<br>- **Task 1.2:** Chuyển đổi không gian màu BGR sang RGB và tích hợp `MediaPipe Pose`.<br>- **Task 1.3:** Hiển thị các điểm khớp (`pose_landmarks`) và đường nối (`POSE_CONNECTIONS`) lên khung hình. | Cao (Sprint 1) |
| **Epic 1: Nhận diện Tư thế & Xử lý Hình ảnh (Core Vision)** | **US-02** | **As a** người tập thể dục (user), **I want to** hệ thống tự động nhận diện bên cơ thể (Trái hoặc Phải) đang quay rõ nhất về phía camera và làm mượt góc đo, **so that** tôi có thể đứng xoay trái hoặc xoay phải tùy ý mà số đo góc không bị nhảy giật. | - **Task 2.1:** Trích xuất tọa độ 6 khớp chính (Vai, Khuỷu tay, Cổ tay, Hông, Đầu gối, Cổ chân) cho cả hai bên.<br>- **Task 2.2:** Tính trung bình chỉ số `visibility` của Vai, Hông, Gối mỗi bên để tự động chọn bên có độ tin cậy cao hơn.<br>- **Task 2.3:** Xây dựng hàm tính góc 2D `calculate_angle(a, b, c)` và bộ lọc khử nhiễu `AngleSmoother` (EMA). | Cao (Sprint 1) |
| **Epic 2: Theo dõi & Đánh giá Bài tập (Exercise Tracking)** | **US-03** | **As a** người tập thể dục (user), **I want to** hệ thống tự động đếm số lần Hít đất (Push-up) và cảnh báo khi tôi bị võng/cong lưng, **so that** tôi tập đủ số lần mục tiêu với tư thế chuẩn xác, tránh chấn thương cột sống. | - **Task 3.1:** Tính góc khuỷu tay (`Shoulder - Elbow - Wrist`) và góc thân người (`Shoulder - Hip - Knee`).<br>- **Task 3.2:** Cài đặt máy trạng thái (State Machine): chuyển sang `DOWN` khi góc khuỷu tay $\le 100^\circ$ (giữ tối thiểu $0.2\text{s}$) và cộng 1 rep khi đẩy thẳng tay lên $\ge 148^\circ$ (kèm cooldown $0.8\text{s}$).<br>- **Task 3.3:** Kiểm tra điều kiện thẳng lưng (góc thân $\ge 130^\circ$); nếu $< 130^\circ$ thì cảnh báo `"CONG LUNG!"` và không tính rep lỗi. | Cao (Sprint 2) |
| **Epic 2: Theo dõi & Đánh giá Bài tập (Exercise Tracking)** | **US-04** | **As a** người tập thể dục (user), **I want to** hệ thống đếm số lần Squat khi tôi hạ đùi đủ sâu và cảnh báo nếu lưng gập quá mức, **so that** các buổi tập chân của tôi đạt hiệu quả cơ bắp tối đa và an toàn. | - **Task 4.1:** Tính góc đầu gối (`Hip - Knee - Ankle`) và góc hông/lưng (`Shoulder - Hip - Knee`).<br>- **Task 4.2:** Xác nhận trạng thái hạ người `DOWN` khi góc gối $\le 100^\circ$ (giữ tối thiểu $0.2\text{s}$), trạng thái chuyển tiếp khi góc gối nằm trong $(100^\circ, 155^\circ)$, và cộng 1 rep khi đứng thẳng $\ge 155^\circ$ (kèm cooldown $0.9\text{s}$).<br>- **Task 4.3:** Kiểm tra góc lưng/hông khi hạ xuống; phát cảnh báo `"CO CHAN, CHUA SQUAT!"` nếu góc hông $> 145^\circ$ hoặc `"LUNG HOI CONG"` nếu góc lưng $< 60^\circ$. | Cao (Sprint 2) |
| **Epic 2: Theo dõi & Đánh giá Bài tập (Exercise Tracking)** | **US-05** | **As a** người tập thể dục (user), **I want to** hệ thống tự động bấm giờ cộng dồn khi tôi giữ tư thế Plank chuẩn và tạm dừng ngay khi tôi sai tư thế, **so that** tôi đo lường chính xác thời gian thực sự cơ bụng chịu lực. | - **Task 5.1:** Tính góc trục cơ thể (`Shoulder - Hip - Ankle`) và đo khoảng thời gian `dt` giữa hai khung hình liên tiếp.<br>- **Task 5.2:** Cộng dồn `dt` vào bộ đếm `plank_time` khi góc thân người duy trì trong ngưỡng chuẩn $[155^\circ, 180^\circ]$ kèm thông báo `"GIU CHUAN!"`.<br>- **Task 5.3:** Dừng cộng thời gian và phát cảnh báo `"SAI FORM!"` ngay khi góc nằm ngoài khoảng $[155^\circ, 180^\circ]$. | Trung bình (Sprint 2) |
| **Epic 3: Giao diện HUD & Điều khiển (UI & Controls)** | **US-06** | **As a** người tập thể dục (user), **I want to** quan sát bảng thông số bán trong suốt (HUD) và thanh đo tiến trình động tác ở góc màn hình, **so that** tôi nắm bắt tức thì số rep/thời gian, FPS, và độ sâu động tác từ xa mà không bị che khuất khuôn mặt. | - **Task 6.1:** Thiết kế lớp phủ mờ Alpha Blending (`alpha = 0.65`) ở góc trên bên trái hiển thị 3 cột: Tên bài tập + FPS, Số Reps/Thời gian, và Phản hồi màu sắc (Xanh/Vàng/Đỏ).<br>- **Task 6.2:** Nội suy tuyến tính (`np.interp`) góc khớp sang phần trăm tiến trình ($0\% - 100\%$) và vẽ thanh dọc bên phải màn hình.<br>- **Task 6.3:** Hiển thị trực tiếp số đo góc (`deg`) ngay cạnh vị trí khớp đang hoạt động trên video. | Trung bình (Sprint 3) |
| **Epic 3: Giao diện HUD & Điều khiển (UI & Controls)** | **US-07** | **As a** người tập thể dục (user), **I want to** chuyển đổi nhanh giữa các bài tập (Push-up, Squat, Plank), đặt lại (reset) bộ đếm hoặc thoát ứng dụng chỉ bằng 1 phím bấm, **so that** quá trình tập luyện liên hoàn diễn ra liền mạch. | - **Task 7.1:** Xây dựng lớp cơ sở trừu tượng `BaseExercise` thống nhất phương thức `update()` và `reset()` cho mọi bài tập.<br>- **Task 7.2:** Bắt sự kiện bàn phím (`cv2.waitKey`): phím `1` (Push-up), `2` (Squat), `3` (Plank), `M` (Mute/Unmute), `R` (Reset bộ đếm về 0), `Q` (Giải phóng camera và đóng ứng dụng).<br>- **Task 7.3:** Vẽ thanh hướng dẫn phím tắt cố định ở đáy màn hình. | Trung bình (Sprint 3) |
| **Epic 3: Giao diện HUD & Điều khiển (UI & Controls)** | **US-08** | **As a** người tập thể dục (user), **I want to** nghe tiếng Beep và giọng nói đếm số rep / nhắc sửa form tự động khi đang tập, **so that** tôi không cần nhìn liên tục vào màn hình mà vẫn biết tiến độ và lỗi tư thế. | - **Task 8.1:** Xây dựng `AudioCoach` chạy trên worker thread riêng kết hợp `queue.Queue` và `pyttsx3` để không làm tụt FPS.<br>- **Task 8.2:** Cài đặt cơ chế cooldown ($2.5\text{s}$) chống lặp cảnh báo và hỗ trợ bật/tắt tiếng (Mute/Unmute). | Trung bình (Sprint 3) |
| **Epic 3: Giao diện HUD & Điều khiển (UI & Controls)** | **US-09** | **As a** người tập thể dục (user), **I want to** sử dụng giao diện Desktop trực quan có thanh đặt mục tiêu, nút Tạm dừng/Tiếp tục và bảng thông số trực tiếp, **so that** tôi dễ dàng theo dõi buổi tập như một ứng dụng chuyên nghiệp. | - **Task 9.1:** Xây dựng `ModernFitnessGUI` (`gui_app.py`) bằng `CustomTkinter` với kiến trúc đa luồng tách camera worker và main UI thread.<br>- **Task 9.2:** Thêm thanh trượt mục tiêu (`Target`), nút `Pause/Resume` và `Reset`. | Trung bình (Sprint 3) |
| **Epic 3: Giao diện HUD & Điều khiển (UI & Controls)** | **US-10** | **As a** người tập thể dục (user), **I want to** hệ thống tự động lưu lại kết quả các buổi tập vào cơ sở dữ liệu cục bộ và hiển thị bảng thống kê tổng hợp, **so that** tôi có thể theo dõi sự tiến bộ và kỷ lục của bản thân qua từng ngày mà không cần kết nối mạng. | - **Task 10.1:** Xây dựng `WorkoutHistoryDB` (`core/history_db.py`) dùng `sqlite3` lưu bảng `workout_sessions` vào `data/workout_history.db`.<br>- **Task 10.2:** Tích hợp tự động lưu vào `WorkoutController.save_current_session` khi đổi bài, Reset hoặc thoát ứng dụng.<br>- **Task 10.3:** Xây dựng cửa sổ `HistoryWindow` trên Desktop GUI hiển thị thống kê tổng hợp, kỷ lục từng bài và danh sách buổi tập gần nhất. | Trung bình (Sprint 3) |

---

## 2. Chi tiết Kịch bản User Story, Task Cards & Test Cases (Theo chuẩn XP)

Trong Extreme Programming (XP), các yêu cầu phức tạp được mô tả dưới dạng **Story Card kịch bản chi tiết**, sau đó tách thành **Task Cards** và thiết kế **Test Case** trước khi lập trình (Test-first development).

### 2.1. Story Card: Kịch bản "Theo dõi và đánh giá bài tập đa năng"

> **Story Title: Theo dõi và đánh giá tư thế tập luyện (Exercise Form & Rep Tracking)**
>
> Luồng video của người tập phải được mở từ webcam để thu nhận hình ảnh đầu vào. Người dùng nhấn phím trên bàn phím để chọn một trong ba chế độ: **'Push-up' (Phím 1)**, **'Squat' (Phím 2)** hoặc **'Plank' (Phím 3)**.
>
> - **Nếu chọn 'Push-up' (Phím 1):** Hệ thống đo góc khuỷu tay và góc thẳng lưng. Khi người tập hạ người xuống đến khi góc khuỷu tay $\le 100^\circ$ (giữ tối thiểu $0.2\text{s}$), hệ thống ghi nhận trạng thái hạ (`DOWN`). Khi người tập đẩy thẳng tay lên ($\ge 148^\circ$), hệ thống kiểm tra góc lưng: nếu lưng thẳng ($\ge 130^\circ$), bộ đếm tăng thêm 1 rep (kèm `rep_cooldown = 0.8s`); nếu lưng cong ($< 130^\circ$), hệ thống từ chối cộng rep và báo lỗi `"SAI FORM LUNG"`.
> - **Nếu chọn 'Squat' (Phím 2):** Hệ thống đo góc đầu gối và góc hông/lưng. Người tập phải hạ hông xuống cho đến khi góc đầu gối $\le 100^\circ$ (trạng thái `DOWN`). Trong lúc hạ, nếu góc hông $> 145^\circ$ hệ thống cảnh báo `"CO CHAN, CHUA SQUAT!"`, nếu góc lưng $< 60^\circ$ hệ thống cảnh báo `"LUNG HOI CONG"`. Khi người tập đứng thẳng dậy hoàn toàn (góc gối $\ge 155^\circ$ sau tối thiểu $0.2\text{s}$), bộ đếm tự động tăng thêm 1 rep (kèm `rep_cooldown = 0.9s`) và báo `"HOAN THANH 1 REP"`.
> - **Nếu chọn 'Plank' (Phím 3):** Hệ thống liên tục đo góc tạo bởi Vai - Hông - Mắt cá chân. Nếu góc nằm trong khoảng chuẩn từ $155^\circ$ đến $180^\circ$, đồng hồ sẽ cộng dồn thời gian thực tế giữa các khung hình (`dt`) và báo `"GIU CHUAN!"`. Nếu hông bị võng xuống hoặc nhô quá cao ngoài khoảng này, đồng hồ lập tức dừng cộng giờ và báo `"SAI FORM!"`.
>
> Trong mọi trường hợp, hệ thống đều lọc nhiễu góc đo bằng thuật toán EMA và cập nhật lên bảng HUD góc trái cùng thanh phần trăm tiến trình bên phải. Người dùng có thể nhấn **Phím 'R'** bất kỳ lúc nào để đặt lại bộ đếm về 0, hoặc nhấn **Phím 'Q'** để đóng luồng camera và thoát chương trình.

---

### 2.2. Các Thẻ Nhiệm Vụ (Task Cards)

#### **Task Card 1: Lựa chọn bên cơ thể rõ nhất & Làm mượt góc đo (Side Selection & Angle Smoothing)**
* **Mô tả:** Đảm bảo phép đo hình học chính xác bất kể người tập đứng quay mặt sang trái hay sang phải trước ống kính, đồng thời triệt tiêu hiện tượng nhảy số do nhiễu khung xương từ camera.
* **Xử lý:** 
  1. Lấy độ rõ (`visibility`) của 3 khớp trọng tâm: Vai (`SHOULDER`), Hông (`HIP`), Đầu gối (`KNEE`) cho cả bên trái và bên phải.
  2. So sánh giá trị trung bình `right_vis` và `left_vis`. Trả về tập khớp của bên có giá trị lớn hơn.
  3. Đưa góc thô tính từ hàm lượng giác `arctan2` qua bộ lọc trung bình trượt hàm mũ (EMA): $S_t = \alpha \cdot Y_t + (1 - \alpha) \cdot S_{t-1}$ (với $\alpha = 0.45$ cho Push-up/Squat và $\alpha = 0.35$ cho Plank).

#### **Task Card 2: Kiểm tra an toàn tư thế & Đếm chu kỳ bài tập (Form Safety & Rep Cycle Checking)**
* **Mô tả:** Kiểm tra tư thế (Form checking) là cơ chế phòng ngừa chấn thương và đảm bảo người tập không gian lận biên độ động tác (ăn gian rep).
* **Xử lý:**
  1. Tra cứu ngưỡng góc mục tiêu của bài tập hiện hành (Ví dụ Push-up: biên độ khuỷu tay $[100^\circ, 148^\circ]$, ngưỡng an toàn lưng $\ge 130^\circ$).
  2. Kiểm tra góc tư thế so với ngưỡng an toàn. Nếu nằm ngoài phạm vi cho phép, đổi trạng thái `feedback_status = "warning"` (hiển thị màu đỏ) và phát thông điệp cảnh báo cụ thể (`"CONG LUNG!"`, `"SAI FORM!"`).
  3. Chỉ kích hoạt tăng bộ đếm (`self.counter += 1`) hoặc cộng thời gian (`self.plank_time += dt`) khi chu kỳ chuyển động đi qua đủ 2 pha `DOWN` -> `UP` và tư thế nằm trong ngưỡng an toàn.

---

### 2.3. Đặc tả Test Case (Theo chuẩn Test-First Development)

#### **Test 1: Kiểm tra tư thế và đếm Rep bài Hít đất (Push-up Form & Rep Checking)**
* **Input:**
  1. Một số nguyên (độ, $0^\circ - 180^\circ$) biểu diễn góc khuỷu tay đã làm mượt (`elbow_angle`).
  2. Một số nguyên (độ, $0^\circ - 180^\circ$) biểu diễn góc thẳng lưng (`body_angle`).
  3. Trạng thái chu kỳ hiện tại của người tập (`stage` là `"UP"` hoặc `"DOWN"`).
* **Tests:**
  1. Kiểm tra đầu vào khi hạ người đủ sâu (`elbow_angle <= 100`) và lưng thẳng (`body_angle >= 130`) $\rightarrow$ Chuyển `stage = "DOWN"`, phản hồi `"HA TOT!"`.
  2. Kiểm tra đầu vào khi hạ người hoặc giữ người nhưng lưng bị võng (`body_angle < 130`) $\rightarrow$ Trạng thái `"warning"`, phản hồi `"CONG LUNG!"`.
  3. Kiểm tra đầu vào khi đẩy người lên thẳng tay (`elbow_angle >= 148`) từ trạng thái `stage == "DOWN"` nhưng lưng bị cong (`body_angle < 130`) $\rightarrow$ Không tăng `counter`, chuyển `stage = "UP"`, phản hồi `"SAI FORM LUNG"`.
  4. Kiểm tra đầu vào khi đẩy người lên thẳng tay (`elbow_angle >= 148`) từ trạng thái `stage == "DOWN"`, giữ đủ `min_down_duration >= 0.2s` và lưng thẳng (`body_angle >= 130`) $\rightarrow$ Tăng `counter` thêm 1, chuyển `stage = "UP"`, phản hồi `"HOAN THANH 1 REP"`.
* **Output:**
  Bộ đếm `counter` được cập nhật chính xác kèm trạng thái `feedback` (`"good"` màu xanh hoặc `"warning"` màu đỏ) tương ứng với độ an toàn của tư thế.

#### **Test 2: Kiểm tra góc giữ và cộng thời gian bài Plank (Plank Hold Checking)**
* **Input:**
  1. Một số nguyên (độ, $0^\circ - 180^\circ$) biểu diễn góc thân người (`plank_angle`).
  2. Một số thực dương (giây) biểu diễn khoảng thời gian chênh lệch giữa 2 khung hình (`dt`).
* **Tests:**
  1. Kiểm tra đầu vào khi `plank_angle < 155` (võng lưng hoặc nhổng mông cao) $\rightarrow$ `plank_time` giữ nguyên không tăng, trạng thái `"warning"`, phản hồi `"SAI FORM!"`.
  2. Kiểm tra đầu vào khi `plank_angle > 180` $\rightarrow$ `plank_time` giữ nguyên không tăng, trạng thái `"warning"`, phản hồi `"SAI FORM!"`.
  3. Kiểm tra đầu vào khi `155 <= plank_angle <= 180` $\rightarrow$ `plank_time` tăng thêm đúng một lượng `dt`, trạng thái `"good"`, phản hồi `"GIU CHUAN!"`.
* **Output:**
  Thời gian tích lũy `plank_time` (giây) và thông báo trạng thái chuẩn xác.

---

## 3. Yêu Cầu Chức Năng (Functional Requirements - FR)

Các yêu cầu chức năng quy định cụ thể những hành vi và tính năng mà hệ thống **AI Fitness Multi-Tracker** thực hiện:

### 3.1. Nhóm chức năng Thu nhận Video & Nhận diện Tư thế (`core/pose_detector.py`)
* **FR-01 (Thu nhận luồng Camera):** Hệ thống phải kết nối và đọc khung hình liên tục từ webcam mặc định của thiết bị thông qua giao thức DirectShow (`cv2.CAP_DSHOW`) để giảm độ trễ khởi tạo trên Windows.
* **FR-02 (Phát hiện khung xương AI):** Hệ thống phải chuyển đổi khung hình từ BGR sang RGB và sử dụng mô hình `MediaPipe Pose` (với ngưỡng `min_detection_confidence = 0.5` và `min_tracking_confidence = 0.5`) để phát hiện 33 điểm mốc cơ thể.
* **FR-03 (Vẽ khung xương trực quan):** Hệ thống phải vẽ trực tiếp các điểm khớp và đường nối khung xương lên khung hình hiển thị cho người tập quan sát.
* **FR-04 (Tự động chọn phía cơ thể tối ưu):** Hệ thống phải trích xuất tọa độ pixel của 6 khớp chính (`shoulder`, `elbow`, `wrist`, `hip`, `knee`, `ankle`) ở cả hai bên trái/phải, tính độ rõ trung bình (`visibility`) của Vai, Hông, Gối và tự động chọn bên có độ rõ cao hơn để phân tích.

### 3.2. Nhóm chức năng Tính toán Hình học & Xử lý Tín hiệu (`core/utils.py`)
* **FR-05 (Tính góc khớp 2D):** Hệ thống phải tính toán chính xác góc tạo bởi 3 điểm khớp bất kỳ $A(x_1, y_1), B(x_2, y_2), C(x_3, y_3)$ với $B$ là đỉnh góc, quy đổi sang đơn vị độ nguyên trong khoảng $[0^\circ, 180^\circ]$.
* **FR-06 (Khử nhiễu góc đo):** Hệ thống phải làm mượt chuỗi giá trị góc theo thời gian thực bằng bộ lọc Exponential Moving Average (`AngleSmoother`) để ngăn chặn hiện tượng nhảy số đột ngột.

### 3.3. Nhóm chức năng Phân tích Bài tập (`exercises/`)
* **FR-07 (Theo dõi bài tập Push-up):**
  * Tính góc khuỷu tay (`Shoulder - Elbow - Wrist`) và góc thẳng lưng (`Shoulder - Hip - Knee`).
  * Kiểm tra định hướng không gian (`body_tilt <= 60°`); nếu đang đứng thẳng thì cảnh báo `"HAY NAM XUONG!"`.
  * Ghi nhận trạng thái hạ người (`DOWN`) khi góc khuỷu tay $\le 100^\circ$ (duy trì tối thiểu `min_down_duration = 0.2s`).
  * Khi đẩy người lên (góc khuỷu tay $\ge 148^\circ$) từ trạng thái `DOWN`: chỉ cộng 1 rep nếu góc lưng $\ge 130^\circ$ (kèm khóa `rep_cooldown = 0.8s`); nếu góc lưng $< 130^\circ$ thì cảnh báo lỗi `"CONG LUNG!"` / `"SAI FORM LUNG"` và không cộng rep.
* **FR-08 (Theo dõi bài tập Squat):**
  * Tính góc đầu gối (`Hip - Knee - Ankle`) và góc hông/lưng (`Shoulder - Hip - Knee`).
  * Kiểm tra định hướng đứng thẳng (`vertical_dist > 100` và `vertical_dist >= horizontal_dist`); nếu không đứng thì cảnh báo `"HAY DUNG THANG!"`.
  * Ghi nhận trạng thái hạ sâu (`DOWN`) khi góc gối $\le 100^\circ$, cảnh báo `"CO CHAN, CHUA SQUAT!"` nếu góc hông $> 145^\circ$, hoặc `"LUNG HOI CONG"` nếu góc lưng $< 60^\circ$.
  * Hiển thị trạng thái chuyển động trung gian (`"DANG HA NGUOI"` hoặc `"DANG DUNG LEN"`) khi góc gối nằm trong khoảng $(100^\circ, 155^\circ)$.
  * Cộng 1 rep khi người tập đứng thẳng hoàn toàn (góc gối $\ge 155^\circ$) sau khi đã ở trạng thái `DOWN` đủ $0.2\text{s}$ (kèm `rep_cooldown = 0.9s`).
* **FR-09 (Theo dõi bài tập Plank):**
  * Tính góc thân người (`Shoulder - Hip - Ankle`) và kiểm tra tư thế nằm ngang (`body_tilt <= 40°`).
  * Cộng dồn thời gian thực (`dt`) vào bộ đếm `plank_time` khi góc thân người nằm trong khoảng $[155^\circ, 180^\circ]$.
  * Dừng cộng thời gian và phát cảnh báo `"SAI FORM!"` khi góc thân người lệch khỏi khoảng $[155^\circ, 180^\circ]$.

### 3.4. Nhóm chức năng Giao diện HUD, Desktop GUI, Audio Coach & Lưu trữ (`ui/hud.py`, `core/audio_coach.py`, `core/history_db.py`, `core/workout_controller.py`, `app.py`, `gui_app.py`)
* **FR-10 (Bảng thông số Dashboard):** Hiển thị bảng thông tin bán trong suốt ở góc trên bên trái gồm 3 khu vực: Tên bài tập kèm chỉ số FPS thực tế, Số lần lặp (`REPS`) hoặc Thời gian giữ (`TIME`), và Thông điệp phản hồi tư thế (`FEEDBACK`) được mã hóa màu sắc:
  * **Màu Xanh lá (`good`):** Tư thế chuẩn / Hoàn thành rep.
  * **Màu Vàng (`info`):** Đang trong pha chuyển động.
  * **Màu Đỏ (`warning`):** Sai tư thế / Vi phạm điều kiện an toàn.
* **FR-11 (Thanh đo tiến trình & Nhãn góc):** Hiển thị thanh tiến trình dọc ($0\% - 100\%$) ở cạnh phải màn hình biểu thị mức độ hoàn thành biên độ động tác và vẽ trực tiếp số đo góc (`deg`) ngay sát vị trí khớp đang xét (khuỷu tay, đầu gối hoặc hông).
* **FR-12 (Điều khiển bằng phím tắt):** Cho phép người dùng tương tác trực tiếp qua bàn phím:
  * Phím `1`: Chuyển sang bài tập Push-up và đặt lại bộ đếm.
  * Phím `2`: Chuyển sang bài tập Squat và đặt lại bộ đếm.
  * Phím `3`: Chuyển sang bài tập Plank và đặt lại bộ đếm.
  * Phím `M`: Bật/tắt âm thanh (Mute/Unmute).
  * Phím `R`: Đặt lại (Reset) bộ đếm và trạng thái của bài tập hiện tại về mặc định.
  * Phím `Q`: Giải phóng thiết bị camera, đóng tất cả cửa sổ hiển thị và kết thúc chương trình an toàn.
* **FR-13 (Huấn luyện viên âm thanh - Audio Coach):** Phát âm thanh Beep + đọc số rep khi hoàn thành rep, nhắc mốc mỗi 5 giây khi giữ Plank và đọc câu nhắc sửa form (có cooldown $2.5\text{s}$) trên luồng nền độc lập.
* **FR-14 (Giao diện Desktop GUI & Theo dõi mục tiêu):** Cung cấp cửa sổ `ModernFitnessGUI` (`CustomTkinter`) cho phép chọn bài tập, chỉnh mục tiêu (5–50 reps/giây), tạm dừng/tiếp tục (`Pause/Resume`) và đặt lại phiên tập.
* **FR-15 (Lưu lịch sử & Thống kê tập luyện cục bộ):** Tự động lưu kết quả buổi tập khi có thành tích (`score > 0`) vào cơ sở dữ liệu SQLite cục bộ (`data/workout_history.db`) gồm: tên bài tập, số reps hoặc thời gian Plank, mục tiêu, thời lượng tập, số lần cảnh báo form và dấu thời gian. Cung cấp cửa sổ `HistoryWindow` trên Desktop GUI để xem thống kê tổng hợp, kỷ lục từng bài, làm mới hoặc xóa lịch sử.
* **FR-16 (Giao diện Web Dashboard & Tìm kiếm lịch sử trực tuyến — `web_app.py`, `web/`):** Cung cấp cổng thông tin Web (`FastAPI` + `WebSocket` + `MediaPipe Web`) cho phép tập luyện trực tiếp qua trình duyệt bằng Webcam hoặc video mẫu, phát giọng nói huấn luyện viên bằng Web Speech API, và hỗ trợ **Tìm kiếm / Lọc lịch sử buổi tập** theo từ khóa (ngày giờ, tên bài tập, điểm số) hoặc theo nhóm bài tập qua REST API `/api/history`.

---

## 4. Yêu Cầu Phi Chức Năng (Non-Functional Requirements - NFR)

Kết hợp giữa đặc thù kỹ thuật của hệ thống Thị giác máy tính (Computer Vision), tiêu chuẩn hiệu năng ứng dụng Web và các nguyên lý cốt lõi của **Agile / Extreme Programming** (*Maintain Simplicity, Refactoring, Testability, Embrace Change*):

### 4.1. Hiệu năng, Tốc độ xử lý & Thời gian thực (Performance, SLA & Real-time Processing)
* **NFR-01 (Tốc độ khung hình - FPS):** Hệ thống phải duy trì tốc độ xử lý đạt tối thiểu **20 - 30 FPS** trên máy tính cá nhân và trình duyệt tiêu chuẩn, đảm bảo luồng video và khung xương chuyển động mượt mà không gây độ trễ khó chịu cho người tập.
* **NFR-02 (Độ trễ phản hồi tư thế - Latency):** Độ trễ từ khi người tập mắc lỗi tư thế (ví dụ: võng lưng) đến khi cảnh báo màu đỏ hiển thị trên HUD / Dashboard phải nhỏ hơn **100ms** (tương đương 1 - 2 khung hình).
* **NFR-03 (Làm mượt tốc độ hiển thị FPS):** Chỉ số FPS hiển thị trên giao diện phải được làm mượt theo công thức trọng số ($FPS_{new} = 0.9 \times FPS_{old} + 0.1 \times \frac{1}{dt}$) để người dùng dễ đọc.
* **NFR-03b (Yêu cầu chuẩn về tốc độ xử lý trên cổng thông tin / ứng dụng Web):**
  * **Thời gian phản hồi tiếp nhận yêu cầu xử lý ($\le 3\text{s}$):** Thời gian cho phép để hệ thống phản hồi lại thông tin đã tiếp nhận yêu cầu xử lý từ phía người sử dụng tối đa là **3 giây (s)**. *(Thực tế đạt `0.01s – 0.08s` nhờ giao tiếp hai chiều qua FastAPI WebSocket `/ws/workout` và hiển thị trực tiếp độ trễ trên huy hiệu trạng thái).*
  * **Thời gian hiển thị đầy đủ trang thông tin ($\le 3\text{s}$):** Thời gian cho phép để hiển thị đầy đủ trang thông tin / giao diện Dashboard điện tử tối đa là **3 giây (s)**. *(Thực tế đạt `0.3s – 0.8s` nhờ kiến trúc gói tài nguyên tĩnh gọn nhẹ `< 30 KB` và cơ chế tải lười mô hình AI chỉ khi kích hoạt camera).*
  * **Thời gian gửi kết quả tìm kiếm thông tin ($\le 10\text{s}$):** Thời gian cho phép để hệ thống truy vấn và gửi kết quả tìm kiếm thông tin lịch sử tập luyện tối đa là **10 giây (s)**. *(Thực tế đạt `< 0.05s` nhờ đánh chỉ mục cơ sở dữ liệu SQLite `idx_workout_sessions_created_at` và `idx_workout_sessions_exercise`, có đo và hiển thị công khai thời gian tìm kiếm trên giao diện).*

### 4.2. Tính khả dụng & Giao diện người dùng (Usability)
* **NFR-04 (Tầm nhìn xa & Không che khuất):** Bảng HUD phải sử dụng kỹ thuật hòa trộn mờ (`Alpha Blending = 0.65`) đặt gọn ở góc trên bên trái kích thước $360 \times 52$ px, tuyệt đối không che khuất vùng trung tâm nơi người tập đứng. Phông chữ và mã màu (Xanh/Vàng/Đỏ) phải đọc rõ được ở khoảng cách đứng xa camera từ **1.5m – 3m**.
* **NFR-05 (Khả năng co giãn cửa sổ):** Cửa sổ ứng dụng phải được khởi tạo ở chế độ `cv2.WINDOW_NORMAL`, cho phép người dùng tự do phóng to toàn màn hình (Fullscreen) hoặc thu nhỏ tùy theo kích thước màn hình thực tế.

### 4.3. Độ tin cậy & Khả năng chịu lỗi (Reliability & Robustness)
* **NFR-06 (Xử lý mất dấu người dùng):** Khi người tập bước ra khỏi khung hình (`body_data = None`), hệ thống không được văng lỗi (crash) mà phải giữ nguyên số rep/thời gian đã tích lũy trước đó và tiếp tục hoạt động bình thường ngay khi người tập quay lại khung hình.
* **NFR-07 (Quản lý tài nguyên phần cứng an toàn):** Việc khởi tạo và đọc luồng camera phải được bọc trong khối `try...finally` để đảm bảo dù có lỗi ngoại lệ xảy ra, webcam (`cap.release()`), cửa sổ OpenCV (`cv2.destroyAllWindows()`) và tiến trình MediaPipe (`detector.close()`) luôn được giải phóng sạch sẽ.

### 4.4. Khả năng bảo trì, Mở rộng & Chuẩn Agile/XP (Maintainability & Extensibility)
* **NFR-08 (Thiết kế đơn giản & Dễ mở rộng - *Agile Principle: Maintain Simplicity & Embrace Change*):** Hệ thống tuân thủ kiến trúc phân tầng rõ ràng (`core`, `exercises`, `ui`). Mọi bài tập đều kế thừa từ lớp trừu tượng `BaseExercise` nhằm tái sử dụng mã nguồn và loại bỏ trùng lặp. Việc thêm một bài tập mới (ví dụ: *Bicep Curl*, *Lunge*) chỉ cần tạo 1 lớp con kế thừa `BaseExercise` mà không phải sửa đổi cấu trúc của `HUDRenderer` hay `PoseDetector`.
* **NFR-09 (Mã nguồn tự mô tả & Liên tục tái cấu trúc - *XP Practice: Refactoring & Minimal Documentation*):** Loại bỏ mã trùng lặp (đưa hàm `calculate_angle` và `AngleSmoother` về `core/utils.py`), đặt tên thuộc tính/phương thức rõ nghĩa kèm Docstring ngắn gọn ngay trong code để giảm thiểu sự phụ thuộc vào tài liệu thiết kế cồng kềnh bên ngoài.
* **NFR-10 (Khả năng kiểm thử tự động - *XP Practice: Test-Driven Development & Test Automation*):** Logic tính toán góc và cập nhật trạng thái bài tập (`update(body_data, frame, dt)`) nhận dữ liệu tọa độ đầu vào độc lập với phần cứng camera, cho phép viết các kịch bản Unit Test tự động trong thư mục `tests/` (`unittest` / `pytest`) giả lập tọa độ khớp để kiểm thử toàn bộ các trường hợp biên (Boundary cases) trước mỗi bản phát hành (Release).

---

## 5. Ma Trận Truy Vết Yêu Cầu (Requirements Traceability Matrix - RTM)

Theo chuẩn **Chương 4 (Requirements Engineering)** và **Chương 8 (Software Testing)**, bảng dưới đây ánh xạ từng yêu cầu sang module cài đặt và kịch bản kiểm thử tương ứng:

| Mã Yêu cầu | Mô tả ngắn gọn | Module / Lớp cài đặt | Kiểm thử (Automated / Manual) |
| :--- | :--- | :--- | :--- |
| **FR-01 – FR-03** | Mở webcam, chạy MediaPipe Pose, vẽ khung xương | `core/pose_detector.py`, `app.py`, `gui_app.py` | Manual / Release test với webcam |
| **FR-04** | Tự động chọn bên cơ thể rõ nhất (`visibility`) | `PoseDetector.extract_body_joints` | `tests/test_core.py::TestPoseDetectorJointExtraction` |
| **FR-05 – FR-06** | Tính góc 2D & khử nhiễu EMA | `core/utils.py` (`calculate_angle`, `AngleSmoother`) | `tests/test_core.py::TestUtils` |
| **FR-07** | Theo dõi & đếm rep Push-up + kiểm tra lưng | `exercises/pushup.py` (`PushUpTracker`) | `tests/test_exercises.py::TestPushUpTracker` |
| **FR-08** | Theo dõi & đếm rep Squat + kiểm tra hông/lưng | `exercises/squat.py` (`SquatTracker`) | `tests/test_exercises.py::TestSquatTracker` |
| **FR-09** | Bấm giờ & kiểm tra form Plank | `exercises/plank.py` (`PlankTracker`) | `tests/test_exercises.py::TestPlankTracker` |
| **FR-10 – FR-12** | Vẽ HUD, thanh tiến trình, phím tắt điều khiển | `ui/hud.py`, `app.py` | Manual / Release test |
| **FR-13** | Audio Coach (Beep, đếm rep, cảnh báo, cooldown) | `core/audio_coach.py`, `core/workout_controller.py` | `tests/test_workout_controller.py` |
| **FR-14** | Desktop GUI, Target Slider, Pause, Reset | `gui_app.py`, `core/workout_controller.py` | `tests/test_workout_controller.py` + UI test |
| **FR-15** | Lưu lịch sử & Thống kê tập luyện (SQLite) | `core/history_db.py`, `core/workout_controller.py`, `gui_app.py`, `app.py` | `tests/test_history_db.py`, `tests/test_workout_controller.py` |
| **FR-16** | Giao diện Web Dashboard, WebSocket & Tìm kiếm lịch sử | `web_app.py`, `web/`, `core/history_db.py` | `tests/test_web_app.py`, `tests/test_history_db.py` |
| **NFR-03b** | Chuẩn tốc độ xử lý Web (Phản hồi $\le 3\text{s}$, Tải trang $\le 3\text{s}$, Tìm kiếm $\le 10\text{s}$) | `web_app.py`, `web/static/app.js`, `core/history_db.py` | `tests/test_web_app.py` |
| **NFR-06** | An toàn khi mất dấu người dùng (`body_data = None`) | `exercises/*.py` | `tests/test_exercises.py` |

---

## 6. Quản Lý Rủi Ro Dự Án (Risk Register - Theo Chương 22)

| Mã | Rủi ro | Nhóm rủi ro | Khả năng | Mức ảnh hưởng | Biện pháp giảm thiểu đã/đang áp dụng |
| :---: | :--- | :--- | :---: | :---: | :--- |
| **R-01** | Nhiễu landmark từ webcam gây nhảy số góc & đếm đúp rep | Kỹ thuật (Technical) | Cao | Cao | Dùng bộ lọc EMA `AngleSmoother`, `min_down_duration = 0.2s` và `rep_cooldown` ($0.8\text{s}-0.9\text{s}$). |
| **R-02** | Ánh sáng yếu hoặc góc camera đặt lệch làm giảm độ chính xác nhận diện | Kỹ thuật / Môi trường | Trung bình | Cao | Tự động chọn bên có `visibility` cao hơn và nới lỏng ngưỡng `body_tilt` theo góc đặt laptop. |
| **R-03** | Nghẽn luồng chính (tụt FPS) khi phát giọng nói TTS | Hiệu năng | Trung bình | Trung bình | Tách `AudioCoach` chạy trên daemon worker thread + `queue.Queue` và `speech_cooldown = 2.5s`. |
| **R-04** | Xung đột dữ liệu đa luồng giữa camera worker và giao diện Desktop GUI | Kỹ thuật (Concurrency) | Thấp | Cao | Bảo vệ `shared_frame` bằng `threading.Lock`, không truy cập widget Tkinter từ worker thread. |
| **R-05** | Mất kết nối webcam hoặc thiếu thư viện âm thanh trên hệ điều hành khác | Môi trường | Thấp | Trung bình | Bọc `try...finally` giải phóng tài nguyên, kiểm tra `try/except ImportError` cho `winsound`. |
| **R-06** | Xung đột truy cập SQLite đa luồng hoặc giữ file handle trên Windows | Kỹ thuật (Persistence) | Thấp | Trung bình | Đồng bộ truy vấn bằng `threading.Lock` và đóng kết nối ngay sau mỗi thao tác bằng `contextlib.closing`. |

---

## 7. Đạo Đức Kỹ Thuật Phần Mềm & Quyền Riêng Tư (Theo Chương 1)

Tuân thủ nguyên tắc bảo mật và quyền riêng tư của kỹ sư phần mềm (*Confidentiality & Privacy*):
* Toàn bộ khung hình thu từ webcam được xử lý **cục bộ ngay trên thiết bị người dùng (On-device processing)**.
* Hệ thống **không ghi hình, không lưu trữ video/ảnh khuôn mặt** xuống ổ đĩa và **không truyền dữ liệu ra mạng bên ngoài**. Dữ liệu lịch sử tập luyện chỉ lưu các số liệu thống kê (bài tập, số rep/thời gian, mục tiêu, số cảnh báo form) vào tệp SQLite cục bộ `data/workout_history.db`.
* Các cảnh báo tư thế chỉ mang tính hỗ trợ tập luyện an toàn, không thay thế tư vấn y khoa chuyên môn.

---

## 8. Kế Hoạch & Kết Quả Kiểm Thử Hệ Thống (System & Acceptance Testing - Chương 8)

### 8.1. Kiểm thử tự động (Automated Unit Tests)
Chạy bằng lệnh `python -m unittest discover -s tests -v` (không cần webcam):
* `tests/test_core.py`: Kiểm thử `calculate_angle`, `AngleSmoother` và chọn bên cơ thể theo `visibility` (7 test cases — **PASS**).
* `tests/test_exercises.py`: Kiểm thử máy trạng thái và bắt lỗi form cho `PushUpTracker`, `SquatTracker`, `PlankTracker` (12 test cases — **PASS**).
* `tests/test_history_db.py`: Kiểm thử `WorkoutHistoryDB` lưu phiên tập, truy vấn gần nhất, lọc/tìm kiếm theo bài tập & từ khóa, thống kê tổng hợp/kỷ lục và xóa lịch sử bằng SQLite tạm (3 test cases — **PASS**).
* `tests/test_workout_controller.py`: Kiểm thử `WorkoutController` chuyển bài, nhắc mốc 5s Plank, Reset và `save_current_session` (4 test cases — **PASS**).
* `tests/test_web_app.py`: Kiểm thử `FastAPI` REST endpoints (`/`, `/api/health`, `/api/history` tìm kiếm & đo thời gian `< 10s`), `WebSocket` `/ws/workout` đếm rep & lưu SQLite, và khởi chạy độc lập môi trường Cloud (5 test cases — **PASS**).
* **Tổng kết Unit Test:** **31/31 PASS**.

### 8.2. Bảng kiểm thử Hệ thống & Chấp nhận (System / UI Acceptance Checklist)
Dùng để nghiệm thu trực tiếp trên webcam và giao diện trước khi phát hành:

| Mã TC | Kịch bản kiểm thử | Kết quả kỳ vọng | Trạng thái |
| :---: | :--- | :--- | :---: |
| **ST-01** | Khởi chạy `gui_app.py` | Mở cửa sổ `ModernFitnessGUI`, webcam hiển thị mượt, vẽ khung xương 33 khớp, không đơ UI. | `[ ]` Chờ nghiệm thu webcam |
| **ST-02** | Tập Push-up / Squat đúng & sai form | Đếm đúng rep, phát Beep + đọc số rep; khi sai form chuyển thẻ đỏ và đọc nhắc sửa form. | `[ ]` Chờ nghiệm thu webcam |
| **ST-03** | Tập Plank chuẩn & sai form | Bấm giờ cộng dồn khi góc thân $155^\circ$–$180^\circ$, nhắc mốc mỗi 5s; dừng giờ ngay khi sai form. | `[ ]` Chờ nghiệm thu webcam |
| **ST-04** | Tự động lưu SQLite & xem `HistoryWindow` | Đổi bài / nhấn Reset / đóng app khi `score > 0` $\rightarrow$ lưu vào `data/workout_history.db`; bấm **📊 LỊCH SỬ & THỐNG KÊ** thấy đúng buổi tập và kỷ lục. | `[ ]` Chờ nghiệm thu webcam |
| **ST-05** | Độ bền dữ liệu & Xóa lịch sử | Tắt app mở lại vẫn còn dữ liệu cũ; bấm **Xóa lịch sử** $\rightarrow$ bảng trống và thống kê về `0`. | `[ ]` Chờ nghiệm thu webcam |
| **ST-06** | Chạy chế độ OpenCV HUD (`app.py`) | Hiển thị lớp phủ HUD, thanh tiến trình dọc; phím `1`/`2`/`3`/`M`/`R`/`Q` hoạt động đúng và tự lưu SQLite. | `[ ]` Chờ nghiệm thu webcam |


