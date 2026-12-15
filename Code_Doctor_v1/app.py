"""Code Doctor: Streamlit project for Python error research and learning."""
import hashlib
import html
import json
import os

import pandas as pd
import streamlit as st

import checker
import browser_profiles
import ai_doctor
import language_errors
import search_history
import line_view
import security_guard
import database as db
import pypi_api
import stack_api
import translate_api
import upload_helper

st.set_page_config(page_title="Code Doctor", page_icon="🩺", layout="wide")
db.initialize()

LANGUAGES = {"한국어": "KO", "English (원문)": "EN", "日本語": "JA"}
ERROR_STATUS = ["미해결", "해결 중", "해결"]


def deepl_key():
    try:
        return st.secrets.get("DEEPL_API_KEY", "") or os.getenv("DEEPL_API_KEY", "")
    except (FileNotFoundError, OSError):
        return os.getenv("DEEPL_API_KEY", "")


def openai_key():
    try:
        return st.secrets.get("OPENAI_API_KEY", "") or os.getenv("OPENAI_API_KEY", "")
    except (FileNotFoundError, OSError):
        return os.getenv("OPENAI_API_KEY", "")


def openai_model():
    try:
        return st.secrets.get("OPENAI_MODEL", "") or os.getenv("OPENAI_MODEL", "") or ai_doctor.DEFAULT_MODEL
    except (FileNotFoundError, OSError):
        return os.getenv("OPENAI_MODEL", "") or ai_doctor.DEFAULT_MODEL


def init_state():
    defaults = {"results": [], "answers": [], "last_record_id": None,
                "query": "", "question_id": None, "quota": None, "search_history": [], "ai_explanation": "", "ai_suggestion": "", "ai_chat": []}
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


init_state()

# Theme preference is per browser session; no database or API behavior changes.
if "dark_mode" not in st.session_state:
    st.session_state.dark_mode = False
with st.sidebar:
    st.toggle("🌙 다크 모드", key="dark_mode", help="밝은 화면과 어두운 화면을 전환합니다.")

dark = st.session_state.dark_mode
bg = "#0b1220" if dark else "#f4f7ff"
surface = "#141f32" if dark else "#ffffff"
foreground = "#e8efff" if dark else "#18243a"
muted = "#a6b5cf" if dark else "#53627a"
border = "#30405d" if dark else "#dce5f6"
sidebar_bg = "#101b2e" if dark else "#eaf0ff"
input_bg = "#17243a" if dark else "#ffffff"
st.markdown(
    f"""<style>
    .stApp {{background: {bg}; color: {foreground};}}
    [data-testid="stSidebar"] {{background: {sidebar_bg}; border-right: 1px solid {border};}}
    [data-testid="stHeader"] {{background: {bg};}}
    .stApp h1, .stApp h2, .stApp h3, .stApp p,
    .stApp label, .stApp [data-testid="stMarkdownContainer"] {{color: {foreground};}}
    .stApp [data-testid="stCaptionContainer"] {{color: {muted};}}
    .stApp [data-testid="stVerticalBlockBorderWrapper"] {{
        border-color: {border}; border-radius: 16px;
    }}
    .stApp [data-testid="stTextInput"] input,
    .stApp [data-testid="stTextArea"] textarea {{
        background: {input_bg}; color: {foreground}; border-radius: 10px;
        border: 1px solid {border};
    }}
    .stApp [data-testid="stSelectbox"] > div > div {{
        background: {input_bg}; color: {foreground}; border-radius: 10px;
    }}
    .stApp .stButton button[kind="primary"],
    .stApp .stFormSubmitButton button[kind="primary"] {{
        background: linear-gradient(110deg, #4169e1, #8055df);
        border: none; color: #fff; border-radius: 10px;
    }}
    .stApp .stButton button:hover, .stApp .stFormSubmitButton button:hover {{
        border-color: #7189ff;
    }}
    .doctor-hero {{
        background: linear-gradient(115deg, #305bc9 0%, #6949b7 65%, #178fa6 100%);
        padding: 1.5rem 1.8rem; border-radius: 20px;
        margin-bottom: 1.3rem; box-shadow: 0 8px 24px #172f6426;
    }}
    .doctor-hero h1 {{color: #fff !important; margin: 0; font-size: 2.25rem;}}
    .doctor-hero p {{color: #e9efff !important; margin: .35rem 0 0;}}
    .doctor-pill {{
        display: inline-block; padding: .25rem .7rem; border-radius: 999px;
        background: #ffffff24; color: white; font-size: .78rem; margin-bottom: .5rem;
    }}
    .doctor-note {{
        background: {surface}; border: 1px solid {border};
        border-left: 4px solid #6685ee; padding: .8rem 1rem;
        border-radius: 12px; color: {foreground}; margin-bottom: 1rem;
    }}
    /* Prominent, genuine Streamlit file upload drop zone. */
    .upload-hero {{
        background: linear-gradient(120deg, #2856bc 0%, #6453c8 70%, #0f92b7 100%);
        padding: 1.15rem 1.35rem;
        border-radius: 16px 16px 0 0;
        margin-top: 0.5rem;
        margin-bottom: 0;
    }}
    .stApp .upload-hero h2 {{
        color: #fff !important;
        margin: 0.1rem 0 0.3rem;
        font-size: 1.38rem;
    }}
    .stApp .upload-hero p {{color: #eef4ff !important; margin: 0;}}
    .upload-tag {{
        display: inline-block; border: 1px solid #ffffff65;
        padding: .18rem .5rem; border-radius: 99px;
        color: #fff; font-weight: 700; font-size: .74rem;
    }}
    .stApp [data-testid="stFileUploader"] {{
        background: {surface};
        border: 2px dashed #7b76e8;
        border-radius: 16px;
        padding: 0.85rem 1rem;
        margin-top: .4rem;
    }}
    .stApp [data-testid="stFileUploaderDropzone"] {{
        border: 1px solid {border};
        background: {input_bg};
        border-radius: 12px;
        min-height: 118px;
    }}
    .stApp [data-testid="stFileUploaderDropzoneInstructions"] span,
    .stApp [data-testid="stFileUploaderDropzoneInstructions"] small {{
        color: {foreground} !important;
    }}
    .stApp [data-testid="stFileUploaderDropzone"] button {{
        background: #566fe5;
        border: none; border-radius: 10px;
        color: white;
    }}
    /* Escaped source preview: only the faulting row is emphasized. */
    .doctor-code-excerpt {{
        margin: .45rem 0 1rem;
        border: 1px solid {border};
        background: {input_bg};
        color: {foreground};
        border-radius: 12px;
        overflow-x: auto;
        font-family: ui-monospace, SFMono-Regular, Consolas, monospace;
        font-size: .87rem;
    }}
    .doctor-code-excerpt .code-normal-line,
    .doctor-code-excerpt .code-error-line {{
        display: flex;
        white-space: pre;
        min-width: max-content;
        padding: .18rem .85rem;
    }}
    .doctor-code-excerpt .code-error-line {{
        background: #e14c4c28;
        box-shadow: inset 4px 0 #dc3b50;
        font-weight: 650;
    }}
    .doctor-code-excerpt .code-line-num {{
        color: {muted};
        user-select: none;
        min-width: 3rem;
        padding-right: 1rem;
        text-align: right;
        border-right: 1px solid {border};
        margin-right: .75rem;
    }}
    .doctor-code-excerpt .code-ellipsis {{
        color: {muted};
        padding: 0 .9rem;
    }}
    /* Smartphone/tablet layout: stack inputs instead of squeezing two columns. */
    @media (max-width: 768px) {{
        .stApp [data-testid="stMainBlockContainer"] {{
            padding: 1.25rem 0.9rem 3rem !important;
        }}
        .doctor-hero {{
            padding: 1.15rem 1rem;
            border-radius: 14px;
            margin-bottom: 0.9rem;
            box-shadow: 0 5px 16px #172f6420;
        }}
        .doctor-hero h1 {{
            font-size: 1.7rem;
            line-height: 1.25;
        }}
        .doctor-hero p {{
            font-size: 0.88rem;
            line-height: 1.5;
        }}
        .doctor-pill {{ font-size: 0.7rem; }}
        .upload-hero {{ padding: 0.95rem 0.9rem; border-radius: 12px 12px 0 0; }}
        .stApp .upload-hero h2 {{ font-size: 1.18rem; }}
        .stApp [data-testid="stFileUploader"] {{ padding: 0.65rem; }}

        .doctor-note {{ font-size: 0.88rem; padding: 0.7rem 0.8rem; }}
        .stApp [data-testid="stHorizontalBlock"] {{
            flex-wrap: wrap !important;
            row-gap: 0.75rem;
        }}
        .stApp [data-testid="column"] {{
            flex: 1 1 100% !important;
            min-width: 0 !important;
            width: 100% !important;
        }}
        .stApp [data-testid="stDataFrame"] {{
            max-width: 100%;
            overflow-x: auto;
        }}
        .stApp .stButton button,
        .stApp .stFormSubmitButton button {{ min-height: 2.65rem; }}
    }}
    </style>""",
    unsafe_allow_html=True,
)
st.markdown(
    """<div class="doctor-hero">
    <span class="doctor-pill">DEVELOPER TOOL · v2.1.2 · 빠른 오류 분석</span>
    <h1>🩺 Code Doctor</h1>
    <p>코드 오류를 진단하고, 해결 방법을 찾고, 경험을 기록하세요.</p>
    </div>""",
    unsafe_allow_html=True,
)
page = st.sidebar.radio("메뉴", ["오류 분석·검색", "저장 기록", "오류 통계", "API·사용 안내", "기기별 프로필"])
st.sidebar.markdown("---")
st.sidebar.caption("Code Doctor · 개발자 오류 해결 도구")
st.sidebar.caption("📁 파일 업로드는 '오류 분석·검색' 화면 맨 위에서 할 수 있어요.")
display_lang = st.sidebar.selectbox("설명 언어", list(LANGUAGES), index=0)
target_language = LANGUAGES[display_lang]
st.sidebar.caption("사용자 코드는 실행하지 않으며, 코드 전체를 외부 API에 전송하지 않습니다.")


def answer_view(answer, question):
    body = answer.get("body", "")
    author = answer.get("owner", {}).get("display_name", "알 수 없음")
    answer_id = answer.get("answer_id")
    st.markdown(f"**답변 작성자:** {html.unescape(author)} · 추천 {answer.get('score', 0)}"
                + (" · ✅ 채택 답변" if answer.get("is_accepted") else ""))
    st.caption("내용은 Stack Overflow 이용자가 작성했습니다. 해결 여부는 직접 검증하세요.")
    if target_language == "EN":
        body_text = translate_api.translate_answer_html(body, "EN", "")
    else:
        try:
            with st.spinner("설명을 번역하는 중... (처음 요청 시 API 사용)"):
                body_text = translate_api.translate_answer_html(body, target_language, deepl_key())
        except translate_api.TranslationError as exc:
            st.warning(str(exc) + " 원문을 대신 표시합니다.")
            body_text = translate_api.translate_answer_html(body, "EN", "")
    st.markdown(body_text or "본문이 없습니다.")
    # Keep navigation on the trusted, expected host.
    link = answer.get("link", "")
    if link.startswith("https://stackoverflow.com/") or link.startswith("http://stackoverflow.com/"):
        st.link_button("Stack Overflow 원본 답변 열기", link)
    st.caption("출처: Stack Overflow · 작성자 및 원본 링크를 함께 표기 · 번역 시 DeepL 사용")
    if st.session_state.last_record_id:
        if st.button("이 답변을 현재 오류 기록에 북마크", key=f"bm_{answer_id}"):
            added = db.add_bookmark(st.session_state.last_record_id, question, answer)
            st.success("참고 자료를 기록에 연결했습니다." if added else "이미 저장된 참고 자료입니다.")
    else:
        st.info("참고 자료를 북마크하려면 먼저 위쪽에서 오류 기록을 저장하세요.")


if page == "오류 분석·검색":
    st.markdown(
        """<div class="upload-hero">
        <span class="upload-tag">STEP 1 · 파일 업로드</span>
        <h2>📁 Python 파일 업로드</h2>
        <p>Python 파일을 여러 개 드래그 앤 드롭하고 분석할 파일을 선택할 수 있어요.</p>
        </div>""", unsafe_allow_html=True
    )
    with st.container(border=True):
        st.markdown("**⬇️ Python 파일을 하나 또는 여러 개 끌어 놓아 주세요**")
        upload = st.file_uploader(
            "Python 파일 선택 · 클릭하거나 드래그 앤 드롭",
            type=["py"], key="python_upload", accept_multiple_files=True,
            help="한 번에 최대 10개 · 파일당 512KB · 전체 2MB · 코드를 실행하지 않습니다.",
        )
        st.caption("지원 형식: .py / UTF-8 · 최대 10개 · 파일당 512KB · 총 2MB")
        uploads = upload if isinstance(upload, list) else ([upload] if upload else [])
        if not uploads:
            st.session_state.pop("last_upload_token", None)
            st.info("파일이 없다면 아래 코드 입력창에 직접 붙여 넣어도 됩니다.")
        else:
            try:
                upload_helper.validate_file_selection(uploads)
            except ValueError as exc:
                st.error(str(exc))
            else:
                st.caption(f"✅ {len(uploads)}개 파일 선택됨 · 파일을 선택하면 해당 코드만 문법 검사합니다.")
                if len(uploads) > 1:
                    selected_index = st.selectbox(
                        "🔎 분석할 파일 선택", range(len(uploads)),
                        format_func=lambda index: f"{index + 1}. {uploads[index].name}",
                        key="upload_file_choice",
                    )
                else:
                    selected_index = 0
                selected_file = uploads[selected_index]
                raw_bytes = selected_file.getvalue()
                upload_token = (
                    selected_index, selected_file.name, hashlib.sha256(raw_bytes).hexdigest()
                )
                if st.session_state.get("last_upload_token") != upload_token:
                    try:
                        imported_source = upload_helper.decode_python_upload(
                            selected_file.name, raw_bytes
                        )
                    except ValueError as exc:
                        st.error(str(exc))
                    else:
                        st.session_state["code_input"] = imported_source
                        st.session_state["last_upload_token"] = upload_token
                if st.session_state.get("last_upload_token") == upload_token:
                    st.success("✅ 선택한 파일을 불러왔습니다! 아래 코드 입력창에 반영됐어요.")
                    st.caption(
                        f"선택한 파일: {selected_file.name} · {selected_file.size:,}바이트"
                    )
                    if len(uploads) > 1:
                        st.caption("각 파일을 개별 검사합니다. 파일 사이의 import 관계 분석은 아직 지원하지 않습니다.")

    st.subheader("✍️ 1. 코드 또는 오류 메시지 입력")
    st.info("파일 업로드는 선택입니다. 오류 메시지나 코드를 직접 입력한 뒤 아래 오류 분석 시작 버튼을 누르세요.")

    col1, col2 = st.columns(2)
    with col1:
        title = st.text_input("오류 기록 제목", placeholder="예: Streamlit 버튼 key 중복")
        language = st.selectbox("프로그래밍 언어", ["python", "javascript", "java", "c#", "전체"])
        environment = st.selectbox("개발 환경", ["VS Code", "Streamlit", "Colab", "PyCharm", "기타"])
        error_message = st.text_area("오류 메시지 (선택)", height=145,
                                     placeholder="예: NameError: name 'x' is not defined")
    with col2:
        code = st.text_area("검사할 Python 코드 (선택 · 서버에서 실행하지 않음)", height=245,
                            placeholder="x = 10\nif x > 5:\n    print(x)", key="code_input")
    description = st.text_area("오류가 발생한 상황 (선택)")
    expected = st.text_input("예상 결과 (선택)")
    actual = st.text_input("실제 결과 (선택)")

    analysis_clicked = st.button("🔍 오류 분석 시작", type="primary", use_container_width=True, key="quick_analysis_start")
    st.caption("로컬 검사는 입력만 해도 갱신됩니다. 오류 분석 시작을 누르면 진단 결과와 검색어를 준비합니다. 외부 API는 자동 호출하지 않습니다.")

    privacy_findings = security_guard.scan_fields({
        "오류 메시지": error_message,
        "코드": code,
        "발생 상황": description,
        "예상 결과": expected,
        "실제 결과": actual,
    })
    if privacy_findings:
        places = ", ".join(
            f"{item['field']} {item['line']}행 ({item['kind']})"
            for item in privacy_findings[:5]
        )
        st.warning(
            f"⚠️ 민감정보로 의심되는 내용 {len(privacy_findings)}개를 발견했어요: {places}. "
            "비밀번호, API 키, 이메일 등을 제거한 뒤 저장하거나 검색하세요. "
            "이 검사는 일부 패턴만 감지하며 모든 민감정보를 찾아내지는 못합니다."
        )

    if language in ("javascript", "java", "c#"):
        error_type, explanation, diagnostic_group = language_errors.classify_log(error_message, language)
    else:
        error_type, explanation = checker.classify_error(error_message)
        diagnostic_group = checker.error_category(error_type)
    syntax_result = None
    st.subheader("2. 로컬 오류 분석")
    if error_type:
        st.info(f"**추출된 오류 유형:** {error_type}\n\n**분류:** {diagnostic_group}\n\n{explanation}")
    elif error_message:
        st.info("오류 유형을 자동 추출하지 못했습니다. 아래에 검색어를 직접 입력할 수 있어요.")
    if code.strip():
        if language == "python":
            syntax_result = checker.check_python(code)
            if syntax_result["passed"]:
                st.success(syntax_result["message"])
            else:
                st.error(f"{syntax_result['error_type']} · {syntax_result.get('line')}행, {syntax_result.get('column')}열: {syntax_result['message']}")
                if security_guard.scan_text(code):
                    st.warning("민감정보로 의심되는 내용이 있어 오류 위치 코드 미리보기를 숨겼습니다.")
                else:
                    excerpt = line_view.highlighted_excerpt(code, syntax_result.get("line"))
                    if excerpt:
                        st.markdown("**🔴 오류가 발생한 코드 줄**")
                        st.markdown(excerpt, unsafe_allow_html=True)
                        st.caption("빨간색으로 표시된 줄의 문법을 확인해 보세요. 코드는 실행하지 않았습니다.")
        else:
            st.warning("Python 이외 언어는 오류 메시지의 유형과 원인 안내만 지원합니다. 실제 구문 검사나 실행은 하지 않아요.")
    else:
        st.caption("코드를 입력하면 Python 문법을 검사할 수 있습니다. 문법 통과는 정상 실행을 보장하지 않아요.")

    if analysis_clicked:
        if not (error_message.strip() or code.strip()):
            st.warning("오류 메시지나 코드를 먼저 입력하세요.")
        elif privacy_findings:
            st.warning("민감정보를 제거한 후 검색어를 준비하세요. 로컬 진단 결과는 위에서 확인할 수 있습니다.")
        else:
            query_source = error_message.strip()
            if not query_source and syntax_result and not syntax_result["passed"]:
                query_source = f"{syntax_result['error_type']}: {syntax_result['message']}"
            if query_source:
                suggested_query = checker.suggest_query(query_source, language)
                if not security_guard.scan_text(suggested_query):
                    st.session_state.query = suggested_query
            st.success("로컬 분석 완료! 아래 해결 방법 검색 또는 AI 분석·수정 코드 탭을 선택하세요.")
            if not query_source:
                st.caption("문법 검사를 통과해도 실행 오류가 있을 수 있습니다. 실행 오류 메시지를 추가하면 검색할 수 있어요.")

    st.subheader("3. 해결 방법 찾기 및 기록")
    st.caption("검색으로 해결 사례를 찾거나 AI 수정 코드를 요청하고, 해결한 내용을 저장하세요.")
    search_tab, ai_tab, save_tab, package_tab = st.tabs([
        "🔎 해결 방법 검색", "🧠 AI 분석·수정 코드", "💾 오류 기록 저장", "📦 패키지 조회"
    ])

    with ai_tab:
        with st.expander("🧠 AI 오류 원인 설명 · 선택 기능", expanded=True):
            st.caption("외부 AI를 사용하는 선택 기능입니다. API 키가 설정된 경우에만 사용할 수 있어요.")
            ai_key = openai_key()
            if not ai_key:
                st.info("AI 연결 대기: Streamlit Secrets에 OPENAI_API_KEY를 등록해야 활성화됩니다.")
            else:
                st.success("AI API 키 설정이 확인됐습니다. 실제 연결은 요청 시 확인합니다.")
            ai_level = st.radio("설명 수준", ["초보자", "전문가"], horizontal=True, key="ai_explain_level")
            st.caption("초보자: 쉬운 용어와 단계별 안내 · 전문가: 원인 분석, 재현·검증 절차")
            ai_code = st.checkbox("AI에 코드도 전송하기 (선택)", value=False, key="ai_send_code")
            st.caption("오류 메시지·발생 상황을 AI 서버로 전송합니다. 위 항목을 선택한 경우에만 코드도 전송합니다.")
            consent = st.checkbox("전송할 내용을 확인했으며 외부 AI 분석에 동의합니다", key="ai_send_consent")
            payload = {"프로그래밍 언어": language, "오류 메시지": error_message, "상황 설명": description}
            if ai_code:
                payload["선택한 코드"] = code
            if st.button("🧠 AI 원인 분석 시작", type="primary", disabled=not (ai_key and consent and (error_message.strip() or description.strip() or (ai_code and code.strip())))):
                try:
                    with st.spinner("AI가 원인을 분석하는 중..."):
                        st.session_state.ai_explanation = ai_doctor.request_response(
                            payload, api_key=ai_key, model=openai_model(),
                            instructions=ai_doctor.level_instructions(ai_level, "explain"),
                        )
                except ai_doctor.AIServiceError as exc:
                    st.error(str(exc))
            if st.session_state.ai_explanation:
                st.markdown("**AI 원인 분석 결과**")
                st.markdown(st.session_state.ai_explanation)
                st.caption("AI는 코드를 실행하거나 해결을 검증하지 않았습니다. 제안은 직접 확인하세요.")
            st.divider()
            st.markdown("**🛠️ AI 수정 코드 제안**")
            st.caption("수정 코드를 제안받으려면 'AI에 코드도 전송하기'와 동의 항목을 선택하세요.")
            if st.button(
                "🛠️ AI 수정 코드 생성",
                disabled=not (ai_key and consent and ai_code and code.strip()),
                key="ai_suggest_button",
            ):
                try:
                    with st.spinner("수정 제안을 생성하는 중..."):
                        st.session_state.ai_suggestion = ai_doctor.request_response(
                            payload, api_key=ai_key, model=openai_model(),
                            instructions=ai_doctor.level_instructions(ai_level, "suggest"),
                        )
                except ai_doctor.AIServiceError as exc:
                    st.error(str(exc))
            if st.session_state.ai_suggestion:
                st.markdown("**수정 코드 제안 결과 (자동 반영되지 않음)**")
                st.markdown(st.session_state.ai_suggestion)
                st.caption("제안은 AI가 생성한 참고 코드이며 원본 입력창을 변경하지 않습니다.")
            st.divider()
            st.markdown("**💬 AI 대화형 디버깅**")
            st.caption("이전 질문을 참고해 후속 질문에 답합니다. 대화는 이번 접속에만 남고 서버 기록 DB에는 저장되지 않습니다.")
            for message in st.session_state.ai_chat:
                st.markdown("**나:**" if message["role"] == "user" else "**AI:**")
                st.write(message["content"])
            chat_question = st.text_area(
                "추가 디버깅 질문", key="ai_chat_question", max_chars=1500,
                placeholder="예: 그 오류가 왜 발생하는지 구체적인 예시로 설명해 줘.",
            )
            if st.button("💬 추가 질문 보내기", disabled=not (ai_key and consent and chat_question.strip())):
                followup_payload = dict(payload)
                followup_payload["이전 대화"] = ai_doctor.chat_context(st.session_state.ai_chat)
                followup_payload["추가 질문"] = chat_question.strip()
                try:
                    with st.spinner("답변을 작성하는 중..."):
                        answer = ai_doctor.request_response(
                            followup_payload, api_key=ai_key, model=openai_model(),
                            instructions=ai_doctor.level_instructions(ai_level, "explain") +
                            " 앞선 대화 내용과 지금 질문을 연결해 설명하세요.",
                        )
                    st.session_state.ai_chat = (
                        st.session_state.ai_chat + [
                            {"role": "user", "content": chat_question.strip()},
                            {"role": "assistant", "content": answer},
                        ]
                    )[-10:]
                    st.rerun()
                except ai_doctor.AIServiceError as exc:
                    st.error(str(exc))
            if st.button("💬 대화 지우기", disabled=not st.session_state.ai_chat):
                st.session_state.ai_chat = []
                st.rerun()

    with save_tab:
        with st.expander("오류 기록에 저장", expanded=True):
            cause = st.text_area("직접 확인한 원인", key="new_cause")
            solution = st.text_area("직접 확인한 해결 방법", key="new_solution")
            status = st.selectbox("상태", ERROR_STATUS)
            store_code = st.checkbox("내 코드도 로컬 DB에 저장 (비밀번호·토큰 확인 후 선택)", value=False)
            if st.button("SQLite에 오류 기록 저장", type="primary"):
                if not title.strip():
                    st.error("오류 기록 제목을 입력하세요.")
                elif not (error_message.strip() or code.strip() or description.strip()):
                    st.error("오류 메시지, 코드, 발생 상황 중 하나 이상을 입력하세요.")
                elif security_guard.scan_fields({
                    "제목": title,
                    "오류 메시지": error_message,
                    "코드": code if store_code else "",
                    "발생 상황": description,
                    "예상 결과": expected,
                    "실제 결과": actual,
                    "원인": cause,
                    "해결 방법": solution,
                }):
                    st.error("민감정보가 의심되는 내용을 삭제하거나 가린 후 저장해 주세요.")
                else:
                    record_id = db.create_error({"title": title.strip(), "language": language,
                        "environment": environment, "error_type": error_type,
                        "error_message": error_message, "source_code": code if store_code else "",
                        "description": description, "expected": expected, "actual": actual,
                        "cause": cause, "solution": solution, "status": status})
                    st.session_state.last_record_id = record_id
                    st.success(f"오류 기록 #{record_id}를 저장했어요. '저장 기록' 메뉴에서 볼 수 있습니다.")

    with search_tab:
        st.subheader("Stack Overflow 질문 검색")
        st.caption("오류 분석 시작 버튼으로 준비한 검색어를 확인하고 관련 질문 10개 검색을 누르세요.")
        st.caption("외부에는 아래 검색어와 언어 태그만 전송됩니다. 입력한 코드나 전체 오류 메시지는 전송하지 않습니다.")
        query_source = error_message.strip()
        if not query_source and syntax_result and not syntax_result["passed"]:
            query_source = f"{syntax_result['error_type']}: {syntax_result['message']}"
        auto_query = checker.suggest_query(query_source, language)
        if st.button("오류 메시지에서 검색어 추출"):
            st.session_state.query = auto_query
        with st.expander("🕘 최근 검색 기록 · 이번 접속", expanded=False):
            saved_searches = st.session_state.search_history
            st.caption("검색어는 현재 접속에만 보관합니다. 서버 DB에 저장하지 않으며 접속이 끊기면 사라질 수 있어요.")
            if not saved_searches:
                st.info("아직 검색 기록이 없습니다. 검색에 성공하면 이곳에 나타납니다.")
            else:
                for number, item in enumerate(saved_searches):
                    left, right = st.columns([4, 1])
                    with left:
                        st.text(f"{item['query']} · {item['language']} · 결과 {item['count']}개")
                    with right:
                        if st.button("다시 사용", key=f"history_reuse_{number}"):
                            st.session_state.query = item["query"]
                            st.success("검색어를 입력창에 불러왔습니다.")
                if st.button("이번 접속 기록 지우기"):
                    st.session_state.search_history = []
                    st.rerun()
        st.text_input("API로 보낼 검색어 (직접 수정 가능)", key="query", placeholder="예: StreamlitDuplicateElementKey")
        if st.button("관련 질문 10개 검색", type="primary"):
            if not st.session_state.query.strip():
                st.error("검색어를 입력하거나 '오류 메시지에서 검색어 추출'을 눌러주세요.")
            elif security_guard.scan_text(st.session_state.query):
                st.error("검색어에 민감정보가 의심되는 내용이 있습니다. 제거한 뒤 다시 검색하세요.")
            else:
                try:
                    with st.spinner("Stack Overflow 질문을 검색하는 중..."):
                        data = stack_api.search_questions(st.session_state.query, language)
                    st.session_state.results = data.get("items", [])
                    st.session_state.answers = []
                    st.session_state.question_id = None
                    st.session_state.quota = data.get("quota_remaining")
                    st.session_state.search_history = search_history.add_search(
                        st.session_state.search_history, st.session_state.query,
                        language, len(st.session_state.results),
                    )
                    st.success(f"{len(st.session_state.results)}개 질문을 가져왔어요.")
                except (stack_api.APIError, ValueError) as exc:
                    st.error(str(exc))
        if st.session_state.quota is not None:
            st.caption(f"Stack Exchange API 남은 요청 한도: {st.session_state.quota}")
        questions = st.session_state.results
        if questions:
            labels = [f"{i+1}. {html.unescape(q.get('title','제목 없음'))[:95]}  ·  답변 {q.get('answer_count', 0)}개"
                      for i,q in enumerate(questions)]
            idx = st.selectbox("검색 결과에서 질문 선택", range(len(labels)), format_func=lambda i: labels[i])
            q = questions[idx]
            st.write(f"**추천 점수:** {q.get('score', 0)} · **태그:** {', '.join(q.get('tags', []))}")
            st.caption(f"질문 작성자: {html.unescape(q.get('owner',{}).get('display_name','알 수 없음'))}")
            if q.get("body"):
                with st.expander("질문 상세 내용 (영어 원문)"):
                    st.markdown(translate_api.translate_answer_html(q["body"], "EN", ""))
            link = q.get("link", "")
            if link.startswith("https://stackoverflow.com/") or link.startswith("http://stackoverflow.com/"):
                st.link_button("질문 원본 보기", link)
            if st.button("이 질문의 실제 답변 가져오기"):
                try:
                    with st.spinner("답변을 가져오는 중..."):
                        data = stack_api.fetch_answers(q["question_id"])
                    st.session_state.answers = data.get("items", [])
                    st.session_state.question_id = q["question_id"]
                    st.success(f"{len(st.session_state.answers)}개 답변을 가져왔어요.")
                except (stack_api.APIError, ValueError) as exc:
                    st.error(str(exc))
            if st.session_state.question_id == q.get("question_id") and st.session_state.answers:
                answers = st.session_state.answers
                a_idx = st.selectbox("답변 선택", range(len(answers)),
                    format_func=lambda i: f"{'✓ 채택 · ' if answers[i].get('is_accepted') else ''}추천 {answers[i].get('score', 0)}점 · 답변 {i+1}")
                answer_view(answers[a_idx], q)
    with package_tab:
        st.subheader("Python 패키지 정보 (PyPI)")
        package_hint = checker.extract_missing_module(error_message)
        package_name = st.text_input("패키지명", value=package_hint,
                                     help="모듈 이름과 PyPI 패키지명이 다를 수 있습니다.")
        if st.button("PyPI 패키지 조회"):
            try:
                pkg = pypi_api.lookup_package(package_name)
                if not pkg:
                    st.warning("PyPI에서 해당 패키지를 찾지 못했어요.")
                else:
                    st.success(f"{pkg['name']} · 버전 {pkg['version']}")
                    st.write(pkg["summary"] or "패키지 설명이 없습니다.")
                    st.write("요구 Python 버전:", pkg["requires_python"])
                    st.link_button("PyPI 공식 페이지", pkg["url"])
                    st.caption("이 정보만으로 내 컴퓨터의 설치 여부를 확인할 수는 없습니다.")
            except (RuntimeError, ValueError) as exc:
                st.error(str(exc))

elif page == "저장 기록":
    st.markdown('<div class="doctor-note">📚 <b>나의 해결 기록</b> · 이전 오류를 검색하고 해결 과정을 관리하세요.</div>', unsafe_allow_html=True)
    st.warning("기존 SQLite 저장 기록은 아직 사용자별로 분리되지 않은 서버 기록입니다. 비밀 코드나 개인정보를 저장하지 마세요. 기기별 프로필 기록은 별도 메뉴에서 관리합니다.")
    st.subheader("SQLite에 저장된 오류 기록")
    col1, col2 = st.columns([2, 1])
    search = col1.text_input("기록 검색 (제목·오류 유형·메시지·해결 방법)")
    status_filter = col2.selectbox("상태 필터", ["전체", *ERROR_STATUS])
    rows = db.list_errors(search, status_filter)
    if not rows:
        st.info("해당하는 저장 기록이 없습니다.")
    else:
        st.dataframe(pd.DataFrame(rows)[["id", "title", "error_type", "status", "created_at"]],
                     hide_index=True, use_container_width=True)
        ids = [r["id"] for r in rows]
        record_id = st.selectbox("수정하거나 확인할 기록", ids,
                                 format_func=lambda x: f"#{x} · {next(r['title'] for r in rows if r['id']==x)}")
        record = db.get_error(record_id)
        with st.form(f"edit_{record_id}"):
            new_title = st.text_input("제목", value=record["title"])
            new_status = st.selectbox("해결 상태", ERROR_STATUS,
                                     index=ERROR_STATUS.index(record["status"]))
            new_cause = st.text_area("원인", value=record["cause"])
            new_solution = st.text_area("해결 방법", value=record["solution"])
            new_desc = st.text_area("발생 상황", value=record["description"])
            submitted = st.form_submit_button("수정 사항 저장", type="primary")
        if submitted:
            if not new_title.strip():
                st.error("제목은 비울 수 없어요.")
            else:
                db.update_error(record_id, {"title": new_title, "status": new_status,
                    "cause": new_cause, "solution": new_solution, "description": new_desc})
                st.success("변경 사항이 저장되었습니다.")
                st.rerun()
        with st.expander("저장된 오류 상세 보기"):
            st.write("**오류 메시지**")
            st.code(record["error_message"] or "(없음)", language=None)
            if record["source_code"]:
                st.write("**저장된 코드**")
                st.code(record["source_code"], language="python")
            st.write("**예상 결과:**", record["expected"] or "(없음)")
            st.write("**실제 결과:**", record["actual"] or "(없음)")
        with st.expander("연결된 참고 자료"):
            refs = db.list_bookmarks(record_id)
            if not refs:
                st.caption("아직 연결된 참고 자료가 없습니다.")
            for ref in refs:
                st.markdown(f"- [{html.unescape(ref['question_title'])}]({ref['question_url']})"
                            + (f" · 답변 ID {ref['answer_id']}" if ref["answer_id"] else ""))
        st.divider()
        confirm = st.checkbox("이 기록을 영구 삭제하는 데 동의합니다.", key=f"confirm_{record_id}")
        if st.button("기록 삭제", disabled=not confirm):
            db.delete_error(record_id)
            if st.session_state.last_record_id == record_id:
                st.session_state.last_record_id = None
            st.success("기록을 삭제했습니다.")
            st.rerun()

elif page == "오류 통계":
    st.markdown('<div class="doctor-note">📊 <b>오류 분석 대시보드</b> · 저장된 기록의 유형과 해결 상태를 확인하세요.</div>', unsafe_allow_html=True)
    st.subheader("저장된 오류의 유형과 해결 현황")
    statuses, categories = db.statistics()
    if not statuses:
        st.info("먼저 오류 기록을 등록하면 통계가 표시됩니다.")
    else:
        st.markdown("**해결 상태별 기록 수**")
        st.bar_chart(pd.DataFrame(statuses).set_index("status")["count"])
        st.markdown("**오류 유형별 기록 수**")
        st.bar_chart(pd.DataFrame(categories).set_index("error_type")["count"])
        st.markdown("**📈 오류 등록 추세**")
        range_days = st.selectbox(
            "조회 기간", [7, 30, 90], index=1,
            format_func=lambda days: f"최근 {days}일",
        )
        trend_rows = db.error_trend(days=range_days)
        if trend_rows:
            trend_df = pd.DataFrame(trend_rows)
            trend_df["day"] = pd.to_datetime(trend_df["day"])
            trend_df = trend_df.set_index("day")[["total", "resolved"]]
            today = pd.Timestamp.today().normalize()
            dates = pd.date_range(end=today, periods=range_days, freq="D")
            trend_df = trend_df.reindex(dates, fill_value=0).rename(
                columns={"total": "등록한 오류", "resolved": "현재 해결 상태"}
            )
            st.line_chart(trend_df)
            st.caption("날짜는 오류 기록을 등록한 날 기준입니다. '현재 해결 상태'는 해당 날짜에 등록해 지금 해결된 기록 수입니다.")
        else:
            st.info("선택한 기간에 등록된 오류 기록이 없어요.")
        st.caption("통계는 실제 코드 실행 횟수가 아니라 SQLite에 저장한 오류 기록을 기준으로 계산합니다. 사용자별 계정은 아직 지원하지 않습니다.")

elif page == "기기별 프로필":
    st.subheader("📱 이 브라우저의 간편 프로필")
    st.warning(
        "실제 온라인 인증 계정이 아닙니다. 브라우저 로컬 저장소에만 이름·PIN 해시·간단한 기록을 "
        "보관합니다. 4자리 PIN은 보안성이 낮으며, 브라우저 데이터를 지우거나 다른 기기에서 "
        "접속하면 복원되지 않습니다. 기존 서버 SQLite 기록은 이 기능과 분리되어 있습니다."
    )
    try:
        from streamlit_local_storage import LocalStorage
        local_storage = LocalStorage()
        # streamlit-local-storage 0.0.25: getItem(itemKey) has no 'key=' argument.
        raw_profiles = local_storage.getItem(browser_profiles.STORAGE_KEY)
    except (ImportError, RuntimeError, ValueError, TypeError) as exc:
        st.error("브라우저 저장소 연결을 초기화하지 못했습니다. 프로필 기능을 사용할 수 없어요.")
        raw_profiles = None
        local_storage = None

    if st.session_state.get("browser_profile_bundle") is None:
        try:
            if raw_profiles is not None:
                st.session_state.browser_profile_bundle = browser_profiles.load_bundle(raw_profiles)
        except ValueError as exc:
            st.error(str(exc))
            st.stop()
    bundle = st.session_state.get("browser_profile_bundle") or browser_profiles.load_bundle(None)

    def save_profile_bundle(changed):
        st.session_state.browser_profile_bundle = changed
        # The component updates browser localStorage asynchronously.
        if local_storage is not None:
            token = st.session_state.get("browser_profile_write_count", 0) + 1
            st.session_state.browser_profile_write_count = token
            local_storage.setItem(
                browser_profiles.STORAGE_KEY,
                json.dumps(changed, ensure_ascii=False),
                key=f"cd_profile_save_{token}",
            )

    user_names = browser_profiles.list_account_names(bundle)
    st.caption(f"이 브라우저에서 확인된 프로필: {', '.join(user_names) if user_names else '없음'}")
    with st.expander("새 기기별 프로필 만들기", expanded=not bool(user_names)):
        with st.form("local_signup"):
            new_name = st.text_input("프로필 이름 (2~20자)")
            new_pin = st.text_input("숫자 4자리 PIN", type="password", max_chars=4)
            signup_clicked = st.form_submit_button("기기에 프로필 만들기", disabled=local_storage is None)
        if signup_clicked:
            try:
                new_bundle = browser_profiles.signup(bundle, new_name, new_pin)
                save_profile_bundle(new_bundle)
                st.session_state.active_browser_profile = new_name.strip()
                st.success("이 기기에 프로필을 저장했습니다. 새로고침 후에도 표시되는지 확인하세요.")
            except ValueError as exc:
                st.error(str(exc))

    active_profile = st.session_state.get("active_browser_profile")
    if not active_profile and user_names:
        with st.form("local_login"):
            selected_name = st.selectbox("로그인할 프로필", user_names)
            pin = st.text_input("4자리 PIN 입력", type="password", max_chars=4)
            login_clicked = st.form_submit_button("기기별 프로필 열기", disabled=local_storage is None)
        if login_clicked:
            if browser_profiles.authenticate(bundle, selected_name, pin):
                st.session_state.active_browser_profile = selected_name
                st.success("프로필을 열었습니다.")
                st.rerun()
            else:
                st.error("프로필 또는 PIN이 올바르지 않습니다.")

    active_profile = st.session_state.get("active_browser_profile")
    if active_profile:
        st.success(f"현재 프로필: {active_profile}")
        if st.button("프로필 잠그기"):
            st.session_state.active_browser_profile = None
            st.rerun()
        st.markdown("#### 📝 기기별 개인 학습 기록")
        st.caption("이곳의 기록만 브라우저 프로필별로 분리됩니다. 기존 SQLite 저장 기록과는 별개입니다.")
        with st.form("local_note"):
            note_title = st.text_input("기록 제목", max_chars=100)
            note_detail = st.text_area("해결 내용", max_chars=3000)
            note_clicked = st.form_submit_button("이 브라우저에 기록 저장", disabled=local_storage is None)
        if note_clicked:
            try:
                updated = browser_profiles.add_note(bundle, active_profile, note_title, note_detail)
                save_profile_bundle(updated)
                st.success("기기에 기록을 추가했습니다.")
                bundle = updated
            except ValueError as exc:
                st.error(str(exc))
        key = active_profile.strip().casefold()
        notes = bundle.get("accounts", {}).get(key, {}).get("notes", [])
        if notes:
            for index, note in enumerate(notes):
                with st.expander(f"{index + 1}. {note['title']}"):
                    st.write(note["detail"])
                    st.caption(note["created_at"])
        else:
            st.info("이 프로필에는 아직 기록이 없습니다.")

elif page == "API·사용 안내":
    st.subheader("연결 상태 및 사용 안내")
    key = deepl_key()
    if key:
        st.success(
        "DeepL API 키 설정을 찾았습니다. 번역 요청으로 실제 작동 여부를 확인하세요."
        )
    else:
        st.warning(
        "DeepL API 키를 찾지 못했습니다. "
        ".streamlit/secrets.toml의 DEEPL_API_KEY 값을 확인하세요."
        )
    st.write("**Stack Exchange API:** 공개 질문 검색은 키 없이 사용 가능합니다.")
    st.write("**PyPI API:** 공개 패키지 조회는 키 없이 사용 가능합니다.")
    st.markdown("""
    **프로그램 사용 순서**
    1. 오류 메시지나 Python 코드를 입력해 오류 유형·문법을 확인합니다.
    2. 전송할 검색어를 직접 확인·수정한 뒤 Stack Overflow를 검색합니다.
    3. 질문과 답변을 골라 확인합니다. 한국어/일본어 선택 시 DeepL 번역을 시도합니다.
    4. 직접 확인한 원인과 해결 방법을 기록하고 저장합니다.
    5. 저장 기록에서 검색·수정·삭제하고 통계에서 결과를 확인합니다.

    **주의 사항**
    - 코드를 실행하지 않으므로 실행 오류나 논리 오류를 자동 검증하지 않습니다.
    - 오류 메시지에 비밀번호, API 키, 개인정보가 포함되어 있다면 입력 전에 제거하세요.
    - 질문/답변은 외부 커뮤니티 작성자의 내용이며 정답을 보장하지 않습니다.
    - Stack Overflow 답변은 해당 게시물의 라이선스·원문 출처를 확인하세요.
    - SQLite는 이 컴퓨터의 로컬 폴더에 저장됩니다. 프로젝트 폴더를 삭제하면 기록도 사라집니다.
    """)
    st.markdown("공식 문서: [Stack Exchange API](https://api.stackexchange.com/docs) · "
                "[DeepL](https://developers.deepl.com/docs) · "
                "[PyPI JSON API](https://docs.pypi.org/api/json/)")
