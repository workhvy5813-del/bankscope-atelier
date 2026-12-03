from pathlib import Path
from io import BytesIO
import hashlib
import pandas as pd
import altair as alt
import streamlit as st
from quality import LABELS, RATIOS, COLUMNS, normalize, audit, recalculate
from operations import workspace, transaction_check

st.set_page_config(page_title='BankScope | Atelier',page_icon='◈',layout='wide')
st.markdown('''<style>
:root {--ink:#17352f;--muted:#6b7970;--accent:#087c69;--paper:#f6f5ef;--line:#e1e5db;--gold:#bd8650;}
.stApp{background:#f6f5ef;color:var(--ink)}
.block-container{max-width:1440px;padding:1.8rem 2.8rem 4rem}
[data-testid="stHeader"]{background:transparent}
[data-testid="stSidebar"]{background:#e9eee5;border-right:1px solid #d8e0d5}
[data-testid="stSidebar"] [data-testid="stSidebarContent"]{padding:1rem .45rem}
.brand{padding:12px 4px 16px;display:flex;align-items:center;gap:11px}.brandmark{width:43px;height:43px;border-radius:13px;display:grid;place-items:center;background:#173e35;color:#e4f2d9;font-size:24px}.brandname{font-family:Georgia,serif;font-size:25px;letter-spacing:-1.4px;font-weight:700;color:#173e35;line-height:1}.brandmeta{font-size:9px;letter-spacing:.22em;color:#66796d;margin-top:7px;font-weight:700}
[data-testid="stSidebar"] [role="radiogroup"]{gap:4px}[data-testid="stSidebar"] [role="radiogroup"] label{padding:9px 10px;border-radius:9px;transition:background .15s;margin:0!important}[data-testid="stSidebar"] [role="radiogroup"] label:hover{background:#dce6da}[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked){background:#d0e3d7;color:#124f40;font-weight:700}
.hero{position:relative;isolation:isolate;overflow:hidden;border-radius:24px;background:linear-gradient(115deg,#123c33 0%,#17584a 60%,#317865 100%);color:#f4f6e9;padding:35px 42px 34px;min-height:232px;box-shadow:0 12px 26px #17352f14}
.hero h1{font:400 clamp(2.8rem,5vw,4.8rem)/1.03 Georgia,serif;letter-spacing:-.065em;color:#f4f6e9;margin:12px 0 13px;padding:0;position:relative;z-index:2}.hero em{font-weight:400;color:#d2e7b7}.hero p{position:relative;z-index:2;color:#dbe9dc;margin:0;max-width:510px;font-size:1rem;line-height:1.6}.hero .kicker{letter-spacing:.20em;font-size:.68rem;font-weight:700;color:#bddbc6;position:relative;z-index:2}.hero .herofoot{display:flex;flex-wrap:wrap;gap:8px;position:relative;z-index:2;margin-top:22px}.hero .tag{border:1px solid #e9f4d74d;background:#133e3433;border-radius:99px;padding:5px 11px;color:#e2efdf;font-size:.73rem}.heroart{position:absolute;right:-25px;top:-36px;width:55%;height:130%;z-index:0;opacity:.9;pointer-events:none}.hero.compact{min-height:132px;padding:26px 35px}.hero.compact h1{font-size:clamp(2rem,3.5vw,3rem);margin:8px 0}.hero.compact .herofoot{display:none}.hero.compact .heroart{opacity:.5}
[data-testid="stMetric"]{min-height:120px;background:#fffdf8;border:1px solid #e1e5da;border-radius:17px;padding:17px 19px;box-shadow:0 4px 12px #17352f05;border-top:3px solid #7da897}
[data-testid="stMetricLabel"]{color:#5d7266;font-size:.84rem}[data-testid="stMetricValue"]{font-family:Georgia,serif;font-weight:500;font-size:clamp(1.5rem,2.7vw,2.45rem);letter-spacing:-.055em;color:#173e35}
[data-testid="stHeading"] h2,[data-testid="stHeading"] h3{color:#173e35;letter-spacing:-.035em;font-weight:650} [data-testid="stVerticalBlockBorderWrapper"]{background:#fffdf8;border-radius:17px;border-color:#e1e5da!important;box-shadow:0 4px 12px #17352f04}
[data-testid="stDataFrame"],[data-testid="stDataEditor"]{border:1px solid #e0e6db;border-radius:12px;overflow:hidden}
.stButton button,.stDownloadButton button{border-radius:10px;min-height:39px;font-weight:600}.stButton button[kind="primary"]{background:#087c69;border-color:#087c69;color:white}.stButton button:hover,.stDownloadButton button:hover{border-color:#087c69;color:#087c69}
.sectionnote{font-size:.76rem;letter-spacing:.14em;color:#748479;font-weight:700;text-transform:uppercase;margin:0 0 8px}.insight{border-left:3px solid #bf8b53;background:#f0ece0;padding:15px 19px;border-radius:0 12px 12px 0;color:#41554a;line-height:1.55;font-size:.89rem;margin:3px 0 10px}
@media(max-width:850px){.block-container{padding:1.4rem 1rem 3rem}.hero{padding:28px 24px}.heroart{opacity:.32;width:75%}.hero.compact{padding:22px 24px}[data-testid="stMetric"]{padding:12px;min-height:95px}}
</style>''',unsafe_allow_html=True)
S=st.session_state
PATH=Path(__file__).parent/'data'/'banks.csv'
NAV=['Tổng quan','Hồ sơ & so sánh','Kho dữ liệu','Xếp hạng Top-k','Quản lý ngân hàng','Mô phỏng giao dịch','Kiểm tra & sửa lỗi','Phương pháp & hỗ trợ']
with st.sidebar:
    st.markdown('<div class="brand"><div class="brandmark">◈</div><div><div class="brandname">BankScope</div><div class="brandmeta">ATELIER / NHÓM 2</div></div></div>',unsafe_allow_html=True)
    nav_icons=['◫','◉','▤','◇','✎','⇄','✓','ⓘ']
    page=st.radio('KHÔNG GIAN LÀM VIỆC',NAV,format_func=lambda x:f'{nav_icons[NAV.index(x)]}   {x}')
    st.divider()
    uploaded=st.file_uploader('Nguồn dữ liệu CSV / Excel',type=['csv','xlsx'])
    st.caption('Đã kèm dữ liệu từ notebook gốc. Tải tệp khác nếu muốn thay nguồn.')
    if st.button('Nạp lại dữ liệu nguồn',use_container_width=True):
        S.pop('source_token',None);st.rerun()

try:
    if uploaded is not None:
        blob=uploaded.getvalue(); token=hashlib.sha256(blob).hexdigest()
        if S.get('source_token')!=token:
            if uploaded.name.lower().endswith('.xlsx'):
                book=pd.ExcelFile(BytesIO(blob)); raw=pd.read_excel(book,sheet_name='Du_lieu' if 'Du_lieu' in book.sheet_names else book.sheet_names[0],dtype={'bank_id':str,'fdic_cert':str})
            else: raw=pd.read_csv(BytesIO(blob),dtype={'bank_id':str,'fdic_cert':str})
    else:
        token='local:'+str(PATH.stat().st_mtime_ns)
        if S.get('source_token')!=token: raw=pd.read_csv(PATH,dtype={'bank_id':str,'fdic_cert':str})
    if S.get('source_token')!=token:
        S.work=normalize(raw);S.original=S.work.copy(deep=True);S.source_token=token;S.jobs=[];S.history=[];S.notice=('info','Sẵn sàng nhận thao tác.');S.revision=0
except Exception as exc:
    st.error('Không thể nạp dữ liệu: '+str(exc))
    st.info('Cách sửa: chạy Phần 1–4 của Colab để tạo data/banks.csv, hoặc tải CSV/Excel đã chuẩn hóa lên thanh bên. Kiểm tra tên cột, mã hóa UTF-8 và định dạng tệp.')
    st.code(', '.join(COLUMNS),language='text');st.stop()

df=S.work.reset_index(drop=True);S.work=df
issues=audit(df);bad=set(issues['Dòng'].astype(int)-1);clean=df.loc[~df.index.isin(bad)].copy();clean['year']=clean.year.astype(int)
names=clean.sort_values('year').drop_duplicates('bank_id',keep='last').set_index('bank_id').bank_name
from html import escape
hero_titles={
'Tổng quan':'Bank<em>Scope.</em>', 'Hồ sơ & so sánh':'Hồ sơ ngân hàng.',
'Kho dữ liệu':'Kho dữ liệu.', 'Xếp hạng Top-k':'Bảng xếp hạng.',
'Quản lý ngân hàng':'Quản lý dữ liệu.', 'Mô phỏng giao dịch':'Phòng mô phỏng.',
'Kiểm tra & sửa lỗi':'Data quality.', 'Phương pháp & hỗ trợ':'Phương pháp & hỗ trợ.'}
hero_desc={
'Tổng quan':'Góc nhìn tài chính ngân hàng Hoa Kỳ — từ dữ liệu đến quyết định.',
'Hồ sơ & so sánh':'Khám phá từng tổ chức và đối chiếu các chỉ tiêu theo thời gian.',
'Kho dữ liệu':'Tìm, lọc và xuất báo cáo theo nhu cầu.', 'Xếp hạng Top-k':'Khám phá những ngân hàng dẫn đầu theo chỉ tiêu bạn chọn.',
'Quản lý ngân hàng':'Thêm, sửa, xóa và quản lý lịch sử trên bản làm việc.',
'Mô phỏng giao dịch':'Thử nghiệm tác động của gửi và rút tiền.',
'Kiểm tra & sửa lỗi':'Phát hiện vấn đề, truy vết nguyên nhân và sửa có kiểm soát.',
'Phương pháp & hỗ trợ':'Minh bạch nguồn dữ liệu, công thức và cách khắc phục sự cố.'}
curves=''.join(f'<ellipse cx="355" cy="190" rx="{70+i*16}" ry="{28+i*10}" transform="rotate(-31 355 190)" fill="none" stroke="#d6edcd" stroke-opacity="{0.16+i*.025:.2f}" stroke-width=".8"/>' for i in range(13))
art=f'<svg class="heroart" viewBox="0 0 520 340" xmlns="http://www.w3.org/2000/svg"><defs><linearGradient id="r" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#bce1b9" stop-opacity=".28"/><stop offset="1" stop-color="#bce1b9" stop-opacity="0"/></linearGradient></defs><circle cx="365" cy="185" r="145" fill="url(#r)"/>{curves}<path d="M20 289 L110 256 L166 273 L239 193 L294 211 L391 112 L465 135" fill="none" stroke="#e9eed1" stroke-width="2" stroke-opacity=".73" stroke-linecap="round" stroke-linejoin="round"/><circle cx="391" cy="112" r="5" fill="#e8d3a0"/><circle cx="239" cy="193" r="4" fill="#e8d3a0"/></svg>'
compact='' if page=='Tổng quan' else 'compact'
st.markdown(f'''<div class="hero {compact}">{art}<div class="kicker">BANKSCOPE ATELIER &nbsp; / &nbsp; {NAV.index(page)+1:02d} &nbsp; / &nbsp; FINANCIAL INTELLIGENCE</div><h1>{hero_titles[page]}</h1><p>{hero_desc[page]}</p><div class="herofoot"><span class="tag">FDIC · USA</span><span class="tag">2021–2025</span><span class="tag">{df.bank_id.nunique()} ngân hàng · {len(df):,} quan sát</span></div></div>''',unsafe_allow_html=True)

with st.sidebar:
    st.divider()
    st.metric('Dòng cần kiểm tra',len(bad))
    if bad: st.warning('Có dữ liệu cần sửa')
    else: st.success('Không phát hiện lỗi theo bộ quy tắc')
    st.caption('Dữ liệu chỉnh sửa chỉ lưu trong phiên. Tải bản làm việc trước khi đóng.')
if bad and page not in ['Kiểm tra & sửa lỗi','Kho dữ liệu','Phương pháp & hỗ trợ']:
    st.warning(f'{len(bad)} dòng lỗi bị loại khỏi thống kê. Vào Kiểm tra & sửa lỗi để xử lý; dữ liệu gốc không bị xóa.')

def fmt(v,ratio=False):
    return '—' if pd.isna(v) else (f'{v:,.2f}%' if ratio else f'{v/1000:,.2f}')
def table(frame,key='table',paged=True):
    if paged:
        a,b,c=st.columns([1,1,2]);size=a.selectbox('Dòng/trang',[5,10,20,50,100],index=0,key=key+'_size');pages=max(1,(len(frame)+size-1)//size);p=b.selectbox('Trang',range(1,pages+1),key=f'{key}_p_{size}_{pages}');start=(p-1)*size;c.caption(f'{start+1 if len(frame) else 0}–{min(start+size,len(frame))} / {len(frame)} dòng');shown=frame.iloc[start:start+size]
    else: shown=frame
    config={k:st.column_config.NumberColumn(v,format='%.3f' if k in RATIOS else '%.2f') for k,v in LABELS.items()}
    config.update({'bank_name':st.column_config.TextColumn('Ngân hàng',width='large'),'bank_id':'Mã FDIC','year':st.column_config.NumberColumn('Năm',format='%d'),'fdic_cert':'Mã chứng nhận','report_date':'Ngày báo cáo'})
    order=[c for c in ['Hạng','bank_name','bank_id','year'] if c in shown]+[c for c in shown if c not in ['Hạng','bank_name','bank_id','year']]
    st.dataframe(shown,hide_index=True,column_order=order,column_config=config,use_container_width=True,height=min(440,38+35*max(1,len(shown))),key=key+'_grid')

def download(frame,key):
    a,b=st.columns(2)
    a.download_button('Tải CSV',frame.to_csv(index=False).encode('utf-8-sig'),f'bankscope_{key}.csv',key=key+'_csv',use_container_width=True)
    out=BytesIO()
    with pd.ExcelWriter(out,engine='openpyxl') as w: frame.to_excel(w,index=False,sheet_name='Du_lieu')
    b.download_button('Tải Excel',out.getvalue(),f'bankscope_{key}.xlsx',key=key+'_xlsx',use_container_width=True)

def chart_config(chart):
    return chart.configure_view(stroke=None).configure_axis(gridColor='#e3e8dd',labelColor='#52665a',titleColor='#52665a',domain=False).configure_legend(orient='bottom',labelColor='#52665a').configure(background='transparent')

def save(frame,msg):
    S.history.append((S.work.copy(deep=True),S.jobs.copy()));S.work=frame.reset_index(drop=True);S.revision+=1;S.notice=('success',msg);st.rerun()

if page=='Tổng quan':
    st.markdown('<div class="sectionnote">01 / Market overview</div>',unsafe_allow_html=True)
    if clean.empty: st.info('Chưa có dòng hợp lệ để phân tích.')
    else:
        left,right=st.columns([3,1],vertical_alignment='bottom')
        left.subheader('Toàn cảnh danh mục')
        year=right.selectbox('Kỳ báo cáo',sorted(clean.year.unique(),reverse=True));current=clean[clean.year.eq(year)]
        previous=clean[clean.year.eq(year-1)];loans=current.total_loans.sum();npl=100*current.noncurrent_loans.sum()/loans if loans else float('nan')
        def pct_change(now,old):
            return f'{(now/old-1)*100:+.1f}% so với năm trước' if old!=0 and len(previous) else None
        prev_npl=100*previous.noncurrent_loans.sum()/previous.total_loans.sum() if len(previous) and previous.total_loans.sum() else float('nan')
        a,b,c,d=st.columns(4)
        a.metric('Ngân hàng',str(current.bank_id.nunique()))
        b.metric('Tài sản · triệu USD',fmt(current.total_assets.sum()),pct_change(current.total_assets.sum(),previous.total_assets.sum()),delta_color='off')
        c.metric('Lợi nhuận · triệu USD',fmt(current.net_income.sum()),pct_change(current.net_income.sum(),previous.net_income.sum()))
        d.metric('NPL danh mục',fmt(npl,True),f'{npl-prev_npl:+.3f} điểm %' if pd.notna(prev_npl) else None,delta_color='inverse')
        annual=clean.groupby('year',as_index=False).agg(total_assets=('total_assets','sum'),deposits=('deposits','sum'),total_loans=('total_loans','sum'),noncurrent_loans=('noncurrent_loans','sum'));annual['NPL']=100*annual.noncurrent_loans/annual.total_loans;annual['Tài sản']=annual.total_assets/1000;annual['Tiền gửi']=annual.deposits/1000;annual['Dư nợ']=annual.total_loans/1000
        a,b=st.columns([1.65,1])
        with a.container(border=True):
            st.markdown('**Quy mô tài chính theo năm**');st.caption('Tài sản, tiền gửi và dư nợ · triệu USD')
            long=annual.melt(id_vars='year',value_vars=['Tài sản','Tiền gửi','Dư nợ'],var_name='Chỉ tiêu',value_name='Giá trị');ch=alt.Chart(long).mark_line(point=alt.OverlayMarkDef(filled=True,size=48),strokeWidth=2.7).encode(x=alt.X('year:O',title=None),y=alt.Y('Giá trị:Q',title='Triệu USD',axis=alt.Axis(format='~s')),color=alt.Color('Chỉ tiêu:N',scale=alt.Scale(range=['#087c69','#bd8650','#587a92'])),tooltip=['year:O','Chỉ tiêu:N',alt.Tooltip('Giá trị:Q',format=',.2f')]);st.altair_chart(chart_config(ch.properties(height=290)),use_container_width=True)
        with b.container(border=True):
            st.markdown('**Chất lượng tín dụng**');st.caption('Tỷ lệ nợ xấu toàn danh mục · %')
            ch=alt.Chart(annual).mark_area(line={'color':'#087c69','strokeWidth':2.8},color='#85b8a4',opacity=.38,point=True).encode(x=alt.X('year:O',title=None),y=alt.Y('NPL:Q',title='%'),tooltip=['year:O',alt.Tooltip('NPL:Q',format='.3f')]);st.altair_chart(chart_config(ch.properties(height=290)),use_container_width=True)
        st.caption('NPL danh mục = tổng nợ xấu / tổng dư nợ × 100. Không cộng tài sản giữa các năm.')
        lead=current.nlargest(1,'total_assets').iloc[0];name=escape(str(lead.bank_name));share=100*lead.total_assets/current.total_assets.sum()
        st.markdown(f'<div class="insight"><b>Điểm nhấn năm {year}.</b> {name} dẫn đầu mẫu về tổng tài sản, chiếm {share:.1f}% tổng tài sản của các ngân hàng hợp lệ trong kỳ.</div>',unsafe_allow_html=True)
        with st.container(border=True):
            st.markdown('**Dẫn đầu theo tổng tài sản**');st.caption('Top 10 · Kéo ngang, sắp xếp cột hoặc chuyển trang để khám phá.')
            table(current.nlargest(10,'total_assets')[['bank_name','bank_id','year','total_assets','net_income','npl_ratio']],'overview')

elif page=='Hồ sơ & so sánh':
    st.subheader('02 / Hồ sơ ngân hàng')
    if clean.empty: st.info('Không có dữ liệu hợp lệ.')
    else:
        a,b,c=st.columns([2,1,2]);ids=list(names.sort_values().index);cert=a.selectbox('Ngân hàng',ids,format_func=lambda x:f'{names[x]} · {x}');bank=clean[clean.bank_id.eq(cert)];year=b.selectbox('Năm',sorted(bank.year.unique(),reverse=True));peer=c.selectbox('Đối chiếu với',['',*[x for x in ids if x!=cert]],format_func=lambda x:f'{names[x]} · {x}' if x else 'Không so sánh');row=bank[bank.year.eq(year)].iloc[0]
        for col,k in zip(st.columns(4),['total_assets','net_income','roa','npl_ratio']):col.metric(LABELS[k]+(' · triệu USD' if k not in RATIOS else ''),fmt(row[k],k in RATIOS))
        metric=st.selectbox('Chỉ tiêu diễn biến',list(LABELS),format_func=LABELS.get);trend=clean[clean.bank_id.isin([cert,peer])].copy();trend['Ngân hàng']=trend.bank_id.map(lambda x:f'{names[x]} · {x}');trend['Giá trị']=trend[metric] if metric in RATIOS else trend[metric]/1000
        ch=alt.Chart(trend).mark_line(point=True,strokeWidth=3).encode(x=alt.X('year:O',title='Năm'),y=alt.Y('Giá trị:Q',title='%' if metric in RATIOS else 'Triệu USD'),color=alt.Color('Ngân hàng:N',scale=alt.Scale(range=['#087c69','#bd8650'])),tooltip=['Ngân hàng:N','year:O',alt.Tooltip('Giá trị:Q',format=',.3f')]);st.altair_chart(chart_config(ch.properties(height=335)),use_container_width=True)
        st.markdown('**Báo cáo chi tiết**');table(trend[COLUMNS].sort_values(['bank_id','year']),'profile');download(trend[COLUMNS],'profile')

elif page=='Kho dữ liệu':
    st.subheader('03 / Tra cứu dữ liệu')
    q=st.text_input('Tìm nhanh tên hoặc mã ngân hàng',placeholder='Nhập từ khóa…').strip().casefold();a,b,c=st.columns(3);years=a.multiselect('Năm',sorted(df.year.dropna().unique()),default=sorted(df.year.dropna().unique()));order=b.selectbox('Sắp xếp tên',['A → Z','Z → A']);scope=c.selectbox('Trạng thái',['Tất cả','Hợp lệ','Có lỗi']);subset=df.copy() if set(years)==set(df.year.dropna().unique()) else df[df.year.isin(years)]
    if q: subset=subset[subset.bank_name.str.casefold().str.contains(q,regex=False)|subset.bank_id.str.contains(q,regex=False)]
    if scope!='Tất cả':subset=subset.loc[subset.index.isin(bad)==(scope=='Có lỗi')]
    subset=subset.assign(_name=subset.bank_name.str.casefold()).sort_values(['_name','year'],ascending=[order=='A → Z',False]).drop(columns='_name');st.caption('Số tiền: nghìn USD · ROA, ROE và NPL: % · Kéo ngang để xem đầy đủ cột.');table(subset,'warehouse');download(subset,'filtered');
    with st.expander('Tải toàn bộ bản làm việc (không phụ thuộc bộ lọc)'):download(df,'full')

elif page=='Xếp hạng Top-k':
    st.subheader('04 / Xếp hạng theo chỉ tiêu')
    if clean.empty: st.info('Không có dòng hợp lệ.')
    else:
        a,b,c,d=st.columns(4);year=a.selectbox('Năm',sorted(clean.year.unique(),reverse=True));metric=b.selectbox('Chỉ tiêu',list(LABELS),format_func=LABELS.get);pool=clean[clean.year.eq(year)];direction=c.selectbox('Thứ tự',['Cao nhất','Thấp nhất']);k=d.number_input('Top k',1,len(pool),min(10,len(pool)));rank=pool.sort_values([metric,'bank_name'],ascending=[direction=='Thấp nhất',True]).head(k).copy();rank['Hạng']=range(1,len(rank)+1);rank['Tên · mã']=rank.bank_name+' · '+rank.bank_id;rank['Giá trị']=rank[metric] if metric in RATIOS else rank[metric]/1000
        p=rank.head(15);ch=alt.Chart(p).mark_bar(cornerRadiusEnd=5,color='#087c69').encode(y=alt.Y('Tên · mã:N',sort=p['Tên · mã'].tolist(),title=None,axis=alt.Axis(labelLimit=260)),x=alt.X('Giá trị:Q',title='%' if metric in RATIOS else 'Triệu USD'),tooltip=['Tên · mã:N',alt.Tooltip('Giá trị:Q',format=',.3f')]);st.altair_chart(chart_config(ch.properties(height=max(160,34*len(p)))),use_container_width=True);table(rank[['Hạng','bank_name','bank_id','year',metric]],'rank');download(rank[['Hạng','bank_name','bank_id','year',metric]],'rank');st.caption('Xếp hạng theo chỉ tiêu đã chọn, không phải xếp hạng mức độ an toàn ngân hàng.')

elif page=='Quản lý ngân hàng':
    st.subheader('05 / Thêm, sửa, xóa & hàng đợi')
    if bad: st.warning('Sửa các dòng lỗi trong trung tâm kiểm tra trước khi thực hiện nghiệp vụ quản lý.')
    else: workspace(df,LABELS)
    if S.notice[0]=='error': st.info('Cách sửa: kiểm tra mã FDIC chưa trùng khi thêm, chọn đúng báo cáo khi sửa/xóa, nhập chỉ tiêu hợp lệ và đối chiếu tài sản = nợ + vốn; dùng trung tâm kiểm tra để rà soát.')

elif page=='Mô phỏng giao dịch':
    st.subheader('06 / Kịch bản gửi – rút tiền')
    if clean.empty: st.info('Không có báo cáo hợp lệ.')
    else:
        a,b=st.columns([2,1]);cert=a.selectbox('Ngân hàng mô phỏng',list(names.sort_values().index),format_func=lambda x:f'{names[x]} · {x}');bank=clean[clean.bank_id.eq(cert)];year=b.selectbox('Năm mô phỏng',sorted(bank.year.unique(),reverse=True));transaction_check(bank[bank.year.eq(year)].iloc[0]);st.info('Ngưỡng cảnh báo do người dùng đặt; không phải kết luận về thanh khoản hay gian lận.')

elif page=='Kiểm tra & sửa lỗi':
    st.subheader('07 / Trung tâm chất lượng dữ liệu')
    for c,(label,val) in zip(st.columns(4),[('Tổng dòng',len(df)),('Dòng hợp lệ',len(clean)),('Dòng có lỗi',len(bad)),('Cảnh báo chi tiết',len(issues))]):c.metric(label,val)
    st.caption('Mẫu gốc kỳ vọng 80 ngân hàng × 5 năm = 400 dòng; việc thêm/xóa có thể làm số lượng thay đổi.')
    if len(df)!=400 or df.bank_id.nunique()!=80:st.warning('Số lượng hiện tại khác mẫu ban đầu. Kiểm tra nếu đây không phải chỉnh sửa có chủ đích.')
    if S.history and st.button('Hoàn tác thay đổi gần nhất'):
        S.work,S.jobs=S.history.pop();S.revision+=1;S.notice=('success','Đã hoàn tác.');st.rerun()
    if not bad:st.success('Không phát hiện lỗi theo các quy tắc hiện tại.')
    else:
        st.error(f'Phát hiện {len(issues)} lỗi tại {len(bad)} dòng. Xem hướng dẫn tương ứng bên dưới.');st.dataframe(issues,hide_index=True,use_container_width=True,height=340);st.download_button('Tải báo cáo lỗi',issues.to_csv(index=False).encode('utf-8-sig'),'bankscope_errors.csv')
        st.markdown('**A / Tự tính lại chỉ tiêu dẫn xuất**');st.caption('Chỉ tính nợ xấu và NPL từ cấu phần không âm, dư nợ dương và tổng cấu phần không vượt dư nợ. Không tự thay đổi số liệu FDIC gốc như tài sản, ROA, ROE.')
        candidate=recalculate(df);changed=((candidate[['noncurrent_loans','npl_ratio']]-df[['noncurrent_loans','npl_ratio']]).abs().gt(1e-8) | (df[['noncurrent_loans','npl_ratio']].isna() & candidate[['noncurrent_loans','npl_ratio']].notna())).any(axis=1);st.caption(f'{changed.sum()} dòng có thể cập nhật chỉ tiêu dẫn xuất.')
        if st.button('Áp dụng tính lại',disabled=not changed.any(),type='primary'):save(candidate,'Đã tính lại chỉ tiêu dẫn xuất.')
        st.markdown('**B / Sửa trực tiếp báo cáo lỗi**');i=st.selectbox('Chọn dòng cần sửa',sorted(bad),format_func=lambda i:f'Dòng {i+1} · {df.loc[i,"bank_name"]} · {df.loc[i,"bank_id"]} · {df.loc[i,"year"]}');st.dataframe(issues[issues['Dòng'].eq(i+1)][['Chỉ tiêu','Lỗi','Cách khắc phục']],hide_index=True,use_container_width=True)
        edited=st.data_editor(df.loc[[i]].reset_index(drop=True),num_rows='fixed',hide_index=True,use_container_width=True,key=f'repair_{i}_{S.revision}',column_config={k:st.column_config.NumberColumn(v) for k,v in LABELS.items()})
        if st.button('Kiểm tra và lưu dòng sửa',type='primary'):
            new=df.copy();row=normalize(edited).iloc[0];new.loc[i,COLUMNS]=row[COLUMNS].values;new=normalize(new);remaining=audit(new);here=remaining[remaining['Dòng'].eq(i+1)]
            # Allow incremental repair only if it removes an issue and introduces none anywhere.
            signature=lambda x:set(zip(x['Dòng'],x['Chỉ tiêu'],x['Lỗi']))
            if signature(remaining)<signature(issues):save(new,'Đã lưu sửa đổi và kiểm tra lại.')
            else:st.error('Chưa lưu: thay đổi chưa giảm lỗi hoặc tạo lỗi mới. Kiểm tra bảng kết quả.');st.dataframe(here,hide_index=True)
        st.caption('Khóa trùng: xác minh báo cáo gốc trước khi sửa hoặc xóa dòng. Không tự loại bản ghi.')
        if issues[(issues['Dòng'].eq(i+1)) & issues['Lỗi'].eq('Trùng khóa ngân hàng–năm')].shape[0]:
            confirmed=st.checkbox('Tôi đã đối chiếu nguồn và xác nhận dòng này là bản trùng cần xóa')
            if st.button('Xóa dòng trùng đã xác nhận',disabled=not confirmed):save(df.drop(index=i),'Đã xóa dòng trùng theo xác nhận.')
    with st.expander('Khôi phục dữ liệu lúc nạp'):
        confirm=st.checkbox('Xác nhận bỏ mọi thay đổi trong bản làm việc')
        if st.button('Khôi phục bản nguồn',disabled=not confirm):save(S.original.copy(deep=True),'Đã khôi phục bản nguồn.')
    download(df,'repaired')

else:
    st.subheader('08 / Phương pháp & hỗ trợ')
    st.write('Mẫu gốc: 80 mã FDIC nhỏ nhất đủ chỉ tiêu và dư nợ dương trong 5 kỳ 31/12, 2021–2025, trong phạm vi truy vấn của notebook. Đây là mẫu có chủ đích, không đại diện toàn bộ hệ thống ngân hàng Mỹ.')
    st.markdown('**Công thức:** Nợ xấu FDIC = quá hạn ≥90 ngày còn ghi nhận lãi + dư nợ ngừng ghi lãi. NPL = 100 × nợ xấu / dư nợ. ROA, ROE lấy từ FDIC. Số tiền gốc: nghìn USD.')
    st.markdown('[Nguồn FDIC BankFind Suite](https://api.fdic.gov/banks/docs)')
    st.markdown('**Khắc phục lỗi thường gặp**')
    st.dataframe(pd.DataFrame([('Không có banks.csv','Chạy Phần 1–4 Colab hoặc tải tệp CSV/Excel đúng cấu trúc.'),('Thiếu thư viện','Chạy pip install -r requirements.txt rồi khởi động lại.'),('API FDIC lỗi','Kiểm tra Internet, chạy lại ô thu thập đúng năm.'),('Trang không mở','Giữ Colab đang chạy, chạy lại ô khởi động web, xem bankscope_streamlit.log.'),('Lỗi chỉ tiêu','Vào Kiểm tra & sửa lỗi, đối chiếu báo cáo gốc, sửa và lưu.')],columns=['Hiện tượng','Hướng xử lý']),hide_index=True,use_container_width=True)
    st.caption('Dữ liệu mặc định được trích nguyên bảng 400 dòng từ kết quả notebook gốc đã lưu. Chưa tải lại FDIC trực tuyến. Mọi sửa đổi chỉ là bản làm việc, không cập nhật FDIC.')
