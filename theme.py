# A light, navy-and-white portal with compact, square mark controls.
THEME = r"""
<style>
:root { --navy: #17365D; --blue: #2459A7; --ink: #172943; --line: #D8E2EF; }
.stApp { background: #F4F6FA; color: var(--ink); }
[data-testid="stHeader"] { background: #F4F6FA; }
[data-testid="stSidebar"] { background: #17365D; }
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"],
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] *,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] label *,
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] * { color: #FFFFFF !important; }
[data-testid="stSidebar"] [data-testid="stButton"] button {
    background: #2459A7 !important; border: 1px solid #7297C8 !important; color: #FFFFFF !important;
}
[data-testid="stMainBlockContainer"] { max-width: 1120px; padding-top: 2.2rem; padding-bottom: 3rem; }
h1,h2,h3 { color: #17365D !important; font-weight: 700 !important; letter-spacing: -.025em; }
h1 { font-size: 2rem !important; }
h2 { font-size: 1.45rem !important; }
h3 { font-size: 1.12rem !important; }
[data-testid="stCaptionContainer"] { color: #536780; }
[data-testid="stVerticalBlockBorderWrapper"], [data-testid="stForm"] {
    border-color: #D8E2EF !important; border-radius: 12px !important; background: #FFFFFF;
}
[data-testid="stForm"] { padding: 1rem; }
[data-testid="stMetric"] {
    background: #FFFFFF; padding: 15px; border: 1px solid #D8E2EF; border-radius: 10px;
}
[data-testid="stMetricValue"] { color: #17365D; font-weight: 650; }
[data-testid="stTextInput"] input, [data-testid="stNumberInput"] input {
    color: #172943 !important; -webkit-text-fill-color: #172943 !important;
    background: #FFFFFF !important; caret-color: #172943 !important;
}
[data-testid="stTextInput"] [data-baseweb="input"],
[data-testid="stNumberInput"] [data-baseweb="input"],
[data-testid="stSelectbox"] [data-baseweb="select"] > div {
    background: #FFFFFF !important; border: 1px solid #C9D6E6 !important; border-radius: 7px !important;
}
.st-key-marks_grid [data-testid="stNumberInput"] {
    max-width: 116px; min-width: 72px;
}
.st-key-marks_grid [data-testid="stNumberInput"] button { display: none !important; }
.st-key-marks_grid [data-testid="stNumberInput"] [data-baseweb="input"],
.st-key-marks_grid [data-testid="stNumberInput"] input {
    height: 58px !important; border-radius: 4px !important; text-align: center;
    font-size: 1.05rem !important; font-weight: 600;
}
.st-key-marks_grid [data-testid="stTextInput"] input { min-height: 58px; }
.st-key-marks_grid [data-testid="stHorizontalBlock"] { align-items: center; }
.st-key-marks_grid [data-testid="stNumberInput"] input::placeholder { color: #77869A !important; opacity: 1; }
[data-testid="stButton"] button, [data-testid="stFormSubmitButton"] button,
[data-testid="stDownloadButton"] button {
    border-radius: 7px !important; transition: background-color .16s ease, box-shadow .16s ease, transform .16s ease;
}
[data-testid="stButton"] button:hover, [data-testid="stFormSubmitButton"] button:hover,
[data-testid="stDownloadButton"] button:hover {
    box-shadow: 0 3px 10px rgba(23,54,93,.12); transform: translateY(-1px);
}
button[kind="primary"], button[kind="primaryFormSubmit"] {
    background-color: #2459A7 !important; border-color: #2459A7 !important; color: white !important;
}
button[kind="primary"] p, button[kind="primaryFormSubmit"] p { color: #FFFFFF !important; }
[data-testid="stAlert"], [data-testid="stAlert"] [data-baseweb="notification"] {
    color: #17365D !important; background: #E9F0FA !important; border-radius: 8px;
}
[data-testid="stAlert"] * { color: #17365D !important; }
.st-key-login_panel { max-width: 460px; margin: auto; }
@media (max-width: 700px) {
    [data-testid="stMainBlockContainer"] { padding: 1.4rem 1rem; }
    h1 { font-size: 1.65rem !important; }
    .st-key-marks_grid [data-testid="stNumberInput"] { max-width: 116px; }
}
@media (prefers-reduced-motion: reduce) { * { transition: none !important; animation: none !important; } }
</style>
"""
