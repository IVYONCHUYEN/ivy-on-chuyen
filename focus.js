/* IVY GIFTED – chế độ làm bài: khi học sinh bắt đầu một bài tập, màn hình chỉ còn nội dung bài.
   Dùng chung cho index.html (vỏ trang học) và các trang bài (lesson.html, buoi-2, de-on-1 – mở trong khung hoặc mở riêng).
   Lớp trên <html>: "ivy-focus" = đang ở chế độ làm bài; "ivy-doing" = đang làm, chưa nộp (chưa cho thoát).
   Trang bài gọi: enter() khi bắt đầu · done() khi nộp xong (hiện nút về màn hình chính) · exit() để về màn hình chính ·
   watch() để đếm số lần thoát màn hình và tự nộp.
   Trang bài mới (không dùng lesson.html): nạp file này, gọi enter() + watch() khi bắt đầu, done() khi xong; tự nộp thì gọi thêm kicked(). */
(function () {
  const ROOT = document.currentScript.src.replace(/focus\.js.*$/, "");
  const top = (() => { try { if (window.top !== window && window.top.document && window.top.IVY_FOCUS) return window.top; } catch (e) {} return window; })();
  const host = top.document, docs = host === document ? [document] : [document, host];
  const mark = (c, on) => docs.forEach(d => d.documentElement.classList.toggle(c, on));
  const has = c => host.documentElement.classList.contains(c);
  const $ = id => host.getElementById(id);
  const drop = id => { const e = $(id); if (e) e.remove(); };

  const CSS = `
#ivyHome{position:fixed;right:18px;bottom:18px;z-index:9998;border:0;cursor:pointer;background:#15803d;color:#fff;font:700 16px/1.2 "Quicksand",system-ui,sans-serif;padding:14px 20px;border-radius:14px;box-shadow:0 8px 24px rgba(0,0,0,.25)}
#ivyAsk{position:fixed;inset:0;z-index:10001;background:rgba(17,24,39,.5);display:grid;place-items:center;padding:16px;font-family:"Quicksand",system-ui,sans-serif}
#ivyAsk .bx{background:#fff;color:#1f2328;border-radius:16px;padding:22px;width:min(440px,100%);box-sizing:border-box}
#ivyAsk h3{margin:0 0 8px;font-size:19px;color:#9b1c1c}#ivyAsk p{margin:0 0 18px;font-size:15px;line-height:1.55}
#ivyAsk .rw{display:flex;gap:10px;justify-content:flex-end;flex-wrap:wrap}
#ivyAsk button{font:700 15px "Quicksand",system-ui,sans-serif;border-radius:12px;padding:11px 18px;cursor:pointer;border:1px solid #e3e6eb;background:#fff;color:#1f2328}
#ivyAsk button.pri{background:#9b1c1c;border-color:#9b1c1c;color:#fff}
#ivyToast{position:fixed;left:50%;top:18px;transform:translateX(-50%);z-index:10000;background:#1f2328;color:#fff;font:700 15px/1.4 "Quicksand",system-ui,sans-serif;padding:12px 20px;border-radius:12px;box-shadow:0 8px 24px rgba(0,0,0,.25);max-width:calc(100vw - 32px);box-sizing:border-box;text-align:center}`;
  function css() { if ($("ivyFocusCss")) return; const s = host.createElement("style"); s.id = "ivyFocusCss"; s.textContent = CSS; host.head.appendChild(s); }

  function enter() { css(); drop("ivyHome"); const fresh = !has("ivy-doing"); mark("ivy-focus", true); mark("ivy-doing", true); if (fresh) top.scrollTo(0, 0); }
  function done() {
    unwatch();
    if (!has("ivy-focus")) return;
    css(); drop("ivyAsk"); mark("ivy-doing", false);
    if ($("ivyHome")) return;
    const b = host.createElement("button"); b.id = "ivyHome"; b.type = "button"; b.textContent = "✓ Hoàn thành · Về màn hình chính";
    b.addEventListener("click", exit); host.body.appendChild(b);
  }
  function clear() { unwatch(); mark("ivy-focus", false); mark("ivy-doing", false); drop("ivyHome"); drop("ivyAsk"); }
  function exit() { clear(); if (top.IVY_HOME) top.IVY_HOME(); else top.location.href = ROOT + "#hom-nay"; }
  function toast(t) { css(); drop("ivyToast"); const d = host.createElement("div"); d.id = "ivyToast"; d.setAttribute("role", "status"); d.textContent = t; host.body.appendChild(d); setTimeout(() => d.remove(), 4000); }
  /* Hỏi lại khi nộp mà còn câu trống. onSubmit: vẫn nộp · onBack: quay lại làm tiếp */
  function askBlank(n, onSubmit, onBack) {
    css(); drop("ivyAsk");
    const d = host.createElement("div"); d.id = "ivyAsk"; d.setAttribute("role", "dialog"); d.setAttribute("aria-modal", "true"); d.setAttribute("aria-labelledby", "ivyAskT");
    d.innerHTML = `<div class="bx"><h3 id="ivyAskT">Em còn ${n} câu chưa làm</h3><p>Em hoàn thành hết rồi hãy nộp nhé. Nếu nộp luôn, các câu trống sẽ tính là sai.</p><div class="rw"><button type="button" data-a="s">Vẫn nộp bài</button><button type="button" class="pri" data-a="b">Làm tiếp</button></div></div>`;
    d.addEventListener("click", e => { const b = e.target.closest("[data-a]"); if (!b) return; d.remove(); b.dataset.a === "s" ? onSubmit() : onBack && onBack(); });
    host.body.appendChild(d); d.querySelector(".pri").focus();
  }
  /* Bảng thông báo một nút */
  function notice(title, msg, btn) {
    css(); drop("ivyAsk");
    const d = host.createElement("div"); d.id = "ivyAsk"; d.setAttribute("role", "alertdialog"); d.setAttribute("aria-modal", "true"); d.setAttribute("aria-labelledby", "ivyAskT");
    d.innerHTML = `<div class="bx"><h3 id="ivyAskT">${title}</h3><p>${msg}</p><div class="rw"><button type="button" class="pri">${btn}</button></div></div>`;
    d.querySelector(".pri").addEventListener("click", () => d.remove()); host.body.appendChild(d); d.querySelector(".pri").focus();
  }

  const kicked = (msg, btn) => notice("Bài đã tự động nộp", msg || `Em đã thoát màn hình làm bài quá ${MAX_OUT} lần nên bài được nộp với những câu em đã làm.`, btn || "Xem kết quả");

  /* ---- Đếm số lần thoát màn hình: quá MAX_OUT lần thì tự nộp ----
     Tính là thoát: chuyển tab, thu nhỏ, sang ứng dụng khác, khoá màn hình (trang bị ẩn);
     hoặc trang vẫn hiện nhưng em bấm sang cửa sổ khác từ BLUR_MS trở lên; hoặc đóng trang rồi mở lại sau CLOSE_MS.
     Tải lại trang nhanh thì không tính. Số lần lưu trong cur.out nên tải lại không bị xoá. */
  const MAX_OUT = 2, BLUR_MS = 3000, CLOSE_MS = 10000;
  let W = null, wake = null;
  const isOut = cur => (cur.out || 0) > MAX_OUT;
  function awake() { try { top.navigator.wakeLock.request("screen").then(l => { if (W) { if (wake) wake.release(); wake = l } else l.release() }).catch(() => {}) } catch (e) {} } // giữ màn hình sáng khi nghe audio
  function unwatch() { if (!W) return; clearInterval(W.timer); W = null; if (wake) { wake.release().catch(() => {}); wake = null } }
  function leave() {
    if (!W || W.away) return; W.away = true;
    const n = W.cur.out = (W.cur.out || 0) + 1; W.save();
    if (n > MAX_OUT) { const w = W; unwatch(); w.submit(); }
    else notice(`⚠️ Cảnh báo ${n}/${MAX_OUT}: em vừa thoát màn hình làm bài`, n < MAX_OUT ? `Em chỉ được thoát tối đa ${MAX_OUT} lần. Quá ${MAX_OUT} lần, bài sẽ tự động nộp.` : "Đây là lần cuối. Nếu em thoát thêm một lần nữa, bài sẽ tự động nộp ngay.", "Tiếp tục làm bài");
  }
  function check() {
    if (!W) return;
    if (host.visibilityState === "hidden") return leave();
    if (host.hasFocus()) { W.away = false; W.blur = 0; W.seen = true; return; }
    if (!W.seen) return; // trang vừa mở, chưa từng được bấm vào
    if (!W.blur) W.blur = Date.now(); else if (Date.now() - W.blur >= BLUR_MS) leave();
  }
  function watch(cur, save, submit) {
    unwatch(); W = { cur, save, submit, away: false, blur: 0, seen: false, timer: setInterval(check, 500) }; awake();
    const left = cur.left; delete cur.left; if (left) save();
    if (left && Date.now() - left > CLOSE_MS) { leave(); if (W) W.away = false; }
  }
  document.addEventListener("visibilitychange", () => { if (!W) return; check(); if (W && document.visibilityState === "visible") awake(); });
  window.addEventListener("pagehide", () => { if (!W) return; if (!W.away) { W.cur.left = Date.now(); W.save(); } unwatch(); });
  window.addEventListener("pageshow", e => { if (e.persisted && has("ivy-doing")) top.location.reload(); });

  window.IVY_FOCUS = { watch, isOut, notice, kicked, MAX_OUT, enter, done, exit, clear, toast, askBlank, on: () => has("ivy-focus"), doing: () => has("ivy-doing") };
})();
