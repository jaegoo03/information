import streamlit as st
import pandas as pd
import requests
import re
import html
from urllib.parse import quote

# =========================
# 페이지 기본 설정
# =========================
st.set_page_config(
    page_title="강릉시 종합 정보 웹페이지",
    page_icon="🌊",
    layout="wide"
)

# =========================
# CSS 디자인
# =========================
st.markdown("""
<style>
.main-title {
    font-size: 42px;
    font-weight: 800;
    color: #0B5ED7;
    text-align: center;
    margin-bottom: 10px;
}
.sub-title {
    font-size: 18px;
    color: #555;
    text-align: center;
    margin-bottom: 30px;
}
.weather-card {
    background-color: #F8FAFC;
    padding: 22px;
    border-radius: 18px;
    box-shadow: 0px 3px 10px rgba(0,0,0,0.08);
    margin-bottom: 15px;
}
.info-box {
    background-color: #E0F2FE;
    color: #075985;
    padding: 18px;
    border-radius: 15px;
    font-size: 16px;
    font-weight: 500;
}
.page-box {
    background-color: #F8FAFC;
    padding: 25px;
    border-radius: 18px;
    box-shadow: 0px 3px 10px rgba(0,0,0,0.08);
    margin-top: 20px;
}
.page-box:hover {
    transform: translateY(-3px);
    transition: 0.2s;
    box-shadow: 0px 6px 16px rgba(0,0,0,0.12);
}
.place-card {
    background-color: #FFFFFF;
    padding: 22px;
    border-radius: 18px;
    border: 1px solid #E2E8F0;
    box-shadow: 0px 3px 10px rgba(0,0,0,0.06);
    margin-bottom: 10px;
}
.place-title {
    font-size: 22px;
    font-weight: 800;
    color: #1E293B;
    margin-bottom: 8px;
}
.place-text {
    font-size: 15px;
    color: #475569;
    line-height: 1.6;
}
.tag {
    display: inline-block;
    background-color: #DBEAFE;
    color: #1D4ED8;
    padding: 5px 10px;
    border-radius: 999px;
    font-size: 13px;
    font-weight: 600;
    margin-right: 5px;
}

/* 사이드바 */
.sidebar-title {
    font-size: 26px;
    font-weight: 900;
    color: #0B5ED7;
    margin-bottom: 8px;
}
.sidebar-subtitle {
    font-size: 14px;
    color: #64748B;
    margin-bottom: 18px;
}
div[data-testid="stSidebar"] div.stButton > button {
    width: 100%;
    min-height: 72px;
    text-align: left;
    border-radius: 16px;
    border: 1px solid #E2E8F0;
    background-color: #F8FAFC;
    color: #1E293B;
    padding: 12px 14px;
    margin-bottom: 8px;
    box-shadow: 0px 2px 6px rgba(0,0,0,0.04);
    transition: 0.2s;
    white-space: pre-line;
    line-height: 1.35;
    font-size: 15px;
    font-weight: 700;
}
div[data-testid="stSidebar"] div.stButton > button:hover {
    border-color: #2563EB;
    background-color: #EFF6FF;
    color: #1D4ED8;
    transform: translateY(-2px);
    box-shadow: 0px 5px 12px rgba(37,99,235,0.14);
}
div[data-testid="stSidebar"] div.stButton > button:active {
    transform: translateY(0px);
}
</style>
""", unsafe_allow_html=True)

# =========================
# 강릉시 읍/면/동 좌표 데이터
# =========================
gangneung_locations = {
    "강릉시청": {"lat": 37.7519, "lon": 128.8761},
    "주문진읍": {"lat": 37.8921, "lon": 128.8256},
    "성산면": {"lat": 37.7198, "lon": 128.8356},
    "왕산면": {"lat": 37.5985, "lon": 128.8377},
    "구정면": {"lat": 37.7184, "lon": 128.8895},
    "강동면": {"lat": 37.7287, "lon": 128.9776},
    "옥계면": {"lat": 37.6108, "lon": 129.0352},
    "사천면": {"lat": 37.8243, "lon": 128.8484},
    "연곡면": {"lat": 37.8595, "lon": 128.8266},
    "홍제동": {"lat": 37.7483, "lon": 128.8820},
    "중앙동": {"lat": 37.7547, "lon": 128.8996},
    "옥천동": {"lat": 37.7604, "lon": 128.9057},
    "교1동": {"lat": 37.7644, "lon": 128.8788},
    "교2동": {"lat": 37.7698, "lon": 128.8847},
    "포남1동": {"lat": 37.7703, "lon": 128.9108},
    "포남2동": {"lat": 37.7742, "lon": 128.9162},
    "초당동": {"lat": 37.7912, "lon": 128.9148},
    "송정동": {"lat": 37.7755, "lon": 128.9341},
    "내곡동": {"lat": 37.7445, "lon": 128.8777},
    "강남동": {"lat": 37.7350, "lon": 128.9011},
    "성덕동": {"lat": 37.7542, "lon": 128.9245},
    "경포동": {"lat": 37.7956, "lon": 128.8966}
}

# =========================
# Streamlit Secrets에서 API 키 가져오기
# =========================
def get_secret_value(key):
    try:
        return st.secrets[key]
    except Exception:
        return ""


NAVER_CLIENT_ID = get_secret_value("NAVER_CLIENT_ID")
NAVER_CLIENT_SECRET = get_secret_value("NAVER_CLIENT_SECRET")

# =========================
# 공통 함수
# =========================
def clean_html_text(text):
    if not text:
        return ""
    text = html.unescape(text)
    text = re.sub(r"<.*?>", "", text)
    return text.strip()


def parse_naver_coordinate(value):
    try:
        return float(value) / 10000000
    except Exception:
        return None


def make_naver_detail_url(place_name, link):
    if link:
        return link

    return f"https://search.naver.com/search.naver?query={quote(place_name)}"


# =========================
# 지도용 검색 결과 저장 함수
# =========================
def save_map_results(df, place_type):
    if df is None or df.empty:
        return

    if "saved_places" not in st.session_state:
        st.session_state.saved_places = pd.DataFrame()

    save_df = df.copy()
    save_df["구분"] = place_type

    needed_columns = ["이름", "카테고리", "주소", "도로명주소", "lat", "lon", "구분"]

    for col in needed_columns:
        if col not in save_df.columns:
            save_df[col] = ""

    save_df = save_df[needed_columns]
    save_df = save_df.dropna(subset=["lat", "lon"])

    if save_df.empty:
        return

    st.session_state.saved_places = pd.concat(
        [st.session_state.saved_places, save_df],
        ignore_index=True
    )

    st.session_state.saved_places = st.session_state.saved_places.drop_duplicates(
        subset=["이름", "주소", "도로명주소", "구분"],
        keep="last"
    ).reset_index(drop=True)


# =========================
# 날씨 관련 함수
# =========================
def weather_description(code):
    weather_map = {
        0: "맑음 ☀️",
        1: "대체로 맑음 🌤️",
        2: "부분적으로 흐림 ⛅",
        3: "흐림 ☁️",
        45: "안개 🌫️",
        48: "짙은 안개 🌫️",
        51: "약한 이슬비 🌦️",
        53: "이슬비 🌦️",
        55: "강한 이슬비 🌧️",
        56: "약한 어는 이슬비 🌧️",
        57: "강한 어는 이슬비 🌧️",
        61: "약한 비 🌧️",
        63: "비 🌧️",
        65: "강한 비 🌧️",
        66: "약한 어는 비 🌧️",
        67: "강한 어는 비 🌧️",
        71: "약한 눈 🌨️",
        73: "눈 🌨️",
        75: "강한 눈 ❄️",
        77: "싸락눈 ❄️",
        80: "약한 소나기 🌦️",
        81: "소나기 🌧️",
        82: "강한 소나기 ⛈️",
        85: "약한 눈 소나기 🌨️",
        86: "강한 눈 소나기 ❄️",
        95: "천둥번개 ⛈️",
        96: "우박을 동반한 천둥번개 ⛈️",
        99: "강한 우박을 동반한 천둥번개 ⛈️"
    }
    return weather_map.get(code, "알 수 없음")


def weather_tip(weather_text, temp, wind_speed, humidity):
    if "비" in weather_text or "소나기" in weather_text:
        return "비가 올 수 있으니 우산을 챙기는 것이 좋습니다."
    elif "눈" in weather_text:
        return "눈이 올 수 있으니 이동할 때 미끄러움에 주의하세요."
    elif "안개" in weather_text:
        return "안개가 있을 수 있으니 운전이나 이동 시 시야 확보에 주의하세요."
    elif "천둥" in weather_text:
        return "천둥번개가 예상될 수 있으니 외출 시 안전에 주의하세요."
    elif temp >= 30:
        return "기온이 매우 높습니다. 물을 자주 마시고 더위에 주의하세요."
    elif temp >= 25:
        return "기온이 높은 편입니다. 가벼운 옷차림이 좋습니다."
    elif temp <= 0:
        return "기온이 매우 낮습니다. 방한용품을 챙기고 체온 유지에 신경 쓰세요."
    elif temp <= 5:
        return "쌀쌀한 날씨입니다. 따뜻한 겉옷을 챙기는 것이 좋습니다."
    elif wind_speed >= 10:
        return "바람이 강한 편입니다. 외출 시 바람에 날릴 수 있는 물건을 조심하세요."
    elif humidity >= 80:
        return "습도가 높은 편입니다. 불쾌지수가 높게 느껴질 수 있습니다."
    else:
        return "날씨가 비교적 무난합니다. 외출 전 기온과 강수확률을 확인하세요."


def get_weather(lat, lon):
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={lat}&longitude={lon}"
        "&current=temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m"
        "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max"
        "&timezone=Asia%2FSeoul"
    )

    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException:
        return None


# =========================
# 네이버 검색 API 함수
# =========================
def search_naver_local(query, display=10, sort="random"):
    if not NAVER_CLIENT_ID or not NAVER_CLIENT_SECRET:
        return None, "네이버 API 키가 설정되지 않았습니다."

    url = "https://openapi.naver.com/v1/search/local.json"

    headers = {
        "X-Naver-Client-Id": NAVER_CLIENT_ID,
        "X-Naver-Client-Secret": NAVER_CLIENT_SECRET
    }

    params = {
        "query": query,
        "display": display,
        "start": 1,
        "sort": sort
    }

    try:
        response = requests.get(url, headers=headers, params=params, timeout=10)

        if response.status_code == 401:
            return None, "네이버 API 인증에 실패했습니다. Client ID와 Client Secret을 확인하세요."

        if response.status_code == 429:
            return None, "네이버 API 호출 한도를 초과했을 수 있습니다."

        response.raise_for_status()
        return response.json().get("items", []), None

    except requests.exceptions.RequestException as e:
        return None, f"검색 중 오류가 발생했습니다: {e}"


def search_naver_blog(query, display=10, sort="date"):
    if not NAVER_CLIENT_ID or not NAVER_CLIENT_SECRET:
        return None, "네이버 API 키가 설정되지 않았습니다."

    url = "https://openapi.naver.com/v1/search/blog.json"

    headers = {
        "X-Naver-Client-Id": NAVER_CLIENT_ID,
        "X-Naver-Client-Secret": NAVER_CLIENT_SECRET
    }

    params = {
        "query": query,
        "display": display,
        "start": 1,
        "sort": sort
    }

    try:
        response = requests.get(url, headers=headers, params=params, timeout=10)

        if response.status_code == 401:
            return None, "네이버 API 인증에 실패했습니다. Client ID와 Client Secret을 확인하세요."

        if response.status_code == 429:
            return None, "네이버 API 호출 한도를 초과했을 수 있습니다."

        response.raise_for_status()
        return response.json().get("items", []), None

    except requests.exceptions.RequestException as e:
        return None, f"블로그 검색 중 오류가 발생했습니다: {e}"


def search_naver_news(query, display=10, sort="date"):
    if not NAVER_CLIENT_ID or not NAVER_CLIENT_SECRET:
        return None, "네이버 API 키가 설정되지 않았습니다."

    url = "https://openapi.naver.com/v1/search/news.json"

    headers = {
        "X-Naver-Client-Id": NAVER_CLIENT_ID,
        "X-Naver-Client-Secret": NAVER_CLIENT_SECRET
    }

    params = {
        "query": query,
        "display": display,
        "start": 1,
        "sort": sort
    }

    try:
        response = requests.get(url, headers=headers, params=params, timeout=10)

        if response.status_code == 401:
            return None, "네이버 API 인증에 실패했습니다. Client ID와 Client Secret을 확인하세요."

        if response.status_code == 429:
            return None, "네이버 API 호출 한도를 초과했을 수 있습니다."

        response.raise_for_status()
        return response.json().get("items", []), None

    except requests.exceptions.RequestException as e:
        return None, f"뉴스 검색 중 오류가 발생했습니다: {e}"


# =========================
# 관광지 추천 관련 함수
# =========================
def get_weather_based_keyword(weather_text, temp):
    if "비" in weather_text or "소나기" in weather_text or "눈" in weather_text:
        return "실내 관광지"
    elif temp >= 30:
        return "실내 관광지"
    elif "맑음" in weather_text:
        return "야외 관광지"
    elif "흐림" in weather_text:
        return "관광지"
    else:
        return "관광지"


def build_tour_query(region, theme, use_weather, weather_keyword):
    theme_keywords = {
        "전체": "관광지",
        "바다": "바다 관광지",
        "역사": "역사 관광지",
        "자연": "자연 관광지",
        "실내": "실내 관광지",
        "시장": "시장 관광지",
        "사진 명소": "사진 명소",
        "가족 여행": "가족 여행 관광지",
        "데이트": "데이트 코스"
    }

    base_keyword = theme_keywords.get(theme, "관광지")

    if use_weather and weather_keyword:
        base_keyword = weather_keyword

    if region == "강릉시 전체":
        return f"강릉 {base_keyword}"
    else:
        return f"강릉 {region} {base_keyword}"


def calculate_recommend_score(item, theme, use_weather, weather_keyword):
    title = clean_html_text(item.get("title", ""))
    category = clean_html_text(item.get("category", ""))
    address = clean_html_text(item.get("address", ""))
    road_address = clean_html_text(item.get("roadAddress", ""))

    text = f"{title} {category} {address} {road_address}"

    score = 50

    if "강릉" in text or "강원" in text:
        score += 20

    if theme != "전체" and theme in text:
        score += 10

    if use_weather and weather_keyword:
        if "실내" in weather_keyword and any(word in text for word in ["뮤지엄", "박물관", "미술관", "전시", "체험", "시장", "카페"]):
            score += 15
        elif "야외" in weather_keyword and any(word in text for word in ["해변", "공원", "호수", "정원", "항", "바다"]):
            score += 15

    return min(score, 100)


def make_places_dataframe(items, theme, use_weather, weather_keyword):
    rows = []

    for item in items:
        title = clean_html_text(item.get("title", ""))
        category = clean_html_text(item.get("category", ""))
        address = clean_html_text(item.get("address", ""))
        road_address = clean_html_text(item.get("roadAddress", ""))
        link = item.get("link", "")

        lon = parse_naver_coordinate(item.get("mapx"))
        lat = parse_naver_coordinate(item.get("mapy"))

        score = calculate_recommend_score(item, theme, use_weather, weather_keyword)

        rows.append({
            "이름": title,
            "카테고리": category,
            "주소": address,
            "도로명주소": road_address,
            "링크": link,
            "추천점수": score,
            "lat": lat,
            "lon": lon
        })

    df = pd.DataFrame(rows)

    if not df.empty:
        df = df.sort_values(by="추천점수", ascending=False).reset_index(drop=True)

    return df


# =========================
# 맛집 검색 관련 함수
# =========================
def build_food_query(region, food_type, keyword):
    if keyword.strip():
        base_keyword = keyword.strip()
    else:
        food_keywords = {
            "전체": "맛집",
            "한식": "한식 맛집",
            "초당순두부": "초당순두부 맛집",
            "장칼국수": "장칼국수 맛집",
            "해산물": "해산물 맛집",
            "회": "횟집",
            "닭강정": "닭강정",
            "카페/디저트": "디저트 맛집",
            "분식": "분식 맛집",
            "고기": "고기 맛집"
        }
        base_keyword = food_keywords.get(food_type, "맛집")

    if region == "강릉시 전체":
        return f"강릉 {base_keyword}"
    else:
        return f"강릉 {region} {base_keyword}"


def calculate_food_score(item, food_type):
    title = clean_html_text(item.get("title", ""))
    category = clean_html_text(item.get("category", ""))
    address = clean_html_text(item.get("address", ""))
    road_address = clean_html_text(item.get("roadAddress", ""))

    text = f"{title} {category} {address} {road_address}"

    score = 50

    if "강릉" in text or "강원" in text:
        score += 20

    food_category_words = [
        "음식점", "한식", "중식", "일식", "양식", "분식",
        "카페", "디저트", "해산물", "횟집", "고기", "닭강정",
        "순두부", "칼국수"
    ]

    if any(word in text for word in food_category_words):
        score += 15

    if food_type != "전체":
        related_words = {
            "한식": ["한식", "백반", "국밥", "찌개"],
            "초당순두부": ["순두부", "초당"],
            "장칼국수": ["장칼국수", "칼국수"],
            "해산물": ["해산물", "물회", "대게", "생선", "조개"],
            "회": ["회", "횟집", "수산"],
            "닭강정": ["닭강정", "치킨"],
            "카페/디저트": ["카페", "디저트", "베이커리", "빵", "커피"],
            "분식": ["분식", "떡볶이", "김밥", "튀김"],
            "고기": ["고기", "삼겹살", "갈비", "한우", "돼지"]
        }

        for word in related_words.get(food_type, []):
            if word in text:
                score += 15
                break

    return min(score, 100)


def make_food_dataframe(items, food_type):
    rows = []

    for item in items:
        title = clean_html_text(item.get("title", ""))
        category = clean_html_text(item.get("category", ""))
        address = clean_html_text(item.get("address", ""))
        road_address = clean_html_text(item.get("roadAddress", ""))
        telephone = clean_html_text(item.get("telephone", ""))
        link = item.get("link", "")

        lon = parse_naver_coordinate(item.get("mapx"))
        lat = parse_naver_coordinate(item.get("mapy"))

        score = calculate_food_score(item, food_type)

        rows.append({
            "이름": title,
            "카테고리": category,
            "주소": address,
            "도로명주소": road_address,
            "전화번호": telephone,
            "링크": link,
            "추천점수": score,
            "lat": lat,
            "lon": lon
        })

    df = pd.DataFrame(rows)

    if not df.empty:
        df = df.sort_values(by="추천점수", ascending=False).reset_index(drop=True)

    return df


# =========================
# 카페 검색 관련 함수
# =========================
def build_cafe_query(region, cafe_type, keyword):
    if keyword.strip():
        base_keyword = keyword.strip()
    else:
        cafe_keywords = {
            "전체": "카페",
            "바다뷰": "바다뷰 카페",
            "디저트": "디저트 카페",
            "베이커리": "베이커리 카페",
            "조용한 카페": "조용한 카페",
            "공부하기 좋은 카페": "공부하기 좋은 카페",
            "사진 명소": "사진 명소 카페",
            "데이트": "데이트 카페",
            "커피 전문점": "커피 전문점",
            "브런치": "브런치 카페"
        }
        base_keyword = cafe_keywords.get(cafe_type, "카페")

    if region == "강릉시 전체":
        return f"강릉 {base_keyword}"
    else:
        return f"강릉 {region} {base_keyword}"


def calculate_cafe_score(item, cafe_type):
    title = clean_html_text(item.get("title", ""))
    category = clean_html_text(item.get("category", ""))
    address = clean_html_text(item.get("address", ""))
    road_address = clean_html_text(item.get("roadAddress", ""))

    text = f"{title} {category} {address} {road_address}"

    score = 50

    if "강릉" in text or "강원" in text:
        score += 20

    cafe_category_words = [
        "카페", "디저트", "베이커리", "커피", "브런치",
        "찻집", "케이크", "빵", "로스터리"
    ]

    if any(word in text for word in cafe_category_words):
        score += 15

    if cafe_type != "전체":
        related_words = {
            "바다뷰": ["바다", "해변", "오션", "안목", "경포", "사천", "주문진"],
            "디저트": ["디저트", "케이크", "마카롱", "크로플", "빙수"],
            "베이커리": ["베이커리", "빵", "브레드", "제과"],
            "조용한 카페": ["조용", "감성", "북카페", "라운지"],
            "공부하기 좋은 카페": ["스터디", "공부", "북카페", "조용"],
            "사진 명소": ["감성", "뷰", "포토", "사진", "예쁜"],
            "데이트": ["데이트", "감성", "분위기", "뷰"],
            "커피 전문점": ["커피", "로스터리", "원두", "에스프레소"],
            "브런치": ["브런치", "샌드위치", "샐러드"]
        }

        for word in related_words.get(cafe_type, []):
            if word in text:
                score += 15
                break

    return min(score, 100)


def make_cafe_dataframe(items, cafe_type):
    rows = []

    for item in items:
        title = clean_html_text(item.get("title", ""))
        category = clean_html_text(item.get("category", ""))
        address = clean_html_text(item.get("address", ""))
        road_address = clean_html_text(item.get("roadAddress", ""))
        telephone = clean_html_text(item.get("telephone", ""))
        link = item.get("link", "")

        lon = parse_naver_coordinate(item.get("mapx"))
        lat = parse_naver_coordinate(item.get("mapy"))

        score = calculate_cafe_score(item, cafe_type)

        rows.append({
            "이름": title,
            "카테고리": category,
            "주소": address,
            "도로명주소": road_address,
            "전화번호": telephone,
            "링크": link,
            "추천점수": score,
            "lat": lat,
            "lon": lon
        })

    df = pd.DataFrame(rows)

    if not df.empty:
        df = df.sort_values(by="추천점수", ascending=False).reset_index(drop=True)

    return df


# =========================
# 축제/행사 검색 관련 함수
# =========================
def build_event_query(event_type, keyword):
    if keyword.strip():
        return f"강릉 {keyword.strip()}"

    event_keywords = {
        "전체": "축제 행사",
        "축제": "축제",
        "공연": "공연 행사",
        "전시": "전시 행사",
        "체험": "체험 행사",
        "문화행사": "문화행사",
        "계절행사": "계절 축제",
        "강릉단오제": "강릉단오제",
        "강릉커피축제": "강릉커피축제",
        "경포 벚꽃축제": "경포 벚꽃축제",
        "정동진 해돋이": "정동진 해돋이 행사"
    }

    base_keyword = event_keywords.get(event_type, "축제 행사")
    return f"강릉 {base_keyword}"


def calculate_event_score(item, event_type, source_type):
    title = clean_html_text(item.get("title", ""))
    description = clean_html_text(item.get("description", ""))

    text = f"{title} {description}"

    score = 50

    if "강릉" in text:
        score += 20

    event_words = [
        "축제", "행사", "공연", "전시", "체험", "문화",
        "페스티벌", "단오제", "커피축제", "벚꽃", "해돋이"
    ]

    if any(word in text for word in event_words):
        score += 15

    if event_type != "전체":
        related_words = {
            "축제": ["축제", "페스티벌"],
            "공연": ["공연", "콘서트", "무대", "음악회"],
            "전시": ["전시", "미술", "작품", "갤러리"],
            "체험": ["체험", "프로그램", "참여"],
            "문화행사": ["문화", "예술", "행사"],
            "계절행사": ["봄", "여름", "가을", "겨울", "벚꽃", "해돋이"],
            "강릉단오제": ["단오제"],
            "강릉커피축제": ["커피축제", "커피"],
            "경포 벚꽃축제": ["경포", "벚꽃"],
            "정동진 해돋이": ["정동진", "해돋이", "일출"]
        }

        for word in related_words.get(event_type, []):
            if word in text:
                score += 15
                break

    if source_type == "뉴스":
        score += 5

    return min(score, 100)


def make_event_dataframe(items, event_type, source_type):
    rows = []

    for item in items:
        title = clean_html_text(item.get("title", ""))
        description = clean_html_text(item.get("description", ""))

        link = item.get("link", "")
        blogger_name = clean_html_text(item.get("bloggername", ""))
        post_date = item.get("postdate", "")
        pub_date = item.get("pubDate", "")

        date_value = post_date if post_date else pub_date

        score = calculate_event_score(
            item=item,
            event_type=event_type,
            source_type=source_type
        )

        rows.append({
            "제목": title,
            "내용": description,
            "출처": source_type,
            "작성자/언론사": blogger_name if blogger_name else "뉴스",
            "날짜": date_value,
            "링크": link,
            "추천점수": score
        })

    df = pd.DataFrame(rows)

    if not df.empty:
        df = df.sort_values(by="추천점수", ascending=False).reset_index(drop=True)

    return df


# =========================
# 카드형 통합 메뉴 설정
# =========================
menu_items = {
    "홈": {
        "icon": "🏠",
        "desc": ""
    },
    "날씨 정보": {
        "icon": "🌤️",
        "desc": ""
    },
    "관광지 추천": {
        "icon": "🏖️",
        "desc": ""
    },
    "맛집 검색": {
        "icon": "🍲",
        "desc": ""
    },
    "카페 검색": {
        "icon": "☕",
        "desc": ""
    },
    "축제/행사": {
        "icon": "🎆",
        "desc": ""
    },
    "지도": {
        "icon": "🗺️",
        "desc": ""
    }
}

if "menu" not in st.session_state:
    st.session_state.menu = "홈"


def move_menu(menu_name):
    st.session_state.menu = menu_name
    st.rerun()


st.sidebar.markdown('<div class="sidebar-title">🌊 강릉 정보 메뉴</div>', unsafe_allow_html=True)
st.sidebar.markdown(
    '<div class="sidebar-subtitle">원하는 기능을 선택하세요.</div>',
    unsafe_allow_html=True
)

for menu_name, item in menu_items.items():
    is_active = st.session_state.menu == menu_name

    if is_active:
        button_text = f"✅ {item['icon']} {menu_name}\n{item['desc']}"
    else:
        button_text = f"{item['icon']} {menu_name}\n{item['desc']}"

    if st.sidebar.button(button_text, key=f"sidebar_{menu_name}"):
        move_menu(menu_name)

st.sidebar.markdown("---")
st.sidebar.info("강릉시의 날씨, 관광지, 맛집, 카페, 축제 정보를 확인할 수 있는 웹페이지입니다.")

menu = st.session_state.menu

# =========================
# 공통 제목
# =========================
st.markdown('<div class="main-title">🌊 강릉시 종합 정보 웹페이지</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="sub-title">강릉의 날씨, 관광, 맛집, 카페, 축제 정보를 한눈에 확인하세요.</div>',
    unsafe_allow_html=True
)

# =========================
# 홈 페이지
# =========================
if menu == "홈":
    st.markdown("## 🏠 홈")

    st.markdown("""
    <div class="page-box">
        <h3>강릉시 종합 정보 웹페이지에 오신 것을 환영합니다.</h3>
        <p>
        이 웹페이지는 Python Streamlit을 활용하여 만든 강릉시 정보 제공 프로그램입니다.
        현재는 강릉시 읍/면/동별 날씨 정보, 네이버 지역 검색 API 기반 관광지 추천 기능,
        맛집 검색 기능, 카페 검색 기능, 축제/행사 검색 기능, 통합 지도 기능을 제공합니다.
        </p>
    </div>
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("구현 기능", "날씨 + 관광지 + 맛집 + 카페 + 행사 + 지도")

    with col2:
        st.metric("지역 범위", "강릉시")

    with col3:
        st.metric("개발 도구", "Streamlit")

    st.markdown("## 📌 메뉴 바로가기")

    home_menu_list = [
        ("날씨 정보", "🌤️", "강릉시 읍/면/동별 현재 날씨와 주간 예보를 확인합니다."),
        ("관광지 추천", "🏖️", "테마와 날씨를 바탕으로 강릉 관광지를 추천받습니다."),
        ("맛집 검색", "🍲", "강릉 맛집 정보를 검색합니다."),
        ("카페 검색", "☕", "강릉 카페 정보를 검색합니다."),
        ("축제/행사", "🎆", "강릉 축제와 행사 정보를 확인합니다."),
        ("지도", "🗺️", "체크한 장소들을 지도에서 확인합니다.")
    ]

    for i in range(0, len(home_menu_list), 3):
        cols = st.columns(3)

        for col, menu_data in zip(cols, home_menu_list[i:i + 3]):
            menu_name, icon, desc = menu_data

            with col:
                st.markdown(f"""
                <div class="page-box">
                    <h3>{icon} {menu_name}</h3>
                    <p>{desc}</p>
                </div>
                """, unsafe_allow_html=True)

                if st.button(f"{menu_name} 바로가기", key=f"home_{menu_name}"):
                    move_menu(menu_name)

# =========================
# 날씨 정보 페이지
# =========================
elif menu == "날씨 정보":
    st.markdown("## 🌤️ 강릉시 읍/면/동 날씨 정보")
    st.write("강릉시 내 읍·면·동을 선택하면 해당 지역의 현재 날씨와 주간 예보를 확인할 수 있습니다.")

    selected_location = st.selectbox(
        "강릉시 읍/면/동을 선택하세요",
        list(gangneung_locations.keys())
    )

    lat = gangneung_locations[selected_location]["lat"]
    lon = gangneung_locations[selected_location]["lon"]

    st.markdown("---")

    col_a, col_b, col_c = st.columns(3)

    with col_a:
        st.write(f"선택 지역: **{selected_location}**")

    with col_b:
        st.write(f"위도: `{lat}`")

    with col_c:
        st.write(f"경도: `{lon}`")

    weather_data = get_weather(lat, lon)

    if weather_data is None:
        st.error("날씨 정보를 불러오지 못했습니다. 인터넷 연결 상태를 확인해주세요.")

    else:
        current = weather_data["current"]
        daily = weather_data["daily"]

        temperature = current["temperature_2m"]
        apparent_temperature = current["apparent_temperature"]
        humidity = current["relative_humidity_2m"]
        wind_speed = current["wind_speed_10m"]
        weather_code = current["weather_code"]

        weather_text = weather_description(weather_code)

        st.markdown(f"## 📍 {selected_location} 현재 날씨")

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric("현재 기온", f"{temperature}℃")

        with col2:
            st.metric("체감 온도", f"{apparent_temperature}℃")

        with col3:
            st.metric("습도", f"{humidity}%")

        with col4:
            st.metric("풍속", f"{wind_speed} km/h")

        st.markdown(f"""
        <div class="weather-card">
            <h3>현재 날씨: {weather_text}</h3>
            <p>선택한 지역은 <b>{selected_location}</b>입니다.</p>
        </div>
        """, unsafe_allow_html=True)

        tip = weather_tip(weather_text, temperature, wind_speed, humidity)

        st.markdown(f"""
        <div class="info-box">
            💡 날씨 주의사항: {tip}
        </div>
        """, unsafe_allow_html=True)

        st.markdown("## 📅 주간 날씨 예보")

        forecast_df = pd.DataFrame({
            "날짜": daily["time"],
            "날씨": [weather_description(code) for code in daily["weather_code"]],
            "최고기온(℃)": daily["temperature_2m_max"],
            "최저기온(℃)": daily["temperature_2m_min"],
            "강수확률(%)": daily["precipitation_probability_max"]
        })

        st.dataframe(forecast_df, use_container_width=True)

        st.markdown("## 📝 날씨 요약")

        today_max = forecast_df.loc[0, "최고기온(℃)"]
        today_min = forecast_df.loc[0, "최저기온(℃)"]
        today_rain = forecast_df.loc[0, "강수확률(%)"]

        st.markdown(f"""
        <div class="weather-card">
            <h3>{selected_location} 오늘의 날씨 요약</h3>
            <p>오늘 {selected_location}의 날씨는 <b>{weather_text}</b>입니다.</p>
            <p>현재 기온은 <b>{temperature}℃</b>, 체감 온도는 <b>{apparent_temperature}℃</b>입니다.</p>
            <p>습도는 <b>{humidity}%</b>, 풍속은 <b>{wind_speed} km/h</b>입니다.</p>
            <p>오늘 최고기온은 <b>{today_max}℃</b>, 최저기온은 <b>{today_min}℃</b>로 예상됩니다.</p>
            <p>강수확률은 <b>{today_rain}%</b>입니다.</p>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("## 🗺️ 선택 지역 위치")

        map_df = pd.DataFrame({
            "lat": [lat],
            "lon": [lon]
        })

        st.map(map_df)

# =========================
# 관광지 추천 페이지
# =========================
elif menu == "관광지 추천":
    st.markdown("## 🏖️ 강릉 관광지 추천")
    st.write("테마와 지역을 선택하면 네이버 지역 검색 API를 이용해 강릉 관광지를 추천합니다.")

    if not NAVER_CLIENT_ID or not NAVER_CLIENT_SECRET:
        st.warning("""
        네이버 API 키가 설정되지 않았습니다.

        로컬 실행 시:
        `.streamlit/secrets.toml` 파일을 만들고 아래 내용을 입력하세요.

        NAVER_CLIENT_ID = "발급받은 Client ID"
        NAVER_CLIENT_SECRET = "발급받은 Client Secret"

        Streamlit Community Cloud 배포 시:
        앱 설정의 Secrets에 같은 내용을 입력하세요.
        """)

    col1, col2, col3 = st.columns(3)

    with col1:
        selected_region = st.selectbox(
            "추천 받을 지역",
            ["강릉시 전체"] + list(gangneung_locations.keys())
        )

    with col2:
        selected_theme = st.selectbox(
            "관광 테마",
            [
                "전체",
                "바다",
                "역사",
                "자연",
                "실내",
                "시장",
                "사진 명소",
                "가족 여행",
                "데이트"
            ]
        )

    with col3:
        result_count = st.slider(
            "검색 결과 개수",
            min_value=5,
            max_value=20,
            value=10,
            step=5
        )

    use_weather_recommend = st.checkbox(
        "현재 날씨를 반영해서 추천하기",
        value=True
    )

    weather_keyword = ""

    if use_weather_recommend:
        if selected_region == "강릉시 전체":
            weather_lat = gangneung_locations["강릉시청"]["lat"]
            weather_lon = gangneung_locations["강릉시청"]["lon"]
            weather_region_name = "강릉시청"
        else:
            weather_lat = gangneung_locations[selected_region]["lat"]
            weather_lon = gangneung_locations[selected_region]["lon"]
            weather_region_name = selected_region

        weather_data = get_weather(weather_lat, weather_lon)

        if weather_data:
            current = weather_data["current"]
            current_temp = current["temperature_2m"]
            current_code = current["weather_code"]
            current_weather_text = weather_description(current_code)

            weather_keyword = get_weather_based_keyword(current_weather_text, current_temp)

            st.info(
                f"{weather_region_name} 현재 날씨는 {current_weather_text}, "
                f"기온은 {current_temp}℃입니다. "
                f"추천 검색 키워드는 '{weather_keyword}'입니다."
            )

        else:
            st.warning("날씨 정보를 가져오지 못해 테마 기준으로만 관광지를 추천합니다.")

    query = build_tour_query(
        region=selected_region,
        theme=selected_theme,
        use_weather=use_weather_recommend,
        weather_keyword=weather_keyword
    )

    st.markdown("### 🔍 검색 조건")
    st.write(f"검색어: **{query}**")

    search_button = st.button("관광지 추천 검색하기", type="primary")

    if search_button:
        items, error = search_naver_local(
            query=query,
            display=result_count,
            sort="random"
        )

        if error:
            st.error(error)

        elif not items:
            st.warning("검색 결과가 없습니다. 다른 지역이나 테마를 선택해보세요.")

        else:
            result_df = make_places_dataframe(
                items=items,
                theme=selected_theme,
                use_weather=use_weather_recommend,
                weather_keyword=weather_keyword
            )

            st.session_state.tour_result_df = result_df

    if "tour_result_df" in st.session_state and not st.session_state.tour_result_df.empty:
        result_df = st.session_state.tour_result_df

        st.markdown("## ✅ 추천 관광지 결과")
        st.caption("지도에 표시하고 싶은 관광지만 체크한 뒤 저장 버튼을 누르세요.")

        selected_tour_rows = []

        for idx, row in result_df.iterrows():
            place_name = row["이름"]
            category = row["카테고리"] if row["카테고리"] else "카테고리 정보 없음"
            address = row["도로명주소"] if row["도로명주소"] else row["주소"]
            link = row["링크"]
            score = row["추천점수"]

            detail_url = make_naver_detail_url(place_name, link)

            st.markdown(f"""
            <div class="place-card">
                <div class="place-title">{idx + 1}. {place_name}</div>
                <span class="tag">{category}</span>
                <span class="tag">추천점수 {score}점</span>
                <p class="place-text"><b>주소:</b> {address}</p>
                <p class="place-text">
                    <a href="{detail_url}" target="_blank">네이버에서 자세히 보기</a>
                </p>
            </div>
            """, unsafe_allow_html=True)

            show_on_map = st.checkbox(
                "이 관광지를 지도에 표시",
                value=False,
                key=f"tour_map_{idx}_{place_name}"
            )

            if show_on_map:
                selected_tour_rows.append(row)

        if selected_tour_rows:
            selected_tour_df = pd.DataFrame(selected_tour_rows)

            if st.button("선택한 관광지를 지도에 저장하기", key="save_tour_map"):
                save_map_results(selected_tour_df, "관광지")
                st.success("선택한 관광지가 지도에 저장되었습니다.")
        else:
            st.info("지도에 표시할 관광지를 선택하세요.")

        st.markdown("## 🗺️ 현재 검색 결과 지도")

        map_df = result_df.dropna(subset=["lat", "lon"])[["lat", "lon", "이름"]]

        if not map_df.empty:
            st.map(map_df)
        else:
            st.info("지도에 표시할 수 있는 좌표 정보가 없습니다.")

        st.markdown("## 📋 검색 결과 표")
        st.dataframe(
            result_df[["이름", "카테고리", "주소", "도로명주소", "추천점수"]],
            use_container_width=True
        )

# =========================
# 맛집 검색 페이지
# =========================
elif menu == "맛집 검색":
    st.markdown("## 🍲 강릉 맛집 검색")
    st.write("지역과 음식 종류를 선택하면 네이버 지역 검색 API를 이용해 강릉 맛집 정보를 검색합니다.")

    if not NAVER_CLIENT_ID or not NAVER_CLIENT_SECRET:
        st.warning("""
        네이버 API 키가 설정되지 않았습니다.

        로컬 실행 시:
        `.streamlit/secrets.toml` 파일을 만들고 아래 내용을 입력하세요.

        NAVER_CLIENT_ID = "발급받은 Client ID"
        NAVER_CLIENT_SECRET = "발급받은 Client Secret"

        Streamlit Community Cloud 배포 시:
        앱 설정의 Secrets에 같은 내용을 입력하세요.
        """)

    col1, col2, col3 = st.columns(3)

    with col1:
        selected_food_region = st.selectbox(
            "검색할 지역",
            ["강릉시 전체"] + list(gangneung_locations.keys()),
            key="food_region"
        )

    with col2:
        selected_food_type = st.selectbox(
            "음식 종류",
            [
                "전체",
                "한식",
                "초당순두부",
                "장칼국수",
                "해산물",
                "회",
                "닭강정",
                "카페/디저트",
                "분식",
                "고기"
            ],
            key="food_type"
        )

    with col3:
        food_result_count = st.slider(
            "검색 결과 개수",
            min_value=5,
            max_value=20,
            value=10,
            step=5,
            key="food_result_count"
        )

    custom_food_keyword = st.text_input(
        "직접 검색어 입력",
        placeholder="예: 강릉 막국수, 강릉 물회, 강릉 중앙시장 먹거리",
        key="custom_food_keyword"
    )

    food_sort_option = st.selectbox(
        "정렬 방식",
        ["관련도순", "이름순"],
        key="food_sort_option"
    )

    if food_sort_option == "관련도순":
        naver_sort = "random"
    else:
        naver_sort = "comment"

    food_query = build_food_query(
        region=selected_food_region,
        food_type=selected_food_type,
        keyword=custom_food_keyword
    )

    st.markdown("### 🔍 검색 조건")
    st.write(f"검색어: **{food_query}**")

    food_search_button = st.button("맛집 검색하기", type="primary")

    if food_search_button:
        items, error = search_naver_local(
            query=food_query,
            display=food_result_count,
            sort=naver_sort
        )

        if error:
            st.error(error)

        elif not items:
            st.warning("검색 결과가 없습니다. 다른 음식 종류나 검색어를 입력해보세요.")

        else:
            food_df = make_food_dataframe(
                items=items,
                food_type=selected_food_type
            )

            st.session_state.food_result_df = food_df

    if "food_result_df" in st.session_state and not st.session_state.food_result_df.empty:
        food_df = st.session_state.food_result_df

        st.markdown("## ✅ 맛집 검색 결과")
        st.caption("지도에 표시하고 싶은 맛집만 체크한 뒤 저장 버튼을 누르세요.")

        selected_food_rows = []

        for idx, row in food_df.iterrows():
            food_name = row["이름"]
            category = row["카테고리"] if row["카테고리"] else "카테고리 정보 없음"
            address = row["도로명주소"] if row["도로명주소"] else row["주소"]
            telephone = row["전화번호"] if row["전화번호"] else "전화번호 정보 없음"
            link = row["링크"]
            score = row["추천점수"]

            detail_url = make_naver_detail_url(food_name, link)

            st.markdown(f"""
            <div class="place-card">
                <div class="place-title">{idx + 1}. {food_name}</div>
                <span class="tag">{category}</span>
                <span class="tag">추천점수 {score}점</span>
                <p class="place-text"><b>주소:</b> {address}</p>
                <p class="place-text"><b>전화번호:</b> {telephone}</p>
                <p class="place-text">
                    <a href="{detail_url}" target="_blank">네이버에서 자세히 보기</a>
                </p>
            </div>
            """, unsafe_allow_html=True)

            show_on_map = st.checkbox(
                "이 맛집을 지도에 표시",
                value=False,
                key=f"food_map_{idx}_{food_name}"
            )

            if show_on_map:
                selected_food_rows.append(row)

        if selected_food_rows:
            selected_food_df = pd.DataFrame(selected_food_rows)

            if st.button("선택한 맛집을 지도에 저장하기", key="save_food_map"):
                save_map_results(selected_food_df, "맛집")
                st.success("선택한 맛집이 지도에 저장되었습니다.")
        else:
            st.info("지도에 표시할 맛집을 선택하세요.")

        st.markdown("## 🗺️ 현재 검색 결과 지도")

        food_map_df = food_df.dropna(subset=["lat", "lon"])[["lat", "lon", "이름"]]

        if not food_map_df.empty:
            st.map(food_map_df)
        else:
            st.info("지도에 표시할 수 있는 좌표 정보가 없습니다.")

        st.markdown("## 📋 검색 결과 표")

        st.dataframe(
            food_df[["이름", "카테고리", "주소", "도로명주소", "전화번호", "추천점수"]],
            use_container_width=True
        )

# =========================
# 카페 검색 페이지
# =========================
elif menu == "카페 검색":
    st.markdown("## ☕ 강릉 카페 검색")
    st.write("지역과 카페 유형을 선택하면 네이버 지역 검색 API를 이용해 강릉 카페 정보를 검색합니다.")

    if not NAVER_CLIENT_ID or not NAVER_CLIENT_SECRET:
        st.warning("""
        네이버 API 키가 설정되지 않았습니다.

        로컬 실행 시:
        `.streamlit/secrets.toml` 파일을 만들고 아래 내용을 입력하세요.

        NAVER_CLIENT_ID = "발급받은 Client ID"
        NAVER_CLIENT_SECRET = "발급받은 Client Secret"

        Streamlit Community Cloud 배포 시:
        앱 설정의 Secrets에 같은 내용을 입력하세요.
        """)

    col1, col2, col3 = st.columns(3)

    with col1:
        selected_cafe_region = st.selectbox(
            "검색할 지역",
            ["강릉시 전체"] + list(gangneung_locations.keys()),
            key="cafe_region"
        )

    with col2:
        selected_cafe_type = st.selectbox(
            "카페 유형",
            [
                "전체",
                "바다뷰",
                "디저트",
                "베이커리",
                "조용한 카페",
                "공부하기 좋은 카페",
                "사진 명소",
                "데이트",
                "커피 전문점",
                "브런치"
            ],
            key="cafe_type"
        )

    with col3:
        cafe_result_count = st.slider(
            "검색 결과 개수",
            min_value=5,
            max_value=20,
            value=10,
            step=5,
            key="cafe_result_count"
        )

    custom_cafe_keyword = st.text_input(
        "직접 검색어 입력",
        placeholder="예: 강릉 안목해변 카페, 강릉 베이커리 카페, 강릉 조용한 카페",
        key="custom_cafe_keyword"
    )

    cafe_sort_option = st.selectbox(
        "정렬 방식",
        ["관련도순", "이름순"],
        key="cafe_sort_option"
    )

    if cafe_sort_option == "관련도순":
        naver_sort = "random"
    else:
        naver_sort = "comment"

    cafe_query = build_cafe_query(
        region=selected_cafe_region,
        cafe_type=selected_cafe_type,
        keyword=custom_cafe_keyword
    )

    st.markdown("### 🔍 검색 조건")
    st.write(f"검색어: **{cafe_query}**")

    cafe_search_button = st.button("카페 검색하기", type="primary")

    if cafe_search_button:
        items, error = search_naver_local(
            query=cafe_query,
            display=cafe_result_count,
            sort=naver_sort
        )

        if error:
            st.error(error)

        elif not items:
            st.warning("검색 결과가 없습니다. 다른 카페 유형이나 검색어를 입력해보세요.")

        else:
            cafe_df = make_cafe_dataframe(
                items=items,
                cafe_type=selected_cafe_type
            )

            st.session_state.cafe_result_df = cafe_df

    if "cafe_result_df" in st.session_state and not st.session_state.cafe_result_df.empty:
        cafe_df = st.session_state.cafe_result_df

        st.markdown("## ✅ 카페 검색 결과")
        st.caption("지도에 표시하고 싶은 카페만 체크한 뒤 저장 버튼을 누르세요.")

        selected_cafe_rows = []

        for idx, row in cafe_df.iterrows():
            cafe_name = row["이름"]
            category = row["카테고리"] if row["카테고리"] else "카테고리 정보 없음"
            address = row["도로명주소"] if row["도로명주소"] else row["주소"]
            telephone = row["전화번호"] if row["전화번호"] else "전화번호 정보 없음"
            link = row["링크"]
            score = row["추천점수"]

            detail_url = make_naver_detail_url(cafe_name, link)

            st.markdown(f"""
            <div class="place-card">
                <div class="place-title">{idx + 1}. {cafe_name}</div>
                <span class="tag">{category}</span>
                <span class="tag">추천점수 {score}점</span>
                <p class="place-text"><b>주소:</b> {address}</p>
                <p class="place-text"><b>전화번호:</b> {telephone}</p>
                <p class="place-text">
                    <a href="{detail_url}" target="_blank">네이버에서 자세히 보기</a>
                </p>
            </div>
            """, unsafe_allow_html=True)

            show_on_map = st.checkbox(
                "이 카페를 지도에 표시",
                value=False,
                key=f"cafe_map_{idx}_{cafe_name}"
            )

            if show_on_map:
                selected_cafe_rows.append(row)

        if selected_cafe_rows:
            selected_cafe_df = pd.DataFrame(selected_cafe_rows)

            if st.button("선택한 카페를 지도에 저장하기", key="save_cafe_map"):
                save_map_results(selected_cafe_df, "카페")
                st.success("선택한 카페가 지도에 저장되었습니다.")
        else:
            st.info("지도에 표시할 카페를 선택하세요.")

        st.markdown("## 🗺️ 현재 검색 결과 지도")

        cafe_map_df = cafe_df.dropna(subset=["lat", "lon"])[["lat", "lon", "이름"]]

        if not cafe_map_df.empty:
            st.map(cafe_map_df)
        else:
            st.info("지도에 표시할 수 있는 좌표 정보가 없습니다.")

        st.markdown("## 📋 검색 결과 표")

        st.dataframe(
            cafe_df[["이름", "카테고리", "주소", "도로명주소", "전화번호", "추천점수"]],
            use_container_width=True
        )

# =========================
# 축제/행사 페이지
# =========================
elif menu == "축제/행사":
    st.markdown("## 🎆 강릉 축제/행사 정보")
    st.write("축제나 행사 유형을 선택하면 네이버 블로그/뉴스 검색 API를 이용해 관련 정보를 검색합니다.")

    if not NAVER_CLIENT_ID or not NAVER_CLIENT_SECRET:
        st.warning("""
        네이버 API 키가 설정되지 않았습니다.

        로컬 실행 시:
        `.streamlit/secrets.toml` 파일을 만들고 아래 내용을 입력하세요.

        NAVER_CLIENT_ID = "발급받은 Client ID"
        NAVER_CLIENT_SECRET = "발급받은 Client Secret"

        Streamlit Community Cloud 배포 시:
        앱 설정의 Secrets에 같은 내용을 입력하세요.
        """)

    col1, col2, col3 = st.columns(3)

    with col1:
        selected_event_type = st.selectbox(
            "행사 유형",
            [
                "전체",
                "축제",
                "공연",
                "전시",
                "체험",
                "문화행사",
                "계절행사",
                "강릉단오제",
                "강릉커피축제",
                "경포 벚꽃축제",
                "정동진 해돋이"
            ],
            key="event_type"
        )

    with col2:
        selected_event_source = st.selectbox(
            "검색 출처",
            [
                "블로그 + 뉴스",
                "블로그",
                "뉴스"
            ],
            key="event_source"
        )

    with col3:
        event_result_count = st.slider(
            "검색 결과 개수",
            min_value=5,
            max_value=20,
            value=10,
            step=5,
            key="event_result_count"
        )

    custom_event_keyword = st.text_input(
        "직접 검색어 입력",
        placeholder="예: 강릉 5월 축제, 강릉 공연, 강릉 전시회",
        key="custom_event_keyword"
    )

    event_sort_option = st.selectbox(
        "정렬 방식",
        ["최신순", "관련도순"],
        key="event_sort_option"
    )

    if event_sort_option == "최신순":
        search_sort = "date"
    else:
        search_sort = "sim"

    event_query = build_event_query(
        event_type=selected_event_type,
        keyword=custom_event_keyword
    )

    st.markdown("### 🔍 검색 조건")
    st.write(f"검색어: **{event_query}**")

    st.caption("※ 검색 결과는 네이버 블로그/뉴스 검색 결과를 기반으로 하므로, 실제 행사 일정은 링크를 눌러 최신 내용을 확인하는 것이 좋습니다.")

    event_search_button = st.button("축제/행사 검색하기", type="primary")

    if event_search_button:
        event_dfs = []

        if selected_event_source in ["블로그 + 뉴스", "블로그"]:
            blog_items, blog_error = search_naver_blog(
                query=event_query,
                display=event_result_count,
                sort=search_sort
            )

            if blog_error:
                st.error(blog_error)
            elif blog_items:
                blog_df = make_event_dataframe(
                    items=blog_items,
                    event_type=selected_event_type,
                    source_type="블로그"
                )
                event_dfs.append(blog_df)

        if selected_event_source in ["블로그 + 뉴스", "뉴스"]:
            news_items, news_error = search_naver_news(
                query=event_query,
                display=event_result_count,
                sort=search_sort
            )

            if news_error:
                st.error(news_error)
            elif news_items:
                news_df = make_event_dataframe(
                    items=news_items,
                    event_type=selected_event_type,
                    source_type="뉴스"
                )
                event_dfs.append(news_df)

        if not event_dfs:
            st.warning("검색 결과가 없습니다. 다른 행사 유형이나 검색어를 입력해보세요.")

        else:
            event_df = pd.concat(event_dfs, ignore_index=True)
            event_df = event_df.sort_values(by="추천점수", ascending=False).reset_index(drop=True)

            st.session_state.event_result_df = event_df

    if "event_result_df" in st.session_state and not st.session_state.event_result_df.empty:
        event_df = st.session_state.event_result_df

        st.markdown("## ✅ 축제/행사 검색 결과")

        for idx, row in event_df.iterrows():
            event_title = row["제목"]
            event_desc = row["내용"] if row["내용"] else "내용 정보 없음"
            source = row["출처"]
            writer = row["작성자/언론사"]
            date_value = row["날짜"] if row["날짜"] else "날짜 정보 없음"
            link = row["링크"]
            score = row["추천점수"]

            link_html = ""
            if link:
                link_html = f'<p class="place-text"><a href="{link}" target="_blank">자세히 보기</a></p>'

            st.markdown(f"""
            <div class="place-card">
                <div class="place-title">{idx + 1}. {event_title}</div>
                <span class="tag">{source}</span>
                <span class="tag">추천점수 {score}점</span>
                <p class="place-text"><b>요약:</b> {event_desc}</p>
                <p class="place-text"><b>작성자/언론사:</b> {writer}</p>
                <p class="place-text"><b>날짜:</b> {date_value}</p>
                {link_html}
            </div>
            """, unsafe_allow_html=True)

        st.markdown("## 📋 검색 결과 표")

        st.dataframe(
            event_df[["제목", "출처", "작성자/언론사", "날짜", "추천점수"]],
            use_container_width=True
        )

# =========================
# 지도 페이지
# =========================
elif menu == "지도":
    st.markdown("## 🗺️ 강릉 장소 통합 지도")
    st.write("관광지, 맛집, 카페 메뉴에서 체크 후 저장한 장소만 지도에서 확인할 수 있습니다.")

    if "saved_places" not in st.session_state or st.session_state.saved_places.empty:
        st.markdown("""
        <div class="page-box">
            <h3>아직 지도에 표시할 장소가 없습니다.</h3>
            <p>
            관광지 추천, 맛집 검색, 카페 검색 메뉴에서 검색 결과를 확인한 뒤
            지도에 표시할 항목을 체크하고 저장 버튼을 눌러주세요.
            </p>
        </div>
        """, unsafe_allow_html=True)

        st.info("먼저 관광지 추천, 맛집 검색, 카페 검색 중 하나를 실행하고 장소를 저장해보세요.")

    else:
        saved_df = st.session_state.saved_places.copy()

        st.markdown("### 📌 지도 표시 옵션")

        col1, col2, col3 = st.columns(3)

        with col1:
            selected_types = st.multiselect(
                "표시할 장소 유형",
                sorted(saved_df["구분"].dropna().unique().tolist()),
                default=sorted(saved_df["구분"].dropna().unique().tolist())
            )

        with col2:
            search_place_keyword = st.text_input(
                "장소명 검색",
                placeholder="예: 경포, 안목, 순두부"
            )

        with col3:
            st.write("")
            st.write("")
            if st.button("저장된 장소 초기화"):
                st.session_state.saved_places = pd.DataFrame()
                st.success("저장된 장소를 초기화했습니다.")
                st.rerun()

        filtered_map_df = saved_df.copy()

        if selected_types:
            filtered_map_df = filtered_map_df[
                filtered_map_df["구분"].isin(selected_types)
            ]

        if search_place_keyword.strip():
            keyword = search_place_keyword.strip()

            filtered_map_df = filtered_map_df[
                filtered_map_df["이름"].str.contains(keyword, case=False, na=False) |
                filtered_map_df["카테고리"].str.contains(keyword, case=False, na=False) |
                filtered_map_df["주소"].str.contains(keyword, case=False, na=False) |
                filtered_map_df["도로명주소"].str.contains(keyword, case=False, na=False)
            ]

        filtered_map_df = filtered_map_df.dropna(subset=["lat", "lon"])

        st.markdown("### 🗺️ 지도")

        if filtered_map_df.empty:
            st.warning("조건에 맞는 장소가 없습니다.")
        else:
            st.map(filtered_map_df[["lat", "lon"]])

            st.markdown("### 📋 지도에 표시된 장소 목록")

            display_df = filtered_map_df.copy()

            display_df["표시주소"] = display_df.apply(
                lambda row: row["도로명주소"] if row["도로명주소"] else row["주소"],
                axis=1
            )

            st.dataframe(
                display_df[["구분", "이름", "카테고리", "표시주소"]],
                use_container_width=True
            )

            st.markdown("### 📍 장소 카드")

            for idx, row in display_df.iterrows():
                place_name = row["이름"]
                place_type = row["구분"]
                category = row["카테고리"] if row["카테고리"] else "카테고리 정보 없음"
                address = row["표시주소"] if row["표시주소"] else "주소 정보 없음"

                st.markdown(f"""
                <div class="place-card">
                    <div class="place-title">{place_name}</div>
                    <span class="tag">{place_type}</span>
                    <span class="tag">{category}</span>
                    <p class="place-text"><b>주소:</b> {address}</p>
                </div>
                """, unsafe_allow_html=True)
