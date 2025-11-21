import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from datetime import datetime, timedelta

# --- PAGE CONFIGURATION ---
st.set_page_config(page_title="Next-Day Stock Predictor", layout="wide")

# --- SESSION STATE MANAGEMENT (FOR RESET) ---
def clear_form():
    st.session_state["open_input"] = 0.0
    st.session_state["close_input"] = 0.0
    st.session_state["high_input"] = 0.0
    st.session_state["low_input"] = 0.0
    st.session_state["vol_input"] = 0

if "open_input" not in st.session_state:
    clear_form()

# --- SIDEBAR SETTINGS ---
with st.sidebar:
    st.header("⚙️ Dashboard Settings")
    stock_symbol = st.text_input("Stock Symbol", value="RELIANCE", max_chars=10).upper()
    market_type = st.selectbox("Market Type", ["NSE", "BSE", "NASDAQ"])
    
    st.markdown("---")
    model_mode = st.radio("Select Model Logic", ["Basic (Momentum)", "Advanced (Pivot/Volatility)"])
    
    st.markdown("---")
    if st.button("🔄 Reset Dashboard"):
        clear_form()
        st.rerun()

# --- MAIN TITLE ---
st.title(f"📈 {stock_symbol} ({market_type}) - Opening Price Predictor")
st.markdown("Enter today's market data to predict tomorrow's opening price.")

# --- INPUT SECTION ---
col1, col2, col3 = st.columns(3)

with col1:
    open_price = st.number_input("Current Day Open (₹/$)", min_value=0.0, key="open_input")
    close_price = st.number_input("Current Day Close (₹/$)", min_value=0.0, key="close_input")

with col2:
    high_price = st.number_input("Current Day High", min_value=0.0, key="high_input")
    low_price = st.number_input("Current Day Low", min_value=0.0, key="low_input")

with col3:
    volume = st.number_input("Volume (Optional)", min_value=0, step=100, key="vol_input")

# --- VALIDATION & CALCULATION ---
if st.button("🚀 Calculate Prediction", type="primary"):
    
    # 1. Validation Checks
    errors = []
    if open_price <= 0 or close_price <= 0:
        errors.append("Prices must be greater than zero.")
    if high_price < low_price:
        errors.append("High price cannot be lower than Low price.")
    if high_price < close_price or high_price < open_price:
        # Warning only, technically possible in some edge auction cases but rare
        st.warning("⚠️ Warning: High price is lower than Open/Close. Please check inputs.")
    
    if errors:
        for err in errors:
            st.error(err)
    else:
        # 2. Run Model Logic
        prediction = 0.0
        explanation = ""
        trend = ""
        confidence_lower = 0.0
        confidence_upper = 0.0

        if model_mode == "Basic (Momentum)":
            # Logic: If Close > Open, momentum carries over.
            delta = close_price - open_price
            prediction = close_price + (delta * 0.25) # Weighted momentum
            
            trend = "BULLISH 🐂" if prediction > close_price else "BEARISH 🐻"
            confidence_range = close_price * 0.01 # 1% variance
            
            explanation = f"""
            **Logic:** Basic Momentum.
            The model calculated the difference between Open ({open_price}) and Close ({close_price}). 
            It assumes 25% of today's momentum will carry over to tomorrow's open.
            """

        else: # Advanced Model
            # Logic: Pivot Points + Volatility
            if high_price == 0 or low_price == 0:
                st.error("Advanced model requires High and Low prices.")
                st.stop()
                
            pivot = (high_price + low_price + close_price) / 3
            volatility = (high_price - low_price) / close_price
            
            # Weighted average of Close and Pivot
            prediction = (close_price * 0.6) + (pivot * 0.4)
            
            # Adjust for volume trend if provided (simple heuristic)
            if volume > 1000000:
                prediction = prediction * 1.002 # High volume bias upwards
            
            trend = "BULLISH 🐂" if prediction > close_price else "BEARISH 🐻"
            if abs(prediction - close_price) < (close_price * 0.001):
                trend = "NEUTRAL ➖"
                
            confidence_range = prediction * volatility
            
            explanation = f"""
            **Logic:** Weighted Pivot Points.
            1. Calculated Pivot Point: {pivot:.2f}
            2. Calculated Volatility Factor: {volatility:.4f}
            3. Weighted Close (60%) vs Pivot (40%).
            """
            
        confidence_lower = prediction - confidence_range
        confidence_upper = prediction + confidence_range

        # --- RESULTS DISPLAY ---
        st.markdown("---")
        res_col1, res_col2, res_col3 = st.columns([1, 1, 2])
        
        with res_col1:
            st.metric(label="Predicted Next Open", value=f"{prediction:.2f}", delta=f"{prediction-close_price:.2f}")
        
        with res_col2:
            st.metric(label="Trend Direction", value=trend)
            st.caption(f"Confidence Range: {confidence_lower:.2f} - {confidence_upper:.2f}")
            
        with res_col3:
            st.info(explanation)

        # --- VISUALIZATION (Mocking History for Demo) ---
        # Generating synthetic past 5 days based on input to make the graph look realistic
        dates = [datetime.today() - timedelta(days=i) for i in range(5, 0, -1)]
        dates.append(datetime.today() + timedelta(days=1)) # Prediction Date
        
        # Creating pseudo-random past data near the current price
        base_price = open_price
        past_opens = [base_price * (1 + np.random.uniform(-0.02, 0.02)) for _ in range(5)]
        
        # Actual vs Predicted Data points
        y_data = past_opens + [prediction]
        types = ["Actual"] * 5 + ["Predicted"]
        
        fig = go.Figure()
        
        # Plot Line
        fig.add_trace(go.Scatter(x=dates, y=y_data, mode='lines+markers', name='Price Trend',
                                 line=dict(color='royalblue', width=3)))
        
        # Highlight Prediction
        fig.add_trace(go.Scatter(x=[dates[-1]], y=[prediction], mode='markers', 
                                 marker=dict(color='orange', size=15), name='Tomorrow Prediction'))

        fig.update_layout(title="Past 5 Days Trend vs Prediction", xaxis_title="Date", yaxis_title="Price")
        st.plotly_chart(fig, use_container_width=True)

        # --- EXPORT ---
        # Create a DataFrame for export
        export_df = pd.DataFrame({
            "Date": [datetime.now().strftime("%Y-%m-%d")],
            "Symbol": [stock_symbol],
            "Input_Open": [open_price],
            "Input_Close": [close_price],
            "Predicted_Open": [prediction],
            "Trend": [trend],
            "Model_Used": [model_mode]
        })
        
        csv = export_df.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="💾 Download Result (CSV)",
            data=csv,
            file_name=f"{stock_symbol}_prediction.csv",
            mime="text/csv",
  )
          
