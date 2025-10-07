import streamlit as st
from PIL import Image
import numpy as np
import pandas as pd
from streamlit_image_coordinates import streamlit_image_coordinates

# ===============================
# Konfigurasi Halaman & Judul
# ===============================
st.set_page_config(page_title="Color Inspector Pro", layout="wide", initial_sidebar_state="collapsed")

st.markdown("<h1 style='text-align: center;'>🧪 Color Inspector Pro</h1>", unsafe_allow_html=True)
st.markdown("Unggah gambar untuk menganalisis warnanya. Klik pada gambar untuk memilih warna, atur kepadatan grid, dan unduh hasilnya sebagai CSV.")

# ================
# Fungsi Utilitas 
# ================
def contrast_text_for(hex_color: str) -> str:
    """Menentukan warna teks (hitam/putih) berdasarkan kontras background."""
    s = hex_color.lstrip("#")
    r, g, b = (int(s[i:i+2], 16) for i in (0, 2, 4))
    luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255
    return "white" if luminance < 0.5 else "black"

def rgb_to_hex_upper(rgb_tuple) -> str:
    """Konversi tuple RGB ke string HEX uppercase."""
    r, g, b = (int(v) for v in rgb_tuple)
    return f"#{r:02X}{g:02X}{b:02X}"

# ===============================
# Upload Gambar
# ===============================
uploaded_file = st.file_uploader(
    "Pilih atau seret gambar Anda ke sini (PNG, JPG, JPEG)",
    type=["png", "jpg", "jpeg"]
)

if not uploaded_file:
    st.info("🖼️ Silakan unggah gambar untuk memulai analisis warna.")
    st.stop()

# ===============================
# Proses & Tampilkan Gambar
# ===============================
img = Image.open(uploaded_file).convert("RGB")

# Resize gambar agar pas di kolom preview (lebar maks 900px)
MAX_W = 900
ratio = min(1.0, MAX_W / img.width)
display_img = img.resize((int(img.width * ratio), int(img.height * ratio)))
img_array = np.asarray(display_img)
height, width, _ = img_array.shape

st.caption(f"Ukuran Pratinjau: **{width}×{height}px** (Ukuran Asli: **{img.width}×{img.height}px**)")

# ===============================
# Layout Utama (Dua Kolom)
# ===============================
left_col, right_col = st.columns([0.6, 0.4], gap="large")

# -------------------------------
# KOLOM KIRI: Interaksi Gambar
# -------------------------------
with left_col:
    st.subheader("📍 Pilih Warna", anchor=False)
    
    # Komponen untuk klik pada gambar
    coords = streamlit_image_coordinates(display_img, key="color_picker")

    st.divider()

    # Tampilkan hasil pemilihan warna
    st.subheader("🔍 Detail Warna Terpilih", anchor=False)
    with st.container(border=True):
        if coords:
            x, y = int(coords["x"]), int(coords["y"])
            if 0 <= x < width and 0 <= y < height:
                r, g, b = (int(v) for v in img_array[y, x])
                hex_code = rgb_to_hex_upper((r, g, b))
                
                # Layout info warna dengan swatch
                swatch_col, data_col = st.columns([0.3, 0.7])
                
                with swatch_col:
                    st.markdown(
                        f"""
                        <div style="
                            width:100%; height:120px; background:{hex_code}; border-radius:10px;
                            border: 1px solid #555; display:flex; align-items:center; justify-content:center;
                            font-family:monospace; font-weight:bold; font-size:1.2rem; color:{contrast_text_for(hex_code)};">
                            {hex_code}
                        </div>
                        """,
                        unsafe_allow_html=True
                    )
                
                with data_col:
                    sub_c1, sub_c2 = st.columns(2)
                    sub_c1.metric("RGB", f"{r}, {g}, {b}")
                    sub_c2.metric("Koordinat (X, Y)", f"{x}, {y}")
            else:
                st.warning("Koordinat di luar batas gambar.")
        else:
            st.info("Klik pada gambar di atas untuk melihat detail warnanya di sini.")
            
    # Rata-rata warna gambar
    st.subheader("🎨 Warna Rata-rata", anchor=False, help="Warna rata-rata dari seluruh piksel pada gambar pratinjau.")
    with st.container(border=True):
        avg_rgb = tuple(map(int, np.round(img_array.mean(axis=(0, 1)))))
        avg_hex = rgb_to_hex_upper(avg_rgb)
        
        swatch_col, data_col = st.columns([0.3, 0.7])
        with swatch_col:
             st.markdown(
                f"""
                <div style="width:100%; height:50px; background:{avg_hex}; border-radius:10px; border: 1px solid #555;"></div>
                """, unsafe_allow_html=True)
        with data_col:
            st.metric("HEX", avg_hex)
            st.write(f"**RGB**: ({avg_rgb[0]}, {avg_rgb[1]}, {avg_rgb[2]})")

# -------------------------------
# KOLOM KANAN: Grid Sampel Warna
# -------------------------------
with right_col:
    st.subheader("🔲 Grid Sampel Warna", anchor=False)

    # Kontrol interaktif untuk kepadatan grid
    step = st.slider(
        "Atur Kepadatan Grid (step pixel)",
        min_value=5,
        max_value=max(50, width // 10), # Max step dinamis
        value=max(10, int(round(width / 30))), # Default value dinamis
        help="Semakin kecil nilainya, semakin padat dan detail grid warnanya."
    )

    with st.container(border=True):
        ys = list(range(0, height, step))
        xs = list(range(0, width, step))

        grid_hex = [[rgb_to_hex_upper(img_array[y, x]) for x in xs] for y in ys]
        df_grid = pd.DataFrame(grid_hex, index=ys, columns=xs)

        # Fungsi styling untuk sel dataframe
        def style_cell(v: str):
            return (
                f"background-color:{v};"
                f"color:{contrast_text_for(v)};"
                "font-size:9px; text-align:center; padding: 2px;"
            )

        st.dataframe(df_grid.style.applymap(style_cell), use_container_width=True, height=450)
        st.caption(f"Grid dibuat dengan mengambil sampel warna setiap **{step}px**. Kolom=X, Baris=Y.")

        # Export ke CSV
        long_data = []
        for y_idx, y in enumerate(ys):
            for x_idx, x in enumerate(xs):
                r, g, b = img_array[y, x]
                hex_val = grid_hex[y_idx][x_idx]
                long_data.append({"X": x, "Y": y, "R": int(r), "G": int(g), "B": int(b), "HEX": hex_val})
        
        df_long = pd.DataFrame(long_data)
        csv_bytes = df_long.to_csv(index=False).encode("utf-8")
        
        base_name = uploaded_file.name.rsplit(".", 1)[0]
        st.download_button(
            label="⬇️ Unduh Data Grid (CSV)",
            data=csv_bytes,
            file_name=f"color_samples_{base_name}_step{step}.csv",
            mime="text/csv",
            use_container_width=True
        )