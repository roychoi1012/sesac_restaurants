import streamlit as st
import pandas as pd
from datetime import datetime
import os
from geopy.geocoders import Nominatim
import time 
import pydeck as pdk 
import numpy as np # np 추가 (데이터프레임 생성에 사용될 경우)

# --- 설정 및 상수 ---
# 페이지 레이아웃 및 제목 설정
st.set_page_config(layout="wide", page_title="🗺️ 나만의 맛집 지도 공유 커뮤니티")
DATA_FILE = 'restaurants_data.csv'

# Nominatim Geocoder 초기화 (무료 지오코딩 서비스)
geolocator = Nominatim(user_agent="restaurant_share_app") 

# --- 회사 위치 설정 (사용자 요청: 서울 중랑구 망우로 313 근사치 좌표) ---
# 이 좌표는 중랑구 망우로 313의 근사치입니다. 필요시 실제 정확한 좌표로 조정해 주세요.
COMPANY_LAT = 37.597148
COMPANY_LON = 127.087381
COMPANY_NAME = "청년취업사관학교 중랑캠퍼스"
# --- 회사 위치 설정 끝 ---


# --- 데이터 로드/저장 함수 ---

def load_data():
    """CSV 파일에서 식당 데이터를 불러옵니다. 좌표(lat, lon) 컬럼이 없으면 새로 추가합니다."""
    if os.path.exists(DATA_FILE):
        try: 
            df = pd.read_csv(DATA_FILE, encoding='utf-8')
            
            # 이전 데이터에 lat/lon 컬럼이 누락된 경우를 대비하여 None으로 초기화합니다.
            if 'lat' not in df.columns or 'lon' not in df.columns:
                 df['lat'] = None
                 df['lon'] = None
                 
            if '날짜' in df.columns:
                df['날짜'] = pd.to_datetime(df['날짜'])
            
            # 지오코딩되지 않은 항목이 있다면, lat/lon 컬럼 타입을 float으로 변환
            if not df.empty and df['lat'].dtype != np.float64:
                 df['lat'] = pd.to_numeric(df['lat'], errors='coerce')
                 df['lon'] = pd.to_numeric(df['lon'], errors='coerce')

            return df.to_dict('records')
        except pd.errors.EmptyDataError: 
            return []
    return []

def save_data(data):
    """현재 데이터를 DataFrame으로 변환하여 CSV 파일에 저장합니다."""
    df_to_save = pd.DataFrame(data)
    
    if not df_to_save.empty and '날짜' in df_to_save.columns:
        df_to_save['날짜'] = df_to_save['날짜'].dt.strftime('%Y-%m-%d %H:%M:%S') 
        
    df_to_save.to_csv(DATA_FILE, index=False, encoding='utf-8-sig')


# --- 지오코딩 및 식당 추가 함수 ---

# @st.cache_data
def geocode_address(address):
    """주소를 위도와 경도로 변환합니다."""
    # Streamlit에서 실행할 때는 Nominatim 대신 Google Maps Geocoding API를 사용하거나, 
    # 안정적인 유료 서비스를 사용하는 것을 추천합니다. 
    # 여기서는 시간 제한을 매우 길게 설정합니다.
    try: 
        # Nominatim 요청 간격 (1초) 유지: 무료 서비스 사용 시 필수
        time.sleep(1) 
        location = geolocator.geocode(address, timeout=10)
        if location:
            return location.latitude, location.longitude
        return None, None
    except Exception: 
        # 오류 발생 시 None 반환
        return None, None

def add_restaurant(name, address, rating, description):
    """새 식당을 추가하고 CSV에 저장합니다."""
    
    # 1. 주소를 좌표로 변환
    # 스피너를 추가하여 지오코딩 중임을 표시
    with st.spinner(f"'{address}' 위치 찾는 중..."):
        lat, lon = geocode_address(address)
    
    if lat is None or lon is None:
        st.error(f"'{address}' 주소의 위치를 찾을 수 없습니다. 상세 주소를 다시 확인해 주세요.")
        return

    # 2. 새 식당 정보 생성 및 세션에 추가
    new_restaurant = {
        'id': st.session_state.next_id,
        '이름': name,
        '주소': address,
        '평점': rating,
        '설명': description,
        '날짜': datetime.now(),
        'lat': lat,  # ⭐ 지도 표시를 위한 핵심 컬럼
        'lon': lon   # ⭐ 지도 표시를 위한 핵심 컬럼
    }
    st.session_state.restaurants.append(new_restaurant)
    st.session_state.next_id += 1
    
    # 3. 데이터 저장
    save_data(st.session_state.restaurants)
    
    st.success(f"**{name}** 식당 정보가 성공적으로 공유 및 저장되었습니다! 🎉")


# --- 세션 상태 초기화 ---
if 'restaurants' not in st.session_state:
    st.session_state.restaurants = load_data()
    
    # ID 초기화
    if st.session_state.restaurants:
        st.session_state.next_id = max(r.get('id', 0) for r in st.session_state.restaurants) + 1
    else:
        st.session_state.next_id = 1


# --- UI 레이아웃 ---

st.title("🗺️ 나만의 맛집 지도 공유 커뮤니티")

# 사이드바: 새 식당 추가 폼
with st.sidebar:
    st.header("➕ 새 식당 정보 공유")
    with st.form("new_restaurant_form", clear_on_submit=True):
        name = st.text_input("식당 이름*", max_chars=50)
        address = st.text_input("상세 주소 (예: 서울 강남구 테헤란로 123)*", max_chars=100) 
        rating = st.slider("평점 (별점)", 1.0, 5.0, 4.0, 0.5)
        description = st.text_area("설명", max_chars=300)
        
        submitted = st.form_submit_button("정보 공유!")
        
        if submitted:
            if name and address:
                add_restaurant(name, address, rating, description)
            else:
                st.error("식당 이름과 상세 주소는 필수 입력 항목입니다.")
    col1, col2, col3 = st.columns([1, 3, 1])
    with col2:
        st.image('https://media2.giphy.com/media/v1.Y2lkPTc5MGI3NjExMmJ0Y3IzbnYycjluOXI3cjBldzY1Mm1sdzVmM2N3Z2xoNDJoc2g2cCZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9Zw/nR4L10XlJcSeQ/giphy.gif', )

# 메인 섹션: 식당 목록 및 지도

st.subheader("📍 공유된 모든 식당")

# DataFrame 변환 및 정리
if not st.session_state.restaurants:
    st.info("아직 공유된 식당 정보가 없습니다. 첫 번째 맛집을 공유해 보세요!")
    df = pd.DataFrame()
else:
    df = pd.DataFrame(st.session_state.restaurants)
    df = df.sort_values(by='평점', ascending=False)
    # 날짜 표시용 컬럼 생성
    df['날짜_표시용'] = pd.to_datetime(df['날짜']).dt.strftime('%Y-%m-%d')


# 1. 검색 및 필터링
if not df.empty:
    search_query = st.text_input("🔍 식당 이름, 주소 또는 설명 검색", "")
    
    # NaN 값 포함 시 오류 방지를 위해 fillna('') 적용
    filtered_df = df[
        df.apply(
            lambda row: search_query.lower() in str(row['이름']).lower() or
                        search_query.lower() in str(row['주소']).lower() or
                        search_query.lower() in str(row['설명']).lower(), 
            axis=1
        )
    ]
    
    # 지도 표시를 위한 필수 컬럼인 'lat', 'lon'을 가진 데이터만 필터링
    map_df = filtered_df.dropna(subset=['lat', 'lon'])
    
    if not map_df.empty:
        st.markdown("### 🗺️ 지도에서 위치 확인 (위성 스타일 적용)")
        
        # --- 회사 위치를 지도 중심에 설정 (사용자 요청 반영) ---
        view_state = pdk.ViewState(
            latitude=COMPANY_LAT, # 중심을 회사 위치로 설정
            longitude=COMPANY_LON, # 중심을 회사 위치로 설정
            zoom=16, # 줌 레벨을 조금 더 올려 회사 위치가 잘 보이도록 조정
            pitch=0,
        )

        # 1. 식당 마커 레이어 (ScatterplotLayer 사용: 안정적인 벡터 마커)
        restaurant_marker_layer = pdk.Layer(
            'ScatterplotLayer',
            data=map_df,
            get_position='[lon, lat]',
            get_fill_color='[255, 69, 0, 200]', # 식당 마커 색상 (주황색, 투명도 200)
            get_radius=5, 
            radius_units='pixels',
            pickable=True,
            auto_highlight=True,
        )

        # 식당 이름 텍스트 레이어
        restaurant_text_layer = pdk.Layer(
            'TextLayer',
            data=map_df,
            get_position='[lon, lat]',
            get_text='이름', 
            get_color='[255, 255, 255, 255]', # 흰색 텍스트
            get_size=5,
            size_units='pixels',
            get_pixel_offset=[0, -25], # 마커 위쪽으로 텍스트 위치 이동 (IconLayer보다 작게 조정)
            pickable=False,
        )

        # --- 2. 회사 위치 레이어 (ScatterplotLayer 사용: 구별되는 벡터 마커) ---
        company_data = pd.DataFrame([
            {'name': COMPANY_NAME, 'lat': COMPANY_LAT, 'lon': COMPANY_LON, '이름': COMPANY_NAME}
        ])
        
        company_marker_layer = pdk.Layer(
            'ScatterplotLayer',
            data=company_data,
            get_position='[lon, lat]',
            get_fill_color='[0, 191, 255, 255]', # 회사 마커 색상 (하늘색)
            get_line_color='[0, 0, 255, 255]',  # 파란색 테두리
            get_line_width=3, # 테두리 두께
            line_width_units='pixels',
            get_radius=10, # 식당보다 크게
            radius_units='pixels',
            pickable=True,
            auto_highlight=True,
        )
        
        # 회사 이름 텍스트 레이어
        company_text_layer = pdk.Layer(
            'TextLayer',
            data=company_data,
            get_position='[lon, lat]',
            get_text='이름', 
            get_color='[0, 191, 255]', # 회사 색상과 맞춤 (하늘색)
            get_size=16,
            size_units='pixels',
            get_pixel_offset=[0, 30], 
            pickable=False,
            font_weight='bold'
        )

        # PyDeck 객체 생성 및 스타일 적용 (모든 레이어 포함)
        r = pdk.Deck(
            layers=[
                restaurant_marker_layer, # 마커 레이어 변경
                restaurant_text_layer,
                company_marker_layer,  # 마커 레이어 변경
                company_text_layer
            ], 
            initial_view_state=view_state,
            map_style='mapbox://styles/mapbox/satellite-streets-v12',
            # 툴팁 기능 (식당 정보 표시)
            tooltip={
                "html": 
                    "<b>장소:</b> {이름}<br/>"
                    "<b>평점:</b> {평점}<br/>"
                    "<b>주소:</b> {주소}<br/>"
                    "<b>설명:</b> {설명}",
                "style": {
                    "backgroundColor": "darkgrey",
                    "color": "white"
                }
            }
        )
        
        # Streamlit에 pydeck 차트 표시
        st.pydeck_chart(r)
    else:
         st.warning("지도에 표시할 수 있는 유효한 좌표를 가진 식당이 없습니다.")

    st.subheader("📝 식당 상세 목록")
    # 지도 표시용 컬럼 제거 후 사용자에게 보여줄 데이터만 정리
    display_df = filtered_df.drop(columns=['id', 'lat', 'lon'], errors='ignore')
    
    # 최종 데이터 표시
    st.dataframe(
        display_df[['이름', '평점', '주소', '설명', '날짜_표시용']],
        use_container_width=True,
        hide_index=True,
        column_order=['날짜_표시용', '이름', '평점', '주소', '설명'],
        column_config={
            "이름": "식당 이름",
            "평점": st.column_config.ProgressColumn( # 💡 수정: ProgressColumn 사용
                "평점",
                format="%.1f / 5.0",
                min_value=1.0,
                max_value=5.0,
                width="small"
            ),
            "주소": "주소",
            "설명": "설명",
            "날짜_표시용": "공유 날짜"
        }
    )

# --- 끝 ---
