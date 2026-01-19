import streamlit as st
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(page_title="Indoor Environment Dashboard", layout="wide")

@st.cache_data
def load_environment_data(path):
    df = pd.read_csv(path)
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    df['Date'] = df['timestamp'].dt.date
    df['Hour'] = df['timestamp'].dt.hour
    df['Season'] = df['timestamp'].dt.month.apply(lambda m: 'Summer' if m in [6,7,8] else 'Intermediate')
    df['SchoolFlag'] = df['School Day'].map({'Y':'School','N':'Non-School'})
    df['CeilingFan'] = df['Classroom Type'].str.contains('Brick')
    df['CeilingFan'] = df['CeilingFan'].map({True:'Has Ceiling Fan', False:'No Ceiling Fan'})
    return df

@st.cache_data
def load_stats_data(path):
    return pd.read_csv(path)

# Load datasets
env_df = load_environment_data("D:\Matkul\Skripsi\Code\SekolahRuangan/all_data.csv")
stats_df1 = load_stats_data("D:\Matkul\Skripsi\Code\SekolahRuangan\Forecast\Ploting Model Per Waktu_CO2_S1.csv")
stats_df2 = load_stats_data("D:\Matkul\Skripsi\Code\SekolahRuangan\Forecast\Ploting Model Per Waktu_CO2_S2.csv")

# Sidebar filters
st.sidebar.header('Filters')
school_no = st.sidebar.multiselect(
    'School Number',
    options=sorted(env_df['School No'].unique()),
    default=sorted(env_df['School No'].unique())
)
season = st.sidebar.multiselect(
    'Season',
    options=['Summer','Intermediate'],
    default=['Summer','Intermediate']
)
ceiling_fan = st.sidebar.multiselect(
    'Ceiling Fan',
    options=['Has Ceiling Fan','No Ceiling Fan'],
    default=['Has Ceiling Fan','No Ceiling Fan']
)

# Filter data
env_filtered = env_df[
    (env_df['School No'].isin(school_no)) &
    (env_df['Season'].isin(season)) &
    (env_df['CeilingFan'].isin(ceiling_fan))
]


# Main dashboard title
st.title('Indoor Environment Dashboard')

# Create tabs
tab1, tab2, tab3, tab4 = st.tabs([
    'Overview',
    'Time Series Analysis',
    'Temperature & CO₂ Distribution',
    'Statistics Data'
])

with tab1:
    st.subheader('Data Overview')

    # Calculate metrics
    metrics = {
        'Avg CO₂': env_filtered['Measured CO2'].mean(),
        'Max CO₂': env_filtered['Measured CO2'].max(),
        'Min CO₂': env_filtered['Measured CO2'].min(),
        'Max Temp': env_filtered['Measured T'].max(),
        'Min Temp': env_filtered['Measured T'].min(),
        'Avg Temp': env_filtered['Measured T'].mean(),
        'Avg RH': env_filtered['Measured RH'].mean(),
        'Max RH': env_filtered['Measured RH'].max(),
        'Min RH': env_filtered['Measured RH'].min(),
    }

    # Map labels for user-friendly display in English
    label_map = {
        'Avg CO₂': 'Average CO₂',
        'Max CO₂': 'Maximum CO₂',
        'Min CO₂': 'Minimum CO₂',
        'Max Temp': 'Maximum Temperature',
        'Min Temp': 'Minimum Temperature',
        'Avg Temp': 'Average Temperature',
        'Avg RH': 'Average Humidity',
        'Max RH': 'Maximum Humidity',
        'Min RH': 'Minimum Humidity'
    }

    # Function to determine units based on metric name
    def get_unit(metric_name):
        if 'CO₂' in metric_name:
            return 'ppm'
        elif 'Temp' in metric_name:
            return '°C'
        elif 'RH' in metric_name:
            return '%'
        else:
            return ''

    # Fixed order of metrics to display
    fixed_metrics = ['Avg CO₂', 'Max CO₂', 'Min CO₂', 'Avg Temp']

    # Create 4 columns to display cards
    cols = st.columns(4)
    for col, metric in zip(cols, fixed_metrics):
        val = metrics[metric]
        unit = get_unit(metric)
        label = label_map.get(metric, metric)
        with col:
            st.info(f"{label}: {val:.1f} {unit}")

    # Menghitung jumlah tiap tipe ruangan
    class_counts = env_filtered['Classroom Type'].value_counts().reset_index()
    class_counts.columns = ['Classroom Type', 'Count']

    # Membuat bar chart
    bar = px.bar(
        class_counts,
        x='Classroom Type',
        y='Count',
        title='Room Count by Classroom Type',
        color='Classroom Type',
        color_discrete_sequence=px.colors.qualitative.Plotly
    )

    # Menampilkan grafik di Streamlit
    st.plotly_chart(bar, use_container_width=True)

with tab2:
    st.subheader('Average Hourly CO₂')
    # Prepare data: average CO2 per hour per school
    hourly_school = (
    env_filtered.dropna(subset=['Measured CO2'])
    .groupby(['School No','Hour'])['Measured CO2']
    .mean()
    .reset_index()
    )

    # Interactive line plot with facets per school
    fig_ts = px.line(
        hourly_school,
        x='Hour', y='Measured CO2',
        facet_col='School No',
        facet_col_wrap=2,
        markers=True,
        labels={'Measured CO2':'CO₂ (ppm)','Hour':'Hour of Day'},
        title='Average Hourly CO₂ by School'
    )

    # Ubah judul facet
    for annotation in fig_ts.layout.annotations:
        annotation.text = f"School {annotation.text.split('=')[1]}"

    fig_ts.update_layout(showlegend=True)

    # Daftar interval
    school_hours = [(7, 14)]
    break_times = [(10, 11), (12, 13)]

    # Tambahkan shading ke semua subplot
    for i, school in enumerate(hourly_school['School No'].unique(), start=1):
        # School hours
        for x0, x1 in school_hours:
            fig_ts.add_vrect(
                x0=x0, x1=x1,
                fillcolor="grey", opacity=0.2,
                line_width=0,
                xref=f"x{i}", yref="paper",
                layer="below",
            )
        # Break times
        for x0, x1 in break_times:
            fig_ts.add_vrect(
                x0=x0, x1=x1,
                fillcolor="purple", opacity=0.2,
                line_width=0,
                xref=f"x{i}", yref="paper",
                layer="below",
            )

    # Tambahkan dummy trace untuk legend
    fig_ts.add_trace(go.Scatter(
        x=[None], y=[None],
        mode='markers',
        marker=dict(size=10, color='grey', opacity=0.5),
        name='School hours (07.00 – 14.00)'
    ))
    fig_ts.add_trace(go.Scatter(
        x=[None], y=[None],
        mode='markers',
        marker=dict(size=10, color='purple', opacity=0.5),
        name='Break time (10–11, 12–13)'
    ))

    st.plotly_chart(fig_ts, use_container_width=True)

    hourly_type = (
        env_filtered.dropna(subset=['Measured CO2'])
        .groupby(['Classroom Type','Hour'])['Measured CO2']
        .mean()
        .reset_index()
    )
    fig_type = px.line(
        hourly_type,
        x='Hour', y='Measured CO2',
        color='Classroom Type', markers=True,
        labels={'Measured CO2':'CO₂ (ppm)','Hour':'Hour of Day'},
        title='Average Hourly CO₂ by Classroom Type',
        color_discrete_sequence=px.colors.qualitative.Plotly
    )
    fig_type.add_vrect(
        x0=7, x1=14, fillcolor='grey', opacity=0.2,
        layer='below', annotation_text='School Hours', annotation_position='top left'
    )
    fig_type.update_layout(legend_title_text='Classroom Type', xaxis=dict(tickmode='array', tickvals=list(range(0,24,4))))
    st.plotly_chart(fig_type, use_container_width=True)

    st.subheader('Average Hourly PM Concentrations')
    pm_cols = ['Measured PM1.0', 'Measured PM2.5', 'Measured PM10']
    # Hitung rata-rata PM per jam (average per jam)
    hourly_pm = (
        env_filtered.dropna(subset=pm_cols)
        .groupby(['Hour'])[pm_cols]
        .mean()
        .reset_index()
    )


    # Buat plot line untuk PM1, PM2.5, dan PM10
    fig_pm = px.line(
        hourly_pm,
        x='Hour',
        y=pm_cols,
        labels={'value': 'Concentration (µg/m³)', 'variable': 'Particulate', 'Hour': 'Hour of Day'},
        title='Average Hourly PM1, PM2.5, and PM10 Concentrations',
        markers=True,
        color_discrete_sequence=px.colors.qualitative.Plotly
    )

    # Tambahkan shading jam sekolah (misal jam 7-16)
    fig_pm.add_vrect(
        x0=7, x1=14,
        fillcolor='grey', opacity=0.2,
        layer='below',
        annotation_text='School Hours',
        annotation_position='top left'
    )

    fig_pm.update_layout(
        xaxis=dict(tickmode='array', tickvals=list(range(0, 24, 4))),
        legend_title_text='Particulate Matter'
    )

    st.plotly_chart(fig_pm, use_container_width=True)




with tab3:
    st.subheader('Daily Average Temperature by Classroom Category')
    # Buat kategori temporary dan permanent berdasarkan Classroom Type
    temporary = ['Container No Insulation', 'Container With Insulation', 'Mobile/Prefab']
    temp_df = env_filtered.dropna(subset=['Measured T']).copy()
    temp_df['Category'] = temp_df['Classroom Type'].apply(
        lambda x: 'Temporary classrooms' if x in temporary else 'Permanent classrooms'
    )
    # Hitung rata-rata harian suhu per kategori
    daily_temp = (
        temp_df.groupby(['Date','Category'])['Measured T']
        .mean()
        .reset_index(name='DailyMeanTemp')
    )
    # Plot garis suhu harian
    fig_temp = px.line(
        daily_temp,
        x='Date',
        y='DailyMeanTemp',
        color='Category',
        labels={'DailyMeanTemp':'Daily Mean Temperature (°C)', 'Date':'Date'},
        title='Daily Average Temperature by Classroom Category',
        color_discrete_map={'Temporary classrooms':'#FF7F0E', 'Permanent classrooms':'#1F77B4'},
        template='plotly_dark'
    )
    st.plotly_chart(fig_temp, use_container_width=True)

    st.subheader('Histogram & KDE of Daily Mean CO₂ by Ceiling Fan')
    # Siapkan data daily mean
    daily_cf = (
        env_filtered.dropna(subset=['Measured CO2'])
        .groupby(['Date','CeilingFan'])['Measured CO2']
        .mean()
        .reset_index(name='DailyMeanCO2')
    )
    # Histogram interaktif
    fig3 = px.histogram(
        daily_cf,
        x='DailyMeanCO2',
        color='CeilingFan',
        barmode='overlay',
        nbins=30,
        opacity=0.6,
        labels={'DailyMeanCO2':'Daily Mean CO₂ (ppm)'},
        color_discrete_map={'Has Ceiling Fan':'blue','No Ceiling Fan':'orange'},
        title='Histogram & Density of Daily Mean CO₂ by Ceiling Fan',
        template='plotly_dark'
    )
    fig3.update_layout(
        xaxis_title='Daily Mean CO₂ (ppm)',
        yaxis_title='Density',
        legend_title_text='Ceiling Fan'
    )
    st.plotly_chart(fig3, use_container_width=True)


with tab4:
    st.subheader('Forecast CO₂')
    # Ensure datetime parsing
    stats_df1['ds'] = pd.to_datetime(stats_df1['ds'])
    stats_df2['ds'] = pd.to_datetime(stats_df2['ds'])
    # School 1 forecast
    st.write('### School 1 Forecast')
    fig1 = px.line(
        stats_df1, x='ds', y=['actual','lstm'],
        labels={'value':'CO₂ (ppm)','variable':'Series','ds':'DateTime'},
        title='CO₂ Forecast vs Actual (School 1 Room 8 Device 37)',
        template='plotly_dark'
    )
    st.plotly_chart(fig1, use_container_width=True)

    # School 2 forecast
    st.write('### School 2 Forecast')
    fig2 = px.line(
        stats_df2, x='ds', y=['actual','lstm'],
        labels={'value':'CO₂ (ppm)','variable':'Series','ds':'DateTime'},
        title='CO₂ Forecast vs Actual (School 2 Room 2 Device 64)',
        template='plotly_dark'
    )
    st.plotly_chart(fig2, use_container_width=True)
