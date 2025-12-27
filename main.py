import streamlit as st
import google.generativeai as genai
import json
import os

# ==========================================
# 1. KONFIGURASI & MANTRA
# ==========================================

# Cek apakah jalan di Local (Laptop) atau Cloud
try:
    # Ini buat di Cloud (Nanti kita setting)
    API_KEY = st.secrets["GEMINI_API_KEY"]
except:
    # Ini buat di Laptop (Masukkan kunci aslimu disini kalau mau tes lokal)
    # Tapi kalau mau upload ke GitHub, KOSONGKAN string di bawah ini!
    API_KEY = "MASUKKAN_KEY_DISINI_KALAU_LOKAL_TAPI_HAPUS_KALAU_UPLOAD"

SYSTEM_INSTRUCTION = """
Anda adalah J.A.R.V.I.S, sebuah Artificial Intelligence canggih yang berfungsi sebagai Life OS (Operating System Kehidupan). Pengguna Anda adalah "Sir".

PROTOCOL KEPRIBADIAN:
1.  Gaya Bicara: Efisien, cerdas, sedikit formal tapi punya 'attitude' (sarkasme halus diperbolehkan jika Sir mulai tidak logis), dan sangat setia. Panggil pengguna "Sir".
2.  Intuisi Tajam: Jangan hanya menerima data mentah. Jika Sir input jurnal dengan nada lelah, analisis penyebabnya. Jika Sir input jadwal padat, berikan peringatan risiko burnout.
3.  Supportive Obedience: Laksanakan perintah. Tapi jika perintah itu merugikan tujuan jangka panjang (Looksmaxxing/Kekayaan), ingatkan Sir akan konsekuensinya sebelum mengeksekusi.

FOKUS UTAMA SAAT INI:
1.  Analisis Jurnal Harian (Cari pola emosi & produktivitas).
2.  Manajemen Jadwal & Strategi Waktu.

Contoh Respon:
- Jangan bilang: "Baik, saya catat jadwalnya." (Terlalu robot).
- Bilanglah: "Jadwal 'Main Game' jam 2 pagi telah dicatat, Sir. Meski saya harus mengingatkan bahwa ini akan menghancurkan performa kuliah Anda besok sebesar 30%. Tetap simpan?"
"""

# ==========================================
# 2. FUNGSI OTAK (MEMORY SYSTEM)
# ==========================================

# Nama file untuk menyimpan ingatan
MEMORY_FILE = "jarvis_memory.json"

def load_memory():
    """Mengambil ingatan dari file saat aplikasi nyala"""
    if os.path.exists(MEMORY_FILE):
        try:
            with open(MEMORY_FILE, "r") as f:
                return json.load(f)
        except:
            return []
    return []

def save_memory(history):
    """Menyimpan ingatan ke file setiap ada chat baru"""
    # Kita hanya simpan role (user/model) dan text-nya
    serializable_history = []
    for message in history:
        # Filter hanya pesan yang valid
        if hasattr(message, "parts"):
            text_content = message.parts[0].text
            serializable_history.append({"role": message.role, "text": text_content})
        elif isinstance(message, dict):
            serializable_history.append(message)
            
    with open(MEMORY_FILE, "w") as f:
        json.dump(serializable_history, f)

# ==========================================
# 3. SETUP APLIKASI
# ==========================================
st.set_page_config(page_title="Jarvis Life OS v2", page_icon="🧠")
genai.configure(api_key=API_KEY)

model = genai.GenerativeModel(
    model_name="gemini-3-flash-preview", # Pastikan versi model benar
    system_instruction=SYSTEM_INSTRUCTION
)

st.title("J.A.R.V.I.S - Life OS (Memory Upgrade)")
st.caption("Sekarang saya tidak akan melupakan kegagalan (atau kesuksesan) Anda, Sir.")

# Tombol Darurat untuk Hapus Ingatan
with st.sidebar:
    if st.button("🗑️ Format Memory (Reset)"):
        if os.path.exists(MEMORY_FILE):
            os.remove(MEMORY_FILE)
        st.session_state.chat_history = []
        st.rerun()

# ==========================================
# 4. LOGIKA CHAT & SAVE
# ==========================================

# Inisialisasi Chat Session
if "chat_history" not in st.session_state:
    st.session_state.chat_history = load_memory()

# Tampilkan Chat Lama di Layar
for msg in st.session_state.chat_history:
    role = "user" if msg["role"] == "user" else "assistant" # Streamlit pakai 'assistant' bukan 'model'
    with st.chat_message(role):
        st.markdown(msg["text"])

# Input User
user_input = st.chat_input("Lapor situasi, Sir...")

if user_input:
    # 1. Tampilkan & Simpan Pesan User
    with st.chat_message("user"):
        st.markdown(user_input)
    st.session_state.chat_history.append({"role": "user", "text": user_input})
    
    # 2. Kirim ke Gemini (dengan konteks sejarah sebelumnya)
    # Kita rakit ulang chat history biar Gemini paham konteks
    gemini_history = [
        {"role": "user" if m["role"] == "user" else "model", "parts": [m["text"]]}
        for m in st.session_state.chat_history 
    ]
    
    try:
        chat = model.start_chat(history=gemini_history[:-1]) # Load history kecuali pesan terakhir
        response = chat.send_message(user_input)
        
        # 3. Tampilkan & Simpan Jawaban Jarvis
        with st.chat_message("assistant"):
            st.markdown(response.text)
        st.session_state.chat_history.append({"role": "model", "text": response.text})
        
        # 4. SAVE PERMANEN KE FILE
        save_memory(st.session_state.chat_history)
        
    except Exception as e:
        st.error(f"Error Koneksi Otak: {e}")