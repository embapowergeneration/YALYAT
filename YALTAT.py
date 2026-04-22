# -*- coding: utf-8 -*-
"""
Created on Mon Apr 20 09:26:50 2026

@author: mustafayarici
"""
import streamlit as st
import pandas as pd
import numpy as np

# Sayfa Ayarları
st.set_page_config(layout="wide", page_title="TEİAŞ YAL/YAT Simülatörü", page_icon="⚡")

# Başlık ve Açıklama
st.title("⚡ Dinamik YAL/YAT Talimat Simülatörü")
st.markdown("""
Bu araç, santrallerin **Rampa Hızlarını (MW/dk)** dikkate alarak her saat için geçerli YAL/YAT teklif limitlerini hesaplar.
Alt bölümde yer alan **Kaskat Talimat (İleri Yönlü Talimat)** modülü sayesinde, santral hedefleri ileriye doğru değiştirilerek YAL/YAT rezerv kapasitesinin nasıl artırılabileceği ve kısmi talimatlarda rezervin nasıl yönetileceği gerçek zamanlı simüle edilebilir.
""")

st.divider()

# 1. Üst Bölüm: Parametreler
st.subheader("⚙️ Santral Parametreleri ve Piyasa Koşulları")

col1, col2, col3, col4 = st.columns(4)

with col1:
    ramp_up = st.number_input("Yük Alma Rampa Hızı (MW/dk)", min_value=0.1, value=3.0, step=0.5, format="%.2f", key="p_rup")
with col2:
    ramp_down = st.number_input("Yük Atma Rampa Hızı (MW/dk)", min_value=0.1, value=3.0, step=0.5, format="%.2f", key="p_rdown")
with col3:
    prev_day_kgup = st.number_input("D-1 Günü 23:00 KGÜP", min_value=0.0, value=650.0, step=10.0, format="%.2f", key="p_prev")
with col4:
    zaman_dilimi = st.radio("D+1 KGÜP Durumu:", ["🕒 15:30 Öncesi", "✅ 15:30 Sonrası"], horizontal=True, label_visibility="collapsed", key="p_zd")
    is_d_plus_1_known = "Sonrası" in zaman_dilimi
    next_day_kgup = st.number_input("D+1 Günü 00:00 KGÜP", min_value=0.0, value=650.0, step=10.0, format="%.2f", disabled=not is_d_plus_1_known, key="p_next")

st.divider()

# 2. Orta Bölüm: Yan Yana Giriş ve Standart Sonuç Ekranı
col_input, col_result = st.columns(2)

# Varsayılan profil
if 'df_input' not in st.session_state:
    hours = [f"{str(i).zfill(2)}:00" for i in range(24)]
    default_eak = [650.0] * 24
    default_mkud = [220.0] * 24
    default_kgup = [650.0] * 24 
    
    st.session_state.df_input = pd.DataFrame({"Saat": hours, "EAK (MW)": default_eak, "KGÜP (MW)": default_kgup, "MKÜD (MW)": default_mkud})

# TEMEL HESAPLAMA (Sadece Standart YAL/YAT)
def calculate_standard_limits(df, r_up, r_down, prev_day_val, next_day_val, is_known):
    results = df.copy()
    yal_list, yat_list = [], []
    R_up = r_up * 15
    R_down = r_down * 15
    
    for i in range(len(df)):
        kgup_t = df.loc[i, "KGÜP (MW)"]
        eak_t = df.loc[i, "EAK (MW)"]
        mkud_t = df.loc[i, "MKÜD (MW)"]
        
        kgup_prev = df.loc[i-1, "KGÜP (MW)"] if i > 0 else prev_day_val
        if i < len(df) - 1:
            kgup_next = df.loc[i+1, "KGÜP (MW)"]
        else:
            kgup_next = next_day_val if is_known else kgup_t
            
        # Standart YAL 
        P0 = kgup_prev
        P1 = min(P0 + 1 * R_up, kgup_next + 3 * R_down)
        P2 = min(P0 + 2 * R_up, kgup_next + 2 * R_down)
        P3 = min(P0 + 3 * R_up, kgup_next + 1 * R_down)
        P4 = min(P0 + 4 * R_up, kgup_next)
        yal_limiti = max(0.0, min((P0 + 2*P1 + 2*P2 + 2*P3 + P4)/8.0, eak_t) - kgup_t)
        
        # Standart YAT 
        P1_min = max(P0 - 1 * R_down, kgup_next - 3 * R_up)
        P2_min = max(P0 - 2 * R_down, kgup_next - 2 * R_up)
        P3_min = max(P0 - 3 * R_down, kgup_next - 1 * R_up)
        P4_min = max(P0 - 4 * R_down, kgup_next)
        yat_limiti = max(0.0, kgup_t - max((P0 + 2*P1_min + 2*P2_min + 2*P3_min + P4_min)/8.0, mkud_t))
        
        yal_list.append(yal_limiti)
        yat_list.append(yat_limiti)
        
    results["Standart YAL"] = np.round(yal_list, 2)
    results["Standart YAT"] = np.round(yat_list, 2)
    return results

with col_input:
    st.subheader("🕒 24 Saatlik Veri Girişi")
    st.markdown("Değerleri excel gibi değiştirebilirsiniz.")
    edited_df = st.data_editor(
        st.session_state.df_input, 
        hide_index=True, 
        use_container_width=True, 
        num_rows="fixed",
        height=900,
        column_config={
            "Saat": st.column_config.TextColumn("Saat", disabled=True),
            "EAK (MW)": st.column_config.NumberColumn("EAK (MW)", format="%.2f"),
            "KGÜP (MW)": st.column_config.NumberColumn("KGÜP (MW)", format="%.2f"),
            "MKÜD (MW)": st.column_config.NumberColumn("MKÜD (MW)", format="%.2f"),
        }
    )

result_df = calculate_standard_limits(edited_df, ramp_up, ramp_down, prev_day_kgup, next_day_kgup, is_d_plus_1_known)

with col_result:
    st.subheader("📊 Operasyonel Rezerv Kapasiteleri")
    st.markdown("İlgili saatte **sadece 1 saatlik talimat verilirse** oluşacak kapasite.")
    st.dataframe(
        result_df[["Saat", "KGÜP (MW)", "Standart YAL", "Standart YAT"]].style.format(precision=2), 
        hide_index=True, 
        use_container_width=True,
        height=900 
    )


# ==============================================================================
# 3. KASKAT MODÜLÜ: KASKAT TALİMAT PROFİL ANALİZİ (Zaman İçinde YAL/YAT Rezerv Artışı)
# ==============================================================================
st.divider()
st.subheader("🎯 Kaskat Talimat Analizi (Zaman İçinde YAL/YAT Rezerv Artışı)")
st.markdown("""
MW ve MWh teknik olarak farklıdır; örneğin santral ilk saatte 60*3=180 MW rampa yaparsa ancak 90 MWh YAT verebilir. 
**Kaskat talimat sayesinde, talimat uzatılarak t+1 KGÜP kısıtının kalkması ve YAL/YAT kapasitenin 2. ve 3. saatlerde de artması sağlanır!**
Aşağıdan talimatın başlayacağı saati ve süresini seçerek, YAL/YAT kapasitenin nasıl arttığını görebilirsiniz:
""")

scol1, scol2, scol3 = st.columns(3)
with scol1:
    sim_start_hour = st.selectbox("Talimat Başlangıç Saati", [f"{str(i).zfill(2)}:00" for i in range(24)], index=12, key="sim_start") 
    start_idx = int(sim_start_hour[:2])
with scol2:
    sim_duration = st.slider("Kesintisiz Kaskat Süresi (Saat)", min_value=1, max_value=8, value=4, key="sim_dur")
with scol3:
    sim_type = st.radio("Talimat Yönü", ["YAT (Yük Atma)", "YAL (Yük Alma)"], key="modul3_yon")
    is_yal = sim_type == "YAL (Yük Alma)"

def simulate_continuous_cascade(df, r_up, r_down, start_idx, duration, is_yal, prev_day_kgup_val, next_day_kgup_val, is_d_plus_1_known):
    N = duration
    R_up = r_up * 15
    R_down = r_down * 15
    
    end_idx = start_idx + N
    if end_idx < len(df):
        target_kgup = df.loc[end_idx, "KGÜP (MW)"]
    else:
        target_kgup = next_day_kgup_val if is_d_plus_1_known else df.loc[len(df)-1, "KGÜP (MW)"]
        
    Q0 = df.loc[start_idx-1, "KGÜP (MW)"] if start_idx > 0 else prev_day_kgup_val
    Qs = [Q0]
    
    for j in range(1, N*4 + 1):
        hour_offset = (j - 1) // 4
        curr_idx = start_idx + hour_offset
        if curr_idx < len(df):
            eak_t = df.loc[curr_idx, "EAK (MW)"]
            mkud_t = df.loc[curr_idx, "MKÜD (MW)"]
        else:
            eak_t = df.loc[len(df)-1, "EAK (MW)"]
            mkud_t = df.loc[len(df)-1, "MKÜD (MW)"]
        
        prev_Q = Qs[-1]
        if is_yal:
            max_possible = prev_Q + R_up
            target_constraint = target_kgup + (N*4 - j) * R_down
            Q_j = min(max_possible, target_constraint, eak_t)
        else:
            min_possible = prev_Q - R_down
            target_constraint = target_kgup - (N*4 - j) * R_up
            Q_j = max(min_possible, target_constraint, mkud_t)
        
        Qs.append(Q_j)
        
    hourly_averages = []
    for h in range(N):
        q_start = h*4
        avg = (Qs[q_start] + 2*Qs[q_start+1] + 2*Qs[q_start+2] + 2*Qs[q_start+3] + Qs[q_start+4]) / 8.0
        hourly_averages.append(avg)
        
    return hourly_averages, Qs

averages, Qs_15min = simulate_continuous_cascade(edited_df, ramp_up, ramp_down, start_idx, sim_duration, is_yal, prev_day_kgup, next_day_kgup, is_d_plus_1_known)

scen_df = edited_df[["Saat", "KGÜP (MW)"]].copy()
scen_vals = list(scen_df["KGÜP (MW)"])
rezerv_vals = [0.0] * 24

for idx, avg in enumerate(averages):
    hour_i = start_idx + idx
    if hour_i < 24:
        scen_vals[hour_i] = avg
        if is_yal:
            rezerv_vals[hour_i] = avg - scen_df.loc[hour_i, "KGÜP (MW)"]
        else:
            rezerv_vals[hour_i] = scen_df.loc[hour_i, "KGÜP (MW)"] - avg

scen_df["Kaskat Senaryosu Gerçekleşen (MWh)"] = np.round(scen_vals, 2)
scen_df[f"Talimat Sayesinde Oluşan Net {sim_type[:3]}"] = np.round(rezerv_vals, 2)

st.info("""
💡 **MW ve MWh farkı:**
Grafikteki renkli çizgi MWh göstergesidir. Bu MWh çizgisi, santral çıkışındaki üretim değişimi "15 Dakikalık MW Çıkışları" bölümündeki değişim neticesinde hesaplanmaktadır.
Santralin saatlik üretim değeri MWh olarak doğrudan aniden ayarlanamamaktadır. 
""")

col_sim1, col_sim2 = st.columns([1, 2])

with col_sim1:
    tablo_baslangic = max(0, start_idx - 1)
    tablo_bitis = min(start_idx + sim_duration + 1, 24)
    st.dataframe(
        scen_df.iloc[tablo_baslangic : tablo_bitis].style.format(precision=2), 
        hide_index=True, use_container_width=True
    )

with col_sim2:
    grafik_df = scen_df.iloc[tablo_baslangic : tablo_bitis].set_index("Saat")[["KGÜP (MW)", "Kaskat Senaryosu Gerçekleşen (MWh)"]]
    st.line_chart(
        grafik_df, 
        color=["#0000FF", "#00FF00" if is_yal else "#FF0000"],
        use_container_width=True
    )

st.divider()
st.subheader("15 Dakikalık MW Çıkışları")
st.markdown("MWh değerleri grafikte yer alan MW çizgisinin altında kalan alanın hesaplanmasıyla elde edilir.")

time_labels = []
for j in range(len(Qs_15min)):
    h = start_idx + (j // 4)
    m = (j % 4) * 15
    if h >= 24:
        h_str = h - 24
        time_labels.append(f"{h_str:02d}:{m:02d} (D+1)")
    else:
        time_labels.append(f"{h:02d}:{m:02d}")

df_15min = pd.DataFrame({
    "Zaman (15 dk)": time_labels,
    "Çıkış Gücü (MW)": np.round(Qs_15min, 2)
})

col_15_1, col_15_2 = st.columns([1, 2])
with col_15_1:
    st.dataframe(df_15min.style.format(precision=2), hide_index=True, use_container_width=True)
with col_15_2:
    st.line_chart(df_15min.set_index("Zaman (15 dk)"), color="#FFA500" if is_yal else "#800080", use_container_width=True)


# ==============================================================================
# 4. TEK Santral KASKAT Talimat Demosu
# ==============================================================================
st.divider()
st.subheader("🛠️ Demo Alanı: Dinamik Kapasiteli Talimatlar")
st.markdown("""
* İptal alanından aktif bir kaskat talimatı seçip kestiğinizde, santralin zorunlu dönüş rotası hesaplanarak **Sarı** renkle tabloya işlenir.
""")

# Talimat Hafızasını (State) Başlat
if 'op_state' not in st.session_state:
    st.session_state.op_state = [None] * 24

# Ortak Styler Fonksiyonu
def style_tpys_table(row):
    durum = str(row['Durum'])
    yön = str(row['Yön'])
    if "Aktif" in durum:
        if "YAL" in yön: return ['background-color: rgba(40, 167, 69, 0.25)'] * len(row)
        else: return ['background-color: rgba(220, 53, 69, 0.25)'] * len(row)
    elif "Zorunlu Dönüş" in durum:
        return ['background-color: rgba(255, 193, 7, 0.25)'] * len(row)
    return [''] * len(row)

# --- 24 SAATLİK SİMÜLASYON MOTORU (Dinamik YAL/YAT & Etkisiz Talimat Filtreli) ---
def simulate_stateful_tpys(df, r_up, r_down, prev_day_kgup_val, next_day_kgup_val, is_d_plus_1_known, current_state):
    R_up = r_up * 15
    R_down = r_down * 15
    Q_prev = df.loc[0, "KGÜP (MW)"] if pd.isna(prev_day_kgup_val) else prev_day_kgup_val 

    results = []
    
    for h in range(24):
        eak_t = df.loc[h, "EAK (MW)"]
        mkud_t = df.loc[h, "MKÜD (MW)"]
        kgup_t = df.loc[h, "KGÜP (MW)"]
        inst = current_state[h]
        
        kgup_next = df.loc[h+1, "KGÜP (MW)"] if h < 23 else (next_day_kgup_val if is_d_plus_1_known else kgup_t)
        
        if inst is not None:
            constraint_h = inst.get('planned_end', h + 1)
        else:
            constraint_h = h + 1
            
        if constraint_h < 24:
            constraint_kgup = df.loc[constraint_h, "KGÜP (MW)"]
        else:
            constraint_kgup = next_day_kgup_val if is_d_plus_1_known else kgup_t
            
        P0 = Q_prev
        
        # 1. BASELINE HESAPLAMASI (Hiç Talimat Verilmeseydi Santral Nerede Olurdu?)
        P0_base = P0
        hour_Qs_base = []
        for step in range(1, 5):
            steps_remaining = 4 - step # constraint is h+1 for baseline
            safe_upper = kgup_next + steps_remaining * R_down
            safe_lower = kgup_next - steps_remaining * R_up
            target_Q = min(max(kgup_t, safe_lower), safe_upper)
            
            if P0_base < target_Q: Q_j = min(P0_base + R_up, target_Q)
            elif P0_base > target_Q: Q_j = max(P0_base - R_down, target_Q)
            else: Q_j = target_Q
            Q_j = min(max(Q_j, mkud_t), eak_t)
            hour_Qs_base.append(Q_j)
            P0_base = Q_j
        mwh_base = (P0 + 2*hour_Qs_base[0] + 2*hour_Qs_base[1] + 2*hour_Qs_base[2] + hour_Qs_base[3]) / 8.0
        
        # 2. DİNAMİK YAL KAPASİTESİ (Mevcut Q_prev'den ulaşılabilecek maksimum YAL)
        P0_yal = P0
        Qs_yal = []
        for step in range(1, 5):
            steps_rem = 4 - step
            s_up = kgup_next + steps_rem * R_down
            s_low = kgup_next - steps_rem * R_up
            target_Q = min(max(eak_t, s_low), s_up)
            if P0_yal < target_Q: Q_j = min(P0_yal + R_up, target_Q)
            elif P0_yal > target_Q: Q_j = max(P0_yal - R_down, target_Q)
            else: Q_j = target_Q
            Q_j = min(max(Q_j, mkud_t), eak_t)
            Qs_yal.append(Q_j)
            P0_yal = Q_j
        mwh_max_yal = (P0 + 2*Qs_yal[0] + 2*Qs_yal[1] + 2*Qs_yal[2] + Qs_yal[3]) / 8.0
        dyn_yal = max(0.0, mwh_max_yal - kgup_t)
        
        # 3. DİNAMİK YAT KAPASİTESİ (Mevcut Q_prev'den inilebilecek maksimum YAT)
        P0_yat = P0
        Qs_yat = []
        for step in range(1, 5):
            steps_rem = 4 - step
            s_up = kgup_next + steps_rem * R_down
            s_low = kgup_next - steps_rem * R_up
            target_Q = min(max(mkud_t, s_low), s_up)
            if P0_yat < target_Q: Q_j = min(P0_yat + R_up, target_Q)
            elif P0_yat > target_Q: Q_j = max(P0_yat - R_down, target_Q)
            else: Q_j = target_Q
            Q_j = min(max(Q_j, mkud_t), eak_t)
            Qs_yat.append(Q_j)
            P0_yat = Q_j
        mwh_max_yat = (P0 + 2*Qs_yat[0] + 2*Qs_yat[1] + 2*Qs_yat[2] + Qs_yat[3]) / 8.0
        dyn_yat = max(0.0, kgup_t - mwh_max_yat)

        # 4. AKTİF TALİMATIN İŞLENMESİ
        hour_Qs = []
        for step in range(1, 5):
            steps_remaining = (constraint_h - h) * 4 - step
            safe_upper = constraint_kgup + steps_remaining * R_down
            safe_lower = constraint_kgup - steps_remaining * R_up
            
            if inst is not None:
                if inst['amount_type'] == "Kısmi (Ara Değer) Gir":
                    ideal_Q = kgup_t + inst.get('amount', 0) if inst['type'] == 'YAL' else kgup_t - inst.get('amount', 0)
                else:
                    ideal_Q = eak_t if inst['type'] == 'YAL' else mkud_t
            else:
                ideal_Q = kgup_t
                
            target_Q = min(max(ideal_Q, safe_lower), safe_upper)
            
            if Q_prev < target_Q: Q_j = min(Q_prev + R_up, target_Q)
            elif Q_prev > target_Q: Q_j = max(Q_prev - R_down, target_Q)
            else: Q_j = target_Q
                
            Q_j = min(max(Q_j, mkud_t), eak_t)
            hour_Qs.append(Q_j)
            Q_prev = Q_j
            
        hourly_mwh = (P0 + 2*hour_Qs[0] + 2*hour_Qs[1] + 2*hour_Qs[2] + hour_Qs[3]) / 8.0
        net_talimat = hourly_mwh - kgup_t
        
        # 5. ETKİSİZ (GEÇERSİZ) TALİMAT FİLTRESİ
        is_effective = True
        if inst is not None:
            # Eğriyi zorunlu rotasından gram saptıramadıysa:
            if abs(hourly_mwh - mwh_base) < 0.05:
                is_effective = False
            # YAL seçtiği halde net üretim KGÜP'ün altındaysa (YAL değil zorunlu dönüşse):
            if inst['type'] == 'YAL' and net_talimat <= 0.05:
                is_effective = False
            # YAT seçtiği halde net üretim KGÜP'ün üstündeyse:
            if inst['type'] == 'YAT' and net_talimat >= -0.05:
                is_effective = False
        
        # 6. KALAN REZERV HESABI
        kalan_rezerv = 0.0
        if inst is not None and inst['amount_type'] == "Kısmi (Ara Değer) Gir" and is_effective:
            if inst['type'] == 'YAL': kalan_rezerv = max(0.0, mwh_max_yal - hourly_mwh)
            else: kalan_rezerv = max(0.0, hourly_mwh - mwh_max_yat)
        
        # 7. DURUM ETİKETLERİ
        if inst is not None and is_effective:
            amt_val = inst.get('amount', 0)
            amt_text = f"Talimat: {amt_val:.2f} MWh" if inst['amount_type'] == "Kısmi (Ara Değer) Gir" else "Maksimum Sınır"
            status = f"Aktif ({amt_text})"
            yön = inst['type']
        elif inst is not None and not is_effective:
            status = "Zorunlu Dönüş (Etkisiz Talimat)"
            yön = "YAL (Zorunlu)" if net_talimat > 0 else "YAT (Zorunlu)"
            inst = None # Ekranda görsel kirlilik yapmaması için
        elif abs(net_talimat) > 0.05:
            status = "Zorunlu Dönüş (Rampa)"
            yön = "YAL (Zorunlu)" if net_talimat > 0 else "YAT (Zorunlu)"
        else:
            status = "Programda"
            yön = "-"
            
        results.append({
            "Saat": f"{str(h).zfill(2)}:00",
            "KGÜP (MW)": kgup_t,
            "Dinamik YAL Kapasitesi": np.round(dyn_yal, 2),
            "Dinamik YAT Kapasitesi": np.round(dyn_yat, 2),
            "Talimatlı Beklenen Üretim (MWh)": np.round(hourly_mwh, 2),
            "Net Talimat (MWh)": np.round(net_talimat, 2),
            "Kalan Rezerv (MWh)": np.round(kalan_rezerv, 2) if inst is not None else "-",
            "Yön": yön,
            "Durum": status
        })
        
    return pd.DataFrame(results)

# --- 1. YENİ TALİMAT GİRİŞİ ---
st.markdown("##### ➕ Yeni Talimat Oluştur")
op_col1, op_col2, op_col3 = st.columns(3)
with op_col1:
    op_start_hour = st.selectbox("Başlangıç Saati", [f"{str(i).zfill(2)}:00" for i in range(24)], index=10, key="tpys_start")
    op_start_idx = int(op_start_hour[:2])
with op_col2:
    end_options = [f"{str(i).zfill(2)}:00" for i in range(op_start_idx + 1, 25)]
    if not end_options: end_options = ["24:00"]
    op_end_hour = st.selectbox("Bitiş Saati (Hariç)", end_options, index=0, key="tpys_end")
    op_end_idx = int(op_end_hour[:2]) if op_end_hour != "24:00" else 24
with op_col3:
    op_type = st.radio("Talimat Yönü", ["YAL (Yük Alma)", "YAT (Yük Atma)"], key="tpys_yon")
    op_type_val = "YAL" if op_type == "YAL (Yük Alma)" else "YAT"

op_col4, op_col5 = st.columns(2)
with op_col4:
    op_amount_type = st.selectbox("Miktar Seçimi", ["Maksimum Kapasite", "Kısmi (Ara Değer) Gir"], key="tpys_amt_type")
with op_col5:
    if op_amount_type == "Kısmi (Ara Değer) Gir":
        op_amount_val = st.number_input(f"İstenen {op_type_val} Miktarı (MWh)", min_value=1.0, value=100.0, step=5.0, format="%.2f", key="tpys_amt_val")
    else:
        op_amount_val = None

# --- TALİMAT ÖN İZLEME REHBERİ ---
guide_state_max = list(st.session_state.op_state)
guide_state_preview = list(st.session_state.op_state)

for h in range(op_start_idx, op_end_idx):
    guide_state_max[h] = {'type': op_type_val, 'amount_type': 'Maksimum Kapasite', 'amount': None, 'planned_end': op_end_idx}
    guide_state_preview[h] = {'type': op_type_val, 'amount_type': op_amount_type, 'amount': op_amount_val, 'planned_end': op_end_idx}

guide_df_max = simulate_stateful_tpys(edited_df, ramp_up, ramp_down, prev_day_kgup, next_day_kgup, is_d_plus_1_known, guide_state_max)
guide_df_preview = simulate_stateful_tpys(edited_df, ramp_up, ramp_down, prev_day_kgup, next_day_kgup, is_d_plus_1_known, guide_state_preview)

guide_subset = pd.DataFrame({'Saat': [f"{str(h).zfill(2)}:00" for h in range(op_start_idx, op_end_idx)]})

max_vals = []
prev_vals = []

for h in range(op_start_idx, op_end_idx):
    max_row = guide_df_max.iloc[h]
    # Sadece ve sadece talimat 'Aktif' olabiliyorsa (yani fiziksel olarak bir etkisi varsa) kapasite göster
    if "Aktif" in str(max_row['Durum']):
        max_vals.append(abs(max_row['Net Talimat (MWh)']))
    else:
        max_vals.append(0.00)

    prev_row = guide_df_preview.iloc[h]
    if "Aktif" in str(prev_row['Durum']):
        prev_vals.append(abs(prev_row['Net Talimat (MWh)']))
    else:
        prev_vals.append(0.00)

guide_subset['MAKSİMUM Sınır (MWh)'] = max_vals
guide_subset['Sisteme İşlenecek Net Değer (MWh)'] = prev_vals


st.info(f"**💡 Talimat Ön İzleme Rehberi:** Tabloda seçtiğiniz {op_type_val} yönündeki fiziksel sınırları ve girdiğiniz kısmi değerin rampa kısıtlarıyla birlikte yansıyacağı net değeri görebilirsiniz. ")
st.dataframe(guide_subset.set_index("Saat").T.style.format(precision=2), use_container_width=True)

st.markdown("<br>", unsafe_allow_html=True)

# TEK VE NET İŞLEM BUTONU 
if st.button(f"🚀 Seçili {op_start_hour} - {op_end_hour} Arasına {op_type_val} Talimatını İŞLE", type="primary", use_container_width=True):
    for h in range(op_start_idx, op_end_idx):
        st.session_state.op_state[h] = {'type': op_type_val, 'amount_type': op_amount_type, 'amount': op_amount_val, 'planned_end': op_end_idx}

st.markdown("---")

# --- 2. İPTAL VE TEMİZLEME İŞLEMLERİ (Blok Seçimli Akıllı İptal) ---
st.markdown("##### 🛑 Talimat İptal / Sonlandırma İşlemleri")

# Aktif talimat bloklarını tespit edelim
active_blocks = []
in_block = False
start_h = 0
current_planned = None

for h in range(24):
    inst = st.session_state.op_state[h]
    if inst is not None and not in_block:
        in_block = True
        start_h = h
        current_planned = inst.get('planned_end', h+1)
    elif inst is None and in_block:
        amt_val = st.session_state.op_state[start_h].get('amount')
        active_blocks.append({'start': start_h, 'end': h, 'type': st.session_state.op_state[start_h]['type'], 'amt': amt_val, 'planned_end': current_planned})
        in_block = False
    elif inst is not None and in_block:
        inst_planned = inst.get('planned_end', h+1)
        if inst_planned != current_planned or inst['type'] != st.session_state.op_state[h-1]['type']:
            amt_val = st.session_state.op_state[start_h].get('amount')
            active_blocks.append({'start': start_h, 'end': h, 'type': st.session_state.op_state[start_h]['type'], 'amt': amt_val, 'planned_end': current_planned})
            start_h = h
            current_planned = inst_planned
            
if in_block:
    amt_val = st.session_state.op_state[start_h].get('amount')
    active_blocks.append({'start': start_h, 'end': 24, 'type': st.session_state.op_state[start_h]['type'], 'amt': amt_val, 'planned_end': current_planned})

if not active_blocks:
    st.warning("Şu an iptal edilecek aktif bir talimat bulunmuyor.")
    if st.button("🔄 Tüm Simülasyonu Sıfırlamak İstiyorum"):
        st.session_state.op_state = [None] * 24
        st.rerun()
else:
    cancel_col1, cancel_col2 = st.columns(2)
    with cancel_col1:
        block_options = [f"{b['start']:02d}:00 - {b['end']:02d}:00 | Yön: {b['type']} | Miktar: {b['amt'] if b['amt'] is not None else 'MAX'}" for b in active_blocks]
        selected_block_str = st.selectbox("İptal Edilecek Talimat Bloğunu Seçin", block_options, key="cancel_block_sel")
        selected_idx = block_options.index(selected_block_str)
        selected_block = active_blocks[selected_idx]
        
    with cancel_col2:
        cancel_hours = [f"{h:02d}:00" for h in range(selected_block['start'], selected_block['end'])]
        cancel_hour_str = st.selectbox("Hangi Saatten İtibaren Kesilsin?", cancel_hours, key="cancel_hour_sel")
        cancel_h_idx = int(cancel_hour_str[:2])
        
    # İptal Ön İzleme Tablosu Oluşturma
    temp_state = list(st.session_state.op_state)
    for h in range(cancel_h_idx, selected_block['end']):
        temp_state[h] = None
        
    cancel_preview_df = simulate_stateful_tpys(edited_df, ramp_up, ramp_down, prev_day_kgup, next_day_kgup, is_d_plus_1_known, temp_state)
    
    st.info("💡 **İptal Ön İzleme:** Talimatı kestiğinizde santralin KGÜP hedefine **Zorunlu Dönüş Rotası** aşağıdaki gibi olacaktır (Seçtiğiniz saatten **İTİBAREN** bloğun kalan kısmı silinir. Tüm bloğu silmek için başlangıç saatini seçin).")
    
    preview_end = min(24, selected_block['planned_end'] + 3) # Dönüş etkisini göstermek için bitişten 2-3 saat sonrasına kadar göster
    st.dataframe(cancel_preview_df.iloc[selected_block['start']:preview_end][["Saat", "KGÜP (MW)", "Dinamik YAL Kapasitesi", "Dinamik YAT Kapasitesi", "Talimatlı Beklenen Üretim (MWh)", "Net Talimat (MWh)", "Yön", "Durum"]].style.apply(style_tpys_table, axis=1).format(precision=2), use_container_width=True)
            
    cancel_act_col1, cancel_act_col2 = st.columns(2)
    with cancel_act_col1:
        if st.button("✂️ Seçili Saatten İtibaren Talimatı KES ve İŞLE", use_container_width=True):
            st.session_state.op_state = temp_state
            st.rerun()
    with cancel_act_col2:
        if st.button("🔄 Tüm Operasyonu Temizle (Sıfırla)", use_container_width=True):
            st.session_state.op_state = [None] * 24
            st.rerun()

# --- 3. ANA OPERASYON TABLOSU ---
final_tpys_df = simulate_stateful_tpys(edited_df, ramp_up, ramp_down, prev_day_kgup, next_day_kgup, is_d_plus_1_known, st.session_state.op_state)

display_df = pd.DataFrame({"Saat": [f"{str(i).zfill(2)}:00" for i in range(24)]})
display_df["KGÜP (MW)"] = edited_df["KGÜP (MW)"]
display_df = display_df.merge(final_tpys_df, on=["Saat", "KGÜP (MW)"])

cols_order = [
    "Saat", "KGÜP (MW)", "Dinamik YAL Kapasitesi", "Dinamik YAT Kapasitesi", 
    "Talimatlı Beklenen Üretim (MWh)", "Net Talimat (MWh)", 
    "Kalan Rezerv (MWh)", "Yön", "Durum"
]
display_df = display_df[cols_order]

st.markdown("#### 🖥️ 24 Saatlik Canlı Operasyon Panosu")
styled_df = display_df.style.apply(style_tpys_table, axis=1).format(precision=2)
st.dataframe(styled_df, hide_index=True, use_container_width=True, height=900)

st.divider()

# Excel Olarak İndirme Butonu
@st.cache_data
def convert_df_final(df):
    return df.to_csv(index=False, sep=";", decimal=",").encode('utf-8')

st.download_button(
    label="📥 Operasyon Panosunu CSV Olarak İndir",
    data=convert_df_final(display_df),
    file_name='TPYS_Operasyon_Panosu.csv',
    mime='text/csv',
)