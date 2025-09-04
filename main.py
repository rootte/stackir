#-*- coding: utf-8 -*-

import streamlit as st
import threading
import time
from datetime import datetime
import pandas as pd
import polars as pl
import io
import matplotlib.pyplot as plt
import os
import tempfile
from aquarel import load_theme


# ---------------------------------
# CSS Styles
# ---------------------------------
st.markdown(
    """
        <style>
            [data-testid="stDecoration"] {
                background-image: linear-gradient(90deg, rgb(0, 102, 79), rgb(91, 191, 118));
            }
            .st-b3.st-bc.st-bd.st-be.st-bf.st-bg {
                flex-direction: row;
            }
        </style>
    """,
    unsafe_allow_html=True
)

#---------------------------------
# define functions
#---------------------------------
def find_voltagedrop(dataframe):
    pass

#---------------------------------
#
#		Streamlit UI
#
#---------------------------------

st.title(":battery: StackIR")
st.subheader("Innenwiderstandsbewertung Stack 2.0")


uploaded_file = st.file_uploader(
"CANopen Trace Datei hochladen", accept_multiple_files=False, type="txt"
)

if uploaded_file is not None:
        try:
            # Temporäre Datei anlegen
            with tempfile.NamedTemporaryFile(delete=False, suffix=".txt") as tmp_file:
                tmp_file.write(uploaded_file.getbuffer())
                tmp_path = tmp_file.name
                
            try:
                with st.spinner("Wird gelesen"):
                    df = pd.read_csv(tmp_path, sep="\\s*\t\\s*", encoding="cp850", skiprows=[1], decimal=",", engine="python")
                    #st.subheader("Statistik:")
                    #st.write(df.describe())
            
            except Exception:
                # Fallback: als Text einlesen
                with open(tmp_path, "r", encoding="cp850", errors="ignore", engine="python") as f:
                    text_data = f.read()
                st.write("Textdatei erfolgreich eingelesen:")
                
            col1, col2 = st.columns(2)
            
            theme = load_theme("arctic_dark")
            theme.apply()
            with col1:
                # Plot erstellen
                fig, ax = plt.subplots()

                for i in range (1,8):
                    
                    ax.plot(df["Diff.-Zeit"][::5], df[f"Spannung Zelle {i}"][::5])
                ax.set_title(f"Spannungsverlauf")
                ax.set_xlabel("dT in s")
                ax.set_ylabel("Wert")

                plt.axhline(y=3.45, color="red")
                plt.axhline(y=3.15, color="red")
                st.pyplot(fig)
            with col2:
                # Plot erstellen
                fig, ax = plt.subplots()

                for i in range (1,8):
                    
                    ax.plot(df["Diff.-Zeit"], df[f"Spannung Zelle {i}"])
                ax.set_title(f"Innenwiderstände")
                ax.set_xlabel("dT in s")
                ax.set_ylabel("Wert")

                st.pyplot(fig)
            theme.apply_transforms()
            
            
        except Exception as e:
            st.error(f"Error reading file: {e}")

