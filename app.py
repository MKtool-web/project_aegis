import streamlit as st
import pandas as pd
import yfinance as yf
import time
import requests
import altair as alt 
import ta
import pytz 
from streamlit_gsheets import GSheetsConnection
from datetime import datetime, timedelta
from aegis_theme import (
    inject_aegis_theme,
    render_login_3d_banner,
    render_aegis_3d_hero,
    style_altair_dark,
)

# ==========================================
# 0. 기본 설정 & 보안 (Security)
# ==========================================
st.set_page_config(page_title="Project Aegis V26.5", page_icon="🛡️", layout="wide")
inject_aegis_theme()

# 🔒 로그인 시스템
def check_password():
    if "authenticated" not in st.session_state: st.session_state["authenticated"] = False
    if "APP_PASSWORD" not in st.secrets:
        st.warning("⚠️ 'secrets.toml'에 'APP_PASSWORD'가 설정되지 않았습니다."); return
    if not st.session_state["authenticated"]:
        _, mid_col, _ = st.columns([1.15, 1.5, 1.15])
        with mid_col:
            render_login_3d_banner()
            st.markdown('<div class="aegis-login-caption">Authorized Operator Access Only</div>', unsafe_allow_html=True)
            user_input = st.text_input("🔑 접속 암호를 입력하세요:", type="password")
            if st.button("로그인", type="primary", use_container_width=True):
                if user_input == st.secrets["APP_PASSWORD"]:
                    st.session_state["authenticated"] = True; st.rerun()
                else: st.error("암호가 틀렸습니다.")
        st.stop()

check_password()
conn = st.connection("gsheets", type=GSheetsConnection)
SHEET_URL = "https://docs.google.com/spreadsheets/d/19EidY2HZI2sHzvuchXX5sKfugHLtEG0QY1Iq61kzmbU/edit?gid=0#gid=0"
SPREAD_BT = 0.009   # 백테스트용 환전 스프레드 (봇의 SPREAD_RATE와 동일)

def send_test_message():
    try:
        token = st.secrets["TELEGRAM_TOKEN"]
        chat_id = st.secrets["TELEGRAM_CHAT_ID"]
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        requests.post(url, data={"chat_id": chat_id, "text": "🔔 [Aegis] 정상 작동 중입니다."})
        st.sidebar.success("✅ 전송 성공!")
    except: st.sidebar.error("⚠️ Secrets 설정을 확인하세요.")

# ==========================================
# 1. 데이터 엔진 & AI 분석
# ==========================================
@st.cache_data(ttl=300) 
def get_current_price(ticker):
    try:
        hist = yf.Ticker(ticker).history(period="5d")
        if hist.empty: return 0.0
        s = hist['Close'].dropna()
        if s.empty: return 0.0
        v = float(s.iloc[-1])
        return v if v > 0 else 0.0
    except: return 0.0

@st.cache_data(ttl=300)
def get_usd_krw():
    max_retries = 3
    for attempt in range(max_retries):
        try: 
            df = yf.Ticker("KRW=X").history(period="5d")
            if df.empty: raise ValueError
            s = df['Close'].dropna()
            if s.empty: raise ValueError
            v = float(s.iloc[-1])
            if v <= 0: raise ValueError
            return v
        except:
            if attempt < max_retries - 1:
                time.sleep(1.0) 
                continue
            else:
                st.warning("⚠️ 실시간 환율을 못 불러왔습니다. 잠시 후 새로고침 해주세요. (임시 1450원 적용 중)")
                # 1450을 캐시에 굳히지 않도록, 예외를 던져 캐시 저장 자체를 막음
                raise RuntimeError("FX fetch failed")

@st.cache_data(ttl=300)
def get_market_analysis(ticker):
    try:
        df = yf.Ticker(ticker).history(period="2mo")
        if len(df) < 14: return 0, 0, pd.DataFrame()
        df['RSI'] = ta.momentum.RSIIndicator(df['Close'], window=14).rsi()
        px = df['Close'].dropna()
        rs = df['RSI'].dropna()
        if px.empty: return 0, 0, pd.DataFrame()
        return float(px.iloc[-1]), (float(rs.iloc[-1]) if not rs.empty else 50.0), df
    except: return 0, 0, pd.DataFrame()

@st.cache_data(ttl=300)
def get_vix_data():
    try:
        df = yf.Ticker("^VIX").history(period="2mo")
        if df.empty: return 0, pd.DataFrame()
        s = df['Close'].dropna()
        if s.empty: return 0, pd.DataFrame()
        return float(s.iloc[-1]), df
    except: return 0, pd.DataFrame()

def get_ai_target_ratios(vix, q_rsi, s_rsi):
    mode = "Normal"; t_qqqm = 45; t_spym = 30; t_sgov = 25; t_qld = 0
    if vix > 30 or (q_rsi < 30 and vix >= 18) or (s_rsi < 30 and vix >= 18):
        mode = "Fear (Tactical Strike)"; t_qqqm = 35; t_spym = 25; t_sgov = 20; t_qld = 20
    elif q_rsi > 70 or s_rsi > 70:
        mode = "Greed (Profit Take)"; t_qqqm = 32; t_spym = 28; t_sgov = 40; t_qld = 0
    return t_qqqm, t_spym, t_sgov, t_qld, mode

def calculate_wallet_balance_detail(df_stock, df_cash):
    krw_deposit = 0; krw_withdrawn = 0; krw_used_for_usd = 0; krw_gained_from_usd = 0
    usd_gained = 0; usd_sold = 0
    
    if not df_cash.empty:
        for col in ['Amount_KRW', 'Amount_USD']:
            if col in df_cash.columns: df_cash[col] = pd.to_numeric(df_cash[col].astype(str).str.replace(',',''), errors='coerce').fillna(0)
            
        krw_deposit = df_cash[df_cash['Type'] == 'Deposit']['Amount_KRW'].sum()
        krw_withdrawn = df_cash[df_cash['Type'] == 'Withdraw']['Amount_KRW'].sum()
        ex_to_usd = df_cash[df_cash['Type'] == 'Exchange']
        krw_used_for_usd = ex_to_usd['Amount_KRW'].sum()
        usd_gained = ex_to_usd['Amount_USD'].sum()
        ex_to_krw = df_cash[df_cash['Type'] == 'Exchange_USD_to_KRW']
        krw_gained_from_usd = ex_to_krw['Amount_KRW'].sum()
        usd_sold = ex_to_krw['Amount_USD'].sum()

    usd_spent = 0; usd_earned_stock = 0; stock_details = []
    if not df_stock.empty:
        for col in ['Qty', 'Price', 'Fee']:
            if col in df_stock.columns: df_stock[col] = pd.to_numeric(df_stock[col].astype(str).str.replace(',',''), errors='coerce').fillna(0)
        buys = df_stock[df_stock['Action'] == 'BUY']
        for _, row in buys.iterrows():
            cost = (row['Qty'] * row['Price']) + row['Fee']
            usd_spent += cost
            stock_details.append(f"[-] 매수 {row['Ticker']}: ${cost:.2f}")
        sells = df_stock[df_stock['Action'] == 'SELL']
        for _, row in sells.iterrows():
            revenue = (row['Qty'] * row['Price']) - row['Fee']
            usd_earned_stock += revenue
            stock_details.append(f"[+] 매도 {row['Ticker']}: ${revenue:.2f}")
        divs = df_stock[df_stock['Action'] == 'DIVIDEND']
        for _, row in divs.iterrows():
            revenue = row['Price'] - row['Fee']
            usd_earned_stock += revenue
            stock_details.append(f"[+] 배당 {row['Ticker']}: ${revenue:.2f}")

    final_krw = (krw_deposit + krw_gained_from_usd) - (krw_used_for_usd + krw_withdrawn)
    final_usd = (usd_gained + usd_earned_stock) - (usd_spent + usd_sold)
    net_principal = krw_deposit - krw_withdrawn

    return {'KRW': final_krw, 'USD': final_usd, 'Net_Principal': net_principal,
            'Detail_USD_In': usd_gained, 'Detail_USD_Out': usd_spent, 'Stock_Log': stock_details}

def calculate_my_avg_exchange_rate(df_cash, df_stock):
    has_stock = False
    if not df_stock.empty:
        df_stock['Qty'] = pd.to_numeric(df_stock['Qty'].astype(str).str.replace(',', ''), errors='coerce').fillna(0)
        total_buy = df_stock[df_stock['Action'] == 'BUY']['Qty'].sum()
        total_sell = df_stock[df_stock['Action'] == 'SELL']['Qty'].sum()
        if (total_buy - total_sell) > 0.001: has_stock = True

    if df_cash.empty: return 1450.0
    df = df_cash.copy()
    if 'Date' in df.columns:
        df['Date'] = pd.to_datetime(df['Date'])
        df = df.sort_values('Date')
    
    total_usd_held = 0.0
    total_krw_spent = 0.0
    last_valid_rate = 1450.0 
    
    for _, row in df.iterrows():
        try:
            amt_krw = float(str(row['Amount_KRW']).replace(',', ''))
            amt_usd = float(str(row['Amount_USD']).replace(',', ''))
        except: continue
            
        if row['Type'] == 'Exchange': 
            total_usd_held += amt_usd
            total_krw_spent += amt_krw
            if total_usd_held > 0: last_valid_rate = total_krw_spent / total_usd_held
            
        elif row['Type'] == 'Exchange_USD_to_KRW': 
            if total_usd_held > 0:
                current_avg = total_krw_spent / total_usd_held
                sell_usd = min(amt_usd, total_usd_held) 
                total_usd_held -= sell_usd
                total_krw_spent -= (sell_usd * current_avg)
            
            if total_usd_held <= 0.1: 
                total_usd_held = 0
                total_krw_spent = 0

    if total_usd_held > 0: return total_krw_spent / total_usd_held
    if has_stock: return last_valid_rate 
    return 1450.0 

def calculate_tax_guard(df_stock):
    if df_stock.empty: return {'realized_profit': 0, 'tax_estimated': 0, 'log': [], 'remaining_allowance': 2500000}
    df = df_stock.copy(); df['Date'] = pd.to_datetime(df['Date'])
    # 추가: 같은 날짜면 BUY(매수)를 먼저 처리하도록 정렬 (원가 꼬임 방지)
    df['_order'] = df['Action'].apply(lambda x: 0 if x == 'BUY' else 1)
    df = df.sort_values(by=['Date', '_order'])
    # 추가: 시트에서 온 값을 안전하게 숫자로 변환 (쉼표 제거 + 빈값 처리)
    for col in ['Qty', 'Price', 'Fee', 'Exchange_Rate']:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col].astype(str).str.replace(',', ''), errors='coerce').fillna(0)
    # 추가: 환율이 0인 매수 기록은 세금 계산에서 제외 (거짓 폭탄 방지)
    df = df[~((df['Action'] == 'BUY') & (df['Exchange_Rate'] <= 0))]
    kst = pytz.timezone('Asia/Seoul')
    holdings = {}; current_year = datetime.now(kst).year; realized_profit_krw = 0; tax_log = []
    for _, row in df.iterrows():
        ticker = row['Ticker']; qty = row['Qty']; price = row['Price']; fee = row['Fee']; rate = row['Exchange_Rate']
        if ticker not in holdings: holdings[ticker] = {'qty': 0, 'total_cost_krw': 0}
        if row['Action'] == 'BUY':
            cost_krw = (qty * price * rate) + (fee * rate)
            holdings[ticker]['qty'] += qty; holdings[ticker]['total_cost_krw'] += cost_krw
        elif row['Action'] == 'SELL':
            if holdings[ticker]['qty'] > 0:
                avg_buy_price_krw = holdings[ticker]['total_cost_krw'] / holdings[ticker]['qty']
                sell_revenue_krw = (qty * price * rate) - (fee * rate)
                buy_cost_krw = avg_buy_price_krw * qty
                profit = sell_revenue_krw - buy_cost_krw
                holdings[ticker]['qty'] -= qty; holdings[ticker]['total_cost_krw'] -= buy_cost_krw
                if row['Date'].year == current_year:
                    realized_profit_krw += profit; tax_log.append(f"{row['Date'].strftime('%Y-%m-%d')} {ticker} 매도: {int(profit):,}원 (수익)")
    return {'realized_profit': realized_profit_krw, 'tax_estimated': max(0, realized_profit_krw - 2500000) * 0.22, 
            'remaining_allowance': max(0, 2500000 - realized_profit_krw), 'log': tax_log}

def calculate_tax_loss_harvest(df_stock, krw_rate, realized_profit):
    # 보유 종목별 '미실현 손익(원화)'을 계산해서, 절세용 손실 수확 후보를 찾는다
    result = {'candidates': [], 'total_loss': 0, 'over_threshold': 0, 'tax_saveable': 0}
    if df_stock.empty:
        return result

    df = df_stock.copy()
    df['Date'] = pd.to_datetime(df['Date'])
    # 추가: 같은 날짜면 BUY(매수)를 먼저 처리하도록 정렬 (원가 꼬임 방지)
    df['_order'] = df['Action'].apply(lambda x: 0 if x == 'BUY' else 1)
    df = df.sort_values(by=['Date', '_order'])
    for col in ['Qty', 'Price', 'Fee', 'Exchange_Rate']:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col].astype(str).str.replace(',', ''), errors='coerce').fillna(0)
    # 세금 계산과 동일하게, 환율 0짜리 매수는 제외 (거짓 원가 방지)
    df = df[~((df['Action'] == 'BUY') & (df['Exchange_Rate'] <= 0))]

    # 종목별로 '지금 남아있는 주식의 원화 매입원가'를 추적
    holdings = {}
    for _, row in df.iterrows():
        t = row['Ticker']
        if t not in holdings: holdings[t] = {'qty': 0, 'cost_krw': 0}
        if row['Action'] == 'BUY':
            holdings[t]['qty'] += row['Qty']
            holdings[t]['cost_krw'] += (row['Qty'] * row['Price'] * row['Exchange_Rate']) + (row['Fee'] * row['Exchange_Rate'])
        elif row['Action'] == 'SELL':
            if holdings[t]['qty'] > 0:
                avg = holdings[t]['cost_krw'] / holdings[t]['qty']
                holdings[t]['qty'] -= row['Qty']
                holdings[t]['cost_krw'] -= avg * row['Qty']

    # 지금 들고 있는 종목 중 '평가손실'인 것만 추려냄
    for t, h in holdings.items():
        if h['qty'] > 0.0001:
            cur_price = get_current_price(t)
            if cur_price == 0: continue
            cur_val_krw = cur_price * krw_rate * h['qty']   # 지금 팔면 받는 원화
            pl = cur_val_krw - h['cost_krw']                # 미실현 손익
            if pl < 0:
                result['candidates'].append({'ticker': t, 'qty': h['qty'], 'loss': pl})
                result['total_loss'] += pl

    over = max(0, realized_profit - 2500000)                # 비과세 한도 초과분
    result['over_threshold'] = over
    offsettable = min(abs(result['total_loss']), over)      # 손실로 메울 수 있는 만큼만
    result['tax_saveable'] = offsettable * 0.22
    return result

def calculate_dividend_analytics(df_stock):
    if df_stock.empty: return pd.DataFrame(), 0.0
    df_div = df_stock[df_stock['Action'] == 'DIVIDEND'].copy()
    if df_div.empty: return pd.DataFrame(), 0.0
    df_div['Net_Dividend'] = df_div['Price'] - df_div['Fee']
    df_div['Date'] = pd.to_datetime(df_div['Date'])
    df_div['Month'] = df_div['Date'].dt.strftime('%Y-%m')
    monthly_div = df_div.groupby('Month')['Net_Dividend'].sum().reset_index()
    total_div = df_div['Net_Dividend'].sum()
    return monthly_div, total_div

def log_cash_flow(date, type_, krw, usd, rate):
    try:
        df = conn.read(spreadsheet=SHEET_URL, worksheet="CashFlow", ttl=0)
        if 'Type' not in df.columns: df = pd.DataFrame(columns=["Date", "Type", "Amount_KRW", "Amount_USD", "Ex_Rate"])
        date_str = date.strftime("%Y-%m-%d")
        new_row = pd.DataFrame([{"Date": date_str, "Type": type_, "Amount_KRW": krw, "Amount_USD": usd, "Ex_Rate": rate}])
        conn.update(spreadsheet=SHEET_URL, worksheet="CashFlow", data=pd.concat([df, new_row], ignore_index=True))
    except: st.error("CashFlow 오류")

def log_stock_trade(date, ticker, action, qty, price, rate, fee):
    try:
        sheet_name = "Sheet1"
        try: conn.read(spreadsheet=SHEET_URL, worksheet="Sheet1", ttl=0, usecols=[0])
        except: sheet_name = "시트1"
        df = conn.read(spreadsheet=SHEET_URL, worksheet=sheet_name, ttl=0)
        date_str = date.strftime("%Y-%m-%d")
        new_row = pd.DataFrame([{"Date": date_str, "Ticker": ticker, "Action": action, "Qty": qty, "Price": price, "Exchange_Rate": rate, "Fee": fee}])
        conn.update(spreadsheet=SHEET_URL, worksheet=sheet_name, data=pd.concat([df, new_row], ignore_index=True))
    except: st.error("시트 오류")

def delete_data_by_date(target_date_str):
    try:
        sheet_name = "Sheet1"
        try: conn.read(spreadsheet=SHEET_URL, worksheet="Sheet1", ttl=0, usecols=[0])
        except: sheet_name = "시트1"
        df_s = conn.read(spreadsheet=SHEET_URL, worksheet=sheet_name, ttl=0)
        if not df_s.empty and 'Date' in df_s.columns:
            df_s['Date'] = df_s['Date'].astype(str); df_s = df_s[df_s['Date'] != target_date_str]
            conn.update(spreadsheet=SHEET_URL, worksheet=sheet_name, data=df_s)
        df_c = conn.read(spreadsheet=SHEET_URL, worksheet="CashFlow", ttl=0)
        if not df_c.empty and 'Date' in df_c.columns:
            df_c['Date'] = df_c['Date'].astype(str); df_c = df_c[df_c['Date'] != target_date_str]
            conn.update(spreadsheet=SHEET_URL, worksheet="CashFlow", data=df_c)
        return True
    except: return False

def calculate_history(df_stock, df_cash):
    if df_stock.empty and df_cash.empty: return pd.DataFrame()
    dates = []
    if not df_stock.empty and 'Date' in df_stock.columns: dates.append(pd.to_datetime(df_stock['Date']).min())
    if not df_cash.empty and 'Date' in df_cash.columns: dates.append(pd.to_datetime(df_cash['Date']).min())
    if not dates: return pd.DataFrame()
    start_date = min(dates); end_date = datetime.today(); date_range = pd.date_range(start=start_date, end=end_date)
    history = []; cum_cash_krw = 0; cum_cash_usd = 0; cum_invested_krw = 0; cum_stock_qty = {'SGOV':0, 'SPYM':0, 'QQQM':0, 'QLD':0, 'GMMF':0}
    df_s = df_stock.copy()
    if not df_s.empty:
        df_s['Date'] = pd.to_datetime(df_s['Date'])
        for col in ['Qty', 'Price', 'Fee']: df_s[col] = pd.to_numeric(df_s[col], errors='coerce').fillna(0)
    df_c = df_cash.copy()
    if not df_c.empty:
        df_c['Date'] = pd.to_datetime(df_c['Date'])
        for col in ['Amount_KRW', 'Amount_USD']: df_c[col] = pd.to_numeric(df_c[col], errors='coerce').fillna(0)
    for d in date_range:
        if not df_c.empty:
            day_cash = df_c[df_c['Date'] == d]
            for _, row in day_cash.iterrows():
                if row['Type'] == 'Deposit': cum_cash_krw += row['Amount_KRW']; cum_invested_krw += row['Amount_KRW']
                elif row['Type'] == 'Withdraw': cum_cash_krw -= row['Amount_KRW']; cum_invested_krw -= row['Amount_KRW']
                elif row['Type'] == 'Exchange': cum_cash_krw -= row['Amount_KRW']; cum_cash_usd += row['Amount_USD']
                elif row['Type'] == 'Exchange_USD_to_KRW': cum_cash_krw += row['Amount_KRW']; cum_cash_usd -= row['Amount_USD']
        if not df_s.empty:
            day_stock = df_s[df_s['Date'] == d]
            for _, row in day_stock.iterrows():
                cost = (row['Qty'] * row['Price']) + row['Fee']
                if row['Action'] == 'BUY': cum_cash_usd -= cost; cum_stock_qty[row['Ticker']] += row['Qty']
                elif row['Action'] == 'SELL': net_gain = (row['Qty'] * row['Price']) - row['Fee']; cum_cash_usd += net_gain; cum_stock_qty[row['Ticker']] -= row['Qty']
                elif row['Action'] == 'DIVIDEND': net_div = row['Price'] - row['Fee']; cum_cash_usd += net_div
        history.append({"Date": d, "Total_Invested": cum_invested_krw, "Cash_KRW": cum_cash_krw, "Cash_USD": cum_cash_usd, 
                        "Stock_SGOV": cum_stock_qty.get('SGOV',0), "Stock_QQQM": cum_stock_qty.get('QQQM',0), "Stock_SPYM": cum_stock_qty.get('SPYM',0), "Stock_QLD": cum_stock_qty.get('QLD',0), "Stock_GMMF": cum_stock_qty.get('GMMF',0)})
    return pd.DataFrame(history)

# 🔥 [방안 C 적용] 최신 V26.5 마스터 스코어 
def calculate_aegis_master_score(ticker, current_price, rsi, vix, ma200, curr_rate, my_avg_rate, krw_ma60, dxy_curr, dxy_ma20, target_weight, current_weight, my_krw, sim_day=None, dry_powder_krw=None, fx_exposure=1.0):
    score = 0.0
    
    score_A = 0
    if rsi < 50:
        if vix >= 18: 
            score_A += (50 - rsi) * 1.5
        else:
            pass 

    if vix > 20: score_A += (vix - 20) * 1.0
    if current_price < ma200: score_A += 20
    score += min(score_A, 60)
    
    score_B = 0
    gap = target_weight - current_weight
    if gap > 5.0:  
        score_B += (gap - 5.0) * 2.5
    score += min(score_B, 30)
    
    score_C = 0
    kst = pytz.timezone('Asia/Seoul')
    today = sim_day if sim_day is not None else datetime.now(kst).day
    days_passed = (today - 5) if today >= 5 else (today + 30 - 5)
    
    fuel = my_krw if dry_powder_krw is None else dry_powder_krw
    if fuel >= 100000:
        rate_per_day = 0.8 + min(1.0, (fuel - 100000) / 500000) * 1.0
        score_C = days_passed * rate_per_day
    score += min(score_C, 50)
    
    score_D = 0
    blended_base_rate = (my_avg_rate * 0.15) + (krw_ma60 * 0.85)

    if curr_rate > blended_base_rate:
        score_D += (curr_rate - blended_base_rate) * 0.5

    if dxy_curr > dxy_ma20:
        score_D = score_D * 0.5

    score -= min(score_D, 50) * fx_exposure

    # 🔥 Score F: 저환율 보너스 (상한 15점)
    score_F = 0
    if curr_rate < blended_base_rate:
        score_F = min((blended_base_rate - curr_rate) * 0.25, 15)
    score += score_F * fx_exposure

    # 🔥 Score E: 과열 페널티 (비싼 장에서 줍줍 방지)
    # RSI가 낮은 폭락장에서는 0이라, 공포매수는 그대로 살아있음
    score_E = 0
    if rsi > 55:
        score_E += (rsi - 55) * 1.2          # 예: RSI 70 → (70-55)*1.2 = 18점 차감
    if current_price > ma200 * 1.10:          # 현재가가 200일선보다 10% 이상 위
        score_E += 15
    score -= score_E

    return score


# ==========================================
# 🧪 백테스트 엔진
# ==========================================
@st.cache_data(ttl=3600, show_spinner=False)
def bt_load(proxy, start, end):
    def _c(t):
        s = yf.Ticker(t).history(start=start, end=end)['Close']
        s.index = pd.to_datetime(s.index).tz_localize(None).normalize()
        return s[~s.index.duplicated(keep='last')]
    df = pd.DataFrame({'P': _c(proxy), 'VIX': _c('^VIX'),
                       'FX': _c('KRW=X'), 'DXY': _c('DX-Y.NYB')}).ffill().dropna()
    df['RSI'] = ta.momentum.RSIIndicator(df['P'], window=14).rsi()
    df['MA200'] = df['P'].rolling(200, min_periods=60).mean()
    df['FX_MA60'] = df['FX'].rolling(60, min_periods=20).mean()
    df['DXY_MA20'] = df['DXY'].rolling(20, min_periods=5).mean()
    return df.dropna()

def bt_parse_schedule(text):
    sched = {}
    for line in text.strip().splitlines():
        line = line.strip()
        if not line or line.startswith('#'): continue
        try:
            ym, amt = line.split('=')
            sched[ym.strip()] = float(amt.strip().replace(',', ''))
        except: continue
    return sched

def bt_run(df, sched, threshold, spread, target_w, panic_dd=0.20):
    inject = {}
    for ym, amt in sched.items():
        if amt <= 0: continue
        try: t = pd.Timestamp(ym + '-05')
        except: continue
        fut = df.index[df.index >= t]
        if len(fut): inject[fut[0]] = inject.get(fut[0], 0) + amt

    def blank():
        return {'krw':0.0,'sh':0.0,'ex_krw':0.0,'ex_usd':0.0,'buys':0,
                'tot_in':0.0,'dip_in':0.0,'panic':0,'halted':False,'resume_px':0.0}
    A, B, C = blank(), blank(), blank()
    hist, idle_days, total_days, peakC = [], 0, 0, 0.0

    def deploy(P, rate, price, vix):
        if P['krw'] <= 0: return
        amt = P['krw']
        usd = amt / (rate * (1 + spread))
        P['ex_krw'] += amt; P['ex_usd'] += usd
        P['tot_in'] += amt
        if vix >= 25: P['dip_in'] += amt
        P['sh'] += usd / price
        P['krw'] = 0.0; P['buys'] += 1

    for d, r in df.iterrows():
        if d in inject:
            for P in (A, B, C): P['krw'] += inject[d]

        # 전략A: 들어온 날 즉시 전량 매수
        deploy(A, r['FX'], r['P'], r['VIX'])

        # 전략B: Aegis 점수가 임계점을 넘을 때만 매수
        if B['krw'] > 0:
            my_avg = (B['ex_krw']/B['ex_usd']) if B['ex_usd'] > 0 else r['FX']
            b_stock = B['sh'] * r['P'] * r['FX']
            b_tot = b_stock + B['krw']
            cur_w = (b_stock / b_tot * 100) if b_tot > 0 else 0.0
            sc = calculate_aegis_master_score(
                'BT', r['P'], r['RSI'], r['VIX'], r['MA200'], r['FX'], my_avg,
                r['FX_MA60'], r['DXY'], r['DXY_MA20'],
                target_w, cur_w, B['krw'], sim_day=int(d.day))
            if sc >= threshold:
                deploy(B, r['FX'], r['P'], r['VIX'])

        # 전략C: 규칙 없는 인간 — 고점 대비 크게 빠지면 공포 매도, 회복하면 재진입
        if not C['halted']:
            deploy(C, r['FX'], r['P'], r['VIX'])
            eqC = C['sh']*r['P']*r['FX'] + C['krw']
            peakC = max(peakC, eqC)
            if C['sh'] > 0 and peakC > 0 and eqC < peakC * (1 - panic_dd):
                C['krw'] += C['sh'] * r['P'] * r['FX'] * (1 - spread)
                C['sh'] = 0.0; C['halted'] = True
                C['resume_px'] = r['P']; C['panic'] += 1
                C['ex_krw'] = 0.0; C['ex_usd'] = 0.0
        else:
            if r['P'] >= C['resume_px']:
                C['halted'] = False
                deploy(C, r['FX'], r['P'], r['VIX'])
            peakC = max(peakC, C['sh']*r['P']*r['FX'] + C['krw'])

        total_days += 1
        if B['krw'] > 0: idle_days += 1
        hist.append({'Date': d,
                     'A': A['sh']*r['P']*r['FX'] + A['krw'],
                     'B': B['sh']*r['P']*r['FX'] + B['krw'],
                     'C': C['sh']*r['P']*r['FX'] + C['krw']})

    h = pd.DataFrame(hist).set_index('Date')
    paid = sum(inject.values())

    def stats(P, col):
        eq = h[col]; cm = eq.cummax()
        mdd = ((eq - cm) / cm.where(cm > 0)).min()
        return {'최종 평가액': eq.iloc[-1],
                '수익률(%)': (eq.iloc[-1]/paid - 1)*100 if paid else 0,
                '평균 환율': (P['ex_krw']/P['ex_usd']) if P['ex_usd'] else 0,
                '매수 횟수': P['buys'],
                '폭락장 매수 비중(%)': (P['dip_in']/P['tot_in']*100) if P['tot_in'] else 0,
                'MDD(%)': (mdd*100) if pd.notna(mdd) else 0}

    return (h, paid, stats(A,'A'), stats(B,'B'), stats(C,'C'),
            (idle_days/total_days*100 if total_days else 0), C['panic'])

# ==========================================
# 📖 가이드 팝업 (Strategy Guide Dialog)
# ==========================================
@st.dialog("🛡️ Project Aegis 전략 가이드", width="large")
def show_strategy_guide():
    st.markdown("""
## 🛡️ Project Aegis — 운영 매뉴얼

> **핵심 철학 (Core Philosophy)**
> 매월 현금을 적립식(**DCA**)으로 넣되, **가치(value)가 시간(time)보다 우선**한다.
> 비쌀 땐 참고, 쌀 땐 공격적으로 줍는다. 미국 대형주에 **의도적으로 집중(intended concentration)**하되, SGOV로 최소 방어선을 지킨다.

---

### 📊 포트폴리오 구성 (Portfolio)
| 종목 | 역할 | 성격 |
|---|---|---|
| **QQQM** | 성장 (Growth) | 나스닥100 코어 |
| **SPYM** | 안정 (Stability) | S&P500 코어 |
| **QLD** | 전술 위성 (Satellite) | 2배 레버리지, 폭락장 공격용 |
| **SGOV** | 방어 (Defense) | 초단기 국채, 현금 파킹 |
| **GMMF** | 기타 (Misc) | 보조 |

⚠️ **집중 위험 (Concentration)**: QQQM·SPYM·QLD는 모두 美 빅테크라 사실상 한 방향 베팅이다. 이는 *분산이 아닌 의도된 집중*이며, 그래서 SGOV 방어선을 항상 유지한다.

---

### 🧠 AI 오토파일럿 (3-Mode Autopilot)
시장 상황에 따라 목표 비중이 자동 전환된다.

| 모드 | 발동 조건 | QQQM / SPYM / SGOV / QLD |
|---|---|---|
| **Normal** | 평상시 | **45** / 30 / **25** / **0** |
| **Fear (Tactical Strike)** | VIX>30 또는 (RSI<30 & VIX≥18) | 35 / 25 / **20** / **20** |
| **Greed (Profit Take)** | RSI>70 | 32 / 28 / **40** / 0 |

→ 평시 주식 노출 75%(공격적 배분). 공포장에선 QLD 20%로 타격하되 **총량 상한 30%**를 넘지 않음. 과열장에도 SGOV 40%까지만 후퇴.

⚠️ **QLD는 평시 0%, 순수 전술 자산**: 2배 레버리지는 매일 재조정되어 횡보장에서 가만히 있어도 가치가 깎입니다(변동성 손실). 지수가 제자리로 와도 QLD는 회복되지 않으므로 장기 보유에 부적합합니다. 따라서 **VIX≥25 폭락장에서만 진입**하고, 평시 목표는 0%입니다. 공격성은 QLD가 아니라 QQQM 비중(45%)으로 표현합니다.

---

### 🔥 Aegis Master Score (매수 신호 엔진)
6개 요소를 합산해 **100점 돌파 시 긴급 매수**, 70점 이상은 '기회 근접'.

- **Score A — 시장 기회 (Max +60)**: RSI·VIX·200일선. 단 **VIX≥18 교차검증** 통과해야 RSI 점수 인정 *(떨어지는 칼날 방지)*.
- **Score B — 비중 갭 (Max +30)**: 목표보다 쪼그라든 종목에 가산점.
- **Score C — 시간 압박 (Max +50)**: 매월 5일 기준, 날이 갈수록 상승하는 **DCA 엔진**. (현금 10만~60만원 구간에서 부드럽게 증가)
- **Score D — 환율 페널티 (Max −50)**: 환율이 (내 평단×0.15 + 60일평균×0.85)보다 비싸면 감점. 달러 강세(DXY↑)면 페널티 완화. *평단 가중치를 낮춰 과거 고환율 앵커 효과를 줄임.*
- **Score E — 과열 페널티 (감점)**: RSI>55거나 200일선 +10% 위면 감점. **단 RSI 낮은 폭락장엔 0점** → 공포매수는 살아있음. *(비싼 장 줍줍 방지의 핵심)*
- **Score F — 저환율 보너스 (Max +15)**: 환율이 기준선보다 싸면 가점. 상한을 15점으로 조여, 환율만으로 100점을 넘지 않게 함.

> 💡 **A vs E의 균형**: A가 "싸니까 사라" 점수를 주면, E는 "비싸니까 참아라"로 깎는다. 시간(C)이 가치 판단을 덮어쓰지 못하게 하는 안전장치.

---

### 🤖 텔레그램 봇 알림 (Bot Signals)
- **긴급 매수/환전**: 3종목 중 최고점 1개만 콕 집어 지시.
- **진성 하락장 매수**: VIX 교차검증 통과 시 QQQM/SPYM/QLD 단계별 공격.
- **추세 필터 (Trend Filter)**: QQQM이 200일선 아래(하락추세)면 매수 강도를 **절반**으로 쪼개 분할 진입. **QLD도 동일 적용** (하락추세 25% / 평시 50%) — 2배 레버리지는 물타기로 평단을 낮춰도 변동성 손실 때문에 회복이 어렵기 때문.
- **현금 천장 (Cash Ceiling 35%)**: 달러 현금이 35% 넘으면 노는 돈으로 보고 SGOV 파킹 권장.
- **매수 가능 수량**: 모든 매수/파킹 알림에 **"○주 매수 가능"** 정확한 정수 주식 수 표시.
- **매도 안전장치**: 모든 매도 지시는 **실제 보유 수량을 초과하지 않음**.

---

### 👮 세금 & 절세 (Tax)
- **세금 지킴이**: 올해 실현수익·남은 비과세(250만원)·예상세금(초과분 22%) 추적.
- **손실 수확 (Tax-Loss Harvesting)**: 수익이 250만원 넘으면, 손실 종목을 팔아 상쇄해 아낄 세금을 자동 계산. 연말(11~12월)엔 강조 알림. *(한국 해외주식 손실은 이월 불가)*

---

### 🛟 안정성 장치 (Safety)
- **환율 실패 보호**: 야후 환율 수신 실패 시 1450원을 캐시에 굳히지 않음 → 다음 새로고침에 재시도.
- **봇 작동 중단**: 데이터 수신 실패 시 0으로 계산하지 않고 봇을 멈춤 → **잘못된 매수 차단**.
- **세금 거짓폭탄 방지**: 환율 0짜리 매수 기록은 세금 계산에서 제외.
- **같은 날 정렬**: 매수를 매도보다 먼저 처리해 원가 꼬임 방지.

---

⚠️ **면책 (Disclaimer)**: 본 시스템은 투자 보조 도구이며, 모든 수치(점수 기준·비중·천장 등)는 검증된 최적값이 아닌 합리적 출발점입니다. 최종 투자 판단과 책임은 본인에게 있습니다.
    """)

# ==========================================
# 3. 데이터 로드
# ==========================================
sheet_name = "Sheet1"
try: conn.read(spreadsheet=SHEET_URL, worksheet="Sheet1", ttl=0, usecols=[0])
except: sheet_name = "시트1"

try:
    df_stock = conn.read(spreadsheet=SHEET_URL, worksheet=sheet_name, ttl=0).fillna(0)
    if 'Date' not in df_stock.columns:
        empty_stock = pd.DataFrame(columns=["Date", "Ticker", "Action", "Qty", "Price", "Exchange_Rate", "Fee"])
        conn.update(spreadsheet=SHEET_URL, worksheet=sheet_name, data=empty_stock)
        df_stock = empty_stock
    else:
        df_stock['Date'] = pd.to_datetime(df_stock['Date']).dt.strftime("%Y-%m-%d")
        df_stock = df_stock.sort_values(by="Date", ascending=False)
except: 
    df_stock = pd.DataFrame(columns=["Date", "Ticker", "Action", "Qty", "Price", "Exchange_Rate", "Fee"])

try:
    df_cash = conn.read(spreadsheet=SHEET_URL, worksheet="CashFlow", ttl=0).fillna(0)
    if 'Type' not in df_cash.columns:
        empty_cash = pd.DataFrame(columns=["Date", "Type", "Amount_KRW", "Amount_USD", "Ex_Rate"])
        conn.update(spreadsheet=SHEET_URL, worksheet="CashFlow", data=empty_cash)
        df_cash = empty_cash
    else: df_cash['Date'] = pd.to_datetime(df_cash['Date']).dt.strftime("%Y-%m-%d")
except: 
    df_cash = pd.DataFrame(columns=["Date", "Type", "Amount_KRW", "Amount_USD", "Ex_Rate"])

my_avg_exchange = calculate_my_avg_exchange_rate(df_cash, df_stock)
wallet_data = calculate_wallet_balance_detail(df_stock, df_cash)
tax_info = calculate_tax_guard(df_stock)
try:
    krw_rate = get_usd_krw()
except Exception:
    krw_rate = 1450.0   # 실패해도 화면은 떠야 하므로 임시값, 단 캐시엔 저장 안 됨
monthly_div, total_div_all = calculate_dividend_analytics(df_stock)

vix_val, vix_hist = get_vix_data()
q_price, q_rsi, q_hist = get_market_analysis("QQQM")
s_price, s_rsi, s_hist = get_market_analysis("SPYM")

# 🔥 시각화 버그 해결 1: QLD 데이터 별도 로드
qld_price, qld_rsi, qld_hist = get_market_analysis("QLD") 
gov_price = get_current_price("SGOV")

# ==========================================
# 4. 사이드바
# ==========================================
st.sidebar.header("🏦 자금 관리")
c1, c2 = st.sidebar.columns(2)
c1.metric("🇰🇷 원화", f"{int(wallet_data['KRW']):,}원")
c2.metric("🇺🇸 달러", f"${wallet_data['USD']:.2f}")

st.sidebar.markdown("---")
with st.sidebar.expander("🎯 포트폴리오 목표 설정", expanded=True):
    use_autopilot = st.toggle("🧠 AI 오토파일럿 모드", value=True)
    if use_autopilot:
        ai_qqqm, ai_spym, ai_sgov, ai_qld, ai_mode = get_ai_target_ratios(vix_val, q_rsi, s_rsi)
        st.info(f"🤖 **AI 판단: {ai_mode}**")
        target_qqqm = st.slider("QQQM (성장)", 0, 100, ai_qqqm, disabled=True)
        target_spym = st.slider("SPYM (안정)", 0, 100, ai_spym, disabled=True)
        target_sgov = st.slider("SGOV (방어)", 0, 100, ai_sgov, disabled=True)
        target_qld  = st.slider("QLD (전술위성)", 0, 100, ai_qld, disabled=True)
    else:
        ai_mode = "Manual"
        st.caption("수동 설정 모드")
        target_qqqm = st.slider("QQQM (성장)", 0, 100, 45, 5)
        target_spym = st.slider("SPYM (안정)", 0, 100, 30, 5)
        target_sgov = st.slider("SGOV (방어)", 0, 100, 25, 5)
        target_qld  = st.slider("QLD (전술위성)", 0, 100, 0, 5)
        
    total_target = target_qqqm + target_spym + target_sgov + target_qld
    if total_target != 100: st.error(f"합계: {total_target}%")
    else: st.success("합계: 100%")

st.sidebar.markdown("---")
mode = st.sidebar.radio("작업 선택", ["주식 거래", "입금/환전", "역환전/출금", "🗑️ 데이터 관리"], horizontal=True)

if mode == "입금/환전":
    st.sidebar.subheader("💱 입금 및 환전")
    act_type = st.sidebar.selectbox("종류", ["원화 입금 (Deposit)", "달러 환전 (Exchange)"])
    with st.sidebar.form("cash_form"):
        kst = pytz.timezone('Asia/Seoul')
        date = st.date_input("날짜", datetime.now(kst).date())
        label_amt = "입금할 원화 금액" if "Deposit" in act_type else "환전에 쓴 원화 금액"
        amount_krw = st.number_input(label_amt, step=10000)
        ex_rate_in = krw_rate
        if "Exchange" in act_type:
            ex_rate_in = st.number_input("적용 환율", value=krw_rate, format="%.2f")
            if ex_rate_in > 0: st.caption(f"💵 예상 획득: ${amount_krw / ex_rate_in:.2f}")
        if st.form_submit_button("실행"):
            if "Deposit" in act_type:
                log_cash_flow(date, "Deposit", amount_krw, 0, 0)
                st.success("💰 입금 완료!")
            else:
                if wallet_data['KRW'] >= amount_krw:
                    usd_out = amount_krw / ex_rate_in
                    log_cash_flow(date, "Exchange", amount_krw, usd_out, ex_rate_in)
                    st.success("💱 환전 완료!")
                else: st.error("❌ 잔고 부족!")
            time.sleep(1); st.rerun()

elif mode == "역환전/출금":
    st.sidebar.subheader("📤 자금 회수 (Exit)")
    act_type = st.sidebar.selectbox("종류", ["역환전 (달러→원화)", "출금 (내 통장으로)"])
    
    if act_type == "역환전 (달러→원화)":
        if my_avg_exchange > 0:
            diff = krw_rate - my_avg_exchange
            pct = (diff / my_avg_exchange) * 100
            st.sidebar.metric("💵 환차익 예상", f"{krw_rate:,.0f}원", f"{diff:+.0f}원 ({pct:+.2f}%)", delta_color="normal")
            if diff > 0: st.sidebar.caption("✅ 지금 바꾸면 환전 이득입니다!")
            else: st.sidebar.caption("⚠️ 지금 바꾸면 환전 손해입니다.")
    
    with st.sidebar.form("exit_form"):
        kst = pytz.timezone('Asia/Seoul')
        date = st.date_input("날짜", datetime.now(kst).date())
        if act_type == "역환전 (달러→원화)":
            usd_amount = st.number_input("매도할 달러($)", step=10.0)
            ex_rate_out = st.number_input("적용 환율", value=krw_rate, format="%.2f")
            if ex_rate_out > 0: st.caption(f"🇰🇷 예상 입금: {int(usd_amount * ex_rate_out):,}원")
            if st.form_submit_button("실행"):
                if wallet_data['USD'] >= usd_amount:
                    krw_out = usd_amount * ex_rate_out
                    log_cash_flow(date, "Exchange_USD_to_KRW", krw_out, usd_amount, ex_rate_out)
                    st.success("✅ 역환전 완료!"); time.sleep(1); st.rerun()
                else: st.error("❌ 달러 잔고 부족")
        else: 
            krw_amount = st.number_input("출금할 원화(KRW)", step=10000)
            if st.form_submit_button("실행"):
                if wallet_data['KRW'] >= krw_amount:
                    log_cash_flow(date, "Withdraw", krw_amount, 0, 0)
                    st.success("💸 출금 기록 완료"); time.sleep(1); st.rerun()
                else: st.error("❌ 원화 잔고 부족")

elif mode == "주식 거래":
    st.sidebar.subheader("📈 주식 매매 & 배당")
    ticker = st.sidebar.selectbox("종목", ["SGOV", "SPYM", "QQQM", "QLD", "GMMF"])
    action = st.sidebar.selectbox("유형", ["BUY", "SELL", "DIVIDEND"])
    with st.sidebar.form("stock_form"):
        kst = pytz.timezone('Asia/Seoul')
        date = st.date_input("날짜", datetime.now(kst).date())
        qty = 1.0
        if action != "DIVIDEND": qty = st.number_input("수량 (Qty)", value=1.0, step=0.01)
        price_label = "배당금 총액 ($)" if action == "DIVIDEND" else "체결 단가 ($)"
        cur_p = 0.0
        if action != "DIVIDEND": cur_p = get_current_price(ticker)
        price = st.number_input(price_label, value=cur_p if cur_p>0 else 0.0, format="%.2f")
        fee = st.number_input("수수료 ($)", value=0.0, format="%.2f")
        rate = st.number_input("환율", value=krw_rate, format="%.2f")
        if st.form_submit_button("기록하기"):
            if action == "DIVIDEND": qty = 1.0 
            cost = (qty * price) + fee
            if action == "BUY":
                if wallet_data['USD'] >= cost:
                    log_stock_trade(date, ticker, action, qty, price, rate, fee)
                    st.success("✅ 매수 완료"); time.sleep(1); st.rerun()
                else: st.error("❌ 달러 부족!")
            elif action == "SELL":
                # current_holdings가 아직 계산 전이면 직접 계산
                _df = df_stock.copy()
                _df['Qty'] = pd.to_numeric(_df['Qty'], errors='coerce').fillna(0)
                _held = (_df[(_df['Ticker']==ticker)&(_df['Action']=='BUY')]['Qty'].sum()
                         - _df[(_df['Ticker']==ticker)&(_df['Action']=='SELL')]['Qty'].sum())
                if qty <= _held:
                    log_stock_trade(date, ticker, action, qty, price, rate, fee)
                    st.success("✅ 매도 완료"); time.sleep(1); st.rerun()
                else:
                    st.error(f"❌ 보유 수량({_held:.2f}주)보다 많이 팔 수 없습니다.")
            elif action == "DIVIDEND":
                log_stock_trade(date, ticker, action, 1.0, price, rate, fee)
                st.success("💰 배당금 입금"); time.sleep(1); st.rerun()

elif mode == "🗑️ 데이터 관리":
    st.sidebar.subheader("📅 날짜별 삭제")
    available_dates = set()
    if not df_stock.empty and 'Date' in df_stock.columns: available_dates.update(df_stock['Date'].unique())
    if not df_cash.empty and 'Date' in df_cash.columns: available_dates.update(df_cash['Date'].unique())
    if available_dates:
        target_date = st.sidebar.selectbox("삭제할 날짜", sorted(list(available_dates), reverse=True))
        if st.sidebar.button("🚨 해당 날짜 데이터 삭제"):
            if delete_data_by_date(target_date): st.success("삭제 완료"); time.sleep(2); st.rerun()
    else: st.sidebar.caption("데이터 없음")

st.sidebar.markdown("---")
if st.sidebar.button("📖 전략 가이드 보기", use_container_width=True):
    show_strategy_guide()
if st.sidebar.button("🔔 텔레그램 테스트", use_container_width=True): send_test_message()

# ==========================================
# 5. 메인 대시보드 계산 & 3D 히어로 배너
# ==========================================
current_holdings = {}
total_stock_val_krw = 0
asset_details = []
if not df_stock.empty and 'Action' in df_stock.columns:
    df_stock['Qty'] = pd.to_numeric(df_stock['Qty'], errors='coerce').fillna(0)
    current_holdings = df_stock.groupby("Ticker").apply(lambda x: x.loc[x['Action']=='BUY','Qty'].sum() - x.loc[x['Action']=='SELL','Qty'].sum()).to_dict()
    for t, q in current_holdings.items():
        if q > 0:
            p = get_current_price(t)
            if p == 0 or pd.isna(p):
                st.warning(f"⚠️ {t} 가격을 못 불러왔습니다. 이 종목은 자산 계산에서 잠시 제외합니다.")
                continue
            val_krw = q * p * krw_rate
            total_stock_val_krw += val_krw
            asset_details.append({"종목": t, "가치": val_krw, "수량": q})

total_deposit = wallet_data['Net_Principal']
total_asset = total_stock_val_krw + wallet_data['KRW'] + (wallet_data['USD'] * krw_rate)
net_profit = total_asset - total_deposit
profit_rate = (net_profit / total_deposit * 100) if total_deposit > 0 else 0

render_aegis_3d_hero(
    ai_mode=ai_mode,
    target_qqqm=target_qqqm,
    target_spym=target_spym,
    target_sgov=target_sgov,
    target_qld=target_qld,
    vix_val=vix_val,
    q_rsi=q_rsi,
    krw_rate=krw_rate,
    total_asset=total_asset,
    profit_rate=profit_rate,
    use_autopilot=use_autopilot,
)

with st.expander("📖 Aegis Master Score 작동 원리 (Introduction)"):
    st.markdown("""
    **Project Aegis**는 매월 일정한 현금 흐름을 바탕으로 우량 ETF를 모아가는 장기 퀀트 시스템입니다.
    봇은 6가지 핵심 요소를 실시간으로 계산하여 **총점 100점** 돌파 시, 비싼 환율과 수수료를 감수하고 전략적 매수를 강행합니다.

    * **📈 시장 기회 (Max 60점):** RSI, VIX, 200일 이동평균선을 분석해 시장의 바겐세일 정도를 수치화합니다. (VIX 교차 검증 적용)
    * **⚖️ 포트폴리오 밸런스 (Max 30점):** 설정된 목표 비중 대비 현재 비중이 쪼그라든 종목에 가산점을 부여해 우선 매수합니다.
    * **⏳ 시간 압박 (Max 50점):** 매월 5일 자본 투입 후, 시간이 지날수록 점수가 상승하여 기계적 적립식 매수를 유도합니다.
    * **📉 환율 페널티 (Max -50점) / 저환율 보너스 (Max +15점):** 기준선(평단×0.15 + 60일평균×0.85)보다 비싸면 감점, 싸면 가점.
    * **🎯 전술적 타격대(QLD):** 평소엔 방어(SGOV)하다가, 진성 폭락장(VIX 25↑)에만 위성 자금(20%)으로 2배 레버리지를 공격적으로 줍줍합니다.
    """)

# 탭 구성
kst = pytz.timezone('Asia/Seoul')
current_year = datetime.now(kst).year
tab1, tab2, tab3, tab4, tab5, tab6, tab7, tab8 = st.tabs(["📊 자산 & 포트폴리오", "💰 배당 & 스노우볼", "⚖️ AI 리밸런싱", "📡 AI 시장 레이더", f"👮‍♂️ {current_year}년 세금 지킴이", "📈 추세 그래프", "📋 상세 기록", "🧪 백테스트"])

with tab1:  
    st.subheader("💰 자산 현황")
    col1, col2, col3 = st.columns(3)
    col1.metric("총 자산 (주식+현금)", f"{int(total_asset):,}원", help="주식 평가액 + 원화 잔고 + (달러 잔고 × 환율)")
    col2.metric("순수 투자원금", f"{int(total_deposit):,}원", help="총 입금액 - 총 출금액")
    col3.metric("총 수익", f"{int(net_profit):+,.0f}원", f"{profit_rate:.2f}%")
    
    st.markdown("---")
    st.subheader("💵 환율 및 주식")
    c1, c2 = st.columns(2)
    
    if my_avg_exchange > 0:
        ex_diff = krw_rate - my_avg_exchange
        ex_pct = (ex_diff / my_avg_exchange) * 100
        c1.metric("현재 환율 (vs 내 평단)", f"{krw_rate:,.0f}원", f"{ex_diff:+.0f}원 ({ex_pct:.2f}%)")
    else:
        c1.metric("현재 환율", f"{krw_rate:,.0f}원")
        
    c2.metric("보유 주식 평가액", f"{int(total_stock_val_krw):,}원")
    p_qqqm = get_current_price("QQQM")
    p_spym = get_current_price("SPYM")
    p_sgov = get_current_price("SGOV")
    p_qld  = get_current_price("QLD")
    p_gmmf = get_current_price("GMMF")
    
    t1, t2, t3, t4, t5 = st.columns(5)
    t1.metric("QQQM (성장)", f"${p_qqqm:.2f}")
    t2.metric("SPYM (안정)", f"${p_spym:.2f}")
    t3.metric("QLD (위성)", f"${p_qld:.2f}")
    t4.metric("SGOV (방어)", f"${p_sgov:.2f}")
    t5.metric("GMMF (기타)", f"${p_gmmf:.2f}")
    
    st.markdown("---")
    with st.expander("🔍 잔고 상세 보기"):
        st.write(f"• 🇰🇷 원화 잔고: {int(wallet_data['KRW']):,}원")
        st.write(f"• 🇺🇸 달러 잔고: ${wallet_data['USD']:.2f}")

    c_pie1, c_pie2 = st.columns(2)
    with c_pie1:
        st.subheader("🍩 자산 구성")
        if total_asset > 0:
            asset_df = pd.DataFrame([{"Type": "주식", "Value": total_stock_val_krw}, {"Type": "현금(KRW)", "Value": wallet_data['KRW']}, {"Type": "현금(USD)", "Value": wallet_data['USD'] * krw_rate}])
            asset_df['Percent'] = (asset_df['Value'] / total_asset * 100).round(1).astype(str) + '%'
            base = alt.Chart(asset_df).encode(theta=alt.Theta("Value", stack=True))
            pie = base.mark_arc(outerRadius=118, innerRadius=62, stroke="#050811", strokeWidth=2).encode(
                color=alt.Color("Type", scale=alt.Scale(range=["#38BDF8", "#10B981", "#818CF8"])),
                order=alt.Order("Value", sort="descending"),
                tooltip=["Type", "Value", "Percent"]
            )
            text = base.mark_text(radius=138, fontWeight="bold").encode(
                text=alt.Text("Percent"),
                order=alt.Order("Value", sort="descending"),
                color=alt.value("#E2E8F0")
            )
            st.altair_chart(style_altair_dark(pie + text), use_container_width=True)
    with c_pie2:
        st.subheader("🥧 종목 비중")
        if asset_details:
            stock_df = pd.DataFrame(asset_details)
            stock_df['Percent'] = (stock_df['가치'] / stock_df['가치'].sum() * 100).round(1).astype(str) + '%'
            base2 = alt.Chart(stock_df).encode(theta=alt.Theta("가치", stack=True))
            pie2 = base2.mark_arc(outerRadius=118, innerRadius=48, stroke="#050811", strokeWidth=2).encode(
                color=alt.Color("종목", scale=alt.Scale(range=["#38BDF8", "#818CF8", "#10B981", "#F59E0B", "#F43F5E"])),
                tooltip=["종목", "가치", "Percent"]
            )
            text2 = base2.mark_text(radius=138, fontWeight="bold").encode(
                text=alt.Text("Percent"),
                order=alt.Order("가치", sort="descending"),
                color=alt.value("#E2E8F0")
            )
            st.altair_chart(style_altair_dark(pie2 + text2), use_container_width=True)

with tab2:
    st.header("💰 Dividend Snowball Effect")
    d1, d2, d3 = st.columns(3)
    d1.metric("총 수령 배당금", f"${total_div_all:.2f}")
    drip_shares = total_div_all / gov_price if gov_price > 0 else 0
    d2.metric("SGOV 환산 (재투자)", f"{drip_shares:.2f}주", help="받은 배당금으로 살 수 있는 SGOV 주식 수")
    d3.metric("현재 SGOV 가격", f"${gov_price:.2f}")
    st.markdown("---")
    with st.expander("ℹ️ 내 종목 배당 주기 확인하기 (클릭)", expanded=True):
        st.markdown("* **📅 월배당 (매달):** `SGOV`, `GMMF`\n* **🍂 분기배당 (3,6,9,12월):** `QQQM`, `SPYM`, `QLD`")
    col_chart, col_log = st.columns([2, 1])
    with col_chart:
        st.subheader("📊 월별 배당금 추이")
        if not monthly_div.empty:
            bar = alt.Chart(monthly_div).mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6, color="#38BDF8").encode(
                x=alt.X('Month', title='월'),
                y=alt.Y('Net_Dividend', title='배당금 ($)'),
                tooltip=['Month', 'Net_Dividend']
            )
            st.altair_chart(style_altair_dark(bar), use_container_width=True)
        else: st.info("배당 기록 없음")
    with col_log:
        st.subheader("📝 최근 배당 기록")
        if not df_stock.empty and 'Action' in df_stock.columns:
            div_logs = df_stock[df_stock['Action'] == 'DIVIDEND'].copy()
            if not div_logs.empty: 
                st.dataframe(div_logs[['Date', 'Ticker', 'Price']].rename(columns={'Price': '세전($)'}), hide_index=True)
            else: 
                st.caption("기록 없음")
        else: 
            st.caption("기록 없음")

with tab3:
    st.header("⚖️ AI Portfolio Rebalancer & Master Score")
    if use_autopilot: st.info(f"🧠 **AI 오토파일럿 작동 중: [{ai_mode}]**")
    else: st.caption("수동 목표 비율 설정 모드")
    
    if asset_details:
        rebal_df = pd.DataFrame(asset_details)
        cash_usd_krw = wallet_data['USD'] * krw_rate           # 보유 달러 현금을 원화로 환산
        total_val = rebal_df['가치'].sum() + cash_usd_krw      # 봇과 동일하게 현금까지 분모에 포함
        rebal_df['Current_%'] = (rebal_df['가치'] / total_val * 100)
        targets = {'QQQM': target_qqqm, 'SPYM': target_spym, 'SGOV': target_sgov, 'QLD': target_qld, 'GMMF': 0}
        rebal_df['Target_%'] = rebal_df['종목'].map(targets).fillna(0)
        
        try:
            ex_df = yf.Ticker("KRW=X").history(period="3mo")
            krw_ma60 = ex_df['Close'].tail(60).mean() if not ex_df.empty else krw_rate
        except: krw_ma60 = krw_rate
            
        try:
            dxy_df = yf.Ticker("DX-Y.NYB").history(period="1mo")
            dxy_curr = dxy_df['Close'].iloc[-1] if not dxy_df.empty else 100
            dxy_ma20 = dxy_df['Close'].mean() if not dxy_df.empty else 100
        except: dxy_curr, dxy_ma20 = 100, 100
        
        my_krw = wallet_data['KRW']
        
        for _, row in rebal_df.iterrows():
            if row['Target_%'] == 0: continue
            
            try:
                hist_1y = yf.Ticker(row['종목']).history(period="1y")
                ma200 = hist_1y['Close'].tail(200).mean() if len(hist_1y) >= 200 else get_current_price(row['종목'])
            except: ma200 = get_current_price(row['종목'])
            
            # 🔥 시각화 버그 해결 2: 각 종목에 맞는 정확한 RSI 배정
            if row['종목'] == 'QQQM': rsi_val = q_rsi
            elif row['종목'] == 'SPYM': rsi_val = s_rsi
            elif row['종목'] == 'QLD': rsi_val = qld_rsi
            else: rsi_val = 50 
            
            _dry_krw = my_krw + wallet_data['USD'] * krw_rate
            _fx_exp = (my_krw / _dry_krw) if _dry_krw > 0 else 1.0
            master_score = calculate_aegis_master_score(
                row['종목'], get_current_price(row['종목']), rsi_val, vix_val, ma200, 
                krw_rate, my_avg_exchange, krw_ma60, dxy_curr, dxy_ma20, 
                row['Target_%'], row['Current_%'], my_krw,
                dry_powder_krw=_dry_krw, fx_exposure=_fx_exp
            )
            
            c_i, c_a = st.columns([2, 1])
            with c_i:
                st.subheader(f"{row['종목']}")
                st.write(f"**현재 {row['Current_%']:.1f}%** vs **목표 {row['Target_%']:.1f}%**")
                st.progress(min(1.0, max(0.0, row['Current_%']/100)))
            with c_a:
                st.metric("🔥 Aegis Master Score", f"{master_score:.0f}점")
                if master_score >= 100:
                    st.error("🚨 긴급 강제 매수/환전 조건 돌파!")
                elif master_score >= 70:
                    st.warning("⚡ 매수 기회 근접")
                else:
                    st.info("❄️ 관망 유지")
            st.markdown("---")
    else: st.info("데이터 부족")

with tab4:
    st.header("📡 AI Market Radar")
    col_vix, col_qqqm, col_spym, col_qld = st.columns(4)
    vix_delta = vix_val - vix_hist['Close'].iloc[-2] if len(vix_hist) > 1 else 0
    with col_vix:
        st.metric("VIX (공포지수)", f"{vix_val:.2f}", f"{vix_delta:.2f}", delta_color="inverse")
    with col_qqqm:
        st.metric("QQQM RSI", f"{q_rsi:.1f}")
    with col_spym:
        st.metric("SPYM RSI", f"{s_rsi:.1f}")
    with col_qld:
        st.metric("QLD RSI", f"{qld_rsi:.1f}")
        
    if not q_hist.empty:
        q_hist = q_hist.reset_index()
        chart = alt.Chart(q_hist).mark_line(color="#38BDF8", strokeWidth=2.4).encode(
            x='Date', y='RSI', tooltip=['Date', 'RSI']
        ).properties(height=300)
        st.altair_chart(style_altair_dark(chart), use_container_width=True)

with tab5:
    st.header(f"👮‍♂️ {current_year}년 세금 지킴이")
    t1, t2, t3 = st.columns(3)
    t1.metric("실현 수익", f"{int(tax_info['realized_profit']):,}원")
    t2.metric("남은 비과세", f"{int(tax_info['remaining_allowance']):,}원")
    t3.metric("예상 세금", f"{int(tax_info['tax_estimated']):,}원")
    st.progress(min(1.0, max(0.0, tax_info['realized_profit'] / 2500000)))
    if tax_info['log']:
        for log in tax_info['log']: st.text(log)
    # 🍂 연말 절세: 손실 수확(Tax-Loss Harvesting) 분석
    st.markdown("---")
    st.subheader("🍂 연말 절세: 손실 수확 검토")
    harvest = calculate_tax_loss_harvest(df_stock, krw_rate, tax_info['realized_profit'])
    current_month = datetime.now(kst).month

    if harvest['over_threshold'] <= 0:
        st.info("✅ 올해 실현수익이 아직 비과세 한도(250만원) 안에 있어 손실 수확이 필요 없습니다.")
    elif not harvest['candidates']:
        st.info("실현수익이 한도를 넘었지만, 현재 손실 중인 종목이 없어 수확할 손실이 없습니다.")
    else:
        if current_month in (11, 12):
            st.warning(f"⏰ **지금이 손실 수확 적기입니다 (현재 {current_month}월).** 연말까지 아래를 검토하세요.")
        else:
            st.info(f"📌 참고용 분석입니다. 실제 손실 수확은 보통 연말(11~12월)에 실행합니다. (현재 {current_month}월)")

        st.write(f"• 올해 비과세 한도 초과분: **{int(harvest['over_threshold']):,}원** (이만큼이 22% 과세 대상)")
        st.write(f"• 손실 종목으로 상쇄 가능한 손실: **{int(abs(harvest['total_loss'])):,}원**")
        st.success(f"💰 손실 수확 시 아낄 수 있는 세금(추정): 최대 **{int(harvest['tax_saveable']):,}원**")

        st.caption("손실 중인 종목 (매도하면 이 손실이 올해 수익과 상쇄됩니다):")
        for c in harvest['candidates']:
            st.text(f"  - {c['ticker']}: {c['qty']:.2f}주 보유, 평가손실 {int(c['loss']):,}원")

        st.caption("⚠️ 한국 해외주식 손실은 다음 해로 이월되지 않으니, 한도 초과분을 메울 만큼만 수확하는 게 효율적입니다.")

with tab6:
    st.subheader("📈 자산 변화 추이")
    history_df = calculate_history(df_stock, df_cash)
    
    if not history_df.empty:
        chart_opt = st.radio("그래프 선택", ["보유 수량", "현금 잔고 (KRW vs USD)", "총 투자원금"], horizontal=True, key="history_chart_opt_v2")
        
        if chart_opt == "보유 수량":
            long_df = history_df.melt('Date', value_vars=['Stock_SGOV', 'Stock_QQQM', 'Stock_SPYM', 'Stock_QLD', 'Stock_GMMF'], var_name='Ticker', value_name='Qty')
            c = alt.Chart(long_df).mark_line(point=True).encode(
                x='Date', 
                y='Qty', 
                color=alt.Color('Ticker', scale=alt.Scale(range=["#10B981", "#38BDF8", "#818CF8", "#F59E0B", "#F43F5E"])), 
                tooltip=['Date', 'Ticker', 'Qty']
            ).interactive()
            st.altair_chart(style_altair_dark(c), use_container_width=True)
            
        elif chart_opt == "현금 잔고 (KRW vs USD)":
            base = alt.Chart(history_df).encode(x='Date:T')
            
            line_krw = base.mark_line(color='#38BDF8', point=True).encode(
                y=alt.Y('Cash_KRW', axis=alt.Axis(title='원화 (KRW)', titleColor='#38BDF8', format=',d')),
                tooltip=['Date', 'Cash_KRW']
            )
            
            line_usd = base.mark_line(color='#10B981', point=True).encode(
                y=alt.Y('Cash_USD', axis=alt.Axis(title='달러 (USD)', titleColor='#10B981', format=',.2f')),
                tooltip=['Date', 'Cash_USD']
            )
            
            combined_chart = (line_krw + line_usd).resolve_scale(y='independent').interactive()
            st.altair_chart(style_altair_dark(combined_chart), use_container_width=True)
            
        elif chart_opt == "총 투자원금":
            c = alt.Chart(history_df).mark_line(point=True, color='#F43F5E', strokeWidth=2.2).encode(
                x='Date', 
                y=alt.Y('Total_Invested', axis=alt.Axis(format=',d')), 
                tooltip=['Date', 'Total_Invested']
            ).interactive()
            st.altair_chart(style_altair_dark(c), use_container_width=True)
            
    else: st.info("데이터 부족: 거래 내역이 쌓이면 그래프가 표시됩니다.")
        
with tab7:
    st.dataframe(df_stock, use_container_width=True)
    st.dataframe(df_cash, use_container_width=True)

with tab8:
    st.header("🧪 Aegis 엔진 검증")
    st.caption("같은 돈을 같은 날 넣었을 때, 점수 엔진이 '아무 생각 없는 적립식'을 이기는지 비교합니다.")

    bc1, bc2, bc3, bc4 = st.columns(4)
    proxy = bc1.selectbox("기준 종목", ["QQQ", "QQQM", "SPY", "QLD"],
                          help="QQQM은 2020년 10월 상장이라 기간이 짧습니다. 장기 검증은 QQQ 권장.")
    bt_start = bc2.date_input("시작일", pd.Timestamp("2019-01-01").date(), key="bt_s")
    threshold = bc3.number_input("매수 임계점", value=100, step=5, key="bt_th")
    panic_dd = bc4.number_input("공포 매도 기준(-%)", value=20, min_value=5, max_value=50,
                                step=5, key="bt_pd",
                                help="전략C가 '못 참고 파는' 하락률. 20이면 고점 대비 -20%에서 전량 매도.")

    st.markdown("**납입 스케줄** — 실제 입금 기록에서 자동 생성됩니다.")

    dep = {}
    if not df_cash.empty and 'Type' in df_cash.columns:
        _d = df_cash[df_cash['Type'].isin(['Deposit', 'Withdraw'])].copy()
        if not _d.empty:
            _d['Date'] = pd.to_datetime(_d['Date'], errors='coerce')
            _d['Amount_KRW'] = pd.to_numeric(
                _d['Amount_KRW'].astype(str).str.replace(',', ''),
                errors='coerce').fillna(0)
            _d = _d.dropna(subset=['Date'])
            _d['Signed'] = _d['Amount_KRW'].where(_d['Type'] == 'Deposit', -_d['Amount_KRW'])
            g = _d.groupby(_d['Date'].dt.to_period('M'))['Signed'].sum()
            dep = {p: float(v) for p, v in g.items() if v > 0}

    if not dep:
        st.warning("입금 기록이 없습니다. 사이드바에서 입금을 먼저 기록해주세요.")
        default_text = ""
    else:
        first_p = min(dep.keys())
        max_span = (pd.Period(pd.Timestamp.today(), freq='M') - first_p).n + 1
        max_span = max(int(max_span), 1)
        n_months = st.slider("관찰 기간 (개월)", 1, max_span, max_span, key="bt_span",
                             help="입금이 없던 달도 '0원'으로 포함합니다. 길게 잡을수록 "
                                  "이미 넣어둔 돈이 굴러간 결과까지 반영됩니다.")
        periods = [first_p + i for i in range(int(n_months))]
        default_text = "\n".join(f"{p.strftime('%Y-%m')}={int(dep.get(p, 0))}" for p in periods)
        inv_cnt = sum(1 for p in periods if dep.get(p, 0) > 0)
        st.caption(f"✅ {first_p.strftime('%Y-%m')}부터 {int(n_months)}개월 "
                   f"(투자 {inv_cnt}개월 + 쉰 달 {int(n_months)-inv_cnt}개월)")
        if inv_cnt < 12:
            st.warning(f"⚠️ 실제 투자가 {inv_cnt}개월치뿐입니다. 통계가 아니라 **참고용 스냅샷**으로만 보세요.")

    sched_text = st.text_area(
        "확인 및 수정 (YYYY-MM=금액) — 여기에 과거 달을 직접 추가하면 긴 기간도 테스트 가능",
        value=default_text, height=160, key="bt_sched_box")

    if st.button("🚀 백테스트 실행", type="primary", key="bt_run"):
        sched = bt_parse_schedule(sched_text)
        if not sched:
            st.error("스케줄을 해석하지 못했습니다.")
        else:
            with st.spinner("과거 데이터 수집 및 시뮬레이션 중..."):
                try:
                    end = max(pd.Timestamp(k + '-05') for k in sched) + pd.DateOffset(months=2)
                    end = min(end, pd.Timestamp.today())
                    df_bt = bt_load(proxy, str(bt_start), end.strftime('%Y-%m-%d'))
                    if df_bt.empty or len(df_bt) < 200:
                        st.error("데이터가 부족합니다. 시작일을 앞당기거나 종목을 바꿔보세요.")
                    else:
                        h, paid, sA, sB, sC, idle, panics = bt_run(
                            df_bt, sched, threshold, SPREAD_BT, 30.0, panic_dd/100.0)

                        m1, m2, m3, m4 = st.columns(4)
                        m1.metric("총 납입액", f"{int(paid):,}원")
                        m2.metric("A. 단순 적립식", f"{int(sA['최종 평가액']):,}원",
                                  f"{sA['수익률(%)']:.1f}%")
                        m3.metric("B. Aegis 엔진", f"{int(sB['최종 평가액']):,}원",
                                  f"{sB['수익률(%)']:.1f}%")
                        m4.metric("C. 규칙 없는 인간", f"{int(sC['최종 평가액']):,}원",
                                  f"{sC['수익률(%)']:.1f}%")

                        diff_ab = sB['최종 평가액'] - sA['최종 평가액']
                        diff_bc = sB['최종 평가액'] - sC['최종 평가액']

                        st.markdown("##### ① 타이밍 효과 (B vs A)")
                        if abs(diff_ab) <= paid * 0.01:
                            st.warning(f"➖ 차이 {int(diff_ab):,}원 — 사실상 동률. 타이밍 기여는 미미합니다.")
                        elif diff_ab > 0:
                            st.success(f"✅ Aegis가 {int(diff_ab):,}원 앞섬 (+{diff_ab/paid*100:.2f}%p). "
                                       f"단, 매수 {sB['매수 횟수']:.0f}회 / 현금 유휴 {idle:.0f}% 를 함께 보세요.")
                        else:
                            st.error(f"❌ Aegis가 {int(-diff_ab):,}원 뒤짐 ({diff_ab/paid*100:.2f}%p).")

                        st.markdown("##### ② 규칙의 가치 (B vs C)")
                        if panics == 0:
                            st.info(f"이 구간엔 −{panic_dd:.0f}% 급락이 없어 공포 매도가 발생하지 않았습니다. "
                                    f"규칙의 가치는 **폭락장에서만** 측정됩니다. 시작일을 2019년이나 2021년으로 "
                                    f"당겨 코로나·긴축 구간을 포함시켜 보세요.")
                        elif diff_bc > 0:
                            st.success(f"🛡️ 공포 매도 {panics}회 발생. 규칙을 지킨 덕에 "
                                       f"**{int(diff_bc):,}원**을 지켰습니다 (납입액의 {diff_bc/paid*100:.2f}%). "
                                       f"→ 이것이 백테스트에 잘 안 잡히던 **'안 팔게 붙잡아주는 가치'**입니다.")
                        else:
                            st.warning(f"공포 매도 {panics}회 발생했지만, 이 구간에선 "
                                       f"오히려 판 쪽이 {int(-diff_bc):,}원 나았습니다.")

                        st.markdown("---")
                        cmp_df = pd.DataFrame({'A. 단순 적립식': sA, 'B. Aegis 엔진': sB,
                                               'C. 규칙 없는 인간': sC}).T
                        st.dataframe(cmp_df.style.format({
                            '최종 평가액': '{:,.0f}원', '수익률(%)': '{:.2f}%',
                            '평균 환율': '{:,.0f}원', '매수 횟수': '{:.0f}회',
                            '폭락장 매수 비중(%)': '{:.1f}%', 'MDD(%)': '{:.1f}%'}),
                            use_container_width=True)

                        k1, k2 = st.columns(2)
                        k1.metric("⏳ B가 현금을 놀린 기간", f"{idle:.1f}%",
                                  help="이 시간만큼 시장 밖에 있었습니다. 50% 넘으면 '타이밍 전략'이 아니라 '거의 안 산 전략'입니다.")
                        k2.metric("🎯 B의 폭락장(VIX≥25) 매수 비중", f"{sB['폭락장 매수 비중(%)']:.1f}%",
                                  f"A: {sA['폭락장 매수 비중(%)']:.1f}%",
                                  help="투입 금액 중 공포 구간에 넣은 비율. 높을수록 '쌀 때 줍는' 설계가 실제로 작동한 것입니다.")

                        long_h = h.reset_index().melt('Date', var_name='전략', value_name='평가액')
                        long_h['전략'] = long_h['전략'].map(
                            {'A': 'A. 단순 적립식', 'B': 'B. Aegis 엔진', 'C': 'C. 규칙 없는 인간'})
                        bt_chart = alt.Chart(long_h).mark_line(strokeWidth=2.2).encode(
                            x='Date:T',
                            y=alt.Y('평가액:Q', axis=alt.Axis(format=',d')),
                            color=alt.Color('전략:N', scale=alt.Scale(
                                domain=['A. 단순 적립식', 'B. Aegis 엔진', 'C. 규칙 없는 인간'],
                                range=['#94A3B8', '#38BDF8', '#F43F5E'])),
                            tooltip=['Date', '전략', '평가액']
                        ).properties(height=380).interactive()
                        st.altair_chart(style_altair_dark(bt_chart), use_container_width=True)
                except Exception as e:
                    st.error(f"백테스트 실패: {e}")

    with st.expander("⚠️ 이 백테스트의 한계 (반드시 읽어주세요)"):
        st.markdown("""
- **단일 종목 시뮬레이션**입니다. QLD 전술타격, SGOV 파킹, 리밸런싱 매도는 반영되지 않습니다.
- **전략B의 유휴 현금은 이자 0%**로 계산했습니다. 실제로는 SGOV에 파킹하므로 전략B가 실제보다 약간 불리하게 나옵니다.
- **과최적화 위험**: 점수 기준(VIX 18, RSI 40, 100점 등)은 최근 시장을 이미 알고 있는 상태에서 정한 값입니다. 과거에 잘 맞는 게 당연할 수 있습니다.
- **표본이 작습니다**: 매수 결정이 수십 회 수준이라 통계적 유의성이 없습니다.
- QQQM은 2020년 10월 상장이라 그 이전 구간은 QQQ로만 검증 가능합니다.
        """)
