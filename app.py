import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime, timedelta

# ==========================================
# 1. データベース設定 & 初期化
# ==========================================
DB_NAME = 'salon.db'

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS reservations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT,
            time TEXT,
            name TEXT,
            phone TEXT,
            email TEXT,
            password TEXT,
            menu TEXT,
            staff TEXT,
            note TEXT,
            status TEXT,
            created_at TEXT
        )
    ''')
    conn.commit()
    conn.close()

init_db()

# ==========================================
# 2. 関数群
# ==========================================
def get_connection():
    return sqlite3.connect(DB_NAME, check_same_thread=False)

def get_active_reservations(date_str):
    conn = get_connection()
    df = pd.read_sql_query(
        "SELECT time FROM reservations WHERE date = ? AND status = 'active'",
        conn, params=(date_str,)
    )
    conn.close()
    return df['time'].tolist()

def add_reservation(data):
    conn = get_connection()
    c = conn.cursor()
    c.execute('''
        INSERT INTO reservations (date, time, name, phone, email, password, menu, staff, note, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', ?)
    ''', (
        data['date'], data['time'], data['name'], data['phone'], 
        data['email'], data['password'], data['menu'], data['staff'], 
        data['note'], datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    ))
    conn.commit()
    conn.close()

def get_all_reservations():
    conn = get_connection()
    df = pd.read_sql_query("SELECT * FROM reservations ORDER BY date DESC, time ASC", conn)
    conn.close()
    return df

def cancel_reservation_logic(res_id):
    conn = get_connection()
    c = conn.cursor()
    c.execute("UPDATE reservations SET status = 'cancelled' WHERE id = ?", (res_id,))
    conn.commit()
    conn.close()

def check_user_booking(email, password):
    conn = get_connection()
    df = pd.read_sql_query(
        "SELECT * FROM reservations WHERE email = ? AND password = ? AND status = 'active'",
        conn, params=(email, password)
    )
    conn.close()
    return df

# ==========================================
# 3. デザイン & UI設定
# ==========================================
st.set_page_config(page_title="J美容院予約", layout="wide")

# CSSでボタンの色を強制的に「青」にする魔法
st.markdown("""
    <style>
    /* メイン背景色 */
    .stApp {
        background-color: #fdfcf0;
    }
    
    /* type="primary" のボタンを青色にする設定 */
    div.stButton > button[kind="primary"] {
        background-color: #007bff !important; /* 鮮やかなブルー */
        color: white !important;
        border: none;
    }
    div.stButton > button[kind="primary"]:hover {
        background-color: #0056b3 !important; /* ホバー時は少し濃い青 */
    }

    /* 満席ボタン（disabled）のスタイル調整 */
    div.stButton > button:disabled {
        background-color: #e0e0e0 !important;
        color: #a0a0a0 !important;
        border: 1px solid #ccc;
    }

    h1 { color: #333; }
    
    /* フッター */
    .footer {
        position: fixed;
        left: 0;
        bottom: 0;
        width: 100%;
        background-color: #f1f1f1;
        color: #555;
        text-align: center;
        padding: 10px;
        font-size: 12px;
        z-index: 999;
    }
    </style>
""", unsafe_allow_html=True)

# セッション状態の初期化
if 'selected_date_log' not in st.session_state:
    st.session_state.selected_date_log = None
if 'selected_time' not in st.session_state:
    st.session_state.selected_time = None

# サイドバー
menu = st.sidebar.selectbox("メニュー選択", ["予約画面", "予約確認", "管理画面"])

# ==========================================
# A. ユーザー予約画面
# ==========================================
if menu == "予約画面":
    st.title("✂️ J美容院 予約画面")
    st.markdown("---")

    # 1. カレンダー (日付選択)
    col1, col2 = st.columns([1, 2])
    with col1:
        st.subheader("1. 日付を選択")
        # 本日から2ヶ月後までを選択可能範囲とする
        min_date = datetime.today().date()
        max_date = min_date + timedelta(days=60)
        
        # カレンダー入力
        selected_date = st.date_input(
            "ご希望の日付を選んでください",
            min_value=min_date,
            max_value=max_date,
            value=min_date
        )
        
        # 日付が変わったら時間選択をリセット
        if st.session_state.selected_date_log != selected_date:
            st.session_state.selected_date_log = selected_date
            st.session_state.selected_time = None
            st.rerun()

    # 2. 時間選択
    with col2:
        st.subheader("2. 時間を選択")
        date_str = selected_date.strftime('%Y-%m-%d')
        active_slots = get_active_reservations(date_str)
        
        time_slots = [f"{h}:00" for h in range(9, 20)] # 9:00〜19:00
        
        cols = st.columns(4)
        for i, time in enumerate(time_slots):
            is_full = time in active_slots
            
            # キーをユニークにする
            btn_key = f"btn_{date_str}_{time}"
            
            with cols[i % 4]:
                if is_full:
                    # 満席：グレーアウト (disabled=True)
                    st.button(f"{time}\n(満)", key=btn_key, disabled=True)
                else:
                    # 空き：青色ボタン (type="primary"を指定し、CSSで青くする)
                    # 選択中の時間は、見た目を変えるロジックを入れるか、そのまま青で押させる
                    if st.button(f"{time}\n(空)", key=btn_key, type="primary"):
                        st.session_state.selected_time = time
                        st.rerun()

    st.markdown("---")

    # 3. 予約フォーム
    if st.session_state.selected_time:
        with st.container():
            # 選択情報の確認表示
            st.info(f"✅ 選択日時: **{date_str} {st.session_state.selected_time}**")
            
            st.subheader("3. 予約情報の入力")
            
            with st.form("booking_form"):
                c1, c2 = st.columns(2)
                with c1:
                    st.markdown("**メニュー (複数選択可)**")
                    menu_cut = st.checkbox("カット")
                    menu_color = st.checkbox("カラー")
                    menu_perm = st.checkbox("パーマ")
                    
                    # リスト作成
                    selected_menus = []
                    if menu_cut: selected_menus.append("カット")
                    if menu_color: selected_menus.append("カラー")
                    if menu_perm: selected_menus.append("パーマ")
                    menu_str = ", ".join(selected_menus)

                    st.markdown("**担当者指名**")
                    staff = st.selectbox("指名する担当者", ["指名なし", "田中", "佐藤"])

                with c2:
                    name = st.text_input("お名前 (必須)")
                    phone = st.text_input("電話番号 (必須)")
                    email = st.text_input("メールアドレス (必須)")
                    password = st.text_input("予約確認用パスワード (必須)", type="password")
                
                note = st.text_area("備考")
                
                # 予約確定ボタン
                submit_btn = st.form_submit_button("予約を確定する")

                if submit_btn:
                    if not name or not phone or not email or not password:
                        st.error("❌ 名前、電話番号、メール、パスワードはすべて必須です。")
                    elif not selected_menus:
                        st.error("❌ メニューを少なくとも1つ選択してください。")
                    else:
                        # 保存処理
                        data = {
                            'date': date_str,
                            'time': st.session_state.selected_time,
                            'name': name, 'phone': phone, 'email': email,
                            'password': password, 'menu': menu_str,
                            'staff': staff, 'note': note
                        }
                        add_reservation(data)
                        
                        st.success("🎉 予約が完了しました！")
                        st.info(f"送信メール(シミュレーション): {name}様 {date_str} {st.session_state.selected_time} で予約承りました。")
                        
                        # 完了後リセット
                        st.session_state.selected_time = None
                        # st.rerun() # 必要に応じてコメントアウト解除

    # フッター
    st.markdown("""
        <div class="footer">
            場所：大阪府大阪市北区鶴野町xxxxxxx<br>
            Copyright © J-online All Rights Reserved<br>
            ※キャンセルの場合はお店に直接TEL連絡してください。
        </div>
    """, unsafe_allow_html=True)

# ==========================================
# A'. ユーザー予約確認
# ==========================================
elif menu == "予約確認":
    st.title("🔍 予約状況の確認")
    with st.form("check_form"):
        email = st.text_input("メールアドレス")
        pwd = st.text_input("パスワード", type="password")
        submitted = st.form_submit_button("確認")
        
    if submitted:
        df = check_user_booking(email, pwd)
        if not df.empty:
            st.success(f"ようこそ {df.iloc[0]['name']} 様")
            for _, row in df.iterrows():
                st.write(f"📅 **{row['date']} {row['time']}** | {row['menu']} | {row['staff']}")
        else:
            st.error("予約が見つかりません")

# ==========================================
# B. 管理者画面
# ==========================================
elif menu == "管理画面":
    st.title("🛠 管理画面")
    
    col1, col2 = st.columns(2)
    admin_id = col1.text_input("ID")
    admin_pass = col2.text_input("PASS", type="password")
    
    if admin_id == "admin" and admin_pass == "pass123":
        st.success("ログイン中")
        
        df = get_all_reservations()
        
        st.subheader("本日の予約")
        today = datetime.today().strftime('%Y-%m-%d')
        st.dataframe(df[(df['date'] == today) & (df['status'] == 'active')])
        
        st.markdown("---")
        st.subheader("予約一覧 & キャンセル操作")
        
        # キャンセル用セレクトボックス
        active_list = df[df['status'] == 'active']
        if not active_list.empty:
            options = active_list.apply(lambda x: f"{x['id']}: {x['date']} {x['time']} {x['name']}", axis=1)
            target = st.selectbox("キャンセル対象を選択", options)
            
            if st.button("キャンセル実行"):
                target_id = int(target.split(":")[0])
                cancel_reservation_logic(target_id)
                st.warning(f"ID {target_id} をキャンセルしました")
                st.rerun()
        
        st.dataframe(df)