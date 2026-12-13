import ast
import csv
import io
import re
from datetime import datetime

# 영문/약어 파일명을 표준 원두명으로 자동 통일하는 매핑 사전 (소문자 기준)
BEAN_NAME_ALIASES = {
    "rehearsal": "리허설",
}


def normalize_bean_name(raw_name: str) -> str:
    s = re.sub(r"\s+", " ", str(raw_name or "")).strip()
    if not s:
        return ""
    key = s.lower()
    if key in BEAN_NAME_ALIASES:
        return BEAN_NAME_ALIASES[key]
    tokens = s.split(" ")
    replaced = [BEAN_NAME_ALIASES.get(tok.lower(), tok) for tok in tokens]
    return " ".join(replaced)


def fmt_time(sec):
    if sec is None or sec < 0:
        return ""
    m, s = divmod(int(round(sec)), 60)
    return f"{m:02d}:{s:02d}"


def safe_round(val, digits=1):
    if val is None:
        return ""
    try:
        return round(float(val), digits)
    except (TypeError, ValueError):
        return ""


def safe_float(val, default=0.0):
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def safe_int(val, default=7):
    try:
        return int(round(float(val)))
    except (TypeError, ValueError):
        return default


def normalize_trigger_token(kind: str, raw_val: str) -> str:
    s = str(raw_val or "").strip()
    if not s:
        return ""
    if kind == "시간(분:초)":
        m = re.match(r"^(\d{1,2}):([0-5]\d)$", s)
        if not m:
            return ""
        return f"{int(m.group(1)):02d}:{m.group(2)}"
    s_clean = re.sub(r"[cC°도\s]+$", "", s)
    try:
        return f"{float(s_clean):g}C"
    except ValueError:
        return ""


def parse_pattern_to_steps(pattern_str: str) -> list:
    steps = []
    if not pattern_str or not str(pattern_str).strip():
        return steps
    for part in str(pattern_str).split(","):
        part = part.strip()
        if not part:
            continue
        t_match = re.match(r"^(\d{1,2}:[0-5]\d)\s+(?:화력|가스)\s*[:=]?\s*(\d+(?:\.\d+)?)$", part)
        c_match = re.match(r"^(\d+(?:\.\d+)?)\s*[cC°도]+\s+(?:화력|가스)\s*[:=]?\s*(\d+(?:\.\d+)?)$", part)
        if t_match:
            steps.append(("시간(분:초)", t_match.group(1), t_match.group(2)))
        elif c_match:
            steps.append(("온도(°C)", c_match.group(1), c_match.group(2)))
    return steps


def parse_probat_preset_rules(pattern_str: str) -> list:
    if not pattern_str or not str(pattern_str).strip():
        return []
    rules = []
    for part in str(pattern_str).split(","):
        part = part.strip()
        if not part:
            continue
        t_match = re.match(r"^(\d{1,2}):(\d{2})\s+(.*)$", part)
        c_match = re.match(r"^(\d+(?:\.\d+)?)\s*[cC°도]+\s+(.*)$", part)
        if t_match:
            trigger_type = "time"
            threshold = int(t_match.group(1)) * 60.0 + int(t_match.group(2))
            rest = t_match.group(3)
        elif c_match:
            trigger_type = "bt"
            threshold = float(c_match.group(1))
            rest = c_match.group(2)
        else:
            continue

        changes = {}
        for key in ("화력", "가스", "공기", "팬", "드럼"):
            m = re.search(rf"{key}\s*[:=]?\s*(\d+(?:\.\d+)?)", rest)
            if m:
                std_key = "화력" if key == "가스" else ("공기" if key == "팬" else key)
                changes[std_key] = float(m.group(1))
        if changes:
            rules.append({"trigger_type": trigger_type, "threshold": threshold, "changes": changes})
    return rules


def _extract_date_from_filename(base: str) -> str:
    m_sep = re.search(r"(?:^|[^\d])(20\d{2}|\d{2})[-_.](\d{1,2})[-_.](\d{1,2})(?:$|[^\d])", base)
    if m_sep:
        y_raw, m_raw, d_raw = m_sep.group(1), int(m_sep.group(2)), int(m_sep.group(3))
        year = int(y_raw) if len(y_raw) == 4 else 2000 + int(y_raw)
        if 1 <= m_raw <= 12 and 1 <= d_raw <= 31:
            return f"{year:04d}-{m_raw:02d}-{d_raw:02d}"

    m_compact = re.match(r"^(20\d{2}|\d{2})(\d{2})(\d{2})(?:$|[\s_-])", base)
    if m_compact:
        y_raw, m_raw, d_raw = m_compact.group(1), int(m_compact.group(2)), int(m_compact.group(3))
        year = int(y_raw) if len(y_raw) == 4 else 2000 + int(y_raw)
        if 1 <= m_raw <= 12 and 1 <= d_raw <= 31:
            return f"{year:04d}-{m_raw:02d}-{d_raw:02d}"

    return ""


def parse_filename_meta(filename: str):
    base = re.sub(r"\.alog$", "", filename, flags=re.IGNORECASE).strip()
    parsed_date = _extract_date_from_filename(base)

    # 1. 중량 추출 (예: 12kg, 500g)
    weight_match = re.search(r"(\d+(?:\.\d+)?)\s*(kg|g)(?=$|[\s_-])", base, flags=re.IGNORECASE)
    weight = f"{weight_match.group(1)}{weight_match.group(2).lower()}" if weight_match else ""

    # 2. 명시적 배치순번 추출 (예: 1번, batch 1, batch1, 1배치, 1차, #1, B1)
    batch_num = ""
    batch_span = None
    batch_patterns = [
        r"(\d+)\s*번",
        r"(?:batch|배치)\s*#?\s*(\d+)",
        r"(\d+)\s*(?:차|배치)",
        r"(?:^|[\s_-])#(\d+)(?=$|[\s_-])",
        r"(?:^|[\s_-])[bB](\d+)(?=$|[\s_-])",
    ]
    for pat in batch_patterns:
        m = re.search(pat, base, flags=re.IGNORECASE)
        if m:
            batch_num = f"{int(m.group(1))}번"
            batch_span = m.group(0)
            break

    # 3. 날짜·시각·중량·배치 토큰 제거 후 순수 원두명 추출
    cleaned = base
    if weight_match:
        cleaned = cleaned.replace(weight_match.group(0), " ")
    if batch_span:
        cleaned = cleaned.replace(batch_span, " ")

    cleaned = re.sub(r"^#\d+[_\s-]+", "", cleaned)
    cleaned = re.sub(r"(?:20\d{2}|\d{2})[-_.]\d{1,2}[-_.]\d{1,2}(?:[_\s-]?\d{4,6})?", " ", cleaned)
    cleaned = re.sub(r"^(?:20\d{2}|\d{2})\d{4}(?:[_\s-]?\d{4,6})?(?=$|[\s_-])", " ", cleaned)
    cleaned = re.sub(r"[_\-\s]+", " ", cleaned).strip()

    # 4. 명시적 표기가 없을 때 원두명 끝에 붙은 배치 번호 추출 (예: 리허설1, 우라가2, rehearsal 1)
    if not batch_num and cleaned:
        m_kor_tail = re.match(r"^(.+[가-힣])\s*(\d{1,2})$", cleaned)
        m_space_tail = re.match(r"^(.+?)\s+(\d{1,2})$", cleaned)
        if m_kor_tail:
            cleaned = m_kor_tail.group(1).strip()
            batch_num = f"{int(m_kor_tail.group(2))}번"
        elif m_space_tail:
            cleaned = m_space_tail.group(1).strip()
            batch_num = f"{int(m_space_tail.group(2))}번"

    raw_bean = cleaned if cleaned else base
    bean_name = normalize_bean_name(raw_bean)
    return bean_name, weight, batch_num, parsed_date


def detect_machine_from_alog(data: dict) -> str:
    roaster_str = str(data.get("roastertype", "")).lower()
    devices_str = " ".join(str(d) for d in (data.get("devices", []) or [])).lower()
    if "kaleido" in roaster_str or "kaleido" in devices_str or "칼레이도" in roaster_str:
        return "칼레이도_스나이퍼"
    return "프로밧_12kg"


def extract_start_epoch(data: dict):
    epoch = data.get("roastepoch")
    if isinstance(epoch, (int, float)) and epoch > 0:
        return float(epoch)
    iso_date = data.get("roastisodate", "")
    roast_time = data.get("roasttime", "")
    if iso_date and roast_time:
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
            try:
                return datetime.strptime(f"{iso_date} {roast_time}", fmt).timestamp()
            except ValueError:
                pass
    return None


def calc_ror_at(timex: list, bt_list: list, idx: int, window_sec: float = 30.0):
    if idx <= 0 or idx >= len(timex) or idx >= len(bt_list):
        return None
    t_now = timex[idx]
    prev_idx = idx - 1
    while prev_idx > 0 and (t_now - timex[prev_idx]) < window_sec:
        prev_idx -= 1
    dt = t_now - timex[prev_idx]
    if dt <= 5.0:
        return None
    return (bt_list[idx] - bt_list[prev_idx]) / dt * 60.0


def analyze_control_reactions(data: dict, timex: list, bt_list: list, charge_idx: int, drop_idx: int):
    ev_indices = data.get("specialevents", []) or []
    ev_types = data.get("specialeventstype", []) or []
    ev_vals = data.get("specialeventsvalue", []) or []
    if not ev_indices or not ev_types or not ev_vals:
        return "", "", "", ""

    by_type = {3: [], 0: [], 1: []}
    for idx, etype, eval_raw in zip(ev_indices, ev_types, ev_vals):
        if etype in by_type and charge_idx <= idx <= drop_idx and idx < len(timex):
            val = (eval_raw - 1.0) * 10.0 if 0 < eval_raw <= 11 else float(eval_raw)
            by_type[etype].append((idx, round(val, 1)))

    def avg_reaction(events):
        if len(events) < 2:
            return ""
        ratios = []
        for i in range(1, len(events)):
            prev_idx, _ = events[i - 1]
            cur_idx, cur_v = events[i]
            prev_v = events[i - 1][1]
            dv = cur_v - prev_v
            if abs(dv) < 0.5:
                continue
            ror_before = calc_ror_at(timex, bt_list, cur_idx, 30.0)
            t_target = timex[cur_idx] + 45.0
            after_idx = cur_idx
            while after_idx < min(drop_idx, len(timex) - 1) and timex[after_idx] < t_target:
                after_idx += 1
            ror_after = calc_ror_at(timex, bt_list, after_idx, 30.0)
            if ror_before is not None and ror_after is not None:
                ratios.append((ror_after - ror_before) / dv)
        if not ratios:
            return ""
        return round(sum(ratios) / len(ratios), 3)

    b_react = avg_reaction(by_type[3])
    a_react = avg_reaction(by_type[0])
    d_react = avg_reaction(by_type[1])
    parts = []
    if by_type[3]:
        parts.append(f"화력 {len(by_type[3])}회")
    if by_type[0]:
        parts.append(f"공기 {len(by_type[0])}회")
    if by_type[1]:
        parts.append(f"드럼 {len(by_type[1])}회")
    return b_react, a_react, d_react, " / ".join(parts)


def build_timeseries_csv(raw_data: dict, preset_pattern: str = "") -> str:
    timex = raw_data.get("timex", [])
    at_list = raw_data.get("temp1", [])
    bt_list = raw_data.get("temp2", [])
    timeindex = raw_data.get("timeindex", [-1] * 8)

    charge_idx = timeindex[0] if len(timeindex) > 0 and timeindex[0] >= 0 else 0
    drop_idx = timeindex[6] if len(timeindex) > 6 and timeindex[6] > 0 else len(timex) - 1
    fc_idx = timeindex[2] if len(timeindex) > 2 and timeindex[2] > 0 else -1
    t0 = timex[charge_idx] if charge_idx < len(timex) else 0.0

    sub_bt = bt_list[charge_idx:min(len(bt_list), charge_idx + 300)]
    tp_idx = charge_idx + sub_bt.index(min(sub_bt)) if sub_bt else charge_idx

    extra_map = {}
    for names, temps in (
        (raw_data.get("extraname1", []) or [], raw_data.get("extratemp1", []) or []),
        (raw_data.get("extraname2", []) or [], raw_data.get("extratemp2", []) or []),
    ):
        for n, arr in zip(names, temps):
            if not arr or all(v == -1.0 for v in arr[:min(10, len(arr))]):
                continue
            ns = str(n).strip()
            if ns == "{3}":
                extra_map["화력"] = arr
            elif ns == "{0}":
                extra_map["공기"] = arr
            elif ns == "{1}":
                extra_map["드럼"] = arr

    ev_indices = raw_data.get("specialevents", []) or []
    ev_types = raw_data.get("specialeventstype", []) or []
    ev_vals = raw_data.get("specialeventsvalue", []) or []
    type_to_name = {0: "공기", 1: "드럼", 3: "화력"}
    ev_by_idx = {}
    for idx, et, ev in zip(ev_indices, ev_types, ev_vals):
        if et in type_to_name:
            val = (ev - 1.0) * 10.0 if 0 < ev <= 11 else float(ev)
            ev_by_idx.setdefault(idx, {})[type_to_name[et]] = round(val, 1)

    preset_rules = parse_probat_preset_rules(preset_pattern)
    applied_rules = [False] * len(preset_rules)

    cur_ctrl = {"화력": "", "공기": "", "드럼": ""}
    for idx in sorted(ev_by_idx.keys()):
        if idx < charge_idx:
            cur_ctrl.update(ev_by_idx[idx])

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["경과시간(초)", "시간(MM:SS)", "BT(°C)", "AT(°C)", "순간RoR(°C/min)", "화력", "공기", "드럼", "구간"])

    for i in range(charge_idx, min(drop_idx + 1, len(timex))):
        elapsed = round(timex[i] - t0, 2)
        bt = bt_list[i] if i < len(bt_list) else ""
        at = at_list[i] if i < len(at_list) else ""
        ror = calc_ror_at(timex, bt_list, i, 30.0)
        ror_val = round(ror, 2) if ror is not None else ""

        if i in ev_by_idx:
            cur_ctrl.update(ev_by_idx[i])

        for r_idx, rule in enumerate(preset_rules):
            if applied_rules[r_idx]:
                continue
            if rule["trigger_type"] == "time" and elapsed >= rule["threshold"]:
                cur_ctrl.update(rule["changes"])
                applied_rules[r_idx] = True
            elif rule["trigger_type"] == "bt" and i >= tp_idx and isinstance(bt, (int, float)) and bt >= rule["threshold"]:
                cur_ctrl.update(rule["changes"])
                applied_rules[r_idx] = True

        row_ctrl = {}
        for key in ("화력", "공기", "드럼"):
            if key in extra_map and i < len(extra_map[key]) and extra_map[key][i] != -1.0:
                row_ctrl[key] = round(extra_map[key][i], 1)
            else:
                row_ctrl[key] = cur_ctrl[key]

        if fc_idx > 0 and i >= fc_idx:
            phase = "디벨롭"
        elif i >= tp_idx and isinstance(bt, (int, float)) and bt >= 150.0:
            phase = "마이야르"
        else:
            phase = "드라이"

        writer.writerow([
            elapsed, fmt_time(elapsed), safe_round(bt, 2), safe_round(at, 2), ror_val,
            row_ctrl["화력"], row_ctrl["공기"], row_ctrl["드럼"], phase,
        ])

    return buf.getvalue()


def parse_uploaded_alog(filename: str, raw_bytes: bytes):
    raw = raw_bytes.decode("utf-8", errors="ignore").strip()
    if not raw.startswith("{"):
        return None
    data = ast.literal_eval(raw)
    if not isinstance(data, dict) or "timex" not in data or "temp2" not in data:
        return None

    timex = data.get("timex", [])
    at_list = data.get("temp1", [])
    bt_list = data.get("temp2", [])
    timeindex = data.get("timeindex", [-1] * 8)
    computed = data.get("computed", {}) or {}
    if not timex or not bt_list:
        return None

    detected_machine = detect_machine_from_alog(data)
    charge_idx = timeindex[0] if len(timeindex) > 0 and timeindex[0] >= 0 else 0
    charge_t0 = timex[charge_idx] if charge_idx < len(timex) else 0.0
    drop_idx = timeindex[6] if len(timeindex) > 6 and timeindex[6] > 0 else len(timex) - 1
    fc_idx = timeindex[2] if len(timeindex) > 2 and timeindex[2] > 0 else -1

    charge_bt = computed.get("CHARGE_BT", bt_list[charge_idx] if charge_idx < len(bt_list) else None)
    charge_at = computed.get("CHARGE_ET", at_list[charge_idx] if charge_idx < len(at_list) else None)

    tp_time = computed.get("TP_time")
    tp_bt = computed.get("TP_BT")
    if tp_time is None or tp_bt is None:
        sub_bt = bt_list[charge_idx:min(len(timex), charge_idx + 300)]
        if sub_bt:
            min_bt = min(sub_bt)
            min_idx = charge_idx + sub_bt.index(min_bt)
            tp_bt = min_bt
            tp_time = timex[min_idx] - charge_t0

    fc_time = computed.get("FCs_time")
    fc_bt = computed.get("FCs_BT")
    if fc_time is None and 0 < fc_idx < len(timex):
        fc_time = timex[fc_idx] - charge_t0
        fc_bt = bt_list[fc_idx]

    drop_time = computed.get("DROP_time") or computed.get("totaltime")
    drop_bt = computed.get("DROP_BT")
    if drop_time is None and drop_idx < len(timex):
        drop_time = timex[drop_idx] - charge_t0
        drop_bt = bt_list[drop_idx]

    pre1c_pct = (fc_time / drop_time * 100.0) if (fc_time and drop_time) else None
    pre1c_rise = (fc_bt - tp_bt) if (fc_bt is not None and tp_bt is not None) else None
    dev_time = (drop_time - fc_time) if (fc_time is not None and drop_time is not None) else None
    dtr_pct = (dev_time / drop_time * 100.0) if (dev_time is not None and drop_time) else None
    dev_rise = (drop_bt - fc_bt) if (drop_bt is not None and fc_bt is not None) else None

    ror_tp_to_fc = None
    if pre1c_rise is not None and fc_time and tp_time is not None and (fc_time - tp_time) > 0:
        ror_tp_to_fc = pre1c_rise / ((fc_time - tp_time) / 60.0)

    ror_dev = None
    if dev_rise is not None and dev_time and dev_time > 0:
        ror_dev = dev_rise / (dev_time / 60.0)

    bean_name, weight_str, batch_num, parsed_date = parse_filename_meta(filename)
    if not weight_str:
        weight_info = data.get("weight", [])
        if len(weight_info) >= 3 and weight_info[0]:
            weight_str = f"{float(weight_info[0]):g}{str(weight_info[2]).lower()}"
    if not batch_num:
        batch_nr = safe_int(data.get("roastbatchnr"), 0)
        if batch_nr > 0:
            batch_num = f"{batch_nr}번"

    roast_date = data.get("roastisodate") or parsed_date or data.get("roastdate", "")
    title = data.get("title") or data.get("beans") or filename
    start_epoch = extract_start_epoch(data)
    charge_epoch = (start_epoch + charge_t0) if start_epoch else None

    b_react, a_react, d_react, ctrl_summary = analyze_control_reactions(
        data, timex, bt_list, charge_idx, drop_idx
    )

    return {
        "raw_data": data,
        "machine": detected_machine,
        "filename": filename,
        "roast_date": str(roast_date),
        "bean_name": bean_name,
        "weight": weight_str,
        "batch_num": batch_num,
        "title": str(title),
        "charge_bt": safe_round(charge_bt),
        "charge_at": safe_round(charge_at),
        "tp_time": fmt_time(tp_time),
        "tp_bt": safe_round(tp_bt),import ast
import csv
import io
import re
from datetime import datetime

# 영문/약어 파일명을 표준 원두명으로 자동 통일하는 매핑 사전 (소문자 기준)
BEAN_NAME_ALIASES = {
    "rehearsal": "리허설",
}


def normalize_bean_name(raw_name: str) -> str:
    s = re.sub(r"\s+", " ", str(raw_name or "")).strip()
    if not s:
        return ""
    key = s.lower()
    if key in BEAN_NAME_ALIASES:
        return BEAN_NAME_ALIASES[key]
    tokens = s.split(" ")
    replaced = [BEAN_NAME_ALIASES.get(tok.lower(), tok) for tok in tokens]
    return " ".join(replaced)


def fmt_time(sec):
    if sec is None or sec < 0:
        return ""
    m, s = divmod(int(round(sec)), 60)
    return f"{m:02d}:{s:02d}"


def safe_round(val, digits=1):
    if val is None:
        return ""
    try:
        return round(float(val), digits)
    except (TypeError, ValueError):
        return ""


def safe_float(val, default=0.0):
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def safe_int(val, default=7):
    try:
        return int(round(float(val)))
    except (TypeError, ValueError):
        return default


def normalize_trigger_token(kind: str, raw_val: str) -> str:
    s = str(raw_val or "").strip()
    if not s:
        return ""
    if kind == "시간(분:초)":
        m = re.match(r"^(\d{1,2}):([0-5]\d)$", s)
        if not m:
            return ""
        return f"{int(m.group(1)):02d}:{m.group(2)}"
    s_clean = re.sub(r"[cC°도\s]+$", "", s)
    try:
        return f"{float(s_clean):g}C"
    except ValueError:
        return ""


def parse_pattern_to_steps(pattern_str: str) -> list:
    steps = []
    if not pattern_str or not str(pattern_str).strip():
        return steps
    for part in str(pattern_str).split(","):
        part = part.strip()
        if not part:
            continue
        t_match = re.match(r"^(\d{1,2}:[0-5]\d)\s+(?:화력|가스)\s*[:=]?\s*(\d+(?:\.\d+)?)$", part)
        c_match = re.match(r"^(\d+(?:\.\d+)?)\s*[cC°도]+\s+(?:화력|가스)\s*[:=]?\s*(\d+(?:\.\d+)?)$", part)
        if t_match:
            steps.append(("시간(분:초)", t_match.group(1), t_match.group(2)))
        elif c_match:
            steps.append(("온도(°C)", c_match.group(1), c_match.group(2)))
    return steps


def parse_probat_preset_rules(pattern_str: str) -> list:
    if not pattern_str or not str(pattern_str).strip():
        return []
    rules = []
    for part in str(pattern_str).split(","):
        part = part.strip()
        if not part:
            continue
        t_match = re.match(r"^(\d{1,2}):(\d{2})\s+(.*)$", part)
        c_match = re.match(r"^(\d+(?:\.\d+)?)\s*[cC°도]+\s+(.*)$", part)
        if t_match:
            trigger_type = "time"
            threshold = int(t_match.group(1)) * 60.0 + int(t_match.group(2))
            rest = t_match.group(3)
        elif c_match:
            trigger_type = "bt"
            threshold = float(c_match.group(1))
            rest = c_match.group(2)
        else:
            continue

        changes = {}
        for key in ("화력", "가스", "공기", "팬", "드럼"):
            m = re.search(rf"{key}\s*[:=]?\s*(\d+(?:\.\d+)?)", rest)
            if m:
                std_key = "화력" if key == "가스" else ("공기" if key == "팬" else key)
                changes[std_key] = float(m.group(1))
        if changes:
            rules.append({"trigger_type": trigger_type, "threshold": threshold, "changes": changes})
    return rules


def _extract_date_from_filename(base: str) -> str:
    m_sep = re.search(r"(?:^|[^\d])(20\d{2}|\d{2})[-_.](\d{1,2})[-_.](\d{1,2})(?:$|[^\d])", base)
    if m_sep:
        y_raw, m_raw, d_raw = m_sep.group(1), int(m_sep.group(2)), int(m_sep.group(3))
        year = int(y_raw) if len(y_raw) == 4 else 2000 + int(y_raw)
        if 1 <= m_raw <= 12 and 1 <= d_raw <= 31:
            return f"{year:04d}-{m_raw:02d}-{d_raw:02d}"

    m_compact = re.match(r"^(20\d{2}|\d{2})(\d{2})(\d{2})(?:$|[\s_-])", base)
    if m_compact:
        y_raw, m_raw, d_raw = m_compact.group(1), int(m_compact.group(2)), int(m_compact.group(3))
        year = int(y_raw) if len(y_raw) == 4 else 2000 + int(y_raw)
        if 1 <= m_raw <= 12 and 1 <= d_raw <= 31:
            return f"{year:04d}-{m_raw:02d}-{d_raw:02d}"

    return ""


def parse_filename_meta(filename: str):
    base = re.sub(r"\.alog$", "", filename, flags=re.IGNORECASE).strip()
    parsed_date = _extract_date_from_filename(base)

    # 1. 중량 추출 (예: 12kg, 500g)
    weight_match = re.search(r"(\d+(?:\.\d+)?)\s*(kg|g)(?=$|[\s_-])", base, flags=re.IGNORECASE)
    weight = f"{weight_match.group(1)}{weight_match.group(2).lower()}" if weight_match else ""

    # 2. 명시적 배치순번 추출 (예: 1번, batch 1, batch1, 1배치, 1차, #1, B1)
    batch_num = ""
    batch_span = None
    batch_patterns = [
        r"(\d+)\s*번",
        r"(?:batch|배치)\s*#?\s*(\d+)",
        r"(\d+)\s*(?:차|배치)",
        r"(?:^|[\s_-])#(\d+)(?=$|[\s_-])",
        r"(?:^|[\s_-])[bB](\d+)(?=$|[\s_-])",
    ]
    for pat in batch_patterns:
        m = re.search(pat, base, flags=re.IGNORECASE)
        if m:
            batch_num = f"{int(m.group(1))}번"
            batch_span = m.group(0)
            break

    # 3. 날짜·시각·중량·배치 토큰 제거 후 순수 원두명 추출
    cleaned = base
    if weight_match:
        cleaned = cleaned.replace(weight_match.group(0), " ")
    if batch_span:
        cleaned = cleaned.replace(batch_span, " ")

    cleaned = re.sub(r"^#\d+[_\s-]+", "", cleaned)
    cleaned = re.sub(r"(?:20\d{2}|\d{2})[-_.]\d{1,2}[-_.]\d{1,2}(?:[_\s-]?\d{4,6})?", " ", cleaned)
    cleaned = re.sub(r"^(?:20\d{2}|\d{2})\d{4}(?:[_\s-]?\d{4,6})?(?=$|[\s_-])", " ", cleaned)
    cleaned = re.sub(r"[_\-\s]+", " ", cleaned).strip()

    # 4. 명시적 표기가 없을 때 원두명 끝에 붙은 배치 번호 추출 (예: 리허설1, 우라가2, rehearsal 1)
    if not batch_num and cleaned:
        m_kor_tail = re.match(r"^(.+[가-힣])\s*(\d{1,2})$", cleaned)
        m_space_tail = re.match(r"^(.+?)\s+(\d{1,2})$", cleaned)
        if m_kor_tail:
            cleaned = m_kor_tail.group(1).strip()
            batch_num = f"{int(m_kor_tail.group(2))}번"
        elif m_space_tail:
            cleaned = m_space_tail.group(1).strip()
            batch_num = f"{int(m_space_tail.group(2))}번"

    raw_bean = cleaned if cleaned else base
    bean_name = normalize_bean_name(raw_bean)
    return bean_name, weight, batch_num, parsed_date


def detect_machine_from_alog(data: dict) -> str:
    roaster_str = str(data.get("roastertype", "")).lower()
    devices_str = " ".join(str(d) for d in (data.get("devices", []) or [])).lower()
    if "kaleido" in roaster_str or "kaleido" in devices_str or "칼레이도" in roaster_str:
        return "칼레이도_스나이퍼"
    return "프로밧_12kg"


def extract_start_epoch(data: dict):
    epoch = data.get("roastepoch")
    if isinstance(epoch, (int, float)) and epoch > 0:
        return float(epoch)
    iso_date = data.get("roastisodate", "")
    roast_time = data.get("roasttime", "")
    if iso_date and roast_time:
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
            try:
                return datetime.strptime(f"{iso_date} {roast_time}", fmt).timestamp()
            except ValueError:
                pass
    return None


def calc_ror_at(timex: list, bt_list: list, idx: int, window_sec: float = 30.0):
    if idx <= 0 or idx >= len(timex) or idx >= len(bt_list):
        return None
    t_now = timex[idx]
    prev_idx = idx - 1
    while prev_idx > 0 and (t_now - timex[prev_idx]) < window_sec:
        prev_idx -= 1
    dt = t_now - timex[prev_idx]
    if dt <= 5.0:
        return None
    return (bt_list[idx] - bt_list[prev_idx]) / dt * 60.0


def analyze_control_reactions(data: dict, timex: list, bt_list: list, charge_idx: int, drop_idx: int):
    ev_indices = data.get("specialevents", []) or []
    ev_types = data.get("specialeventstype", []) or []
    ev_vals = data.get("specialeventsvalue", []) or []
    if not ev_indices or not ev_types or not ev_vals:
        return "", "", "", ""

    by_type = {3: [], 0: [], 1: []}
    for idx, etype, eval_raw in zip(ev_indices, ev_types, ev_vals):
        if etype in by_type and charge_idx <= idx <= drop_idx and idx < len(timex):
            val = (eval_raw - 1.0) * 10.0 if 0 < eval_raw <= 11 else float(eval_raw)
            by_type[etype].append((idx, round(val, 1)))

    def avg_reaction(events):
        if len(events) < 2:
            return ""
        ratios = []
        for i in range(1, len(events)):
            prev_idx, _ = events[i - 1]
            cur_idx, cur_v = events[i]
            prev_v = events[i - 1][1]
            dv = cur_v - prev_v
            if abs(dv) < 0.5:
                continue
            ror_before = calc_ror_at(timex, bt_list, cur_idx, 30.0)
            t_target = timex[cur_idx] + 45.0
            after_idx = cur_idx
            while after_idx < min(drop_idx, len(timex) - 1) and timex[after_idx] < t_target:
                after_idx += 1
            ror_after = calc_ror_at(timex, bt_list, after_idx, 30.0)
            if ror_before is not None and ror_after is not None:
                ratios.append((ror_after - ror_before) / dv)
        if not ratios:
            return ""
        return round(sum(ratios) / len(ratios), 3)

    b_react = avg_reaction(by_type[3])
    a_react = avg_reaction(by_type[0])
    d_react = avg_reaction(by_type[1])
    parts = []
    if by_type[3]:
        parts.append(f"화력 {len(by_type[3])}회")
    if by_type[0]:
        parts.append(f"공기 {len(by_type[0])}회")
    if by_type[1]:
        parts.append(f"드럼 {len(by_type[1])}회")
    return b_react, a_react, d_react, " / ".join(parts)


def build_timeseries_csv(raw_data: dict, preset_pattern: str = "") -> str:
    timex = raw_data.get("timex", [])
    at_list = raw_data.get("temp1", [])
    bt_list = raw_data.get("temp2", [])
    timeindex = raw_data.get("timeindex", [-1] * 8)

    charge_idx = timeindex[0] if len(timeindex) > 0 and timeindex[0] >= 0 else 0
    drop_idx = timeindex[6] if len(timeindex) > 6 and timeindex[6] > 0 else len(timex) - 1
    fc_idx = timeindex[2] if len(timeindex) > 2 and timeindex[2] > 0 else -1
    t0 = timex[charge_idx] if charge_idx < len(timex) else 0.0

    sub_bt = bt_list[charge_idx:min(len(bt_list), charge_idx + 300)]
    tp_idx = charge_idx + sub_bt.index(min(sub_bt)) if sub_bt else charge_idx

    extra_map = {}
    for names, temps in (
        (raw_data.get("extraname1", []) or [], raw_data.get("extratemp1", []) or []),
        (raw_data.get("extraname2", []) or [], raw_data.get("extratemp2", []) or []),
    ):
        for n, arr in zip(names, temps):
            if not arr or all(v == -1.0 for v in arr[:min(10, len(arr))]):
                continue
            ns = str(n).strip()
            if ns == "{3}":
                extra_map["화력"] = arr
            elif ns == "{0}":
                extra_map["공기"] = arr
            elif ns == "{1}":
                extra_map["드럼"] = arr

    ev_indices = raw_data.get("specialevents", []) or []
    ev_types = raw_data.get("specialeventstype", []) or []
    ev_vals = raw_data.get("specialeventsvalue", []) or []
    type_to_name = {0: "공기", 1: "드럼", 3: "화력"}
    ev_by_idx = {}
    for idx, et, ev in zip(ev_indices, ev_types, ev_vals):
        if et in type_to_name:
            val = (ev - 1.0) * 10.0 if 0 < ev <= 11 else float(ev)
            ev_by_idx.setdefault(idx, {})[type_to_name[et]] = round(val, 1)

    preset_rules = parse_probat_preset_rules(preset_pattern)
    applied_rules = [False] * len(preset_rules)

    cur_ctrl = {"화력": "", "공기": "", "드럼": ""}
    for idx in sorted(ev_by_idx.keys()):
        if idx < charge_idx:
            cur_ctrl.update(ev_by_idx[idx])

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["경과시간(초)", "시간(MM:SS)", "BT(°C)", "AT(°C)", "순간RoR(°C/min)", "화력", "공기", "드럼", "구간"])

    for i in range(charge_idx, min(drop_idx + 1, len(timex))):
        elapsed = round(timex[i] - t0, 2)
        bt = bt_list[i] if i < len(bt_list) else ""
        at = at_list[i] if i < len(at_list) else ""
        ror = calc_ror_at(timex, bt_list, i, 30.0)
        ror_val = round(ror, 2) if ror is not None else ""

        if i in ev_by_idx:
            cur_ctrl.update(ev_by_idx[i])

        for r_idx, rule in enumerate(preset_rules):
            if applied_rules[r_idx]:
                continue
            if rule["trigger_type"] == "time" and elapsed >= rule["threshold"]:
                cur_ctrl.update(rule["changes"])
                applied_rules[r_idx] = True
            elif rule["trigger_type"] == "bt" and i >= tp_idx and isinstance(bt, (int, float)) and bt >= rule["threshold"]:
                cur_ctrl.update(rule["changes"])
                applied_rules[r_idx] = True

        row_ctrl = {}
        for key in ("화력", "공기", "드럼"):
            if key in extra_map and i < len(extra_map[key]) and extra_map[key][i] != -1.0:
                row_ctrl[key] = round(extra_map[key][i], 1)
            else:
                row_ctrl[key] = cur_ctrl[key]

        if fc_idx > 0 and i >= fc_idx:
            phase = "디벨롭"
        elif i >= tp_idx and isinstance(bt, (int, float)) and bt >= 150.0:
            phase = "마이야르"
        else:
            phase = "드라이"

        writer.writerow([
            elapsed, fmt_time(elapsed), safe_round(bt, 2), safe_round(at, 2), ror_val,
            row_ctrl["화력"], row_ctrl["공기"], row_ctrl["드럼"], phase,
        ])

    return buf.getvalue()


def parse_uploaded_alog(filename: str, raw_bytes: bytes):
    raw = raw_bytes.decode("utf-8", errors="ignore").strip()
    if not raw.startswith("{"):
        return None
    data = ast.literal_eval(raw)
    if not isinstance(data, dict) or "timex" not in data or "temp2" not in data:
        return None

    timex = data.get("timex", [])
    at_list = data.get("temp1", [])
    bt_list = data.get("temp2", [])
    timeindex = data.get("timeindex", [-1] * 8)
    computed = data.get("computed", {}) or {}
    if not timex or not bt_list:
        return None

    detected_machine = detect_machine_from_alog(data)
    charge_idx = timeindex[0] if len(timeindex) > 0 and timeindex[0] >= 0 else 0
    charge_t0 = timex[charge_idx] if charge_idx < len(timex) else 0.0
    drop_idx = timeindex[6] if len(timeindex) > 6 and timeindex[6] > 0 else len(timex) - 1
    fc_idx = timeindex[2] if len(timeindex) > 2 and timeindex[2] > 0 else -1

    charge_bt = computed.get("CHARGE_BT", bt_list[charge_idx] if charge_idx < len(bt_list) else None)
    charge_at = computed.get("CHARGE_ET", at_list[charge_idx] if charge_idx < len(at_list) else None)

    tp_time = computed.get("TP_time")
    tp_bt = computed.get("TP_BT")
    if tp_time is None or tp_bt is None:
        sub_bt = bt_list[charge_idx:min(len(timex), charge_idx + 300)]
        if sub_bt:
            min_bt = min(sub_bt)
            min_idx = charge_idx + sub_bt.index(min_bt)
            tp_bt = min_bt
            tp_time = timex[min_idx] - charge_t0

    fc_time = computed.get("FCs_time")
    fc_bt = computed.get("FCs_BT")
    if fc_time is None and 0 < fc_idx < len(timex):
        fc_time = timex[fc_idx] - charge_t0
        fc_bt = bt_list[fc_idx]

    drop_time = computed.get("DROP_time") or computed.get("totaltime")
    drop_bt = computed.get("DROP_BT")
    if drop_time is None and drop_idx < len(timex):
        drop_time = timex[drop_idx] - charge_t0
        drop_bt = bt_list[drop_idx]

    pre1c_pct = (fc_time / drop_time * 100.0) if (fc_time and drop_time) else None
    pre1c_rise = (fc_bt - tp_bt) if (fc_bt is not None and tp_bt is not None) else None
    dev_time = (drop_time - fc_time) if (fc_time is not None and drop_time is not None) else None
    dtr_pct = (dev_time / drop_time * 100.0) if (dev_time is not None and drop_time) else None
    dev_rise = (drop_bt - fc_bt) if (drop_bt is not None and fc_bt is not None) else None

    ror_tp_to_fc = None
    if pre1c_rise is not None and fc_time and tp_time is not None and (fc_time - tp_time) > 0:
        ror_tp_to_fc = pre1c_rise / ((fc_time - tp_time) / 60.0)

    ror_dev = None
    if dev_rise is not None and dev_time and dev_time > 0:
        ror_dev = dev_rise / (dev_time / 60.0)

    bean_name, weight_str, batch_num, parsed_date = parse_filename_meta(filename)
    if not weight_str:
        weight_info = data.get("weight", [])
        if len(weight_info) >= 3 and weight_info[0]:
            weight_str = f"{float(weight_info[0]):g}{str(weight_info[2]).lower()}"
    if not batch_num:
        batch_nr = safe_int(data.get("roastbatchnr"), 0)
        if batch_nr > 0:
            batch_num = f"{batch_nr}번"

    roast_date = data.get("roastisodate") or parsed_date or data.get("roastdate", "")
    title = data.get("title") or data.get("beans") or filename
    start_epoch = extract_start_epoch(data)
    charge_epoch = (start_epoch + charge_t0) if start_epoch else None

    b_react, a_react, d_react, ctrl_summary = analyze_control_reactions(
        data, timex, bt_list, charge_idx, drop_idx
    )

    return {
        "raw_data": data,
        "machine": detected_machine,
        "filename": filename,
        "roast_date": str(roast_date),
        "bean_name": bean_name,
        "weight": weight_str,
        "batch_num": batch_num,
        "title": str(title),
        "charge_bt": safe_round(charge_bt),
        "charge_at": safe_round(charge_at),
        "tp_time": fmt_time(tp_time),
        "tp_bt": safe_round(tp_bt),
        "fc_time": fmt_time(fc_time),
        "fc_bt": safe_round(fc_bt),
        "pre1c_pct": safe_round(pre1c_pct),
        "pre1c_rise": safe_round(pre1c_rise),
        "drop_time": fmt_time(drop_time),
        "drop_bt": safe_round(drop_bt),
        "dev_time": fmt_time(dev_time),
        "dtr_pct": safe_round(dtr_pct),
        "dev_rise": safe_round(dev_rise),
        "ror_tp_to_fc": safe_round(ror_tp_to_fc, 2),
        "ror_dev": safe_round(ror_dev, 2),
        "charge_epoch": charge_epoch,
        "burner_react": b_react,
        "air_react": a_react,
        "drum_react": d_react,
        "ctrl_summary": ctrl_summary,
    }


def make_group_key(roast_date: str, bean_name: str, machine_name: str) -> str:
    return f"{roast_date} | {bean_name} ({machine_name})"
        "fc_time": fmt_time(fc_time),
        "fc_bt": safe_round(fc_bt),
        "pre1c_pct": safe_round(pre1c_pct),
        "pre1c_rise": safe_round(pre1c_rise),
        "drop_time": fmt_time(drop_time),
        "drop_bt": safe_round(drop_bt),
        "dev_time": fmt_time(dev_time),
        "dtr_pct": safe_round(dtr_pct),
        "dev_rise": safe_round(dev_rise),
        "ror_tp_to_fc": safe_round(ror_tp_to_fc, 2),
        "ror_dev": safe_round(ror_dev, 2),
        "charge_epoch": charge_epoch,
        "burner_react": b_react,
        "air_react": a_react,
        "drum_react": d_react,
        "ctrl_summary": ctrl_summary,
    }


def make_group_key(roast_date: str, bean_name: str, machine_name: str) -> str:
    return f"{roast_date} | {bean_name} ({machine_name})"
