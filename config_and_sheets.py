import json
import urllib.request
import pandas as pd
import streamlit as st

# ==========================================================
# 웹 앱 URL, 직원 접속 비밀번호, 삭제용 비밀번호 설정
# ==========================================================
WEB_APP_URL = "https://script.google.com/macros/s/AKfycbxejkORPrLcDPS7hU3wd9a5wRqP828l_t3MqdBJOME0Yq-DFff-AKKbLjnuEhPGT-T2/exec"
APP_ACCESS_PASSWORD = "9900"  # 비워두면("") 비밀번호 화면 생략
DELETE_PASSWORD = "qwer1234!"

DEFAULT_MACHINES = ["프로밧_12kg", "칼레이도_스나이퍼"]

SYSTEM_TABS = {"테이스팅_피드백", "로스터_조정노트", "프로밧_화력프리셋", "시트1", "Sheet1"}

FLAVOR_TAGS = [
    "자스민", "꽃향기", "베르가못", "레몬/라임", "오렌지/시트러스",
    "베리류(딸기/블루베리)", "복숭아/살구", "사과/배", "열대과일", "건과일(건포도/자두)",
    "흑설탕", "캐러멜", "꿀", "바닐라", "밀크초콜릿", "다크초콜릿", "카카오",
    "아몬드", "헤이즐넛", "땅콩", "고소한 곡물",
    "시나몬/스파이스", "허브/티라이크", "스모키", "로스티", "우디",
    "클린컵", "주이시", "실키/크리미", "텁텁함(아스트린젠트)", "탄맛/쓴맛", "풋내(언더디벨롭)", "베이크드(단조로움)",
]


@st.cache_data(show_spinner="구글 시트 데이터를 불러오는 중...")
def fetch_all_sheets(url: str):
    if not url or "여기에_웹앱_URL" in url:
        return None, "config_and_sheets.py의 WEB_APP_URL에 구글 Apps Script 주소를 입력해 주세요."
    try:
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=20) as resp:
            res = json.loads(resp.read().decode("utf-8"))
            if res.get("status") == "ok":
                return res.get("sheets", {}), None
            return None, "시트 데이터를 불러오지 못했습니다."
    except Exception as e:
        return None, f"구글 시트 연결 오류: {e}"


def post_to_sheets(url: str, payload: dict, timeout: int = 60):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def sheet_to_df(sheets_dict: dict, sheet_name: str) -> pd.DataFrame:
    """원본 시트 배열을 복사해 DataFrame으로 변환하고 시트 행 번호(_row_num)를 부여"""
    rows = (sheets_dict or {}).get(sheet_name, [])
    if len(rows) < 2:
        cols = list(rows[0]) if rows else []
        df = pd.DataFrame(columns=cols)
        df["_row_num"] = pd.Series(dtype="int64")
        return df
    headers = list(rows[0])
    body = [list(r) for r in rows[1:]]
    df = pd.DataFrame(body, columns=headers)
    df["_row_num"] = list(range(2, len(rows) + 1))
    return df


def get_machine_list(sheets_dict: dict) -> list:
    """프로밧_12kg를 1순위로 두고 시트의 머신 탭을 정렬"""
    extra = [
        k for k in (sheets_dict or {}).keys()
        if k not in SYSTEM_TABS and k not in DEFAULT_MACHINES
    ]
    return list(DEFAULT_MACHINES) + extra