import math
import re
import pandas as pd
import streamlit as st


def key_mask(frame, row):
    return frame.bank_id.eq(row["bank_id"]) & frame.year.eq(row["year"])


def validate(frame, job):
    row = job["row"]
    if not re.fullmatch(r"[1-9][0-9]{0,5}", row["bank_id"]):
        raise ValueError("Mã FDIC cần có 1–6 chữ số, bắt đầu từ 1–9.")
    if job.get("scope") == "bank" and job["action"] == "Xóa":
        if not frame.bank_id.eq(row["bank_id"]).any():
            raise ValueError("Ngân hàng này không còn trong danh sách.")
        return
    exists = key_mask(frame, row).any()
    if job["action"] == "Xóa":
        if not exists:
            raise ValueError("Không tìm thấy báo cáo cần xóa.")
        return
    if job["action"] == "Sửa" and not exists:
        raise ValueError("Không tìm thấy báo cáo cần sửa.")
    if job["action"] == "Thêm" and frame.bank_id.eq(row["bank_id"]).any():
        raise ValueError("Mã FDIC đã thuộc về một ngân hàng. Chọn bút để sửa dữ liệu.")
    if job["action"] == "Sửa":
        if not job["changes"]:
            raise ValueError("Chưa có dữ liệu thay đổi.")
        row = edited_row(frame, job)
    if not row["bank_name"].strip():
        raise ValueError("Cần nhập tên ngân hàng.")
    nums = {k: v for k, v in row.items() if k not in ("bank_id","fdic_cert","year","bank_name","report_date")}
    if not all(math.isfinite(v) for v in nums.values()):
        raise ValueError("Mọi chỉ tiêu phải là số hữu hạn.")
    for k in ("total_liabilities","deposits","noncurrent_loans","loans_past_due_90d","loans_nonaccrual"):
        if row[k] < 0:
            raise ValueError("Nợ, tiền gửi và các cấu phần tín dụng phải từ 0 trở lên.")
    if min(row["total_assets"], row["total_loans"]) <= 0:
        raise ValueError("Tổng tài sản và tổng dư nợ phải lớn hơn 0.")
    if abs(row["total_assets"] - row["total_liabilities"] - row["equity"]) > 1:
        raise ValueError("Tài sản lệch nợ phải trả cộng vốn chủ sở hữu quá 1 nghìn USD.")
    if row["noncurrent_loans"] > row["total_loans"] or row["deposits"] > row["total_liabilities"]:
        raise ValueError("Kiểm tra dư nợ xấu so với tổng dư nợ và tiền gửi so với nợ phải trả.")


def edited_row(frame, job):
    row = frame.loc[key_mask(frame, job["row"])].iloc[0].to_dict()
    row.update(job["changes"])
    row["noncurrent_loans"] = row["loans_past_due_90d"] + row["loans_nonaccrual"]
    row["npl_ratio"] = 100 * row["noncurrent_loans"] / row["total_loans"] if row["total_loans"] else 0
    return row


def apply(frame, job):
    validate(frame, job)
    if job["action"] == "Xóa":
        mask = frame.bank_id.eq(job["row"]["bank_id"]) if job.get("scope") == "bank" else key_mask(frame, job["row"])
        return frame.loc[~mask].reset_index(drop=True)
    if job["action"] == "Sửa":
        mask = key_mask(frame, job["row"])
        replacement = pd.DataFrame([edited_row(frame, job)], columns=frame.columns, index=frame.index[mask])
        return pd.concat([frame.loc[~mask], replacement]).sort_index()
    return pd.concat([frame, pd.DataFrame([job["row"]], columns=frame.columns)], ignore_index=True)

def next_job(queue, priority):
    return min(range(len(queue)), key=lambda i: queue[i]["priority"]) if priority else 0


def commit(frame, queue, level, message):
    state = st.session_state
    state.history.append((state.work, state.jobs.copy()))
    state.work, state.jobs, state.notice = frame, queue, (level, message)
    state.revision = state.get("revision",0) + 1
    st.rerun()

def workspace(frame, labels):
    state = st.session_state
    st.subheader("Quản lý ngân hàng")
    st.caption("Thao tác trên bản làm việc của phiên này. Tải CSV trong Bảng dữ liệu trước khi đóng hoặc tải lại trang.")
    level, message = state.notice
    banner = st.empty()
    getattr(banner, level)(message)
    icons = {"Thêm": ":material/add:", "Xóa": ":material/delete:", "Sửa": ":material/edit:"}
    if "report_mode" not in state:
        state.report_mode = "Thêm"
    toolbar = st.columns([1,1,1,1,5])
    for slot, (mode, icon) in zip(toolbar, icons.items()):
        if slot.button(icon, help={"Thêm":"Thêm ngân hàng", "Xóa":"Xóa thông tin hoặc ngân hàng", "Sửa":"Sửa dữ liệu"}[mode], key=f"mode_{mode}",
                       type="primary" if state.report_mode == mode else "secondary",
                       use_container_width=True):
            state.report_mode = mode
            st.rerun()
    if toolbar[3].button(":material/undo:", help="Hoàn tác thao tác gần nhất", disabled=not state.history, use_container_width=True):
        state.work, state.jobs = state.history.pop()
        state.revision = state.get("revision",0) + 1
        state.notice = ("success", "Đã hoàn tác và khôi phục trạng thái trước đó.")
        st.rerun()
    action = state.report_mode
    scope = "report"
    if action == "Xóa":
        choice = st.radio("Phạm vi xóa", ["Báo cáo một năm", "Toàn bộ ngân hàng"], horizontal=True)
        scope = "bank" if choice == "Toàn bộ ngân hàng" else "report"
    if action == "Thêm":
        st.caption("Nhập mã FDIC mới và báo cáo đầu tiên của ngân hàng.")
        cert = st.text_input("Mã FDIC mới").strip()
        year = st.selectbox("Năm báo cáo đầu tiên", list(range(2025, 2020, -1)))
    elif not frame.empty:
        names = frame.sort_values("year").drop_duplicates("bank_id", keep="last").set_index("bank_id").bank_name
        cert = st.selectbox("Chọn ngân hàng", list(names.sort_values().index), format_func=lambda c: f"{names[c]} · {c}")
        years = sorted(frame.loc[frame.bank_id.eq(cert), "year"].unique(), reverse=True)
        year = years[0] if scope == "bank" else st.selectbox("Năm báo cáo", years)
        if scope == "bank":
            st.warning(f"Thao tác sẽ xóa {names[cert]} và toàn bộ {len(years)} báo cáo của ngân hàng trong phiên.")
    else:
        cert, year = "", 2025
        st.info("Danh sách ngân hàng đang trống.")
    row = {"bank_id": cert, "fdic_cert": cert, "year": year}
    if cert and scope != "bank":
        present = frame.bank_id.eq(cert).any()
        matched = key_mask(frame, row).any()
        st.caption(("Mã đã tồn tại" if present else "Mã chưa tồn tại") + " · " +
                   ("Đã có báo cáo năm này" if matched else "Chưa có báo cáo năm này"))
    existing = frame.loc[key_mask(frame, row)]
    editing = action == "Sửa"
    if action == "Thêm" or (editing and not existing.empty):
        source = existing.iloc[0].to_dict() if editing else {}
        prefix = f"edit_{cert}_{year}_{hash(tuple(source.values()))}" if editing else "add"
        fields = [k for k in labels if k not in ("noncurrent_loans", "npl_ratio")]
        selected = ["bank_name", *fields]
        if editing:
            row.update(source)
            selected = st.multiselect("Thông tin cần sửa", selected, format_func=lambda k: "Tên ngân hàng trong báo cáo" if k == "bank_name" else labels[k])
        if "bank_name" in selected:
            row["bank_name"] = st.text_input("Tên ngân hàng", value=source.get("bank_name", ""), key=prefix+"_name").strip()
        row["report_date"] = f"{year}-12-31"
        st.caption("Số tiền tính bằng nghìn USD. ROA và ROE nhập theo %. Hai chỉ tiêu nợ xấu được tính từ các cấu phần bên dưới.")
        columns = st.columns(3)
        fields = [k for k in labels if k not in ("noncurrent_loans", "npl_ratio")]
        for i, field in enumerate(k for k in fields if k in selected):
            row[field] = columns[i % 3].number_input(labels[field], value=float(source.get(field, 0)), format="%.4f", key=prefix+"_"+field)
        row["noncurrent_loans"] = row["loans_past_due_90d"] + row["loans_nonaccrual"]
        row["npl_ratio"] = 100 * row["noncurrent_loans"] / row["total_loans"] if row["total_loans"] else 0
    priority = st.selectbox("Mức ưu tiên khi xếp hàng", [1,2,3], index=1, format_func={1:"Cao",2:"Vừa",3:"Thấp"}.get)
    job = {"action":action, "row":row, "priority":priority, "scope":scope}
    if editing:
        job["changes"] = {k:row[k] for k in selected if row[k] != source[k]} if not existing.empty else {}
    target = f"ngân hàng {cert} (mọi năm)" if scope == "bank" else f"{cert} · {year}"
    c1, c2, c3, _ = st.columns([1,1,1,6])
    check = c1.button(":material/fact_check:", help="Kiểm tra dữ liệu hợp lệ", use_container_width=True)
    now = c2.button(":material/check:", help=f"Xác nhận {action.lower()} báo cáo", use_container_width=True)
    enqueue = c3.button(":material/playlist_add:", help="Đưa vào hàng đợi", use_container_width=True)
    if check or now or enqueue:
        try:
            validate(frame, job)
            if enqueue:
                commit(frame, state.jobs + [job], "success", f"Đã xếp yêu cầu {action.lower()} {target}.")
            if now:
                commit(apply(frame, job), state.jobs, "success", f"Đã {action.lower()} {target}.")
            state.notice = ("success", "Dữ liệu hợp lệ cho tác vụ đã chọn.")
        except ValueError as exc:
            state.notice = ("error", f"Dữ liệu không hợp lệ. {exc}")
        getattr(banner, state.notice[0])(state.notice[1])
    st.subheader("Hàng đợi xử lý")
    if state.jobs:
        st.info(f"Hàng đợi còn {len(state.jobs)} yêu cầu.")
        st.dataframe(pd.DataFrame([{"Lượt":i+1,"Tác vụ":{"Thêm":"+","Xóa":"🗑","Sửa":"✎"}[j["action"]],"Mã FDIC":j["row"]["bank_id"],
                     "Năm":"Mọi năm" if j.get("scope") == "bank" else str(j["row"]["year"]),"Ưu tiên":{1:"Cao",2:"Vừa",3:"Thấp"}[j["priority"]]}
                     for i,j in enumerate(state.jobs)]), hide_index=True)
    else:
        st.info("Hàng đợi rỗng.")
    st.caption("Mỗi lần xử lý một yêu cầu. Nếu cùng mức ưu tiên, yêu cầu đến trước được xử lý trước.")
    a,b,_ = st.columns([1,1,7])
    fifo = a.button(":material/play_arrow:", help="Xử lý theo lượt", use_container_width=True, disabled=not state.jobs)
    ranked = b.button(":material/priority_high:", help="Xử lý theo ưu tiên", use_container_width=True, disabled=not state.jobs)
    if fifo or ranked:
        queue = state.jobs.copy()
        current = queue.pop(next_job(queue, ranked))
        period = "mọi năm" if current.get("scope") == "bank" else current["row"]["year"]
        who = f'{current["action"]} {current["row"]["bank_id"]} · {period}'
        try:
            changed = apply(frame, current)
        except ValueError as exc:
            commit(frame, queue, "error", f"{who} bị lỗi. {exc} Yêu cầu đã rời hàng đợi.")
        else:
            commit(changed, queue, "success", f"Đã xử lý yêu cầu {who}.")

def transaction_check(row):
    st.subheader("Mô phỏng gửi và rút tiền")
    st.write("Nếu khách hàng gửi hoặc rút tiền, quy mô tiền gửi và tỷ lệ dư nợ trên tiền gửi của ngân hàng sẽ thay đổi thế nào?")
    st.caption(f'{row.bank_name} · FDIC {row.bank_id} · 31/12/{row.year}. Chọn ngân hàng và kỳ báo cáo ngay phía trên.')
    direction = st.radio("Loại giao dịch", ["Rút tiền", "Gửi tiền"], horizontal=True)
    deposits = float(row.deposits)
    loans = float(row.total_loans)
    mode = st.radio("Cách nhập", ["Theo tỷ lệ tiền gửi", "Theo số tiền"], horizontal=True)
    if mode == "Theo tỷ lệ tiền gửi":
        pct = st.slider("Quy mô giao dịch (% tiền gửi đầu kỳ mô phỏng)", 0.0, 100.0, 5.0, 0.5)
        amount = deposits * pct / 100
    else:
        amount = st.number_input("Số tiền giao dịch (nghìn USD)", min_value=0.0, value=100.0)
    threshold = st.number_input("Cảnh báo khi giao dịch đạt (% tiền gửi ban đầu)", min_value=0.1, max_value=100.0, value=10.0)
    if amount <= 0 or (direction == "Rút tiền" and amount > deposits):
        st.warning("Nhập số tiền dương. Số tiền rút tối đa bằng tiền gửi hiện có.")
        return
    after = deposits + (amount if direction == "Gửi tiền" else -amount)
    ratio = amount / deposits * 100 if deposits else None
    if ratio is None:
        st.info("Tiền gửi ban đầu bằng 0, chưa thể so sánh với ngưỡng phần trăm.")
    elif ratio >= threshold:
        st.warning(f"Giao dịch bất thường theo ngưỡng mô phỏng: chiếm {ratio:.2f}% tiền gửi ban đầu.")
    else:
        st.success(f"Giao dịch bình thường theo ngưỡng mô phỏng: chiếm {ratio:.2f}% tiền gửi ban đầu.")
    left, right = st.columns(2)
    left.metric("Tiền gửi sau giao dịch (triệu USD)", f"{after / 1000:,.2f}", f"{(after-deposits)/1000:+,.2f} triệu USD", delta_color="off")
    before_ratio = loans / deposits * 100 if deposits else None
    after_ratio = loans / after * 100 if after else None
    right.metric("Dư nợ / tiền gửi sau giao dịch", f"{after_ratio:.2f}%" if after_ratio is not None else "Không xác định",
                 f"{after_ratio-before_ratio:+.2f} điểm %" if before_ratio is not None and after_ratio is not None else None, delta_color="off")
    st.dataframe(pd.DataFrame({
        "Chỉ tiêu":["Tiền gửi (nghìn USD)", "Dư nợ / tiền gửi (%)"],
        "Trước giao dịch":[deposits, loans / deposits * 100 if deposits else None],
        "Sau giao dịch":[after, loans / after * 100 if after else None],
    }), hide_index=True)
    st.caption(f"Quy mô giao dịch: {amount:,.2f} nghìn USD. Giả định dư nợ giữ nguyên. Tỷ lệ để trống khi tiền gửi bằng 0. Kịch bản chỉ dùng để phân tích, dữ liệu báo cáo gốc được giữ nguyên.")