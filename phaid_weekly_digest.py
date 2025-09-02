import streamlit as st
import pandas as pd
from datetime import datetime
import re

# Page configuration
st.set_page_config(
    page_title="PH-AID Weekly Digest",
    page_icon="📖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for light purple and green theme with high contrast
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #ad69d6;
        text-align: center;
        margin-bottom: 2rem;
    }
    .content-card {
        background-color: #ffffff;
        padding: 2rem;
        border-radius: 15px;
        border-left: 5px solid #8e24aa;
        margin-bottom: 1.5rem;
        box-shadow: 0 4px 8px rgba(142, 36, 170, 0.1);
        border: 1px solid #e1bee7;
        min-height: 200px;
    }
    .content-card h3 {
        color: #4a148c;
        margin-bottom: 1rem;
    }
    .content-card p {
        color: #1b5e20;
        line-height: 1.6;
        font-size: 1rem;
        margin-bottom: 1rem;
    }
    .date-badge {
        background-color: #c8e6c9;
        color: #1b5e20;
        padding: 0.4rem 1rem;
        border-radius: 20px;
        font-size: 0.9rem;
        font-weight: bold;
        border: 1px solid #66bb6a;
    }
    .region-badge {
        background-color: #e1bee7;
        color: #4a148c;
        padding: 0.4rem 1rem;
        border-radius: 20px;
        font-size: 0.9rem;
        font-weight: bold;
        border: 1px solid #ba68c8;
    }
    .url-link {
        color: #6a1b9a;
        text-decoration: none;
        font-weight: 600;
        padding: 0.5rem 1rem;
        background-color: #f3e5f5;
        border-radius: 8px;
        border: 1px solid #ce93d8;
        display: inline-block;
        margin-top: 0.5rem;
    }
    .url-link:hover {
        background-color: #e1bee7;
        text-decoration: none;
    }
    .summary-text {
        color: #2e7d32;
        font-size: 1rem;
        line-height: 1.7;
        text-align: justify;
    }
</style>
""", unsafe_allow_html=True)

@st.cache_data
def load_data_from_gsheet(sheet_url):
    """Load and preprocess data from Google Sheets"""
    try:
        # Convert Google Sheets URL to CSV export URL
        if 'docs.google.com/spreadsheets' in sheet_url:
            # Extract the spreadsheet ID
            sheet_id = sheet_url.split('/d/')[1].split('/')[0]
            
            # Extract gid if present
            gid = '0'  # default
            if 'gid=' in sheet_url:
                gid = sheet_url.split('gid=')[1].split('&')[0].split('#')[0]
            
            # Create CSV export URL
            csv_url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv&gid={gid}"
        else:
            csv_url = sheet_url
        
        # Load the data
        df = pd.read_csv(csv_url)
        
        # Remove copy_paste column if it exists
        if 'copy_paste' in df.columns:
            df = df.drop('copy_paste', axis=1)
        
        # Clean and standardize date_key format
        if 'date_key' in df.columns:
            df['date_key'] = df['date_key'].astype(str).str.strip()
        
        # Clean other text fields
        text_columns = ['region', 'summary', 'url_link']
        for col in text_columns:
            if col in df.columns:
                df[col] = df[col].astype(str).str.strip()
        
        return df
    except Exception as e:
        st.error(f"Error loading data: {str(e)}")
        return None

def parse_date_key(date_str):
    """Parse date_key into a sortable format"""
    try:
        # Handle MM-YYYY format
        if '-' in str(date_str):
            month, year = str(date_str).split('-')
            return f"{year}-{month.zfill(2)}"
        return str(date_str)
    except:
        return str(date_str)

def display_content_card(row, index):
    """Display a single content item as a card with full text"""
    st.markdown(f"""
    <div class="content-card">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1.5rem; flex-wrap: wrap; gap: 1rem;">
            <span class="date-badge">{row.get('date_key', 'N/A')}</span>
            <span class="region-badge">{row.get('region', 'N/A')}</span>
        </div>
        <div style="margin-bottom: 1.5rem;">
            <div class="summary-text">
                {row.get('summary', 'No summary available')}
            </div>
        </div>
        <div>
            <a href="{row.get('url_link', '#')}" target="_blank" class="url-link">
                📖 View Full Article
            </a>
        </div>
    </div>
    """, unsafe_allow_html=True)

def main():
    # Header
    st.markdown('<h1 class="main-header">📖 PH-AID Weekly Digest</h1>', unsafe_allow_html=True)
    
    # Load data from the locked Google Sheets URL
    sheet_url = "https://docs.google.com/spreadsheets/d/1gEzy_18iJm1N-RxB72TG7fyZba_DzYwWE-sclulBs8o/edit?gid=567316775#gid=567316775"
    
    # Load data
    with st.spinner("Loading latest digest content..."):
        df = load_data_from_gsheet(sheet_url)
    
    if df is None or df.empty:
        st.error("❌ Could not load data from Google Sheets. Please ensure the sheet is publicly accessible.")
        return
    
    # Sidebar filters
    st.sidebar.header("🔍 Filters")
    
    # Region filter
    if 'region' in df.columns:
        regions = ['All'] + sorted(df['region'].dropna().unique().tolist())
        selected_region = st.sidebar.selectbox("Select Region:", regions)
    else:
        selected_region = 'All'
    
    # Date filter
    if 'date_key' in df.columns:
        dates = sorted(df['date_key'].dropna().unique().tolist(), key=parse_date_key)
        date_options = ['All'] + dates
        selected_date = st.sidebar.selectbox("Select Date:", date_options)
    else:
        selected_date = 'All'
    
    # Text search
    search_term = st.sidebar.text_input("🔍 Search in summaries:", placeholder="Enter keywords...")
    
    # Apply filters
    filtered_df = df.copy()
    
    # Filter by region
    if selected_region != 'All' and 'region' in df.columns:
        filtered_df = filtered_df[filtered_df['region'] == selected_region]
    
    # Filter by date
    if selected_date != 'All' and 'date_key' in df.columns:
        filtered_df = filtered_df[filtered_df['date_key'] == selected_date]
    
    # Filter by search term
    if search_term and 'summary' in df.columns:
        mask = filtered_df['summary'].str.contains(search_term, case=False, na=False)
        filtered_df = filtered_df[mask]
    
    # Display results
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Total Items", len(df))
    with col2:
        st.metric("Filtered Results", len(filtered_df))
    
    st.markdown("---")
    
    if len(filtered_df) == 0:
        st.warning("🔍 No results found with the current filters. Try adjusting your selection.")
        return
    
    # Sort by date (newest first)
    if 'date_key' in filtered_df.columns:
        filtered_df['sort_key'] = filtered_df['date_key'].apply(parse_date_key)
        filtered_df = filtered_df.sort_values('sort_key', ascending=False)
        filtered_df = filtered_df.drop('sort_key', axis=1)
    
    # Display options
    view_mode = st.radio(
        "View Mode:",
        ["Card View", "Table View"],
        horizontal=True
    )
    
    if view_mode == "Card View":
        # Display as cards
        for index, row in filtered_df.iterrows():
            display_content_card(row, index)
    
    else:
        # Display as table
        display_columns = [col for col in filtered_df.columns if col != 'copy_paste']
        st.dataframe(
            filtered_df[display_columns],
            use_container_width=True,
            hide_index=True
        )

if __name__ == "__main__":
    main()
