import streamlit as st
import numpy as np
import pandas as pd

st.set_page_config(page_title="Biodiversity and SIV Calculator", layout="wide")
st.title("🌿 Biodiversity and SIV Calculator")
st.caption("Created by **Venzer Jay P. Penute**")

with st.expander("📐 View Ecological Formulas Used"):
    st.markdown("""
    **Community-Level Indices:**
    * **Total Individuals ($N$):** $\\sum n_i$
    * **Species Richness ($S$):** Total number of unique species present
    * **Shannon's Diversity Index ($H'$):** $-\\sum (p_i \\cdot \\ln(p_i))$, where $p_i = n_i / N$
    * **Pielou's Evenness ($J'$):** $H' / \\ln(S)$
    * **Index of Dominance ($D$):** $\\sum (p_i)^2$

    **Species-Level & SIV Formulas:**
    * **Abundance ($A$):** $\\frac{\\text{Total individuals of species}}{\\text{Number of plots where species occurred}}$
    * **Relative Abundance ($RA$):** $\\left(\\frac{A_i}{\\sum A}\\right) \\times 100$
    * **Density ($De$):** $\\frac{\\text{Total individuals of species}}{\\text{Total number of plots sampled}}$
    * **Relative Density ($RD$):** $\\left(\\frac{De_i}{\\sum De}\\right) \\times 100$
    * **Frequency ($F$):** $\\left(\\frac{\\text{Plots where species occurred}}{\\text{Total plots sampled}}\\right) \\times 100$
    * **Relative Frequency ($RF$):** $\\left(\\frac{F_i}{\\sum F}\\right) \\times 100$
    * **Dominance ($Do$):** $\\frac{\\text{Total basal area of species}}{\\text{Total number of plots sampled}}$ *(or $p_i^2 = (n_i / N)^2$ when basal area is 0)*
    * **Relative Dominance ($RDo$):** $\\left(\\frac{Do_i}{\\sum Do}\\right) \\times 100$
    * **Species Importance Value ($SIV$):** $RD + RF + RDo$ *(or $RD + RF + RA$ when basal area is 0)*
    """)

def analyze_biodiversity(df, total_plots):
    if df is None or df.empty:
        return None, None

    df = df.dropna(subset=['Species', 'Individuals']).copy()
    df['Species'] = df['Species'].astype(str).str.strip()
    df = df[df['Species'] != '']
    df['Individuals'] = pd.to_numeric(df['Individuals'], errors='coerce').fillna(0)

    if 'Basal_Area' in df.columns:
        df['Basal_Area'] = pd.to_numeric(df['Basal_Area'], errors='coerce').fillna(0)
    else:
        df['Basal_Area'] = 0.0

    has_basal = df['Basal_Area'].sum() > 0
    total_community_ind = df['Individuals'].sum()
    species_stats = []

    for sp, group in df.groupby('Species'):
        total_ind = group['Individuals'].sum()
        if total_ind <= 0:
            continue

        plots_present = group[group['Individuals'] > 0]['Plot'].nunique()
        abundance = total_ind / plots_present
        density = total_ind / total_plots
        frequency = (plots_present / total_plots) * 100
        basal = group['Basal_Area'].sum()
        # Uses Basal Area / Total Plots when Basal Area is entered; falls back to (ni/N)^2 for count-only surveys
        dominance = (basal / total_plots) if has_basal else ((total_ind / total_community_ind) ** 2)

        species_stats.append({
            'Species': sp,
            'Individuals': int(total_ind),
            'Plots_Present': int(plots_present),
            'Abundance': round(abundance, 4),
            'Density': round(density, 4),
            'Frequency (%)': round(frequency, 2),
            'Basal_Area': round(basal, 4),
            'Dominance': round(dominance, 4),
        })

    sp_df = pd.DataFrame(species_stats)
    if sp_df.empty:
        return None, None

    sp_df['Rel_Abundance (%)'] = ((sp_df['Abundance'] / sp_df['Abundance'].sum()) * 100).round(2)
    sp_df['Rel_Density (%)'] = ((sp_df['Density'] / sp_df['Density'].sum()) * 100).round(2)
    sp_df['Rel_Frequency (%)'] = ((sp_df['Frequency (%)'] / sp_df['Frequency (%)'].sum()) * 100).round(2)
    sp_df['Rel_Dominance (%)'] = ((sp_df['Dominance'] / sp_df['Dominance'].sum()) * 100).round(2)

    if has_basal:
        sp_df['SIV'] = (sp_df['Rel_Density (%)'] + sp_df['Rel_Frequency (%)'] + sp_df['Rel_Dominance (%)']).round(2)
    else:
        sp_df['SIV'] = (sp_df['Rel_Density (%)'] + sp_df['Rel_Frequency (%)'] + sp_df['Rel_Abundance (%)']).round(2)

    N = sp_df['Individuals'].sum()
    S = len(sp_df)
    p = sp_df['Individuals'] / N

    shannon_H = -np.sum(p * np.log(p))
    evenness_J = shannon_H / np.log(S) if S > 1 else 0
    dominance_D = np.sum(p**2)

    community_summary = {
        'Total Individuals (N)': int(N),
        'Species Richness (S)': int(S),
        "Shannon's Diversity (H')": round(shannon_H, 4),
        "Evenness (J')": round(evenness_J, 4),
        'Index of Dominance (D)': round(dominance_D, 4),
    }

    return community_summary, sp_df.sort_values(by='SIV', ascending=False)

# --- PLOT CONTROLS ---
if 'num_plots' not in st.session_state:
    st.session_state.num_plots = 3
if 'clear_data' not in st.session_state:
    st.session_state.clear_data = False

col_b1, col_b2, col_b3, col_b4 = st.columns([1.1, 1.3, 1.4, 3.5])
with col_b1:
    if st.button("➕ Add Plot"):
        st.session_state.num_plots += 1
with col_b2:
    if st.session_state.num_plots > 1 and st.button("➖ Remove Plot"):
        st.session_state.num_plots -= 1
with col_b3:
    if st.button("🗑️ Clear Sample"):
        st.session_state.clear_data = True
with col_b4:
    include_basal = st.checkbox("Show Basal Area input column", value=True)

st.subheader("1. Species Enumeration per Plot")
st.caption("List the species found in each plot along with their number of individuals (and Basal Area if applicable). Click '+' at the bottom of any plot to add more rows.")

sample_plots = {
    1: pd.DataFrame({'Species': ['Narra', 'Lauan'], 'Individuals': list((10, 25)), 'Basal_Area': [1.2, 3.4]}),
    2: pd.DataFrame({'Species': ['Narra', 'Molave'], 'Individuals': list((5, 12)), 'Basal_Area': [0.8, 2.1]}),
    3: pd.DataFrame({'Species': ['Lauan', 'Yakal'], 'Individuals': list((30, 4)), 'Basal_Area': [4.0, 0.5]}),
}

all_plot_dfs = []
for start_idx in range(1, st.session_state.num_plots + 1, 3):
    cols = st.columns(min(3, st.session_state.num_plots - start_idx + 1))
    for offset, col in enumerate(cols):
        plot_num = start_idx + offset
        with col:
            st.markdown(f"#### 📍 Plot {plot_num}")
            if st.session_state.clear_data:
                initial_df = pd.DataFrame({'Species': [''], 'Individuals': list((0,)), 'Basal_Area': [0.0]})
            else:
                initial_df = sample_plots.get(
                    plot_num,
                    pd.DataFrame({'Species': [''], 'Individuals': list((0,)), 'Basal_Area': [0.0]})
                ).copy()

            if not include_basal:
                initial_df = initial_df[['Species', 'Individuals']]

            edited = st.data_editor(
                initial_df,
                num_rows="dynamic",
                use_container_width=True,
                key=f"plot_editor_{plot_num}_{include_basal}_{st.session_state.clear_data}"
            )
            edited['Plot'] = f"Plot {plot_num}"
            all_plot_dfs.append(edited)

combined_df = pd.concat(all_plot_dfs, ignore_index=True)

# --- RESULTS SECTION ---
summary, sp_table = analyze_biodiversity(combined_df, st.session_state.num_plots)

if summary and sp_table is not None:
    st.subheader("2. Community Diversity Indices")
    cols = st.columns(5)
    for col, (metric, val) in zip(cols, summary.items()):
        col.metric(label=metric, value=val)

    st.subheader("3. Species Metrics & Species Importance Value (SIV)")
    st.dataframe(sp_table, use_container_width=True, hide_index=True)

    st.subheader("4. SIV Comparison Chart")
    st.bar_chart(sp_table.set_index('Species')['SIV'])

    csv_export = sp_table.to_csv(index=False).encode('utf-8')
    st.download_button(
        label="📥 Download Results as CSV",
        data=csv_export,
        file_name="biodiversity_siv_results.csv",
        mime="text/csv",
    )
else:
    st.info("Enter at least one species with 1 or more individuals in any plot above to compute results.")

st.divider()
st.caption("© 2026 | Developed by **Venzer Jay P. Penute**")
