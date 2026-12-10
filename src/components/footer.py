import streamlit as st
import base64
from pathlib import Path

def footer_home():
    logo_path = Path(__file__).resolve().parents[2] / "assets" / "name_logo.png"

    with open(logo_path, "rb") as image_file:
        encoded_image = base64.b64encode(image_file.read()).decode()

    st.markdown(f"""
        <div style="display: flex; items-align: center; justify-content: center; margin-top:2px; gap: 6px;">
            <p style="color: white; font-weight: bold;">Crafted by</p>
            <img src="data:image/png;base64,{encoded_image}" style="max-height:25px;" />
        </div>
    """, unsafe_allow_html=True)

def footer_dashboard():
    logo_path = Path(__file__).resolve().parents[2] / "assets" / "name_logo_black.png"

    with open(logo_path, "rb") as image_file:
        encoded_image = base64.b64encode(image_file.read()).decode()

    st.markdown(f"""
        <div style="display: flex; items-align: center; justify-content: center; margin-top:2px; gap: 6px;">
            <p style="color: black; font-weight: bold;">Crafted by</p>
            <img src="data:image/png;base64,{encoded_image}" style="max-height:25px;" />
        </div>
    """, unsafe_allow_html=True)