import streamlit as st
import pandas as pd
from datetime import datetime, timedelta, date
from io import BytesIO
from pytz import timezone

# PDF
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.lib.enums import TA_CENTER

# -------------------------------------------------
# Page Config
# -------------------------------------------------
st.set_page_config(
    page_title="Ghadiyalu Calculator",
    page_icon="⏱️",
    layout="centered"
)

IST = timezone("Asia/Kolkata")

# -------------------------------------------------
# Styles
# -------------------------------------------------
st.markdown("""
<style>
.section-header {
    background-color: #4a90e2;
    color: white;
    padding: 10px;
    border-radius: 8px;
    font-size: 20px;
    margin-top: 20px;
}
.sun-box {
    background: linear-gradient(90deg, #f6d365, #fda085);
    padding: 12px;
    border-radius: 10px;
    text-align: center;
    font-weight: 600;
    font-size: 18px;
}
.date-week-box {
    background-color: #ffffff;
    color: #1E3A8A;
    padding: 10px;
    border-radius: 10px;
    text-align: center;
    font-size: 18px;
    font-weight: 600;
    box-shadow: 0 2px 6px rgba(0,0,0,0.1);
}
</style>
""", unsafe_allow_html=True)

# -------------------------------------------------
# Helpers
# -------------------------------------------------
def parse_hhmm(value: str):
    return datetime.strptime(value, "%H:%M").time()


def seconds_per_ghadi(total_minutes: float) -> int:
    return int(round((total_minutes * 60) / 30))


def build_ghadi_rows(start_dt, seconds, batch, fixed_week=None):
    rows = []
    current = start_dt

    for ghadi in range(1, 31):
        next_time = current + timedelta(seconds=seconds)
        rows.append({
            "Date": current.strftime("%d/%m/%Y"),
            "Week": fixed_week or current.strftime("%A"),
            "Batch": batch,
            "Ghadi": ghadi,
            "Start": current.strftime("%H:%M:%S"),
            "End": next_time.strftime("%H:%M:%S"),
        })
        current = next_time

    return rows


def highlight_current(df, now):
    if now.tzinfo is None:
        now = IST.localize(now)

    def style_row(row):
        start = IST.localize(datetime.combine(now.date(), datetime.strptime(row["Start"], "%H:%M:%S").time()))
        end = IST.localize(datetime.combine(now.date(), datetime.strptime(row["End"], "%H:%M:%S").time()))

        if end <= start:
            end += timedelta(days=1)

        if start <= now <= end:
            return ["background-color:#1B5E20;color:white;font-weight:bold"] * len(row)
        return [""] * len(row)

    return df.style.apply(style_row, axis=1)


# -------------------------------------------------
# PDF Generator
# -------------------------------------------------
def generate_pdf(morning_df, evening_df, calc_date, sunrise, sunset):
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    elements = []

    title = styles["Title"]
    title.alignment = TA_CENTER
    elements.append(Paragraph("<b>GHADIYALU</b>", title))

    elements.append(
        Paragraph(
            f"Date: {calc_date.strftime('%d/%m/%Y')} | Sunrise: {sunrise} | Sunset: {sunset}",
            styles["Normal"],
        )
    )

    table_style = TableStyle([
        ("GRID", (0, 0), (-1, -1), 1, colors.black),
        ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
    ])

    col_widths = [2.5 * cm, 3 * cm, 3 * cm, 1.5 * cm, 3 * cm, 3 * cm]

    for heading, df in [("Morning Ghadiyalu", morning_df), ("Evening Ghadiyalu", evening_df)]:
        elements.append(Paragraph(f"<br/><b>{heading}</b>", styles["Heading2"]))
        table = Table([df.columns.tolist()] + df.values.tolist(), colWidths=col_widths, repeatRows=1)
        table.setStyle(table_style)
        elements.append(table)

    doc.build(elements)
    buffer.seek(0)
    return buffer


# -------------------------------------------------
# UI
# -------------------------------------------------
st.markdown("<h1 style='text-align:center;'>⏱️ Ghadiyalu Calculator</h1>", unsafe_allow_html=True)

st.subheader("🗓️ Select Date")
calc_date = st.date_input(
    "Select Date",
    value=date.today(),
    min_value=date(1972, 1, 1),
    max_value=date(2073, 12, 31),
    format="DD-MM-YYYY",
)

st.success(f"Selected Date: {calc_date.strftime('%d-%m-%Y')}")

st.subheader("🌅 Sun Timings")
col1, col2 = st.columns(2)
with col1:
    sunrise_str = st.text_input("Sunrise (HH:MM)", "06:00")
with col2:
    sunset_str = st.text_input("Sunset (HH:MM)", "18:00")


# -------------------------------------------------
# Calculate
# -------------------------------------------------
if st.button("🔍 Calculate Ghadiyalu", use_container_width=True):
    sunrise = IST.localize(datetime.combine(calc_date, parse_hhmm(sunrise_str)))
    sunset = IST.localize(datetime.combine(calc_date, parse_hhmm(sunset_str)))

    if sunset <= sunrise:
        sunset += timedelta(days=1)

    next_sunrise = sunrise + timedelta(days=1)

    day_minutes = (sunset - sunrise).total_seconds() / 60
    night_minutes = (next_sunrise - sunset).total_seconds() / 60

    morning_df = pd.DataFrame(
        build_ghadi_rows(sunrise, seconds_per_ghadi(day_minutes), "Morning")
    )
    evening_df = pd.DataFrame(
        build_ghadi_rows(
            sunset,
            seconds_per_ghadi(night_minutes),
            "Evening",
            fixed_week=sunset.strftime("%A"),
        )
    )

    now = datetime.now(IST)

    st.markdown(
        f"<div class='date-week-box'>📅 {calc_date.strftime('%d/%m/%Y')} | {calc_date.strftime('%A')}</div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        f"<div class='sun-box'>🌅 {sunrise_str} | 🌇 {sunset_str}</div>",
        unsafe_allow_html=True,
    )

    st.markdown("<div class='section-header'>🌅 Morning Ghadiyalu</div>", unsafe_allow_html=True)
    st.dataframe(highlight_current(morning_df, now), use_container_width=True, hide_index=True)

    st.markdown("<div class='section-header'>🌙 Evening Ghadiyalu</div>", unsafe_allow_html=True)
    st.dataframe(highlight_current(evening_df, now), use_container_width=True, hide_index=True)

    st.download_button(
        "⬇ Download PDF",
        generate_pdf(morning_df, evening_df, calc_date, sunrise_str, sunset_str),
        file_name="ghadiyalu.pdf",
        mime="application/pdf",
    )

st.caption("© Ghadiyalu Calculator")
