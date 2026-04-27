import streamlit as st
import pandas as pd
from rectpack import newPacker, guillotine
import matplotlib.pyplot as plt
import matplotlib.patches as patches

st.set_page_config(layout="wide", page_title="Optimizador de Corte Pro")

st.title("✂️ Optimizador de Corte de Material")
st.write("Configura tu herramienta, ingresa medidas y calcula tu cotización.")

# --- BARRA LATERAL: CONFIGURACIONES ---
st.sidebar.header("⚙️ Configuración de Herramienta")

# Selector de herramienta con valores sugeridos
tipo_herramienta = st.sidebar.selectbox(
    "Selecciona la herramienta:",
    ["Láser", "Router CNC", "Disco (Sierra)", "Personalizado"]
)

# Lógica de grosores automáticos
if tipo_herramienta == "Láser":
    val_default = 0.2
elif tipo_herramienta == "Router CNC":
    val_default = 3.175
elif tipo_herramienta == "Disco (Sierra)":
    val_default = 3.2
else:
    val_default = 0.0

grosor_corte = st.sidebar.number_input(
    f"Grosor del corte para {tipo_herramienta} (mm)", 
    min_value=0.0, 
    value=float(val_default), 
    step=0.1,
    format="%.3f"
)

st.sidebar.info(f"💡 El grosor de {grosor_corte}mm se aplicará como separación entre cada pieza.")

# --- ENTRADA DE DATOS ---
col1, col2 = st.columns(2)

with col1:
    st.subheader("📦 Inventario de Hojas (MDF / Retazos)")
    hojas_iniciales = pd.DataFrame([{"Largo (mm)": 2440, "Ancho (mm)": 1220, "Cantidad": 2}])
    tabla_hojas = st.data_editor(hojas_iniciales, num_rows="dynamic", key="hojas")

with col2:
    st.subheader("🧩 Piezas a Cortar (Paneles)")
    piezas_iniciales = pd.DataFrame([{"Largo (mm)": 600, "Ancho (mm)": 400, "Cantidad": 5}])
    tabla_piezas = st.data_editor(piezas_iniciales, num_rows="dynamic", key="piezas")

# --- BOTÓN DE CALCULAR ---
if st.button("🚀 Calcular y Optimizar", type="primary"):
    
    packer = newPacker(pack_algo=guillotine.GuillotineBssfSas)
    total_piezas_solicitadas = 0
    area_total_piezas = 0
    
    # 1. Agregar Piezas (Pieza + Grosor)
    for index, fila in tabla_piezas.iterrows():
        if fila["Largo (mm)"] > 0 and fila["Ancho (mm)"] > 0 and fila["Cantidad"] > 0:
            l_con_margen = fila["Largo (mm)"] + grosor_corte
            a_con_margen = fila["Ancho (mm)"] + grosor_corte
            cant = int(fila["Cantidad"])
            total_piezas_solicitadas += cant
            area_total_piezas += (fila["Largo (mm)"] * fila["Ancho (mm)"]) * cant
            for _ in range(cant):
                packer.add_rect(l_con_margen, a_con_margen)

    # 2. Agregar Hojas de Inventario
    for index, fila in tabla_hojas.iterrows():
        if fila["Largo (mm)"] > 0 and fila["Ancho (mm)"] > 0 and fila["Cantidad"] > 0:
            for _ in range(int(fila["Cantidad"])):
                packer.add_bin(fila["Largo (mm)"], fila["Ancho (mm)"])

    packer.pack()

    # --- ESTADÍSTICAS ---
    st.divider()
    st.header("📊 Resultados")
    
    piezas_acomodadas = sum(len(b) for b in packer)
    area_hojas_usadas = sum(b.width * b.height for b in packer)
    
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Hojas Utilizadas", len(packer))
    m2.metric("Piezas Logradas", f"{piezas_acomodadas}/{total_piezas_solicitadas}")
    
    if area_hojas_usadas > 0:
        aprovechamiento = (area_total_piezas / area_hojas_usadas) * 100
        m3.metric("Aprovechamiento", f"{aprovechamiento:.1f}%")
        m4.metric("Desperdicio", f"{100-aprovechamiento:.1f}%")

    # --- DIAGRAMAS ---
    st.subheader("🗺️ Plan de Corte")
    for i, b in enumerate(packer):
        st.write(f"**Hoja {i+1}** ({b.width}x{b.height}mm)")
        fig, ax = plt.subplots(figsize=(10, 5))
        ax.set_xlim(0, b.width)
        ax.set_ylim(0, b.height)
        ax.add_patch(patches.Rectangle((0, 0), b.width, b.height, facecolor='#eeeeee', edgecolor='black'))
        
        for rect in b:
            # Dibujar con el espaciado visual centrado
            w_real = rect.width - grosor_corte
            h_real = rect.height - grosor_corte
            x_dibujo = rect.x + (grosor_corte / 2)
            y_dibujo = rect.y + (grosor_corte / 2)
            
            ax.add_patch(patches.Rectangle((x_dibujo, y_dibujo), w_real, h_real, facecolor='#4CAF50', edgecolor='black', alpha=0.8))
            ax.text(x_dibujo + w_real/2, y_dibujo + h_real/2, f"{int(w_real)}x{int(h_real)}", 
                    ha='center', va='center', color='white', fontsize=7, fontweight='bold')
        
        st.pyplot(fig)