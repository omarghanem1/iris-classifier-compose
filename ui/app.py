import os

import requests
import streamlit as st


API_URL = os.getenv("API_URL", "http://api:8000").rstrip("/")

st.set_page_config(page_title="Iris Species Predictor", page_icon="🌸", layout="centered")
st.title("🌸 Iris Species Predictor")
st.write("Enter the flower measurements in centimetres to predict its species.")

with st.form("prediction_form"):
    left, right = st.columns(2)
    with left:
        sepal_length = st.number_input(
            "Sepal length (cm)", min_value=0.1, max_value=10.0, value=5.1, step=0.1
        )
        petal_length = st.number_input(
            "Petal length (cm)", min_value=0.1, max_value=10.0, value=1.4, step=0.1
        )
    with right:
        sepal_width = st.number_input(
            "Sepal width (cm)", min_value=0.1, max_value=10.0, value=3.5, step=0.1
        )
        petal_width = st.number_input(
            "Petal width (cm)", min_value=0.1, max_value=10.0, value=0.2, step=0.1
        )

    submitted = st.form_submit_button("Predict species", type="primary", use_container_width=True)

if submitted:
    payload = {
        "sepal_length": sepal_length,
        "sepal_width": sepal_width,
        "petal_length": petal_length,
        "petal_width": petal_width,
    }
    try:
        response = requests.post(f"{API_URL}/predict", json=payload, timeout=15)
        response.raise_for_status()
        result = response.json()
        st.success(f"Predicted species: **{result['predicted_species']}**")
        st.caption(f"Inference #{result['inference_id']} was saved to PostgreSQL.")
        with st.expander("Prediction details"):
            st.json({"measurements": payload, **result})
    except requests.RequestException as exc:
        detail = ""
        if exc.response is not None:
            try:
                detail = exc.response.json().get("detail", "")
            except ValueError:
                detail = exc.response.text
        st.error(f"The API could not complete the prediction. {detail or exc}")

st.divider()
st.caption("Each prediction is written to the PostgreSQL database.")
st.markdown("API documentation: [Open Swagger UI](http://localhost:8000/docs)")

