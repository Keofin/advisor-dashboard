@echo off
title Keofin Advisor Dashboard
echo Starting Streamlit Dashboard...
python -m pip install streamlit requests
python -m streamlit run app.py
pause