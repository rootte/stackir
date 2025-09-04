import streamlit as st
import threading
import time
from datetime import datetime
import pandas as pd
from PCANBasic import PCANBasic, PCAN_ERROR_OK, PCAN_USBBUS1, PCAN_BAUD_500K, PCAN_MESSAGE_STANDARD

# ------------------------
# Session state init
# ------------------------
for key in ["pcan", "connected", "recording", "record_thread", "stop_record_flag", "log_rows", "last_sample_time"]:
    if key not in st.session_state:
        st.session_state[key] = None if key=="pcan" else False if key in ["connected","recording","stop_record_flag"] else []

# ------------------------
# App UI
# ------------------------
st.title("CANopen PDO Zellspannungs-Logger")

col1, col2 = st.columns([1,1])
with col1:
    if st.button("Verbinden"):
        pcan = PCANBasic()
        try:
            pcan.Uninitialize(PCAN_USBBUS1)
        except:
            pass
        sts = pcan.Initialize(PCAN_USBBUS1, PCAN_BAUD_500K)
        if sts == PCAN_ERROR_OK:
            st.session_state.pcan = pcan
            st.session_state.connected = True
            st.success("PCAN verbunden")
        else:
            st.session_state.connected = False
            st.error(f"PCAN Connect fehlgeschlagen: {sts}")

with col2:
    if st.button("Trennen"):
        if st.session_state.pcan:
            st.session_state.pcan.Uninitialize(PCAN_USBBUS1)
        st.session_state.connected = False
        st.session_state.pcan = None
        st.success("Getrennt")

st.write(f"Status: {'verbunden' if st.session_state.connected else 'nicht verbunden'}")

# ------------------------
# Konfiguration PDO Mapping
# ------------------------
# Beispielhafte Mapping-Konfiguration: 8 PDOs, jede PDO liefert 4 Werte (Spannung, Temperatur, Status1, Status2)
# Wir loggen nur Spannung (erste Value pro PDO/Subindex)
PDO_CONFIG = [
    {"cob_id": 0x180+1, "cells": [1,2,3,4]},
    {"cob_id": 0x181+1, "cells": [5,6,7,8]},
    {"cob_id": 0x182+1, "cells": [9,10,11,12]},
    {"cob_id": 0x183+1, "cells": [13,14,15,16]},
    {"cob_id": 0x184+1, "cells": [17,18,19,20]},
    {"cob_id": 0x185+1, "cells": [21,22,23,24]},
    {"cob_id": 0x186+1, "cells": [25,26,27,28]},
    {"cob_id": 0x187+1, "cells": [29,30,31,32]}
]

# ------------------------
# Helper: Heartbeat check
# ------------------------
def check_heartbeat(pcan, node=1, timeout=1.0):
    cob = 0x700 + node
    t0 = time.time()
    while time.time() - t0 < timeout:
        sts, msg, _ = pcan.Read(PCAN_USBBUS1)
        if sts == PCAN_ERROR_OK and msg.ID == cob:
            return True
        time.sleep(0.01)
    return False

hb_ok = False  # Default


if st.session_state.connected:
    st.write("Überprüfe Heartbeat...")
    hb_ok = check_heartbeat(st.session_state.pcan)
    st.write("Heartbeat gefunden ✅" if hb_ok else "Kein Heartbeat ❌")

# ------------------------
# Recording controls
# ------------------------
def pdo_listener():
    pcan = st.session_state.pcan
    interval = 0.1  # 100 ms
    prev_time = None
    while not st.session_state.stop_record_flag:
        t = datetime.utcnow()
        delta = (t - prev_time).total_seconds() if prev_time else 0
        prev_time = t
        row = {"timestamp": t.isoformat(timespec='milliseconds')+"Z", "delta_s": delta}
        sts, msg, _ = pcan.Read(PCAN_USBBUS1)
        if sts == PCAN_ERROR_OK:
            for pdo in PDO_CONFIG:
                if msg.ID == pdo["cob_id"]:
                    for i, cell in enumerate(pdo["cells"]):
                        # Spannung = erstes Byte-Paar als uint16 / 1000
                        if len(msg.DATA) >= 2:
                            value = (msg.DATA[0] + (msg.DATA[1]<<8)) / 1000.0
                        else:
                            value = None
                        row[f"cell_{cell}"] = value
        st.session_state.log_rows.append(row)
        time.sleep(interval)

if hb_ok:
    if not st.session_state.recording and st.button("Start Aufzeichnung"):
        st.session_state.log_rows = []
        st.session_state.stop_record_flag = False
        st.session_state.recording = True
        t = threading.Thread(target=pdo_listener, daemon=True)
        st.session_state.record_thread = t
        t.start()

if st.session_state.recording:
    if st.button("STOP"):
        st.session_state.stop_record_flag = True
        st.session_state.recording = False

# ------------------------
# Display & CSV
# ------------------------
if st.session_state.log_rows:
    df = pd.DataFrame(st.session_state.log_rows)
    st.dataframe(df.tail(20))
    csv = df.to_csv(sep=";", index=False).encode('utf-8')
    st.download_button("CSV herunterladen", data=csv, file_name="zellen_log.csv")
