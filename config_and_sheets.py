import json
import re
import urllib.error
import urllib.request
import pandas as pd
import streamlit as st

# Streamlit Secrets에서 환경변수 로드 (없을 경우 기본값 사용)
APP_ACCESS_PASSWORD = st.secrets.get("APP_ACCESS_PASSWORD", "crackers1234")import json
import re
import urllib.error
import urllib.request
import pandas as pd
import streamlit as st

# Streamlit Secrets에서 환경변수 로드 (없을 경우 기본값 사용)
APP_ACCESS_PASSWORD = st.secrets.get("APP_ACCESS_PASSWORD", "crackers1234")
DELETE_PASSWORD = st.secrets.get("DELETE_PASSWORD", "crackers9999")
WEB_APP_URL = st.secrets.get("WEB_APP_URL", "")

# 시스템 전용 시트 목록 (머신 시트 자동 분류 시 제외)
SYSTEM_SHEETS = {
    "테이스팅_피드백",
    "로스터_조정노트",
    "프로밧_화력프리셋",
    "원두_별칭설정",
    "설정",
    "config",
}

# 기본 원두 별칭 (시트 설정 전에도 동작)
DEFAULT_BEAN_ALIASES = {
    "rehearsal": "리허설",
    "curtain call": "커튼콜",
    "curtaincall": "커튼콜",
}

# 커핑휠 기반 맛 태그 목록
FLAVOR_TAGS = [
    "플로럴(자스민/꽃향)",
    "시트러스(레몬/오렌지/자몽)",
    "베리류(딸기/블루베리/라즈베리)",
    "핵과류(복숭아/살구/자두)",
    "열대과일(망고/파인애플)",
    "사과/배/포도",
    "브라운슈거/카라멜",
    "꿀/메이플시럽",
    "밀크초콜릿",
    "다크초콜릿/카카오",
    "견과류(아몬드/헤이즐넛)",
    "구운곡물/비스킷",
    "스파이시(시나몬/정향)",
    "허브/티라이크",
    "발효/와이니",
    "스모키/로스티",
    "떫음/아스트린젠트",
    "풋내/그린",
]


def canonical_alias_key(text: str) -> str:
    """공백, 하이픈, 언더바, 괄호, 대소문자를 모두 제거해 비교용 키를 생성합니다."""
    return re.sub(r"[\s_\-()\[\]{}]+", "", str(text or "").strip().lower())


def extract_bean_alias_map(sheets_data: dict) -> dict:
    """구글 시트(원두_별칭설정)에서 {비교키: 표준 원두명} 매핑 사전을 생성합니다."""
    alias_map = {}
    for k, v in DEFAULT_BEAN_ALIASES.items():
        ck = canonical_alias_key(k)
        if ck:
            alias_map[ck] = v

    if not isinstance(sheets_data, dict):
        return alias_map

    raw_rows = sheets_data.get("원두_별칭설정", [])
    if not raw_rows or len(raw_rows) < 2:
        return alias_map

    for r in raw_rows[1:]:
        if not isinstance(r, (list, tuple)) or len(r) < 2:
            continue
        std_name = str(r[0] or "").strip()
        aliases_raw = str(r[1] or "").strip()
        if not std_name:
            continue

        std_key = canonical_alias_key(std_name)
        if std_key:
            alias_map[std_key] = std_name

        for part in re.split(r"[,;/\n]+", aliases_raw):
            token = part.strip()
            ck = canonical_alias_key(token)
            if ck:
                alias_map[ck] = std_name

    return alias_map


def normalize_bean_label(raw_name: str, alias_map: dict) -> str:
    """별칭 사전을 이용해 원두 표기를 표준 원두명으로 통일합니다."""
    s = re.sub(r"\s+", " ", str(raw_name or "")).strip()
    if not s or not alias_map:
        return s

    full_key = canonical_alias_key(s)
    if full_key in alias_map:
        return alias_map[full_key]

    tokens = s.split(" ")
    replaced = []
    for tok in tokens:
        tk = canonical_alias_key(tok)
        replaced.append(alias_map.get(tk, tok))
    joined = " ".join(replaced).strip()
    joined_key = canonical_alias_key(joined)
    return alias_map.get(joined_key, joined)


@st.cache_data(ttl=120, show_spinner=False)
def fetch_all_sheets(web_app_url: str):
    """Google Apps Script Web App에서 전체 시트 데이터를 가져옵니다."""
    if not web_app_url or not str(web_app_url).strip():
        return {}, "WEB_APP_URL이 설정되지 않았습니다. Streamlit Secrets를 확인해 주세요."

    try:
        req = urllib.request.Request(str(web_app_url).strip(), method="GET")
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw_text = resp.read().decode("utf-8", errors="replace").strip()

        if not raw_text:
            return {}, "Google Apps Script(doGet)에서 빈 응답을 반환했습니다."

        data = json.loads(raw_text)
        if isinstance(data, dict) and data.get("status") == "error":
            return {}, f"Apps Script 조회 오류: {data.get('message', '알 수 없는 오류')}"

        if isinstance(data, dict) and "sheets" in data:
            return data["sheets"], None
        if isinstance(data, dict):
            return data, None

        return {}, "시트 데이터 형식이 올바르지 않습니다."
    except Exception as e:
        return {}, f"구글 시트 데이터 불러오기 실패: {e}"


def get_machine_list(sheets_data: dict) -> list:
    """전체 시트 중 시스템 시트를 제외한 로스팅 머신 시트 목록을 반환합니다."""
    if not isinstance(sheets_data, dict):
        return ["프로밧_12kg", "칼레이도_스나이퍼"]

    machines = [
        name for name in sheets_data.keys()
        if str(name).strip() and str(name).strip() not in SYSTEM_SHEETS
    ]
    return machines if machines else ["프로밧_12kg", "칼레이도_스나이퍼"]


def sheet_to_df(sheets_data: dict, sheet_name: str) -> pd.DataFrame:
    """2차원 리스트 시트 데이터를 실제 시트 행 번호(_row_num) 포함 DataFrame으로 변환합니다."""
    if not isinstance(sheets_data, dict):
        return pd.DataFrame()

    raw_rows = sheets_data.get(sheet_name, [])
    if not raw_rows or len(raw_rows) < 2:
        return pd.DataFrame()

    raw_headers = [str(h).strip() for h in raw_rows[0]]
    if not any(raw_headers):
        return pd.DataFrame()

    headers = []
    seen = {}
    for idx, h in enumerate(raw_headers):
        base = h if h else f"col_{idx + 1}"
        if base in seen:
            seen[base] += 1
            headers.append(f"{base}_{seen[base]}")
        else:
            seen[base] = 1
            headers.append(base)

    num_cols = len(headers)
    normalized_rows = []
    for sheet_row_idx, r in enumerate(raw_rows[1:], start=2):
        row_list = list(r) if isinstance(r, (list, tuple)) else [r]
        if not any(str(cell).strip() for cell in row_list):
            continue
        if len(row_list) < num_cols:
            row_list.extend([""] * (num_cols - len(row_list)))
        elif len(row_list) > num_cols:
            row_list = row_list[:num_cols]
        row_list.append(sheet_row_idx)
        normalized_rows.append(row_list)

    full_cols = headers + ["_row_num"]
    if not normalized_rows:
        return pd.DataFrame(columns=full_cols)

    df = pd.DataFrame(normalized_rows, columns=full_cols)

    if sheet_name != "원두_별칭설정" and "원두" in df.columns:
        alias_map = extract_bean_alias_map(sheets_data)
        df["원두"] = df["원두"].apply(lambda x: normalize_bean_label(x, alias_map))

    return df


def post_to_sheets(web_app_url: str, payload: dict):
    """Google Apps Script Web App으로 JSON 데이터를 전송하고 결과를 검증합니다."""
    if not web_app_url or not str(web_app_url).strip():
        raise ValueError("WEB_APP_URL이 비어 있습니다. Streamlit Secrets 설정을 확인해 주세요.")

    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        str(web_app_url).strip(),
        data=data,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw_text = resp.read().decode("utf-8", errors="replace").strip()
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="replace")
        clean_err = re.sub(r"<[^>]+>", " ", err_body)
        clean_err = re.sub(r"\s+", " ", clean_err).strip()[:300]
        raise ValueError(f"HTTP {e.code} 오류: {clean_err}") from e

    if not raw_text:
        raise ValueError("Google Apps Script가 빈 응답을 반환했습니다. doPost 반환값(ContentService)을 확인해 주세요.")

    try:
        result = json.loads(raw_text)
    except json.JSONDecodeError as e:
        clean_preview = re.sub(r"<[^>]+>", " ", raw_text)
        clean_preview = re.sub(r"\s+", " ", clean_preview).strip()[:300]
        raise ValueError(f"Apps Script가 JSON이 아닌 응답을 반환했습니다: {clean_preview}") from e

    if isinstance(result, dict) and result.get("status") == "error":
        raise ValueError(f"Apps Script 저장 오류: {result.get('message', '알 수 없는 오류')}")

    return result
DELETE_PASSWORD = st.secrets.get("DELETE_PASSWORD", "crackers9999")
WEB_APP_URL = st.secrets.get("WEB_APP_URL", "https://script.google.com/macros/s/AKfycbzVOCyVgaZyqaWepg837a242YZ90rY8TszS-WWzIjl8vnudsW2bpBzLKfbCilsEJrlb/exec")

# 시스템 전용 시트 목록 (머신 시트 자동 분류 시 제외)
SYSTEM_SHEETS = {
    "테이스팅_피드백",
    "로스터_조정노트",
    "프로밧_화력프리셋",
    "설정",
    "config",
}

# 커핑휠 기반 맛 태그 목록
FLAVOR_TAGS = [
    "플로럴(자스민/꽃향)",
    "시트러스(레몬/오렌지/자몽)",
    "베리류(딸기/블루베리/라즈베리)",
    "핵과류(복숭아/살구/자두)",
    "열대과일(망고/파인애플)",
    "사과/배/포도",
    "브라운슈거/카라멜",
    "꿀/메이플시럽",
    "밀크초콜릿",
    "다크초콜릿/카카오",
    "견과류(아몬드/헤이즐넛)",
    "구운곡물/비스킷",
    "스파이시(시나몬/정향)",
    "허브/티라이크",
    "발효/와이니",
    "스모키/로스티",
    "떫음/아스트린젠트",
    "풋내/그린",
]


@st.cache_data(ttl=120, show_spinner=False)
def fetch_all_sheets(web_app_url: str):
    """Google Apps Script Web App에서 전체 시트 데이터를 가져옵니다."""
    if not web_app_url or not str(web_app_url).strip():
        return {}, "WEB_APP_URL이 설정되지 않았습니다. Streamlit Secrets를 확인해 주세요."

    try:
        req = urllib.request.Request(str(web_app_url).strip(), method="GET")
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw_text = resp.read().decode("utf-8", errors="replace").strip()

        if not raw_text:
            return {}, "Google Apps Script(doGet)에서 빈 응답을 반환했습니다."

        data = json.loads(raw_text)
        if isinstance(data, dict) and data.get("status") == "error":
            return {}, f"Apps Script 조회 오류: {data.get('message', '알 수 없는 오류')}"

        if isinstance(data, dict) and "sheets" in data:
            return data["sheets"], None
        if isinstance(data, dict):
            return data, None

        return {}, "시트 데이터 형식이 올바르지 않습니다."
    except Exception as e:
        return {}, f"구글 시트 데이터 불러오기 실패: {e}"


def get_machine_list(sheets_data: dict) -> list:
    """전체 시트 중 시스템 시트를 제외한 로스팅 머신 시트 목록을 반환합니다."""
    if not isinstance(sheets_data, dict):
        return ["프로밧12kg", "칼레이도"]

    machines = [
        name for name in sheets_data.keys()
        if str(name).strip() and str(name).strip() not in SYSTEM_SHEETS
    ]
    return machines if machines else ["프로밧12kg", "칼레이도"]


def sheet_to_df(sheets_data: dict, sheet_name: str) -> pd.DataFrame:
    """2차원 리스트 시트 데이터를 실제 시트 행 번호(_row_num) 포함 DataFrame으로 변환합니다."""
    if not isinstance(sheets_data, dict):
        return pd.DataFrame()

    raw_rows = sheets_data.get(sheet_name, [])
    if not raw_rows or len(raw_rows) < 2:
        return pd.DataFrame()

    raw_headers = [str(h).strip() for h in raw_rows[0]]
    if not any(raw_headers):
        return pd.DataFrame()

    headers = []
    seen = {}
    for idx, h in enumerate(raw_headers):
        base = h if h else f"col_{idx + 1}"
        if base in seen:
            seen[base] += 1
            headers.append(f"{base}_{seen[base]}")
        else:
            seen[base] = 1
            headers.append(base)

    num_cols = len(headers)
    normalized_rows = []
    for sheet_row_idx, r in enumerate(raw_rows[1:], start=2):
        row_list = list(r) if isinstance(r, (list, tuple)) else [r]
        if not any(str(cell).strip() for cell in row_list):
            continue
        if len(row_list) < num_cols:
            row_list.extend([""] * (num_cols - len(row_list)))
        elif len(row_list) > num_cols:
            row_list = row_list[:num_cols]
        row_list.append(sheet_row_idx)
        normalized_rows.append(row_list)

    full_cols = headers + ["_row_num"]
    if not normalized_rows:
        return pd.DataFrame(columns=full_cols)

    return pd.DataFrame(normalized_rows, columns=full_cols)


def post_to_sheets(web_app_url: str, payload: dict):
    """Google Apps Script Web App으로 JSON 데이터를 전송하고 결과를 검증합니다."""
    if not web_app_url or not str(web_app_url).strip():
        raise ValueError("WEB_APP_URL이 비어 있습니다. Streamlit Secrets 설정을 확인해 주세요.")

    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        str(web_app_url).strip(),
        data=data,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw_text = resp.read().decode("utf-8", errors="replace").strip()
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="replace")
        clean_err = re.sub(r"<[^>]+>", " ", err_body)
        clean_err = re.sub(r"\s+", " ", clean_err).strip()[:300]
        raise ValueError(f"HTTP {e.code} 오류: {clean_err}") from e

    if not raw_text:
        raise ValueError("Google Apps Script가 빈 응답을 반환했습니다. doPost 반환값(ContentService)을 확인해 주세요.")

    try:
        result = json.loads(raw_text)
    except json.JSONDecodeError as e:
        clean_preview = re.sub(r"<[^>]+>", " ", raw_text)
        clean_preview = re.sub(r"\s+", " ", clean_preview).strip()[:300]
        raise ValueError(f"Apps Script가 JSON이 아닌 응답을 반환했습니다: {clean_preview}") from e

    if isinstance(result, dict) and result.get("status") == "error":
        raise ValueError(f"Apps Script 저장 오류: {result.get('message', '알 수 없는 오류')}")

    return result
