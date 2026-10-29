# Tài Liệu Đặc Tả Yêu Cầu & Agile User Stories: AI Fitness Multi-Tracker

> **Dự án:** Hệ thống theo dõi và đánh giá tư thế tập thể dục bằng Trí tuệ nhân tạo (AI Fitness Multi-Tracker)  
> **Phương pháp tiếp cận:** Agile Software Development (Scrum & Extreme Programming - XP) dựa trên tài liệu *Chapter 3 – Agile Software Development (Ian Sommerville)*.

---

## 1. Cấu trúc Product Backlog (Theme -> Epic -> User Stories -> Tasks)

Theo mô hình phân rã yêu cầu của Agile (Slide 14, 15, 21), toàn bộ chức năng của hệ thống được tổ chức từ **Theme** tổng quát xuống các **Epic**, **User Stories** (theo chuẩn *"As a <role>, I want to <goal>, so that <benefit>"*) và các **Implementation Tasks** (nhiệm vụ lập trình cụ thể).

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
```

### Bảng tổng hợp Product Backlog (Theo mẫu Slide 15)

| Epic | Mã US | User Story (Câu chuyện người dùng) | Tasks (Nhiệm vụ triển khai kỹ thuật) | Độ ưu tiên |
| :--- | :---: | :--- | :--- | :---: |
| **Epic 1: Nhận diện Tư thế & Xử lý Hình ảnh (Core Vision)** | **US-01** | **As a** người tập thể dục (user), **I want to** nhìn thấy khung xương 33 điểm khớp cơ thể được vẽ trực tiếp lên hình ảnh webcam theo thời gian thực, **so that** tôi biết hệ thống đang nhận diện đúng vị trí cơ thể mình trước khi tập. | - **Task 1.1:** Khởi tạo luồng thu hình OpenCV (`cv2.VideoCapture`) từ webcam.<br>- **Task 1.2:** Chuyển đổi không gian màu BGR sang RGB và tích hợp `MediaPipe Pose`.<br>- **Task 1.3:** Hiển thị các điểm khớp (`pose_landmarks`) và đường nối (`POSE_CONNECTIONS`) lên khung hình. | Cao (Sprint 1) |
| **Epic 1: Nhận diện Tư thế & Xử lý Hình ảnh (Core Vision)** | **US-02** | **As a** người tập thể dục (user), **I want to** hệ thống tự động nhận diện bên cơ thể (Trái hoặc Phải) đang quay rõ nhất về phía camera và làm mượt góc đo, **so that** tôi có thể đứng xoay trái hoặc xoay phải tùy ý mà số đo góc không bị nhảy giật. | - **Task 2.1:** Trích xuất tọa độ 6 khớp chính (Vai, Khuỷu tay, Cổ tay, Hông, Đầu gối, Cổ chân) cho cả hai bên.<br>- **Task 2.2:** Tính trung bình chỉ số `visibility` của Vai, Hông, Gối mỗi bên để tự động chọn bên có độ tin cậy cao hơn.<br>- **Task 2.3:** Xây dựng hàm tính góc 2D `calculate_angle(a, b, c)` và bộ lọc khử nhiễu `AngleSmoother` (EMA). | Cao (Sprint 1) |
| **Epic 2: Theo dõi & Đánh giá Bài tập (Exercise Tracking)** | **US-03** | **As a** người tập thể dục (user), **I want to** hệ thống tự động đếm số lần Hít đất (Push-up) và cảnh báo khi tôi bị võng/cong lưng, **so that** tôi tập đủ số lần mục tiêu với tư thế chuẩn xác, tránh chấn thương cột sống. | - **Task 3.1:** Tính góc khuỷu tay (`Shoulder - Elbow - Wrist`) và góc thân người (`Shoulder - Hip - Knee`).<br>- **Task 3.2:** Cài đặt máy trạng thái (State Machine): chuyển sang `DOWN` khi góc khuỷu tay $\le 90^\circ$ và cộng 1 rep khi đẩy thẳng tay lên $\ge 160^\circ$.<br>- **Task 3.3:** Kiểm tra điều kiện thẳng lưng (góc thân $\ge 145^\circ$); nếu $< 145^\circ$ thì cảnh báo `"CONG LUNG!"` và không tính rep lỗi. | Cao (Sprint 2) |
| **Epic 2: Theo dõi & Đánh giá Bài tập (Exercise Tracking)** | **US-04** | **As a** người tập thể dục (user), **I want to** hệ thống đếm số lần Squat khi tôi hạ đùi đủ sâu và cảnh báo nếu lưng gập quá mức, **so that** các buổi tập chân của tôi đạt hiệu quả cơ bắp tối đa và an toàn. | - **Task 4.1:** Tính góc đầu gối (`Hip - Knee - Ankle`) và góc nghiêng lưng (`Shoulder - Hip - Knee`).<br>- **Task 4.2:** Xác nhận trạng thái hạ người `DOWN` khi góc gối $\le 95^\circ$, trạng thái chuyển tiếp khi góc gối nằm trong $(95^\circ, 155^\circ)$, và cộng 1 rep khi đứng thẳng $\ge 160^\circ$.<br>- **Task 4.3:** Kiểm tra góc lưng khi hạ xuống; phát cảnh báo `"CONG LUNG QUA!"` nếu góc lưng $< 65^\circ$. | Cao (Sprint 2) |
| **Epic 2: Theo dõi & Đánh giá Bài tập (Exercise Tracking)** | **US-05** | **As a** người tập thể dục (user), **I want to** hệ thống tự động bấm giờ cộng dồn khi tôi giữ tư thế Plank chuẩn và tạm dừng ngay khi tôi sai tư thế, **so that** tôi đo lường chính xác thời gian thực sự cơ bụng chịu lực. | - **Task 5.1:** Tính góc trục cơ thể (`Shoulder - Hip - Ankle`) và đo khoảng thời gian `dt` giữa hai khung hình liên tiếp.<br>- **Task 5.2:** Cộng dồn `dt` vào bộ đếm `plank_time` khi góc thân người duy trì trong ngưỡng chuẩn $[155^\circ, 180^\circ]$ kèm thông báo `"GIU CHUAN!"`.<br>- **Task 5.3:** Dừng cộng thời gian và phát cảnh báo `"SAI FORM!"` ngay khi góc nằm ngoài khoảng $[155^\circ, 180^\circ]$. | Trung bình (Sprint 2) |
| **Epic 3: Giao diện HUD & Điều khiển (UI & Controls)** | **US-06** | **As a** người tập thể dục (user), **I want to** quan sát bảng thông số bán trong suốt (HUD) và thanh đo tiến trình động tác ở góc màn hình, **so that** tôi nắm bắt tức thì số rep/thời gian, FPS, và độ sâu động tác từ xa mà không bị che khuất khuôn mặt. | - **Task 6.1:** Thiết kế lớp phủ mờ Alpha Blending (`alpha = 0.65`) ở góc trên bên trái hiển thị 3 cột: Tên bài tập + FPS, Số Reps/Thời gian, và Phản hồi màu sắc (Xanh/Vàng/Đỏ).<br>- **Task 6.2:** Nội suy tuyến tính (`np.interp`) góc khớp sang phần trăm tiến trình ($0\% - 100\%$) và vẽ thanh dọc bên phải màn hình.<br>- **Task 6.3:** Hiển thị trực tiếp số đo góc (`deg`) ngay cạnh vị trí khớp đang hoạt động trên video. | Trung bình (Sprint 3) |
| **Epic 3: Giao diện HUD & Điều khiển (UI & Controls)** | **US-07** | **As a** người tập thể dục (user), **I want to** chuyển đổi nhanh giữa các bài tập (Push-up, Squat, Plank), đặt lại (reset) bộ đếm hoặc thoát ứng dụng chỉ bằng 1 phím bấm, **so that** quá trình tập luyện liên hoàn diễn ra liền mạch. | - **Task 7.1:** Xây dựng lớp cơ sở trừu tượng `BaseExercise` thống nhất phương thức `update()` và `reset()` cho mọi bài tập.<br>- **Task 7.2:** Bắt sự kiện bàn phím (`cv2.waitKey`): phím `1` (Push-up), `2` (Squat), `3` (Plank), `R` (Reset bộ đếm về 0), `Q` (Giải phóng camera và đóng ứng dụng).<br>- **Task 7.3:** Vẽ thanh hướng dẫn phím tắt cố định ở đáy màn hình. | Trung bình (Sprint 3) |

---

## 2. Chi tiết Kịch bản User Story, Task Cards & Test Cases (Theo chuẩn XP - Slide 22, 23, 31)

Trong Extreme Programming (XP), các yêu cầu phức tạp được mô tả dưới dạng **Story Card kịch bản chi tiết** (tương tự ví dụ *Prescribing medication* ở Slide 22), sau đó tách thành **Task Cards** (Slide 23) và thiết kế **Test Case** trước khi lập trình (Test-first development - Slide 28, 31).

### 2.1. Story Card: Kịch bản "Theo dõi và đánh giá bài tập đa năng"

> **Story Title: Theo dõi và đánh giá tư thế tập luyện (Exercise Form & Rep Tracking)**
>
> Luồng video của người tập phải được mở từ webcam để thu nhận hình ảnh đầu vào. Người dùng nhấn phím trên bàn phím để chọn một trong ba chế độ: **'Push-up' (Phím 1)**, **'Squat' (Phím 2)** hoặc **'Plank' (Phím 3)**.
>
> - **Nếu chọn 'Push-up' (Phím 1):** Hệ thống đo góc khuỷu tay và góc thẳng lưng. Khi người tập hạ người xuống đến khi góc khuỷu tay $\le 90^\circ$, hệ thống ghi nhận trạng thái hạ (`DOWN`). Khi người tập đẩy thẳng tay lên ($\ge 160^\circ$), hệ thống kiểm tra góc lưng: nếu lưng thẳng ($\ge 145^\circ$), bộ đếm tăng thêm 1 rep; nếu lưng cong ($< 145^\circ$), hệ thống từ chối cộng rep và báo lỗi `"SAI FORM LUNG"`.
> - **Nếu chọn 'Squat' (Phím 2):** Hệ thống đo góc đầu gối và góc gập lưng. Người tập phải hạ hông xuống cho đến khi góc đầu gối $\le 95^\circ$ (trạng thái `DOWN`). Trong lúc hạ, nếu góc lưng gập quá sâu ($< 65^\circ$), hệ thống cảnh báo `"CONG LUNG QUA!"`. Khi người tập đứng thẳng dậy hoàn toàn (góc gối $\ge 160^\circ$), bộ đếm tự động tăng thêm 1 rep và báo `"HOAN THANH 1 REP"`.
> - **Nếu chọn 'Plank' (Phím 3):** Hệ thống liên tục đo góc tạo bởi Vai - Hông - Mắt cá chân. Nếu góc nằm trong khoảng chuẩn từ $155^\circ$ đến $180^\circ$, đồng hồ sẽ cộng dồn thời gian thực tế giữa các khung hình (`dt`) và báo `"GIU CHUAN!"`. Nếu hông bị võng xuống hoặc nhô quá cao ngoài khoảng này, đồng hồ lập tức dừng cộng giờ và báo `"SAI FORM!"`.
>
> Trong mọi trường hợp, hệ thống đều lọc nhiễu góc đo bằng thuật toán EMA và cập nhật lên bảng HUD góc trái cùng thanh phần trăm tiến trình bên phải. Người dùng có thể nhấn **Phím 'R'** bất kỳ lúc nào để đặt lại bộ đếm về 0, hoặc nhấn **Phím 'Q'** để đóng luồng camera và thoát chương trình.

---

### 2.2. Các Thẻ Nhiệm Vụ (Task Cards - Theo mẫu Slide 23)

#### **Task Card 1: Lựa chọn bên cơ thể rõ nhất & Làm mượt góc đo (Side Selection & Angle Smoothing)**
* **Mô tả:** Đảm bảo phép đo hình học chính xác bất kể người tập đứng quay mặt sang trái hay sang phải trước ống kính, đồng thời triệt tiêu hiện tượng nhảy số do nhiễu khung xương từ camera.
* **Xử lý:** 
  1. Lấy độ rõ (`visibility`) của 3 khớp trọng tâm: Vai (`SHOULDER`), Hông (`HIP`), Đầu gối (`KNEE`) cho cả bên trái và bên phải.
  2. So sánh giá trị trung bình `right_vis` và `left_vis`. Trả về tập khớp của bên có giá trị lớn hơn.
  3. Đưa góc thô tính từ hàm lượng giác `arctan2` qua bộ lọc trung bình trượt hàm mũ (EMA): $S_t = \alpha \cdot Y_t + (1 - \alpha) \cdot S_{t-1}$ với $\alpha = 0.35$.

#### **Task Card 2: Kiểm tra an toàn tư thế & Đếm chu kỳ bài tập (Form Safety & Rep Cycle Checking)**
* **Mô tả:** Kiểm tra tư thế (Form checking) là cơ chế phòng ngừa chấn thương và đảm bảo người tập không gian lận biên độ động tác (ăn gian rep).
* **Xử lý:**
  1. Tra cứu ngưỡng góc mục tiêu của bài tập hiện hành (Ví dụ Push-up: biên độ khuỷu tay $[90^\circ, 160^\circ]$, ngưỡng an toàn lưng $\ge 145^\circ$).
  2. Kiểm tra góc tư thế so với ngưỡng an toàn. Nếu nằm ngoài phạm vi cho phép, đổi trạng thái `feedback_status = "warning"` (hiển thị màu đỏ) và phát thông điệp cảnh báo cụ thể (`"CONG LUNG!"`, `"SAI FORM!"`).
  3. Chỉ kích hoạt tăng bộ đếm (`self.counter += 1`) hoặc cộng thời gian (`self.plank_time += dt`) khi chu kỳ chuyển động đi qua đủ 2 pha `DOWN` -> `UP` và tư thế nằm trong ngưỡng an toàn.

---

### 2.3. Đặc tả Test Case (Theo chuẩn Test-First Development - Slide 31)

#### **Test 1: Kiểm tra tư thế và đếm Rep bài Hít đất (Push-up Form & Rep Checking)**
* **Input:**
  1. Một số nguyên (độ, $0^\circ - 180^\circ$) biểu diễn góc khuỷu tay đã làm mượt (`elbow_angle`).
  2. Một số nguyên (độ, $0^\circ - 180^\circ$) biểu diễn góc thẳng lưng (`body_angle`).
  3. Trạng thái chu kỳ hiện tại của người tập (`stage` là `"UP"` hoặc `"DOWN"`).
* **Tests:**
  1. Kiểm tra đầu vào khi hạ người đủ sâu (`elbow_angle <= 90`) và lưng thẳng (`body_angle >= 145`) $\rightarrow$ Chuyển `stage = "DOWN"`, phản hồi `"HA TOT"`.
  2. Kiểm tra đầu vào khi hạ người hoặc giữ người nhưng lưng bị võng (`body_angle < 145`) $\rightarrow$ Trạng thái `"warning"`, phản hồi `"CONG LUNG!"`.
  3. Kiểm tra đầu vào khi đẩy người lên thẳng tay (`elbow_angle >= 160`) từ trạng thái `stage == "DOWN"` nhưng lưng bị cong (`body_angle < 145`) $\rightarrow$ Không tăng `counter`, chuyển `stage = "UP"`, phản hồi `"SAI FORM LUNG"`.
  4. Kiểm tra đầu vào khi đẩy người lên thẳng tay (`elbow_angle >= 160`) từ trạng thái `stage == "DOWN"` và lưng thẳng (`body_angle >= 145`) $\rightarrow$ Tăng `counter` thêm 1, chuyển `stage = "UP"`, phản hồi `"FORM CHUAN"`.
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
  * Ghi nhận trạng thái hạ người (`DOWN`) khi góc khuỷu tay $\le 90^\circ$.
  * Khi đẩy người lên (góc khuỷu tay $\ge 160^\circ$) từ trạng thái `DOWN`: chỉ cộng 1 rep nếu góc lưng $\ge 145^\circ$; nếu góc lưng $< 145^\circ$ thì cảnh báo lỗi `"CONG LUNG!"` / `"SAI FORM LUNG"` và không cộng rep.
* **FR-08 (Theo dõi bài tập Squat):**
  * Tính góc đầu gối (`Hip - Knee - Ankle`) và góc lưng (`Shoulder - Hip - Knee`).
  * Ghi nhận trạng thái hạ sâu (`DOWN`) khi góc gối $\le 95^\circ$, đồng thời cảnh báo `"CONG LUNG QUA!"` nếu góc lưng $< 65^\circ$.
  * Hiển thị trạng thái chuyển động trung gian (`"DANG HA NGUOI"` hoặc `"DANG DUNG LEN"`) khi góc gối nằm trong khoảng $(95^\circ, 155^\circ)$.
  * Cộng 1 rep khi người tập đứng thẳng hoàn toàn (góc gối $\ge 160^\circ$) sau khi đã ở trạng thái `DOWN`.
* **FR-09 (Theo dõi bài tập Plank):**
  * Tính góc thân người (`Shoulder - Hip - Ankle`).
  * Cộng dồn thời gian thực (`dt`) vào bộ đếm `plank_time` khi góc thân người nằm trong khoảng $[155^\circ, 180^\circ]$.
  * Dừng cộng thời gian và phát cảnh báo `"SAI FORM!"` khi góc thân người lệch khỏi khoảng $[155^\circ, 180^\circ]$.

### 3.4. Nhóm chức năng Giao diện HUD & Điều khiển (`ui/hud.py`, `app.py`)
* **FR-10 (Bảng thông số Dashboard):** Hiển thị bảng thông tin bán trong suốt ở góc trên bên trái gồm 3 khu vực: Tên bài tập kèm chỉ số FPS thực tế, Số lần lặp (`REPS`) hoặc Thời gian giữ (`TIME`), và Thông điệp phản hồi tư thế (`FEEDBACK`) được mã hóa màu sắc:
  * **Màu Xanh lá (`good`):** Tư thế chuẩn / Hoàn thành rep.
  * **Màu Vàng (`info`):** Đang trong pha chuyển động.
  * **Màu Đỏ (`warning`):** Sai tư thế / Vi phạm điều kiện an toàn.
* **FR-11 (Thanh đo tiến trình & Nhãn góc):** Hiển thị thanh tiến trình dọc ($0\% - 100\%$) ở cạnh phải màn hình biểu thị mức độ hoàn thành biên độ động tác và vẽ trực tiếp số đo góc (`deg`) ngay sát vị trí khớp đang xét (khuỷu tay, đầu gối hoặc hông).
* **FR-12 (Điều khiển bằng phím tắt):** Cho phép người dùng tương tác trực tiếp qua bàn phím:
  * Phím `1`: Chuyển sang bài tập Push-up và đặt lại bộ đếm.
  * Phím `2`: Chuyển sang bài tập Squat và đặt lại bộ đếm.
  * Phím `3`: Chuyển sang bài tập Plank và đặt lại bộ đếm.
  * Phím `R`: Đặt lại (Reset) bộ đếm và trạng thái của bài tập hiện tại về mặc định.
  * Phím `Q`: Giải phóng thiết bị camera, đóng tất cả cửa sổ hiển thị và kết thúc chương trình an toàn.

---

## 4. Yêu Cầu Phi Chức Năng (Non-Functional Requirements - NFR)

Kết hợp giữa đặc thù kỹ thuật của hệ thống Thị giác máy tính (Computer Vision) và các nguyên lý cốt lõi của **Agile / Extreme Programming** trong tài liệu *Chương 3 (Maintain Simplicity, Refactoring, Testability, Embrace Change)*:

### 4.1. Hiệu năng & Thời gian thực (Performance & Real-time Processing)
* **NFR-01 (Tốc độ khung hình - FPS):** Hệ thống phải duy trì tốc độ xử lý đạt tối thiểu **20 - 30 FPS** trên máy tính cá nhân tiêu chuẩn (chạy CPU), đảm bảo luồng video và khung xương chuyển động mượt mà không có độ trễ gây khó chịu cho người tập.
* **NFR-02 (Độ trễ phản hồi - Latency):** Độ trễ từ khi người tập mắc lỗi tư thế (ví dụ: võng lưng) đến khi cảnh báo màu đỏ hiển thị trên HUD phải nhỏ hơn **100ms** (tương đương 1 - 2 khung hình).
* **NFR-03 (Làm mượt tốc độ hiển thị FPS):** Chỉ số FPS hiển thị trên giao diện phải được làm mượt theo công thức trọng số ($FPS_{new} = 0.9 \times FPS_{old} + 0.1 \times \frac{1}{dt}$) để người dùng dễ đọc.

### 4.2. Tính khả dụng & Giao diện người dùng (Usability)
* **NFR-04 (Tầm nhìn xa & Không che khuất):** Bảng HUD phải sử dụng kỹ thuật hòa trộn mờ (`Alpha Blending = 0.65`) đặt gọn ở góc trên bên trái kích thước $360 \times 52$ px, tuyệt đối không che khuất vùng trung tâm nơi người tập đứng. Phông chữ và mã màu (Xanh/Vàng/Đỏ) phải đọc rõ được ở khoảng cách đứng xa camera từ **1.5m – 3m**.
* **NFR-05 (Khả năng co giãn cửa sổ):** Cửa sổ ứng dụng phải được khởi tạo ở chế độ `cv2.WINDOW_NORMAL`, cho phép người dùng tự do phóng to toàn màn hình (Fullscreen) hoặc thu nhỏ tùy theo kích thước màn hình thực tế.

### 4.3. Độ tin cậy & Khả năng chịu lỗi (Reliability & Robustness)
* **NFR-06 (Xử lý mất dấu người dùng):** Khi người tập bước ra khỏi khung hình (`body_data = None`), hệ thống không được văng lỗi (crash) mà phải giữ nguyên số rep/thời gian đã tích lũy trước đó và tiếp tục hoạt động bình thường ngay khi người tập quay lại khung hình.
* **NFR-07 (Quản lý tài nguyên phần cứng an toàn):** Việc khởi tạo và đọc luồng camera phải được bọc trong khối `try...finally` để đảm bảo dù có lỗi ngoại lệ xảy ra, webcam (`cap.release()`), cửa sổ OpenCV (`cv2.destroyAllWindows()`) và tiến trình MediaPipe (`detector.close()`) luôn được giải phóng sạch sẽ.

### 4.4. Khả năng bảo trì, Mở rộng & Chuẩn Agile/XP (Maintainability & Extensibility)
* **NFR-08 (Thiết kế đơn giản & Dễ mở rộng - *Agile Principle: Maintain Simplicity & Embrace Change*):** Hệ thống tuân thủ kiến trúc phân tầng rõ ràng (`core`, `exercises`, `ui`). Mọi bài tập đều kế thừa từ lớp trừu tượng `BaseExercise` (Slide 26 - *Re-organization of a class hierarchy to remove duplicate code*). Việc thêm một bài tập mới (ví dụ: *Bicep Curl*, *Lunge*) chỉ cần tạo 1 lớp con kế thừa `BaseExercise` mà không phải sửa đổi cấu trúc của `HUDRenderer` hay `PoseDetector`.
* **NFR-09 (Mã nguồn tự mô tả & Liên tục tái cấu trúc - *XP Practice: Refactoring & Minimal Documentation*):** Tuân thủ triết lý Agile trên Slide 25 - 26: loại bỏ mã trùng lặp (đưa hàm `calculate_angle` và `AngleSmoother` về `core/utils.py`), đặt tên thuộc tính/phương thức rõ nghĩa kèm Docstring ngắn gọn ngay trong code để giảm thiểu sự phụ thuộc vào tài liệu thiết kế cồng kềnh bên ngoài.
* **NFR-10 (Khả năng kiểm thử tự động - *XP Practice: Test-Driven Development & Test Automation*):** Logic tính toán góc và cập nhật trạng thái bài tập (`update(body_data, frame, dt)`) nhận dữ liệu tọa độ đầu vào độc lập với phần cứng camera, cho phép viết các kịch bản Unit Test tự động (như `exercise_test.py` hoặc `pytest`/`unittest`) giả lập tọa độ khớp để kiểm thử toàn bộ các trường hợp biên (Boundary cases) trước mỗi bản phát hành (Release).

---

## 5. Ước Lượng Lịch Trình & Chi Phí Theo Chức Năng (Agile Schedule & Cost Estimation)

> **Cơ sở lý thuyết từ tài liệu Chương 3:**
> - **Slide 21 (User stories for requirements):** *"These are written on cards and the development team break them down into implementation tasks. These tasks are the basis of schedule and cost estimates."* (User stories được chia nhỏ thành các Tasks. Các Tasks này là cơ sở để ước lượng lịch trình và chi phí).
> - **Slide 42 (Scrum terminology - Sprint & Velocity):** Mỗi **Sprint** kéo dài 2 tuần. **Velocity** là ước lượng nỗ lực (Story Points / Giờ công) mà nhóm hoàn thành trong 1 Sprint.
> - **Slide 54 (Contractual issues):** Hợp đồng trong Agile thường tính chi phí dựa trên **thời gian của lập trình viên (Developer time)** thay vì cố định cứng nhắc từ đầu.

### 5.1. Giả định thông số dự án (Project Parameters)
* **Quy mô nhóm (Scrum/XP Team):** 2 Developers (áp dụng *Pair Programming* - Slide 36) + 1 Product Owner / Tester bán thời gian.
* **Độ dài mỗi Sprint (Iteration):** 2 tuần/Sprint (Tổng dự án gồm **3 Sprints = 6 tuần**).
* **Quy ước quy đổi nỗ lực (Effort):** `1 Story Point (SP) = 4 giờ làm việc (Man-hours)`.
* **Đơn giá nhân sự trung bình (Rate):** `150.000 VNĐ / giờ` (tương đương `~600.000 VNĐ / Story Point`).

### 5.2. Bảng ước lượng chi phí theo từng User Story & Chức năng (Functional Cost Breakdown)

| Sprint | Mã US | Tên Chức Năng / User Story | Các Tasks Kỹ Thuật Chính | Độ phức tạp (Story Points) | Thời gian (Giờ công) | Chi phí nhân công (VNĐ) |
| :---: | :---: | :--- | :--- | :---: | :---: | ---: |
| **Sprint 1**<br>*(Tuần 1-2)* | **US-01** | Nhận diện & Vẽ khung xương 33 điểm khớp thời gian thực | Task 1.1, Task 1.2, Task 1.3 (`core/pose_detector.py`) | 5 SP | 20 giờ | 3.000.000 ₫ |
| **Sprint 1**<br>*(Tuần 1-2)* | **US-02** | Tự động chọn bên cơ thể rõ nhất & Lọc nhiễu góc đo (EMA) | Task 2.1, Task 2.2, Task 2.3 (`core/pose_detector.py`, `core/utils.py`) | 8 SP | 32 giờ | 4.800.000 ₫ |
| **Sprint 2**<br>*(Tuần 3-4)* | **US-03** | Theo dõi, đếm Rep & bắt lỗi cong lưng bài **Push-up** | Task 3.1, Task 3.2, Task 3.3 (`exercises/pushup.py`) | 5 SP | 20 giờ | 3.000.000 ₫ |
| **Sprint 2**<br>*(Tuần 3-4)* | **US-04** | Theo dõi, đếm Rep & bắt lỗi gập lưng bài **Squat** | Task 4.1, Task 4.2, Task 4.3 (`exercises/squat.py`) | 5 SP | 20 giờ | 3.000.000 ₫ |
| **Sprint 2**<br>*(Tuần 3-4)* | **US-05** | Bấm giờ tự động & bắt lỗi tư thế bài **Plank** | Task 5.1, Task 5.2, Task 5.3 (`exercises/plank.py`) | 3 SP | 12 giờ | 1.800.000 ₫ |
| **Sprint 3**<br>*(Tuần 5-6)* | **US-06** | Thiết kế giao diện **HUD Dashboard** mờ & Thanh tiến trình | Task 6.1, Task 6.2, Task 6.3 (`ui/hud.py`) | 5 SP | 20 giờ | 3.000.000 ₫ |
| **Sprint 3**<br>*(Tuần 5-6)* | **US-07** | Kiến trúc kế thừa `BaseExercise`, Phím tắt & Tích hợp hệ thống | Task 7.1, Task 7.2, Task 7.3 (`exercises/base_exercise.py`, `app.py`) | 5 SP | 20 giờ | 3.000.000 ₫ |
| **Tổng** | **7 US** | **Toàn bộ chức năng phần mềm (21 Tasks)** | **4 Modules (`core`, `exercises`, `ui`, `app`)** | **36 SP** | **144 giờ** | **21.600.000 ₫** |

### 5.3. Bảng tổng hợp ngân sách toàn dự án (Total Project Budget)

Ngoài chi phí lập trình trực tiếp cho các chức năng (User Stories), dự án Agile/XP cần ngân sách cho hoạt động **Kiểm thử tự động (TDD/Unit Test - Slide 27)**, **Tái cấu trúc mã nguồn (Refactoring - Slide 24)** và **Hạ tầng phần cứng**:

| Hạng mục chi phí | Mô tả chi tiết | Thời lượng / Số lượng | Thành tiền (VNĐ) | Tỷ trọng |
| :--- | :--- | :---: | ---: | :---: |
| **1. Chi phí phát triển chức năng (Development)** | Triển khai 7 User Stories (21 Tasks) qua 3 Sprints | 144 giờ (36 SP) | 21.600.000 ₫ | 75.0% |
| **2. Kiểm thử & Tái cấu trúc (Testing & Refactoring)** | Viết Unit Tests (`exercise_test.py`, `pose_test.py`), Acceptance Tests và Refactoring định kỳ theo chuẩn XP | 28 giờ (7 SP) | 4.200.000 ₫ | 14.6% |
| **3. Quản lý dự án Agile (Scrum Ceremonies)** | Tổ chức Sprint Planning, Daily Scrum, Sprint Review & Retrospective | 12 giờ (3 SP) | 1.800.000 ₫ | 6.2% |
| **4. Chi phí phần cứng & Thư viện (Infrastructure)** | - Thư viện mã nguồn mở (`OpenCV`, `MediaPipe`, `NumPy`): **Miễn phí (0 ₫)**<br>- Trang bị Webcam HD 720p/1080p góc rộng để kiểm thử thực tế | 1 thiết bị | 1.200.000 ₫ | 4.2% |
| **TỔNG CỘNG NGÂN SÁCH DỰ ÁN** | **Trọn gói 3 Sprints (6 tuần) - Bàn giao sản phẩm hoàn chỉnh** | **184 giờ + Thiết bị** | **28.800.000 ₫** | **100%** |

> [!TIP]
> **Nhận xét theo góc độ Quản lý dự án Agile (Slide 16, 48):**
> - **Tốc độ nhóm (Team Velocity):** Trung bình đạt **12 Story Points / Sprint** (tương đương ~48 giờ lập trình/Sprint).
> - **Phát hành nhỏ (Small Releases):** Chỉ sau **Sprint 1 + Sprint 2** (tốn khoảng **15.600.000 ₫**), khách hàng đã có ngay bản MVP (*Minimum Viable Product*) đếm chuẩn cả 3 bài tập Push-up, Squat, Plank trước khi đầu tư thêm **6.000.000 ₫** ở Sprint 3 để hoàn thiện giao diện HUD chuyên nghiệp.

