import {
  FilesetResolver,
  PoseLandmarker,
} from "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14";

// ================= THAM CHIẾU DOM =================
const videoEl = document.getElementById("inputVideo");
const canvasEl = document.getElementById("outputCanvas");
const ctx = canvasEl.getContext("2d");

const connBadge = document.getElementById("connBadge");
const connDot = document.getElementById("connDot");
const connText = document.getElementById("connText");
const btnToggleCam = document.getElementById("btnToggleCam");
const videoUpload = document.getElementById("videoUpload");
const btnMirror = document.getElementById("btnMirror");
const exerciseBtns = document.querySelectorAll(".seg-btn");
const targetSlider = document.getElementById("targetSlider");
const targetLabel = document.getElementById("targetLabel");
const btnVoice = document.getElementById("btnVoice");
const workoutControls = document.getElementById("workoutControls");
const btnPause = document.getElementById("btnPause");
const btnReset = document.getElementById("btnReset");
const btnHistory = document.getElementById("btnHistory");
const btnTheme = document.getElementById("btnTheme");

const stagePlaceholder = document.getElementById("stagePlaceholder");
const placeholderTitle = document.getElementById("placeholderTitle");
const placeholderDesc = document.getElementById("placeholderDesc");

const hudExercise = document.getElementById("hudExercise");
const depthFill = document.getElementById("depthFill");
const depthPct = document.getElementById("depthPct");
const goalBarFill = document.getElementById("goalBarFill");

const scoreTitle = document.getElementById("scoreTitle");
const scoreValue = document.getElementById("scoreValue");
const goalValue = document.getElementById("goalValue");
const feedbackCard = document.getElementById("feedbackCard");
const feedbackValue = document.getElementById("feedbackValue");

const historyModal = document.getElementById("historyModal");
const btnRefreshHistory = document.getElementById("btnRefreshHistory");
const btnClearHistory = document.getElementById("btnClearHistory");
const btnCloseHistory = document.getElementById("btnCloseHistory");
const historySearchInput = document.getElementById("historySearchInput");
const historyExerciseFilter = document.getElementById("historyExerciseFilter");
const btnSearchHistory = document.getElementById("btnSearchHistory");
const searchMeta = document.getElementById("searchMeta");
const sumSessions = document.getElementById("sumSessions");
const sumReps = document.getElementById("sumReps");
const sumPlank = document.getElementById("sumPlank");
const sumBest = document.getElementById("sumBest");
const sessionList = document.getElementById("sessionList");

// ================= CẤU HÌNH SKELETON MEDIAPIPE =================
const POSE_CONNECTIONS = [
  [11, 12], [11, 13], [13, 15], [12, 14], [14, 16],
  [11, 23], [12, 24], [23, 24],
  [23, 25], [25, 27], [27, 29], [29, 31],
  [24, 26], [26, 28], [28, 30], [30, 32],
];

const JOINT_LANDMARK_MAP = {
  LEFT: { shoulder: 11, elbow: 13, wrist: 15, hip: 23, knee: 25, ankle: 27 },
  RIGHT: { shoulder: 12, elbow: 14, wrist: 16, hip: 24, knee: 26, ankle: 28 },
};

// ================= TRẠNG THÁI ỨNG DỤNG =================
let poseLandmarker = null;
let ws = null;
let mediaStream = null;
let uploadedVideoUrl = null;
let isMediaActive = false;
let isVideoEnded = false;
let isMirror = true;
let awaitingServerAck = false;

let serverState = {
  exercise: "Push-up",
  unit: "reps",
  counter: 0,
  target: 15,
  goal_pct: 0,
  rep_progress_pct: 0,
  stage: "UP",
  feedback: "SẴN SÀNG",
  feedback_raw: "SAN SANG",
  feedback_status: "good",
  current_angle: null,
  focus_joint: "elbow",
  active_side: null,
  is_paused: false,
  is_muted: false,
};

let lastFrameTs = performance.now();
let smoothedFps = 0;
let lastVideoTime = -1;

// ================= ÂM THANH TRÌNH DUYỆT (BEEP + WEB SPEECH API) =================
let audioCtx = null;

function ensureAudioContext() {
  if (!audioCtx) {
    const AudioContextClass = window.AudioContext || window.webkitAudioContext;
    if (AudioContextClass) {
      audioCtx = new AudioContextClass();
    }
  }
  if (audioCtx && audioCtx.state === "suspended") {
    audioCtx.resume().catch(() => {});
  }
}

function playBeep(freq = 1200, durationMs = 100) {
  if (serverState.is_muted) return;
  ensureAudioContext();
  if (!audioCtx) return;

  const osc = audioCtx.createOscillator();
  const gain = audioCtx.createGain();
  osc.type = "sine";
  osc.frequency.value = freq;
  gain.gain.setValueAtTime(0.18, audioCtx.currentTime);
  gain.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + durationMs / 1000);

  osc.connect(gain);
  gain.connect(audioCtx.destination);
  osc.start();
  osc.stop(audioCtx.currentTime + durationMs / 1000);
}

function speakText(text) {
  if (serverState.is_muted || !("speechSynthesis" in window)) return;
  try {
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(String(text));
    utter.lang = "en-US";
    utter.rate = 1.1;
    utter.volume = 0.95;
    window.speechSynthesis.speak(utter);
  } catch (_) {}
}

function handleAudioEvents(events) {
  if (!Array.isArray(events) || serverState.is_muted) return;
  for (const ev of events) {
    if (ev.type === "rep") {
      playBeep(1200, 100);
      speakText(String(ev.count));
    } else if (ev.type === "beep") {
      playBeep(ev.freq || 1000, ev.duration || 100);
    } else if (ev.type === "speak") {
      speakText(ev.text);
    }
  }
}

let lastWsSendTs = 0;

// ================= KẾT NỐI WEBSOCKET TỚI FASTAPI =================
function connectWebSocket() {
  const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
  const wsUrl = `${proto}//${window.location.host}/ws/workout`;
  ws = new WebSocket(wsUrl);

  ws.onopen = () => {
    connDot.className = "dot online";
    connBadge.classList.add("hidden");
    awaitingServerAck = false;
  };

  ws.onmessage = (event) => {
    awaitingServerAck = false;
    const data = JSON.parse(event.data);
    if (data.type === "state") {
      serverState = { ...serverState, ...data };
      renderDashboardState();
      handleAudioEvents(data.audio_events);
    }
  };

  ws.onclose = () => {
    connDot.className = "dot offline";
    connText.textContent = "Mất kết nối mạng — Đang thử lại...";
    connBadge.classList.remove("hidden");
    awaitingServerAck = false;
    setTimeout(connectWebSocket, 1800);
  };
}

function sendWs(payload) {
  if (ws && ws.readyState === WebSocket.OPEN) {
    lastWsSendTs = performance.now();
    ws.send(JSON.stringify(payload));
  }
}

// ================= CẬP NHẬT GIAO DIỆN DASHBOARD =================
function syncQuickToolButtons() {
  if (btnVoice) {
    const isMuted = Boolean(serverState.is_muted);
    btnVoice.textContent = isMuted ? "🔇" : "🔊";
    btnVoice.classList.toggle("active", !isMuted);
    btnVoice.classList.toggle("muted", isMuted);
    btnVoice.setAttribute("aria-pressed", String(!isMuted));
  }
  if (btnMirror) {
    btnMirror.classList.toggle("active", isMirror);
    btnMirror.classList.toggle("muted", !isMirror);
    btnMirror.setAttribute("aria-pressed", String(isMirror));
  }
}

function renderDashboardState() {
  const st = serverState;
  hudExercise.textContent = st.exercise.toUpperCase();

  // Bài tập đang chọn
  exerciseBtns.forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.exercise === st.exercise);
  });

  // Mục tiêu
  const unitLabel = st.unit === "s" ? "giây" : "nhịp";
  targetLabel.textContent = `${st.target} ${unitLabel}`;
  if (Number(targetSlider.value) !== st.target) {
    targetSlider.value = st.target;
  }

  // Điểm số & Tiến độ
  if (st.unit === "s") {
    scoreTitle.textContent = "THỜI GIAN GIỮ";
    scoreValue.textContent = `${Number(st.counter).toFixed(1)}s`;
  } else {
    scoreTitle.textContent = "SỐ NHỊP";
    scoreValue.textContent = String(st.counter);
  }

  goalValue.textContent = `${st.goal_pct}%`;
  goalBarFill.style.width = `${st.goal_pct}%`;

  depthFill.style.height = `${st.rep_progress_pct}%`;
  depthPct.textContent = `${st.rep_progress_pct}%`;

  // Trạng thái Tư thế
  feedbackValue.textContent = st.feedback;
  feedbackCard.className = `stat-card feedback-card status-${st.feedback_status}`;

  // Ẩn/hiện cụm nút điều khiển khi chưa tập
  const hasActiveSession = isMediaActive || Boolean(uploadedVideoUrl && isVideoEnded);
  if (workoutControls) {
    workoutControls.classList.toggle("hidden", !hasActiveSession);
  }

  // Nút Tạm dừng / Phát lại khi video kết thúc
  if (uploadedVideoUrl && isVideoEnded) {
    btnPause.textContent = "🔁 Phát lại video";
    btnPause.className = "btn btn-success";
  } else if (st.is_paused) {
    btnPause.textContent = "▶ Tiếp tục";
    btnPause.className = "btn btn-success";
  } else {
    btnPause.textContent = "⏸ Tạm dừng";
    btnPause.className = "btn btn-warning";
  }

  // Đồng bộ tạm dừng/tiếp tục với video mẫu đang phát
  if (uploadedVideoUrl && isMediaActive && !isVideoEnded) {
    if (st.is_paused && !videoEl.paused) {
      videoEl.pause();
    } else if (!st.is_paused && videoEl.paused && !videoEl.ended) {
      videoEl.play().catch(() => {});
    }
  }

  syncQuickToolButtons();
}

// ================= KHỞI TẠO MEDIAPIPE POSE LANDMARKER =================
async function initPoseLandmarker() {
  if (poseLandmarker) return poseLandmarker;

  placeholderTitle.textContent = "Đang tải mô hình AI MediaPipe Pose...";
  placeholderDesc.textContent = "Chỉ mất vài giây ở lần mở đầu tiên.";

  const vision = await FilesetResolver.forVisionTasks(
    "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14/wasm"
  );

  const modelAssetPath =
    "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task";

  try {
    poseLandmarker = await PoseLandmarker.createFromOptions(vision, {
      baseOptions: { modelAssetPath, delegate: "GPU" },
      runningMode: "VIDEO",
      numPoses: 1,
      minPoseDetectionConfidence: 0.5,
      minPosePresenceConfidence: 0.5,
      minTrackingConfidence: 0.5,
    });
  } catch (_) {
    poseLandmarker = await PoseLandmarker.createFromOptions(vision, {
      baseOptions: { modelAssetPath, delegate: "CPU" },
      runningMode: "VIDEO",
      numPoses: 1,
      minPoseDetectionConfidence: 0.5,
      minPosePresenceConfidence: 0.5,
      minTrackingConfidence: 0.5,
    });
  }
  return poseLandmarker;
}

// ================= QUẢN LÝ WEBCAM & VIDEO MẪU =================
function stopCurrentMedia() {
  isMediaActive = false;
  isVideoEnded = false;
  awaitingServerAck = false;
  if (mediaStream) {
    mediaStream.getTracks().forEach((t) => t.stop());
    mediaStream = null;
  }
  videoEl.pause();
  videoEl.srcObject = null;
  if (uploadedVideoUrl) {
    URL.revokeObjectURL(uploadedVideoUrl);
    uploadedVideoUrl = null;
  }
  videoEl.removeAttribute("src");
  btnToggleCam.textContent = "📷 Bắt đầu Camera";
  btnToggleCam.className = "btn btn-primary";
  stagePlaceholder.classList.remove("hidden");
  placeholderTitle.textContent = "Đã dừng buổi tập";
  placeholderDesc.textContent =
    "Mở camera để huấn luyện viên ảo bắt đầu đếm nhịp và chỉnh tư thế cho bạn, hoặc chọn “🎬 Video mẫu” để tập thử ngay.";
  sendWs({ action: "save_session" });
  renderDashboardState();
}

async function startWebcam() {
  ensureAudioContext();
  if (isMediaActive) {
    stopCurrentMedia();
    return;
  }

  try {
    stagePlaceholder.classList.remove("hidden");
    await initPoseLandmarker();

    if (uploadedVideoUrl) {
      URL.revokeObjectURL(uploadedVideoUrl);
      uploadedVideoUrl = null;
    }

    mediaStream = await navigator.mediaDevices.getUserMedia({
      video: { width: { ideal: 960 }, height: { ideal: 540 }, facingMode: "user" },
      audio: false,
    });

    videoEl.srcObject = mediaStream;
    videoEl.loop = false;
    await videoEl.play();

    isMirror = true;
    isMediaActive = true;
    lastVideoTime = -1;

    stagePlaceholder.classList.add("hidden");
    btnToggleCam.textContent = "⏹ Dừng Camera";
    btnToggleCam.className = "btn btn-danger";
    renderDashboardState();
    requestAnimationFrame(renderLoop);
  } catch (err) {
    placeholderTitle.textContent = "Không thể truy cập Camera";
    placeholderDesc.textContent =
      "Vui lòng cấp quyền Camera cho trình duyệt, hoặc chọn nút “🎬 Video mẫu” để tập thử ngay.";
    console.error(err);
  }
}

async function startUploadedVideo(file) {
  if (!file) return;
  ensureAudioContext();

  try {
    if (mediaStream) {
      mediaStream.getTracks().forEach((t) => t.stop());
      mediaStream = null;
    }
    if (uploadedVideoUrl) {
      URL.revokeObjectURL(uploadedVideoUrl);
    }

    stagePlaceholder.classList.remove("hidden");
    await initPoseLandmarker();

    uploadedVideoUrl = URL.createObjectURL(file);
    videoEl.srcObject = null;
    videoEl.src = uploadedVideoUrl;
    videoEl.loop = false;
    isVideoEnded = false;
    awaitingServerAck = false;
    sendWs({ action: "reset" });
    if (serverState.is_paused) {
      sendWs({ action: "toggle_pause" });
    }
    await videoEl.play();

    isMirror = false;
    isMediaActive = true;
    lastVideoTime = -1;

    stagePlaceholder.classList.add("hidden");
    btnToggleCam.textContent = "⏹ Dừng Video";
    btnToggleCam.className = "btn btn-danger";
    renderDashboardState();
    requestAnimationFrame(renderLoop);
  } catch (err) {
    console.error("Lỗi mở video mẫu:", err);
  }
}

async function replayUploadedVideo() {
  if (!uploadedVideoUrl) return;
  ensureAudioContext();
  try {
    isVideoEnded = false;
    lastVideoTime = -1;
    awaitingServerAck = false;
    sendWs({ action: "reset" });
    if (serverState.is_paused) {
      sendWs({ action: "toggle_pause" });
    }
    videoEl.currentTime = 0;
    await videoEl.play();
    isMediaActive = true;
    stagePlaceholder.classList.add("hidden");
    renderDashboardState();
    requestAnimationFrame(renderLoop);
  } catch (err) {
    console.error("Lỗi phát lại video mẫu:", err);
  }
}

videoEl.addEventListener("ended", () => {
  if (!uploadedVideoUrl) return;
  isVideoEnded = true;
  isMediaActive = false;
  renderDashboardState();

  const w = canvasEl.width;
  const h = canvasEl.height;
  if (w > 0 && h > 0) {
    const msg = "⏹ Video đã kết thúc — Bấm [R] hoặc Phát lại để đếm từ đầu";
    ctx.font = "700 15px Inter, sans-serif";
    const tw = ctx.measureText(msg).width;
    const boxW = Math.min(w - 24, tw + 32);
    const bx = (w - boxW) / 2;
    ctx.fillStyle = "rgba(15, 23, 42, 0.85)";
    ctx.beginPath();
    ctx.roundRect(bx, h - 54, boxW, 38, 10);
    ctx.fill();
    ctx.fillStyle = "#38bdf8";
    ctx.fillText(msg, Math.max(20, (w - tw) / 2), h - 30);
  }
});

// ================= VẼ SKELETON & CHỈ SỐ GÓC LÊN CANVAS =================
function mapX(normX, width) {
  return (isMirror ? 1 - normX : normX) * width;
}

function drawSkeletonAndOverlays(landmarks, w, h) {
  if (!landmarks || landmarks.length === 0) return;

  // 1. Vẽ đường nối khung xương
  ctx.lineWidth = 3;
  ctx.strokeStyle = "rgba(0, 229, 255, 0.78)";
  for (const [i, j] of POSE_CONNECTIONS) {
    const a = landmarks[i];
    const b = landmarks[j];
    if (!a || !b || (a.visibility ?? 1) < 0.35 || (b.visibility ?? 1) < 0.35) continue;
    ctx.beginPath();
    ctx.moveTo(mapX(a.x, w), a.y * h);
    ctx.lineTo(mapX(b.x, w), b.y * h);
    ctx.stroke();
  }

  // 2. Vẽ các điểm khớp
  const activeSide = serverState.active_side || "RIGHT";
  const activeIndices = new Set(Object.values(JOINT_LANDMARK_MAP[activeSide] || {}));

  for (let idx = 11; idx < landmarks.length; idx++) {
    const lm = landmarks[idx];
    if (!lm || (lm.visibility ?? 1) < 0.35) continue;
    const x = mapX(lm.x, w);
    const y = lm.y * h;
    const isKey = activeIndices.has(idx);

    ctx.beginPath();
    ctx.arc(x, y, isKey ? 6.5 : 4, 0, Math.PI * 2);
    ctx.fillStyle = isKey ? "#00ff7f" : "#f8fafc";
    ctx.fill();
    ctx.lineWidth = 2;
    ctx.strokeStyle = "#0f172a";
    ctx.stroke();
  }

  // 3. Vẽ nhãn góc khớp trực tiếp tại khuỷu tay / đầu gối / hông (giống bản OpenCV)
  if (serverState.current_angle !== null && serverState.focus_joint) {
    const jointIdx = JOINT_LANDMARK_MAP[activeSide]?.[serverState.focus_joint];
    const lm = jointIdx !== undefined ? landmarks[jointIdx] : null;
    if (lm) {
      const jx = mapX(lm.x, w);
      const jy = lm.y * h;
      const label =
        serverState.exercise === "Plank"
          ? `${serverState.current_angle}°`
          : `${serverState.current_angle}° [${serverState.stage}]`;

      ctx.font = "700 15px Inter, sans-serif";
      const textW = ctx.measureText(label).width;
      const boxX = Math.min(w - textW - 22, Math.max(10, jx + 14));
      const boxY = Math.max(34, jy - 10);

      ctx.fillStyle = "rgba(15, 23, 42, 0.85)";
      ctx.beginPath();
      ctx.roundRect(boxX - 8, boxY - 18, textW + 16, 26, 7);
      ctx.fill();

      ctx.fillStyle = serverState.stage === "DOWN" ? "#00ff7f" : "#00e5ff";
      ctx.fillText(label, boxX, boxY);
    }
  }

  // 4. Banner cảnh báo tư thế (khi đứng lúc Push-up/Plank hoặc nằm lúc Squat)
  if (
    serverState.feedback_raw === "HAY NAM XUONG!" ||
    serverState.feedback_raw === "HAY DUNG THANG!"
  ) {
    const warnMsg =
      serverState.feedback_raw === "HAY NAM XUONG!"
        ? `⚠️ VUI LÒNG NẰM XUỐNG ĐỂ TẬP ${serverState.exercise.toUpperCase()}`
        : "⚠️ VUI LÒNG ĐỨNG THẲNG ĐỂ TẬP SQUAT";

    ctx.font = "700 16px Inter, sans-serif";
    const tw = ctx.measureText(warnMsg).width;
    const bx = (w - tw) / 2 - 16;
    ctx.fillStyle = "rgba(220, 38, 38, 0.88)";
    ctx.beginPath();
    ctx.roundRect(Math.max(12, bx), 58, Math.min(w - 24, tw + 32), 36, 9);
    ctx.fill();

    ctx.fillStyle = "#ffffff";
    ctx.fillText(warnMsg, Math.max(24, (w - tw) / 2), 82);
  }
}

// ================= VÒNG LẶP XỬ LÝ THỜI GIAN THỰC =================
function renderLoop() {
  if (!isMediaActive || (uploadedVideoUrl && (isVideoEnded || videoEl.ended))) return;

  const now = performance.now();
  const dtMs = now - lastFrameTs;
  lastFrameTs = now;
  if (dtMs > 0) {
    const instFps = 1000 / dtMs;
    smoothedFps = smoothedFps === 0 ? instFps : smoothedFps * 0.9 + instFps * 0.1;
  }

  if (videoEl.readyState >= 2 && videoEl.videoWidth > 0) {
    const vw = videoEl.videoWidth;
    const vh = videoEl.videoHeight;
    if (canvasEl.width !== vw || canvasEl.height !== vh) {
      canvasEl.width = vw;
      canvasEl.height = vh;
    }

    // Vẽ khung hình video (lật gương nếu bật)
    ctx.save();
    if (isMirror) {
      ctx.translate(vw, 0);
      ctx.scale(-1, 1);
    }
    ctx.drawImage(videoEl, 0, 0, vw, vh);
    ctx.restore();

    // Nhận diện tư thế & gửi tọa độ khớp sang Python Backend
    let detectedLandmarks = null;
    if (poseLandmarker && videoEl.currentTime !== lastVideoTime) {
      lastVideoTime = videoEl.currentTime;
      const result = poseLandmarker.detectForVideo(videoEl, now);
      if (result.landmarks && result.landmarks.length > 0) {
        detectedLandmarks = result.landmarks[0];
      }

      if (ws && ws.readyState === WebSocket.OPEN && !awaitingServerAck && !serverState.is_paused) {
        awaitingServerAck = true;
        const compactLandmarks = detectedLandmarks
          ? detectedLandmarks.map((lm) => ({
              x: Number(lm.x.toFixed(4)),
              y: Number(lm.y.toFixed(4)),
              visibility: Number((lm.visibility ?? 0).toFixed(3)),
            }))
          : null;

        sendWs({
          action: "pose",
          landmarks: compactLandmarks,
          width: vw,
          height: vh,
        });
      }
    }

    if (detectedLandmarks) {
      drawSkeletonAndOverlays(detectedLandmarks, vw, vh);
    }
  }

  requestAnimationFrame(renderLoop);
}

// ================= LỊCH SỬ & THỐNG KÊ (REST API + TÌM KIẾM) =================
async function loadHistory() {
  sessionList.innerHTML = `<p class="empty-note">Đang tìm kiếm dữ liệu...</p>`;
  const tStart = performance.now();

  try {
    const params = new URLSearchParams({ limit: "50" });
    const q = historySearchInput?.value?.trim() || "";
    const ex = historyExerciseFilter?.value || "ALL";
    if (q) params.set("q", q);
    if (ex && ex !== "ALL") params.set("exercise", ex);

    const res = await fetch(`/api/history?${params.toString()}`);
    const data = await res.json();
    const roundTripSec = ((performance.now() - tStart) / 1000).toFixed(3);
    const summary = data.summary || {};

    sumSessions.textContent = String(summary.total_sessions ?? 0);
    sumReps.textContent = String(summary.total_reps ?? 0);
    sumPlank.textContent = `${Number(summary.total_plank_sec ?? 0).toFixed(1)}s`;

    const byEx = summary.by_exercise || {};
    const bestParts = [];
    for (const name of ["Push-up", "Squat", "Plank"]) {
      if (byEx[name]) {
        const info = byEx[name];
        const val = info.unit === "s" ? `${Number(info.best_score).toFixed(1)}s` : `${Math.round(info.best_score)}`;
        bestParts.push(`${name[0]}:${val}`);
      }
    }
    sumBest.textContent = bestParts.length ? bestParts.join(" | ") : "-";

    const sessions = data.sessions || [];
    if (searchMeta) {
      searchMeta.textContent = `⚡ Tìm thấy ${sessions.length} kết quả trong ${roundTripSec}s (Đạt chuẩn ≤ 10s)`;
    }

    if (!sessions.length) {
      const hasFilter = Boolean(q) || ex !== "ALL";
      sessionList.innerHTML = hasFilter
        ? `<p class="empty-note">Không tìm thấy buổi tập nào khớp với bộ lọc hiện tại.</p>`
        : `<p class="empty-note">Chưa có buổi tập nào được lưu. Hãy thực hiện vài reps rồi bấm <strong>Reset</strong> hoặc <strong>Đổi bài tập</strong> để lưu!</p>`;
      return;
    }

    sessionList.innerHTML = sessions
      .map((s) => {
        const scoreStr = s.unit === "s" ? `${Number(s.score).toFixed(1)}s` : `${Math.round(s.score)} reps`;
        const targetStr = s.target != null ? ` / Mục tiêu: ${Math.round(s.target)}` : "";
        const timeStr = String(s.created_at || "").replace("T", " ");
        return `
          <div class="session-row">
            <div class="session-main">
              <span class="ex-badge">${s.exercise_name}</span>
              <strong>${scoreStr}${targetStr}</strong>
            </div>
            <div class="session-meta">
              🕒 ${timeStr} &nbsp;•&nbsp; ⏱ ${Math.round(s.duration_sec)}s &nbsp;•&nbsp; ⚠️ Cảnh báo: ${s.warning_count}
            </div>
          </div>
        `;
      })
      .join("");
  } catch (err) {
    sessionList.innerHTML = `<p class="empty-note">Không thể tải lịch sử tập luyện.</p>`;
  }
}

// ================= GẮN SỰ KIỆN NÚT BẤM & PHÍM TẮT =================
btnToggleCam.addEventListener("click", startWebcam);

videoUpload.addEventListener("change", (e) => {
  const file = e.target.files?.[0];
  if (file) {
    startUploadedVideo(file);
    videoUpload.value = "";
  }
});

btnMirror.addEventListener("click", () => {
  isMirror = !isMirror;
  syncQuickToolButtons();
});

exerciseBtns.forEach((btn) => {
  btn.addEventListener("click", () => {
    ensureAudioContext();
    sendWs({ action: "switch_exercise", exercise: btn.dataset.exercise });
  });
});

targetSlider.addEventListener("input", () => {
  const val = Number(targetSlider.value);
  const unitLabel = serverState.unit === "s" ? "giây" : "nhịp";
  targetLabel.textContent = `${val} ${unitLabel}`;
  sendWs({ action: "set_target", target: val });
});

btnVoice.addEventListener("click", () => {
  ensureAudioContext();
  sendWs({ action: "toggle_mute" });
});

// Chuyển đổi giao diện Sáng / Tối
function applyTheme(theme) {
  document.documentElement.setAttribute("data-theme", theme);
  localStorage.setItem("fitness_theme", theme);
  if (btnTheme) {
    btnTheme.textContent = theme === "dark" ? "☀️ Giao diện sáng" : "🌙 Giao diện tối";
  }
}

applyTheme(localStorage.getItem("fitness_theme") || "light");
if (btnTheme) {
  btnTheme.addEventListener("click", () => {
    const current = document.documentElement.getAttribute("data-theme") || "light";
    applyTheme(current === "dark" ? "light" : "dark");
  });
}

btnPause.addEventListener("click", () => {
  ensureAudioContext();
  if (uploadedVideoUrl && isVideoEnded) {
    replayUploadedVideo();
    return;
  }
  sendWs({ action: "toggle_pause" });
});

btnReset.addEventListener("click", () => {
  ensureAudioContext();
  if (uploadedVideoUrl) {
    replayUploadedVideo();
    return;
  }
  sendWs({ action: "reset" });
});

btnHistory.addEventListener("click", () => {
  historyModal.classList.remove("hidden");
  loadHistory();
});

btnRefreshHistory.addEventListener("click", () => {
  if (historySearchInput) historySearchInput.value = "";
  if (historyExerciseFilter) historyExerciseFilter.value = "ALL";
  loadHistory();
});

btnSearchHistory.addEventListener("click", loadHistory);
historyExerciseFilter.addEventListener("change", loadHistory);
historySearchInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter") loadHistory();
});

btnClearHistory.addEventListener("click", async () => {
  if (!confirm("Bạn có chắc muốn xóa toàn bộ lịch sử tập luyện?")) return;
  await fetch("/api/history", { method: "DELETE" });
  loadHistory();
});

btnCloseHistory.addEventListener("click", () => {
  historyModal.classList.add("hidden");
});

historyModal.addEventListener("click", (e) => {
  if (e.target === historyModal) historyModal.classList.add("hidden");
});

// Phím tắt giống bản Desktop OpenCV HUD: 1, 2, 3, M, R, Space
window.addEventListener("keydown", (e) => {
  if (!historyModal.classList.contains("hidden")) {
    if (e.key === "Escape") historyModal.classList.add("hidden");
    return;
  }
  if (["1", "2", "3"].includes(e.key)) {
    sendWs({ action: "switch_exercise", exercise: e.key });
  } else if (e.key.toLowerCase() === "m") {
    sendWs({ action: "toggle_mute" });
  } else if (e.key.toLowerCase() === "r") {
    if (uploadedVideoUrl) {
      replayUploadedVideo();
    } else {
      sendWs({ action: "reset" });
    }
  } else if (e.code === "Space" && document.activeElement?.tagName !== "BUTTON") {
    e.preventDefault();
    if (uploadedVideoUrl && isVideoEnded) {
      replayUploadedVideo();
    } else {
      sendWs({ action: "toggle_pause" });
    }
  }
});

// Khởi chạy kết nối WebSocket ngay khi mở trang
connectWebSocket();
