import pandas as pd
import numpy as np

LABELS = {'total_assets':'Tổng tài sản','total_liabilities':'Nợ phải trả','equity':'Vốn chủ sở hữu','deposits':'Tiền gửi','total_loans':'Tổng dư nợ','noncurrent_loans':'Nợ xấu FDIC','net_income':'Lợi nhuận ròng','npl_ratio':'Tỷ lệ nợ xấu','roa':'ROA','roe':'ROE','loans_past_due_90d':'Quá hạn ≥90 ngày còn ghi lãi','loans_nonaccrual':'Dư nợ ngừng ghi lãi'}
RATIOS = {'npl_ratio','roa','roe'}
KEY = ['bank_id','year']
COLUMNS = ['bank_id','year','bank_name','report_date','fdic_cert',*LABELS]

def normalize(frame):
    frame = frame.copy()
    frame.columns = frame.columns.astype(str).str.strip()
    missing = [c for c in COLUMNS if c not in frame]
    if missing:
        raise ValueError('Thiếu cột: '+', '.join(missing)+'. Dùng data/banks.csv hoặc sheet Du_lieu của banks.xlsx từ Phần 4.')
    frame = frame[COLUMNS].reset_index(drop=True)
    for c in ['bank_id','fdic_cert','bank_name','report_date']:
        frame[c] = frame[c].astype('string').fillna('').str.strip().astype(str)
    for c in ['year',*LABELS]:
        frame[c] = pd.to_numeric(frame[c],errors='coerce').replace([np.inf,-np.inf],np.nan)
    return frame

def audit(frame):
    records=[]
    def add(mask, field, problem, fix, auto=False):
        for i in frame.index[mask.fillna(False)]:
            r=frame.loc[i]
            records.append({'Dòng':int(i)+1,'Mã FDIC':r.bank_id,'Ngân hàng':r.bank_name,'Năm':r.year,'Chỉ tiêu':field,'Lỗi':problem,'Cách khắc phục':fix,'Tự tính lại':auto})
    add(~frame.bank_id.str.fullmatch(r'[1-9][0-9]{0,5}'),'bank_id','Mã FDIC không hợp lệ','Đối chiếu mã chính thức trong báo cáo FDIC.')
    add(frame.fdic_cert.ne(frame.bank_id),'fdic_cert','Mã không đồng nhất','Đối chiếu cả hai mã với nguồn FDIC.')
    add(frame.bank_name.eq(''),'bank_name','Thiếu tên','Nhập tên theo báo cáo gốc.')
    add(~frame.year.isin(range(2021,2026)),'year','Năm ngoài phạm vi hoặc thiếu','Kiểm tra năm 2021–2025.')
    dates=pd.to_datetime(frame.report_date,errors='coerce',format='mixed')
    add(dates.isna() | dates.dt.year.ne(frame.year) | dates.dt.month.ne(12) | dates.dt.day.ne(31),'report_date','Ngày báo cáo sai','Đối chiếu ngày 31/12 của năm báo cáo.')
    add(frame.duplicated(KEY,keep=False),'bank_id/year','Trùng khóa ngân hàng–năm','Đối chiếu nguồn, giữ một báo cáo đúng; không tự xóa.')
    for c in LABELS:
        add(frame[c].isna(),c,'Thiếu hoặc không phải số','Tra lại báo cáo gốc.' if c not in ['npl_ratio','noncurrent_loans'] else 'Tính lại từ các cấu phần hợp lệ.',c in ['npl_ratio','noncurrent_loans'])
    for c in ['total_liabilities','deposits','noncurrent_loans','loans_past_due_90d','loans_nonaccrual']:
        add(frame[c].lt(0),c,'Giá trị âm không hợp lệ','Đối chiếu và sửa số tiền gốc.')
    for c in ['total_assets','total_loans']:
        add(frame[c].le(0),c,'Phải lớn hơn 0','Kiểm tra số tiền và điều kiện chọn mẫu.')
    add((frame.total_assets-frame.total_liabilities-frame.equity).abs().gt(1),'total_assets / total_liabilities / equity','Lệch cân đối > 1 nghìn USD','Đối chiếu A = L + E; không tự sửa số báo cáo.')
    add(frame.deposits.gt(frame.total_liabilities),'deposits','Tiền gửi vượt nợ phải trả','Kiểm tra tiền gửi và nợ phải trả.')
    add(frame.noncurrent_loans.gt(frame.total_loans),'noncurrent_loans','Nợ xấu vượt dư nợ','Kiểm tra dư nợ và cấu phần nợ xấu.')
    expected=frame.loans_past_due_90d+frame.loans_nonaccrual
    add((frame.noncurrent_loans-expected).abs().gt(0.001),'noncurrent_loans','Không khớp tổng cấu phần','Tính lại từ quá hạn 90 ngày + ngừng ghi lãi.',True)
    ratio=100*frame.noncurrent_loans/frame.total_loans.where(frame.total_loans.gt(0))
    add((frame.npl_ratio-ratio).abs().gt(0.0001) | frame.npl_ratio.lt(0) | frame.npl_ratio.gt(100),'npl_ratio','Tỷ lệ NPL sai','Tính lại NPL = 100 × nợ xấu / dư nợ.',True)
    return pd.DataFrame(records,columns=['Dòng','Mã FDIC','Ngân hàng','Năm','Chỉ tiêu','Lỗi','Cách khắc phục','Tự tính lại'])

def recalculate(frame):
    frame=frame.copy()
    total=frame.loans_past_due_90d+frame.loans_nonaccrual
    valid=frame.loans_past_due_90d.ge(0)&frame.loans_nonaccrual.ge(0)&frame.total_loans.gt(0)&total.le(frame.total_loans)
    frame.loc[valid,'noncurrent_loans']=total[valid]
    frame.loc[valid,'npl_ratio']=100*total[valid]/frame.loc[valid,'total_loans']
    return frame
