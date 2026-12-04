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
    * **Simpson's Index of Dominance ($D$):** $\\sum (p_i)^2$

    **Species-Level & SIV Formulas:**
    * **Abundance ($A$):** $\\frac{\\text{Total individuals of species}}{\\text{Number of plots where species occurred}}$
    * **Relative Abundance ($RA$):** $\\left(\\frac{A_i}{\\sum A}\\right) \\times 100$  *(Community Proportion: $\\frac{n_i}{N} \\times 100$)*
    * **Density ($De$):** $\\frac{\\text{Total individuals of species}}{\\text{Total number of plots sampled}}$
    * **Relative Density ($RD$):** $\\left(\\frac{De_i}{\\sum De}\\right) \\times 100$
    * **Frequency ($F$):** $\\left(\\frac{\\text{Plots where species occurred}}{\\text{Total plots sampled}}\\right) \\times 100$
    * **Relative Frequency ($RF$):** $\\left(\\frac{F_i}{\\sum F}\\right) \\times 100$
    * **Relative Dominance ($RDo$):** $\\left(\\frac{\\text{Basal area of species}}{\\text{Total basal area}}\\right) \\times 100$
    * **Species Importance Value ($SIV$):** $RD + RF + RDo$ *(or $RD + RF + RA$ when basal area is 0)*
    """)

def analyze_biodiversity(df):
    df = df.dropna(subset=['plot_id', 'species', 'count'])
    df['count'] = pd.to_numeric(df['count'], errors='coerce').fillna(0)
    if 'basal_area' in df.columns:
        df['basal_area'] = pd.to_numeric(df['basal_area'], errors='coerce').fillna(0)

    total_plots = df['plot_id'].nunique()
    total_community_ind = df['count'].sum()
    has_basal = 'basal_area' in df.columns and df['basal_area'].sum() > 0

    species_stats = []
    for sp, group in df.groupby('species'):
        total_ind = group['count'].sum()
        if total_ind <= 0:
            continue

        plots_present = group[group['count'] > 0]['plot_id'].nunique()
        abundance = total_ind / plots_present
        comm_rel_abundance = (total_ind / total_community_ind) * 100
        density = total_ind / total_plots
        frequency = (plots_present / total_plots) * 100
        basal = group['basal_area'].sum() if has_basal else 0

        species_stats.append({
            'Species': sp,
            'Individuals': int(total_ind),
            'Plots_Present': int(plots_present),
            'Abundance': round(abundance, 4),
            'Comm_Rel_Abundance (%)': round(comm_rel_abundance, 2),
            'Density': round(density, 4),
            'Frequency (%)': round(frequency, 2),
            'Basal_Area': round(basal, 4),
        })

    sp_df = pd.DataFrame(species_stats)
    if sp_df.empty:
        return None, None

    sp_df['Rel_Abundance (%)'] = ((sp_df['Abundance'] / sp_df['Abundance'].sum()) * 100).round(2)
    sp_df['Rel_Density (%)'] = ((sp_df['Density'] / sp_df['Density'].sum()) * 100).round(2)
    sp_df['Rel_Frequency (%)'] = ((sp_df['Frequency (%)'] / sp_df['Frequency (%)'].sum()) * 100).round(2)

    if has_basal:
        sp_df['Rel_Dominance (%)'] = ((sp_df['Basal_Area'] / sp_df['Basal_Area'].sum()) * 100).round(2)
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

st.sidebar.header("Data Input")
input_mode = st.sidebar.radio("Choose input method:", ["Edit Table Manually", "Upload CSV File"])

if input_mode == "Upload CSV File":
    uploaded_file = st.sidebar.file_uploader("Upload CSV (columns: plot_id, species, count, basal_area)", type=["csv"])
    if uploaded_file:
        df = pd.read_csv(uploaded_file)
    else:
        st.info("Upload a CSV file on the left, or switch to 'Edit Table Manually'.")
        st.stop()
else:
    st.subheader("1. Enter or Edit Quadrat/Plot Data")
    st.caption("Add rows below or edit existing values. Leave 'basal_area' as 0 if doing count-only surveys.")
    default_data = pd.DataFrame({
        'plot_id': ['P1', 'P1', 'P2', 'P2', 'P3', 'P3'],
        'species': ['Narra', 'Lauan', 'Narra', 'Molave', 'Lauan', 'Yakal'],
        'count': list((10, 25, 5, 12, 30, 4)),
        'basal_area': [1.2, 3.4, 0.8, 2.1, 4.0, 0.5],
    })
    df = st.data_editor(default_data, num_rows="dynamic", use_container_width=True)

summary, sp_table = analyze_biodiversity(df)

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

st.divider()
st.caption("© 2026 | Developed by **Venzer Jay P. Penute**")
