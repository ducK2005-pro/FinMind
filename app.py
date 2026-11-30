# Name: SonLHX
# Date: 10/11/2026
# Mô tả: Dashboard mô phỏng tâm lý đám đông chứng khoán bằng Mesa, trò chơi 2/3 và blockchain audit.
import base64
from dataclasses import asdict, replace
import json
import secrets
from pathlib import Path
import random
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from models.beauty import score_game, reasoning_levels
from models.market import MODEL_VERSION, Settings, StockMarket, TYPES, metrics, random_group_counts

st.set_page_config(page_title='FinMind Lab 4.0', page_icon='📈', layout='wide', initial_sidebar_state='expanded')

@st.cache_data
def local_font_css():
    font_dir = Path(__file__).resolve().parent / 'assets' / 'fonts'
    css = (font_dir / 'fonts.css').read_text(encoding='utf-8')
    for font in font_dir.glob('*.woff2'):
        data = base64.b64encode(font.read_bytes()).decode('ascii')
        css = css.replace(f'url({font.name})', f'url(data:font/woff2;base64,{data})')
    return css


st.markdown(f'<style>{local_font_css()}</style>', unsafe_allow_html=True)

st.markdown("""<style>
:root{--bg:#07101d;--surface:#101d30;--surface2:#15263b;--line:#26364e;--muted:#8c9db6;--mint:#4ee6c5;--white:#f2f8ff}
html,body,[data-testid="stApp"],.stApp,button,input,textarea,select{font-family:'Be Vietnam Pro',sans-serif!important}
[data-testid="stAppViewContainer"]{background:radial-gradient(ellipse at 88% 0%,rgba(26,70,89,.18),transparent 32%),#08111f;color:var(--white)}
[data-testid="stHeader"]{background:transparent}
#MainMenu,footer,[data-testid="stDecoration"]{display:none!important}
.block-container{padding:1.25rem 2.3rem 3rem;max-width:1660px}
[data-testid="stSidebar"]{background:#0b1525;border-right:1px solid #263449;min-width:285px}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"]{gap:.55rem}
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p{font-size:12px;color:#9eb1ca;font-weight:600}
[data-testid="stSidebar"] [data-testid="stRadio"]>div{gap:5px}
[data-testid="stSidebar"] [data-testid="stRadio"] label{background:transparent;border:1px solid transparent;padding:.65rem .8rem;border-radius:12px;transition:.2s}
[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked){background:linear-gradient(90deg,rgba(78,230,197,.13),rgba(78,230,197,.025));border-color:rgba(78,230,197,.27)}
[data-testid="stSidebar"] [data-testid="stRadio"] label p{font-size:14px;font-weight:650;color:#dde9f8}
[data-testid="stSidebar"] [data-testid="stRadio"] label [data-testid="stMarkdownContainer"]{margin-left:5px}
[data-testid="stSidebar"] [data-testid="stRadio"] label [data-testid="stMarkdownContainer"] p{margin:0}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] label>div:first-child{display:none}
[data-testid="stSidebar"] [data-testid="stSlider"]{margin-bottom:3px}
[data-testid="stSidebar"] hr{border-color:#26364c;margin:.7rem 0}
h1,h2,h3{font-family:'Manrope',sans-serif!important;letter-spacing:-.035em!important}
h3{font-size:1.15rem!important;margin-bottom:.6rem!important}
p{line-height:1.6}
[data-testid="stMetric"]{background:linear-gradient(153deg,#14283b,#111d2f);padding:20px 22px;border:1px solid #294155;border-radius:18px;min-height:117px;box-shadow:0 8px 22px #00000015}
[data-testid="stMetricLabel"] p{color:#9db1c8;font-weight:700;font-size:11px;letter-spacing:.09em;text-transform:uppercase}
[data-testid="stMetricValue"]{font-family:'Manrope',sans-serif;font-weight:700;letter-spacing:-.04em;color:#f2fbff}
[data-testid="stMetricDelta"]{font-weight:700}
[data-testid="stPlotlyChart"]{background:#101e30;border:1px solid #263950;border-radius:18px;padding:10px 12px;box-shadow:0 12px 24px #00000012}
[data-testid="stDataFrame"]{border:1px solid #263950;border-radius:14px;overflow:hidden}
.stButton>button{border-radius:11px!important;border:1px solid #35506a!important;min-height:44px;font-weight:700!important;background:#172a40!important;color:#dfedf9!important}
.stButton>button[kind="primary"]{background:linear-gradient(90deg,#42d8b8,#77ecd2)!important;color:#06271f!important;border:0!important;box-shadow:0 8px 20px #32cda128}
.stDownloadButton>button{border-radius:11px!important;background:#14253a!important;border:1px solid #31536b!important;color:#75f0d7!important;font-weight:700}
[data-testid="stTabs"] button{font-weight:650;color:#9cb4cb}
[data-testid="stTabs"] button[aria-selected="true"]{color:#62dfc5}
[data-testid="stTabs"] [data-baseweb="tab-highlight"]{background:#62dfc5}
[data-testid="stExpander"]{border:1px solid #2a4059;border-radius:12px;background:#101d30}
[data-testid="stSlider"] [role="slider"]{background:#4ee6c5}
.brand{display:flex;align-items:center;gap:12px;padding:12px 2px 8px}
.brand-icon{width:45px;height:45px;border-radius:14px;background:linear-gradient(145deg,#4ee6c5,#278a9a);display:flex;align-items:center;justify-content:center;font-size:27px;font-weight:800;color:#052533;box-shadow:0 7px 25px #30d4b742}
.brand-title{font-family:'Manrope';font-size:22px;letter-spacing:-.055em;font-weight:700;color:#f8fcff}
.brand-sub{font-size:10px;color:#7891ab;letter-spacing:.14em;font-weight:800}
.nav-caption{font-size:10px;color:#617d9b;letter-spacing:.18em;font-weight:800;padding:6px 3px}
.side-foot{border:1px solid #284156;border-radius:13px;background:#12263a;padding:13px;color:#9eb6cc;font-size:12px;line-height:1.6}
.side-dot{display:inline-block;width:7px;height:7px;border-radius:50%;background:#54e5b0;box-shadow:0 0 0 4px #54e5b020;margin-right:8px}
.hero{position:relative;overflow:hidden;background:radial-gradient(ellipse at 92% 12%,#245b604f 0%,transparent 43%),linear-gradient(105deg,#17304a,#102136 75%);padding:33px 38px;border:1px solid #2c5160;border-radius:22px;margin:3px 0 22px;box-shadow:0 15px 40px #00000019}
.hero:after{content:'◈';position:absolute;font-size:205px;line-height:1;right:22px;top:-32px;color:#63d9c6;opacity:.10;font-family:'Manrope';pointer-events:none}
.hero .eyebrow{color:#75f0d8;letter-spacing:.18em;font-size:10px;font-weight:800}
.hero h1{color:#f6fbff;font-size:clamp(29px,3vw,45px);line-height:1.15;margin:11px 0 12px;font-weight:700;max-width:890px}
.hero p{color:#afc2d8;font-size:14px;max-width:760px;margin:0;line-height:1.7}
.kicker{font-size:11px;letter-spacing:.13em;color:#70dac8;font-weight:800;margin:14px 0 7px}
.tile{background:linear-gradient(155deg,#162b40,#101e32);border:1px solid #2d435b;border-radius:17px;padding:21px 17px;min-height:141px}
.tile b{font-family:'Manrope';font-size:27px;color:#f3fcff;display:block;margin:11px 0 5px}
.tile small{color:#9bb2c9;line-height:1.5}
.note{border:1px solid #275858;border-left:4px solid #4de0c3;background:linear-gradient(90deg,#12343a,#14243a);padding:16px 19px;border-radius:12px;color:#b8d4e1;font-size:13px;line-height:1.7}
.context-card{background:#101f32;border:1px solid #2c4259;border-radius:16px;padding:20px 23px;margin:12px 0 20px}
.context-card strong{color:#f4fbff;font-size:15px}
.context-card p{color:#aabbd1;font-size:13px;margin:7px 0 0}
.pill-row{display:flex;gap:9px;flex-wrap:wrap;margin-top:17px}
.pill{border:1px solid #3b6370;background:#1b3b45;color:#87ead6;font-size:11px;font-weight:700;padding:6px 12px;border-radius:100px}
.page-top{display:flex;align-items:center;justify-content:space-between;gap:12px;margin:0 0 8px}
.breadcrumb{font-weight:750;color:#99adc6;font-size:11px;letter-spacing:.12em}
.status{background:#14392f;border:1px solid #2b7660;color:#6ff0b4;border-radius:99px;padding:6px 12px;font-size:10px;letter-spacing:.09em;font-weight:800}
[data-testid="stAlert"]{border-radius:13px}
@media(max-width:900px){.block-container{padding:1rem .8rem}.hero{padding:23px}.hero:after{display:none}}
</style>""", unsafe_allow_html=True)

COLORS = {'FOMO':'#26D6AF','Panic':'#F47E90','Fundamental':'#6B9CFF','Contrarian':'#F0C46E','Strategic':'#AF92F3'}

def fig_line(df, x, y, name, color='#45DDC4'):
    fig=go.Figure()
    fig.add_trace(go.Scatter(x=df[x],y=df[y],mode='lines',line={'color':color,'width':3.5,'shape':'spline'},fill='tozeroy',fillcolor='rgba(69,221,196,.085)',name=name,hovertemplate='%{x}: %{y:,.3f}<extra></extra>'))
    fig.update_layout(template='plotly_dark',height=360,margin=dict(l=5,r=10,t=20,b=10),
                      paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',font={'family':'Be Vietnam Pro','color':'#a9c0d9'},
                      xaxis={'showgrid':False},yaxis={'gridcolor':'#25334B'},
                      showlegend=False,hovermode='x unified')
    return fig

@st.cache_data(show_spinner=False)
def run_cached(count,sessions,seed,share,herd,news,group_counts=None):
    config=Settings(count=count,sessions=sessions,seed=seed,fomo_share=share,herd=herd,news=news,group_counts=group_counts)
    m=StockMarket(config)
    m.run()
    return m.history, m.agent_rows


MAX_SEED = 999999


def prepare_replay_seed():
    config = st.session_state.get('simulation_config')
    if st.session_state['seed_mode'] == 'Dùng seed cố định' and config is not None:
        st.session_state['replay_seed'] = config.seed if config.seed <= MAX_SEED else 0


with st.sidebar:
    st.markdown('<div class="brand"><div class="brand-icon">◈</div><div><div class="brand-title">finmind<span style="color:#50e4c6">.</span></div><div class="brand-sub">LAB 4.0 · RESEARCH STUDIO</div></div></div>',unsafe_allow_html=True)
    st.markdown('<div class="nav-caption">KHÔNG GIAN NGHIÊN CỨU</div>',unsafe_allow_html=True)
    page=st.radio('Điều hướng', ['◫  Mô phỏng thị trường', '⌁  Thí nghiệm đối chứng', '◎  Trò chơi 2/3'], label_visibility='collapsed')
    st.divider()
    st.markdown('<div class="nav-caption">SIMULATION CONTROL</div>',unsafe_allow_html=True)
    seed_mode = st.radio(
        'Cách chọn seed', ['Ngẫu nhiên mỗi lần chạy', 'Dùng seed cố định'],
        key='seed_mode', on_change=prepare_replay_seed,
    )
    with st.form('simulation_controls'):
        input_count = st.slider('Số nhà đầu tư', 20, 1000, 20, 20)
        input_sessions = st.slider('Số phiên giao dịch', 5, 200, 5, 1)
        input_herd = st.slider('Ảnh hưởng đám đông', 0.0, 2.0, 0.0, 0.05)
        input_news = st.slider('Xu hướng tin tức', -1.0, 1.0, 0.0, 0.05)
        input_seed = 0
        if seed_mode == 'Dùng seed cố định':
            if st.session_state.get('replay_seed', 0) > MAX_SEED:
                st.session_state['replay_seed'] = 0
            input_seed = st.number_input(
                'Seed để chạy lại', min_value=0, max_value=MAX_SEED, step=1,
                key='replay_seed',
                help='Nhập seed rồi bấm Chạy mô phỏng. Cùng seed và cấu hình sẽ cho cùng kết quả.',
            )
        else:
            st.caption('Seed mới sẽ được tạo khi bạn bấm Chạy mô phỏng.')
        submitted = st.form_submit_button('Chạy mô phỏng', type='primary', use_container_width=True)
    st.caption('Tỷ trọng 5 nhóm được chọn ngẫu nhiên khi chạy. Tối thiểu 20 nhà đầu tư và 5 phiên.')

if submitted:
    run_seed = int(input_seed)
    if seed_mode == 'Ngẫu nhiên mỗi lần chạy':
        previous_config = st.session_state.get('simulation_config')
        run_seed = secrets.randbelow(MAX_SEED + 1)
        while previous_config is not None and run_seed == previous_config.seed:
            run_seed = secrets.randbelow(MAX_SEED + 1)
    group_counts = random_group_counts(input_count, run_seed)
    requested_config = Settings(
        count=input_count, sessions=input_sessions, seed=run_seed,
        fomo_share=group_counts[0] / input_count, herd=input_herd, news=input_news,
        group_counts=group_counts,
    )
    try:
        requested_config.validate()
    except ValueError:
        st.error('Cần từ 20 đến 1.000 nhà đầu tư và từ 5 đến 200 phiên để chạy mô phỏng.')
        st.stop()
    st.session_state['simulation_config'] = requested_config

config = st.session_state.get('simulation_config')
if config is not None:
    st.sidebar.caption(f'Seed của lượt đã chạy: **{config.seed}**')
if not page.startswith('◎'):
    if config is None:
        st.info('Chỉnh tham số ở thanh bên trái rồi bấm “Chạy mô phỏng” để xem kết quả.')
        st.stop()
    n, sessions, seed = config.count, config.sessions, config.seed
    share, herd, news = config.fomo_share, config.herd, config.news
    try:
        rows, agents = run_cached(n, sessions, seed, share, herd, news, config.group_counts)
        df = pd.DataFrame(rows)
        af = pd.DataFrame(agents)
        stat = metrics(rows)
    except (ImportError, ValueError) as ex:
        st.error(f'Không thể chạy mô phỏng: {ex}')
        st.stop()
    st.caption(
        f'Kết quả đã chạy · {n} nhà đầu tư · {sessions} phiên · '
        f'FOMO {share:.0%} · Ảnh hưởng đám đông {herd:.2f} · '
        f'Tin tức {news:.2f} · Seed {seed}'
    )
    actual_counts = tuple(int((af['type'] == kind).sum()) for kind in TYPES)
    st.caption('Cơ cấu đã chạy · ' + ' · '.join(
        f'{kind} {count} người ({count / n:.1%})'
        for kind, count in zip(TYPES, actual_counts)
    ))
    payload = {
        'model': MODEL_VERSION if config.group_counts is not None else 'finmind-mesa-v3',
        'investor_types': TYPES,
        'settings': asdict(config), 'history': rows,
    }

st.markdown('<div class="page-top"><div class="breadcrumb">FINMIND LAB <span style="color:#516c86">/</span> RESEARCH WORKSPACE</div><div class="status">● MODEL ONLINE</div></div>', unsafe_allow_html=True)

if page.startswith('◫'):
    st.markdown('''<div class="hero"><div class="eyebrow">BEHAVIORAL FINANCE · MULTI-AGENT MARKET</div>
    <h1>Thị trường vận động<br>bởi con người.</h1><p>Khám phá cơ chế hình thành giá từ quyết định của các nhà đầu tư với kỳ vọng khác nhau. Theo dõi hành vi đám đông trong từng phiên mô phỏng.</p><div class="pill-row"><span class="pill">● LIVE SIMULATION</span><span class="pill">MESA ENGINE</span><span class="pill">BEHAVIORAL FINANCE</span></div></div>''', unsafe_allow_html=True)
    c1,c2,c3,c4=st.columns(4)
    c1.metric('GIÁ CUỐI MÔ PHỎNG',f"{stat['end_price']:,.2f}",f"{stat['total_return']:+.2f}%")
    c2.metric('SỐ TÁC NHÂN',n)
    c3.metric('DRAWDOWN LỚN NHẤT',f"{stat['max_drawdown']:.2f}%")
    c4.metric('DAO ĐỘNG / PHIÊN',f"{stat['daily_vol']:.2f}%")
    left,right=st.columns([1.8,1])
    with left:
        st.subheader('Biến động giá cổ phiếu mô phỏng')
        st.plotly_chart(fig_line(df,'session','price','Market price'),use_container_width=True)
    with right:
        st.subheader('Cơ cấu nhà đầu tư')
        counts=af['type'].value_counts().reindex(TYPES,fill_value=0)
        f=go.Figure(go.Pie(labels=counts.index,values=counts.values,hole=.67,marker={'colors':[COLORS[x] for x in counts.index]},textinfo='percent',sort=False))
        f.update_layout(template='plotly_dark',height=360,paper_bgcolor='rgba(0,0,0,0)',margin=dict(l=0,r=0,t=10,b=0),legend={'orientation':'h','y':-.04},font={'family':'Be Vietnam Pro','color':'#a9c0d9'})
        st.plotly_chart(f,use_container_width=True)
    st.download_button(
        'Tải kết quả và cấu hình JSON',
        json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2).encode('utf-8'),
        'mesa_simulation.json', 'application/json',
    )
    st.subheader('Áp lực thị trường qua từng phiên')
    f=go.Figure()
    for key,color in [('buy','#36D6AD'),('sell','#F47E90'),('hold','#617A9A')]:
        f.add_trace(go.Bar(x=df.session,y=df[key],name=key.upper(),marker_color=color))
    f.update_layout(barmode='stack',template='plotly_dark',height=270,paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',font={'family':'Be Vietnam Pro','color':'#a9c0d9'},margin=dict(l=0,r=0,t=0,b=0),xaxis={'showgrid':False},yaxis={'gridcolor':'#25334B'})
    st.plotly_chart(f,use_container_width=True)
    st.markdown('<div class="note">Chỉ số và biểu đồ đều do các tác nhân Mesa sinh ra. Đây là thí nghiệm giả lập; giá không phải dữ liệu chứng khoán thật và không dùng để dự báo hay ra quyết định đầu tư.</div>',unsafe_allow_html=True)


    with st.expander('Nhà đầu tư và dữ liệu tác nhân'):
        st.subheader('5 chiến lược nhà đầu tư')
        cols=st.columns(5)
        desc={'FOMO':'Mua theo xu hướng tăng','Panic':'Nhạy cảm với đà giảm','Fundamental':'So sánh giá và giá trị','Contrarian':'Ưa giao dịch ngược chiều','Strategic':'Dự đoán phản ứng số đông'}
        for c,kind in zip(cols,TYPES):
            with c:
                st.markdown(f'<div class="tile"><small>{kind.upper()}</small><b style="color:{COLORS[kind]}">{len(af[af.type==kind])} agents</b><small>{desc[kind]}</small></div>',unsafe_allow_html=True)
        st.subheader('Dữ liệu tác nhân cuối kỳ')
        st.dataframe(af.rename(columns={'id':'Mã','type':'Nhóm','cash':'Tiền mặt','shares':'Cổ phiếu','equity':'Tổng tài sản','last_action':'Quyết định cuối'}),height=380,use_container_width=True,hide_index=True)
        st.download_button('⬇ Xuất danh sách tác nhân',af.to_csv(index=False).encode('utf-8-sig'),'agents.csv','text/csv')

    with st.expander('Cơ chế mô hình Mesa'):
        st.latex(r's_i(t) = f_i(\Delta P_t,\ \text{tin tức},\ \text{định giá},\ \text{tâm lý}) + \epsilon_i')
        st.latex(r'a_i(t)=\begin{cases}\mathrm{BUY}&s_i>\tau_i\\ \mathrm{SELL}&s_i<-\tau_i\\ \mathrm{HOLD}&|s_i|\leq\tau_i\end{cases}')
        st.latex(r'r_{t+1}=\operatorname{clip}\left(0.038\frac{B_t-S_t}{N}+0.007\,n_t+\eta_t,\,-0.08,\,0.08\right)')
        st.caption('Đây là mô hình tạo giá rút gọn theo áp lực lệnh, không phải hệ thống khớp lệnh của sở giao dịch. Lệnh được thực thi với giá cập nhật để đơn giản hóa. Không mô phỏng đối tác khớp lệnh, phí và độ trễ.')


elif page.startswith('◎'):
    st.markdown('''<div class="hero"><div class="eyebrow">GAME THEORY · BEAUTY CONTEST</div><h1>Bạn có đọc được<br>suy nghĩ đám đông?</h1><p>Trải nghiệm Beauty Contest: chọn số nguyên từ 0 đến 100, so tài với các đối thủ AI và quan sát cơ chế suy luận chiến lược.</p><div class="pill-row"><span class="pill">GAME THEORY</span><span class="pill">2/3 AVERAGE</span><span class="pill">NASH EQUILIBRIUM</span></div></div>''',unsafe_allow_html=True)
    mode = st.radio('Chế độ chơi', ['Với đối thủ AI', 'Blockchain · Commit–Reveal'], horizontal=True)
    if mode == 'Blockchain · Commit–Reveal':
        from blockchain.dashboard import render_game
        render_game()
    else:
        left,right=st.columns([1.1,1])
        with left:
            st.subheader('Bàn chơi tương tác')
            my_guess=st.number_input('Số bạn chọn',0,100,30,1)
            bots=st.slider('Số đối thủ AI',4,49,19)
            bot_seed=st.number_input('Seed đối thủ',0,100000,12)
            rng=random.Random(bot_seed)
            bot_guesses=[max(0,min(100,round(50*(2/3)**rng.choice([0,1,1,2,2,3,4])+rng.gauss(0,7)))) for _ in range(bots)]
            game=score_game([my_guess]+bot_guesses)
            x,y,z=st.columns(3)
            x.metric('TRUNG BÌNH',f"{game['average']:.2f}")
            y.metric('MỤC TIÊU 2/3',f"{game['target']:.2f}")
            z.metric('ĐỘ LỆCH CỦA BẠN',f"{game['gaps'][0]:.2f}")
            if 0 in game['winners']:
                st.success('🏆 Bạn chiến thắng!' if len(game['winners'])==1 else '🏆 Bạn đồng chiến thắng!')
            else:
                st.info(f"Người thắng chọn {([my_guess]+bot_guesses)[game['winners'][0]]}.")
            st.caption('Đối thủ được tạo theo các cấp độ suy luận, có nhiễu ngẫu nhiên; đây là mô phỏng hành vi, không phải kết quả khảo sát người thật.')
        with right:
            st.subheader('Phân bố lựa chọn')
            fig=go.Figure()
            fig.add_trace(go.Histogram(x=bot_guesses,xbins=dict(start=0,end=101,size=5),marker_color='#5C85CE',name='Đối thủ'))
            fig.add_vline(x=game['target'],line_dash='dash',line_color='#47E2C0',annotation_text='Mục tiêu')
            fig.add_vline(x=my_guess,line_color='#F0C46E',annotation_text='Bạn')
            fig.update_layout(template='plotly_dark',height=330,paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',font={'family':'Be Vietnam Pro','color':'#a9c0d9'},margin=dict(l=5,r=5,t=15,b=5),xaxis_title='Số được chọn',yaxis_title='Số người')
            st.plotly_chart(fig,use_container_width=True)
        st.subheader('Suy luận lặp và cân bằng Nash')
        levels=reasoning_levels()
        st.dataframe(pd.DataFrame({'Bậc suy luận':list(range(len(levels))),'Giá trị dự đoán':levels}),hide_index=True,use_container_width=True)
        st.markdown('<div class="note">Nếu tất cả đều lý trí hoàn toàn và điều đó là hiểu biết chung, cân bằng Nash của trò chơi 2/3 này là chọn 0. Thị trường chứng khoán có mục tiêu khác trò chơi nên không áp dụng trực tiếp kết quả “0” cho giá cổ phiếu.</div>',unsafe_allow_html=True)


elif page.startswith('⌁'):
    st.markdown('''<div class="hero"><div class="eyebrow">CONTROLLED EXPERIMENTS</div><h1>Thay đổi tâm lý.<br>Đo lường tác động.</h1><p>Thiết kế thí nghiệm có kiểm soát và đặt hai kịch bản cạnh nhau. Điều chỉnh tỷ lệ FOMO để nghiên cứu biến động giá.</p><div class="pill-row"><span class="pill">A/B EXPERIMENT</span><span class="pill">CONTROLLED SEED</span><span class="pill">CSV EXPORT</span></div></div>''',unsafe_allow_html=True)
    c1,c2=st.columns(2)
    with c1: low=st.slider('Kịch bản A: FOMO (%)',0,100,10,5)/100
    with c2: high=st.slider('Kịch bản B: FOMO (%)',0,100,70,5)/100
    if low==high: st.warning('Chọn hai tỷ lệ khác nhau để thấy tác động.')
    a_counts = random_group_counts(n, seed, fomo_share=low)
    b_counts = random_group_counts(n, seed, fomo_share=high)
    a,_=run_cached(n,sessions,seed,low,herd,news,a_counts)
    b,_=run_cached(n,sessions,seed,high,herd,news,b_counts)
    st.caption('A/B dùng chung seed và tỷ trọng nền giữa Panic, Fundamental, Contrarian, Strategic; số người được làm tròn theo quy mô thị trường.')
    st.dataframe(pd.DataFrame({
        'Nhóm': TYPES, 'Số người A': a_counts, 'Số người B': b_counts,
    }), hide_index=True, use_container_width=True)
    dfa,dfb=pd.DataFrame(a),pd.DataFrame(b)
    f=go.Figure()
    for d,name,color in [(dfa,f'A · {low:.0%} FOMO','#53A8FA'),(dfb,f'B · {high:.0%} FOMO','#52DDB6')]:
        f.add_trace(go.Scatter(x=d.session,y=d.price,name=name,mode='lines',line={'width':3,'color':color}))
    f.update_layout(template='plotly_dark',height=410,paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',font={'family':'Be Vietnam Pro','color':'#a9c0d9'},xaxis={'showgrid':False},yaxis={'gridcolor':'#25334B'},margin=dict(l=0,r=0,t=10,b=0))
    st.plotly_chart(f,use_container_width=True)
    summary=pd.DataFrame([{'Kịch bản':'A','FOMO':f'{low:.0%}',**metrics(a)}, {'Kịch bản':'B','FOMO':f'{high:.0%}',**metrics(b)}])
    st.dataframe(summary,hide_index=True,use_container_width=True)
    st.download_button('⬇ Tải dữ liệu so sánh', pd.concat([dfa.assign(scenario='A'),dfb.assign(scenario='B')]).to_csv(index=False).encode('utf-8-sig'),'experiment.csv','text/csv')
    st.markdown('<div class="note">Để kết luận có tính thống kê, cần lặp lại thí nghiệm với nhiều seed và báo cáo trung bình/khoảng tin cậy. Một cặp đường giá không chứng minh quan hệ nhân quả tổng quát.</div>',unsafe_allow_html=True)


    st.divider()
    st.subheader('Lưu và kiểm chứng trên blockchain')
    selected_scenario = st.selectbox('Kịch bản ghi lên blockchain', ['A', 'B'])
    selected_share = low if selected_scenario == 'A' else high
    selected_history = a if selected_scenario == 'A' else b
    selected_counts = a_counts if selected_scenario == 'A' else b_counts
    selected_config = replace(config, fomo_share=selected_share, group_counts=selected_counts)
    experiment_payload = {
        'model': MODEL_VERSION, 'investor_types': TYPES,
        'settings': asdict(selected_config), 'history': selected_history,
    }
    st.caption(f'Kịch bản {selected_scenario} · FOMO {selected_share:.0%} · Seed {int(seed)}')
    from blockchain.dashboard import render_experiment
    render_experiment(experiment_payload)

st.divider()
st.caption('FINMIND LAB 4.0  ·  Mesa + Streamlit + Ethereum Sepolia + Solidity  ·  Mô phỏng giáo dục và ETH thử nghiệm.')
