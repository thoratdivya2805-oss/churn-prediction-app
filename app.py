from pathlib import Path
import joblib
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
import matplotlib.pyplot as plt
from supabase import create_client
supabase = create_client(
    st.secrets["SUPABASE_URL"],
    st.secrets["SUPABASE_KEY"]
)
if (
    st.session_state.get("supabase_access_token")
    and st.session_state.get("supabase_refresh_token")
):
    try:
        supabase.auth.set_session(
            st.session_state["supabase_access_token"],
            st.session_state["supabase_refresh_token"]
        )
    except Exception:
        st.session_state["logged_in"] = False
        st.session_state.pop("supabase_access_token", None)
        st.session_state.pop("supabase_refresh_token", None)

def capture_recovery_tokens():
    components.html(
        """
        <script>
        const hash = window.parent.location.hash;

        if (hash && hash.includes("access_token=")) {
            const params = new URLSearchParams(hash.substring(1));

            const access = params.get("access_token");
            const refresh = params.get("refresh_token");
            const type = params.get("type");

            if (access && refresh && type === "recovery") {
                const url = new URL(window.parent.location.href);
                url.hash = "";
                url.searchParams.set("access_token", access);
                url.searchParams.set("refresh_token", refresh);
                url.searchParams.set("type", type);

                window.parent.location.replace(url.toString());
            }
        }
        </script>
        """,
        height=0
    )
    
ROOT = Path(__file__).resolve().parent

# Support both layouts: model files in the repository root OR in a models/ folder.
def find_model_file(filename):
    for candidate in (ROOT / filename, ROOT / "models" / filename):
        if candidate.exists():
            return candidate
    return None

MODEL_PATH = find_model_file("churn_model.pkl")
COLUMNS_PATH = find_model_file("model_columns.pkl")

st.set_page_config(page_title="Customer Churn Prediction", page_icon="📊", layout="wide")
capture_recovery_tokens()
st.title("📊 AI-Powered Customer Churn Prediction")
st.caption("Final-year project prototype | Upload a customer CSV to estimate churn risk.")
st.warning("Predictions are estimates, not guarantees. Use columns compatible with the training dataset.")
st.subheader("🏢 Company Portal")

tab1, tab2, tab3 = st.tabs(["Login", "Register", "Reset Password"])
with tab1:
    st.subheader("Company Login")

    login_email = st.text_input("Email", key="login_email")
    login_password = st.text_input(
        "Password",
        type="password",
        key="login_password"
    )

    if st.button("Login"):
        if login_email.strip() and login_password:
            try:
                response = supabase.auth.sign_in_with_password({
                    "email": login_email.strip(),
                    "password": login_password
                })
                st.session_state["supabase_access_token"] = response.session.access_token
st.session_state["supabase_refresh_token"] = response.session.refresh_token

                st.session_state["logged_in"] = True
                st.session_state["user_id"] = response.user.id
                st.session_state["user_metadata"] = response.user.user_metadata or {}
                st.session_state["user_email"] = login_email.strip()

                st.success("Login successful!")
                st.rerun()

            except Exception as e:
                st.error(f"Login failed: {e}")
        else:
            st.warning("Please enter email and password.")

    if st.button("Forgot Password"):
        if login_email.strip():
            try:
                supabase.auth.reset_password_for_email(
                    login_email.strip(),
                    options={
                        "redirect_to": "https://churn-prediction-app-azns7bm2lq8q6h4l3jpzyu.streamlit.app/"
                    }
                )
                st.success("Password reset link sent to your email!")
            except Exception as e:
                st.error(f"Password reset failed: {e}")
        else:
            st.warning("Please enter your email first.")
                                            
with tab2:
    st.subheader("Company Registration")

    company_name = st.text_input("Company Name")
    owner_name = st.text_input("Owner Name")
    company_email = st.text_input("Email")
    company_password = st.text_input("Password", type="password")
    company_address = st.text_area("Company Address")
    if st.button("Register Company"):
        if company_name and owner_name and company_email and company_password and company_address:
            try:
                response = supabase.auth.sign_up({
                    "email": company_email,
                    "password": company_password,
                    "options": {
                        "data": {
                            "company_name": company_name,
                            "owner_name": owner_name,
                            "company_address": company_address
                        }
                    }
                })
                st.success("Registration successful! Check your email.")

            except Exception as e:
                st.error(f"Registration failed: {e}")
        else:
            st.warning("Please fill all fields.")
with tab3:
    st.subheader("Reset Password")

    # Read recovery tokens from URL
    params = st.query_params
    access_token = params.get("recovery_access_token")
    refresh_token = params.get("recovery_refresh_token")
    recovery_type = params.get("recovery_type")

    # Convert URL fragment into query parameters
    components.html("""
    <script>
    const hash = window.parent.location.hash;
    if (hash.includes("access_token=") && hash.includes("type=recovery")) {
        const p = new URLSearchParams(hash.substring(1));
        const url = new URL(window.parent.location.href);
        url.hash = "";
        url.searchParams.set("recovery_access_token", p.get("access_token"));
        url.searchParams.set("recovery_refresh_token", p.get("refresh_token"));
        url.searchParams.set("recovery_type", p.get("type"));
        window.parent.location.replace(url.toString());
    }
    </script>
    """, height=0)

    if (
        access_token
        and refresh_token
        and recovery_type == "recovery"
        and not st.session_state.get("recovery_verified", False)
    ):
        try:
            supabase.auth.set_session(access_token, refresh_token)
            st.session_state["recovery_verified"] = True
            st.query_params.clear()
            st.success("Recovery verified! Set your new password.")
            st.rerun()
        except Exception as e:
            st.error(f"Recovery failed: {e}")

    if st.session_state.get("recovery_verified", False):
        new_password = st.text_input(
            "New Password",
            type="password",
            key="new_password"
        )

        confirm_password = st.text_input(
            "Confirm Password",
            type="password",
            key="confirm_password"
        )

        if st.button("Update Password"):
            if len(new_password) < 6:
                st.error("Password must be at least 6 characters.")
            elif new_password != confirm_password:
                st.error("Passwords do not match.")
            else:
                try:
                    supabase.auth.update_user({"password": new_password})
                    st.success("Password updated successfully!")
                    st.session_state["recovery_verified"] = False
                    supabase.auth.sign_out()
                    st.rerun()
                except Exception as e:
                    st.error(f"Password update failed: {e}")
    else:
        st.info("Open the latest password recovery email link.")
        # Login protection and Logout
if not st.session_state.get("logged_in", False):
    st.info("Please login to access the Company Dashboard.")
    st.stop()

st.write(f"Logged in: {st.session_state.get('user_email', '')}")
user_id = st.session_state.get("user_id")

company_response = supabase.table("companies").select("*").eq(
    "owner_id", user_id
).execute()
if not company_response.data:
    company_name = st.session_state.get("user_metadata", {}).get("company_name") or "XYZ Technology"

    supabase.table("companies").insert({
        "company_name": company_name,
        "owner_id": user_id
    }).execute()

    st.success("Company registered successfully!")

if st.button("🚪 Logout"):
    try:
        supabase.auth.sign_out()
    except Exception:
        pass

    st.session_state["logged_in"] = False
    st.session_state.pop("user_email", None)
    st.session_state.pop("user_id", None)
st.session_state.pop("user_metadata", None)
st.session_state.pop("supabase_access_token", None)
st.session_state.pop("supabase_refresh_token", None)
st.session_state.pop("company_id", None)
    st.rerun()
                               
@st.cache_resource
def load_model():
    if MODEL_PATH is None or COLUMNS_PATH is None:
        return None, None
    return joblib.load(MODEL_PATH), joblib.load(COLUMNS_PATH)

model, model_columns = load_model()
if model is None:
    st.error(
        "Trained model files were not found. Add both churn_model.pkl and "
        "model_columns.pkl either beside app.py or inside a models/ folder."
    )
    st.stop()

uploaded_file = st.file_uploader("Upload customer CSV", type=["csv"])
if uploaded_file is None:
    st.info("Upload a CSV file to see customer preview and predictions.")
    st.subheader("Project workflow")
    st.write("CSV upload → preprocessing → ML prediction → risk summary → downloadable results")
    st.stop()

try:
    raw_df = pd.read_csv(uploaded_file)
except Exception as exc:
    st.error(f"Could not read CSV: {exc}")
    st.stop()

if raw_df.empty:
    st.error("The uploaded CSV is empty.")
    st.stop()

st.subheader("👥 Customer Data Preview")
st.dataframe(raw_df.head(10), use_container_width=True)

# Keep only the feature columns used for training, in the original training order.
X = raw_df.reindex(columns=model_columns)

try:
    predictions = model.predict(X)
    probabilities_all = model.predict_proba(X)
    classes = list(model.classes_)
    # Find probability corresponding to class 1 (churn); fall back safely if class 1 is absent.
    if 1 in classes:
        churn_index = classes.index(1)
    else:
        churn_index = len(classes) - 1
    probabilities = probabilities_all[:, churn_index]
except Exception as exc:
    st.error(
        "Prediction failed. The uploaded CSV must contain the same feature columns "
        "and compatible data types as the training dataset."
    )
    st.code(str(exc))
    st.stop()

def risk_level(probability):
    if probability >= 0.70:
        return "High Risk"
    if probability >= 0.40:
        return "Medium Risk"
    return "Low Risk"

results = raw_df.copy()
results["Churn Prediction"] = ["Yes" if int(p) == 1 else "No" for p in predictions]
results["Churn Probability (%)"] = (probabilities * 100).round(2)
results["Risk Level"] = [risk_level(float(p)) for p in probabilities]

st.subheader("🔮 Prediction Results")
st.dataframe(results, use_container_width=True)
if st.button("Save Predictions"):
    save_data = pd.DataFrame({
        "customer_id": results["customer_id"].astype(str),
        "churn_prediction": results["Churn Prediction"].astype(str),
        "risk_level": results["Risk Level"].astype(str)
    })
    response = supabase.table("predictions").insert(
    save_data.to_dict("records"),
    returning="minimal"
).execute()
    
    st.success("Predictions saved successfully!")
    
total = len(results)
churn_count = int((predictions == 1).sum())
active_count = total - churn_count
churn_rate = (churn_count / total * 100) if total else 0.0

a, b, c, d = st.columns(4)
a.metric("Total Customers", total)
b.metric("Predicted Churn", churn_count)
c.metric("Predicted Not Churning", active_count)
d.metric("Predicted Churn Rate", f"{churn_rate:.1f}%")

st.subheader("⚠️ Risk Summary")
risk_counts = results["Risk Level"].value_counts().reindex(
    ["High Risk", "Medium Risk", "Low Risk"], fill_value=0
)
r1, r2, r3 = st.columns(3)
r1.metric("High Risk", int(risk_counts["High Risk"]))
r2.metric("Medium Risk", int(risk_counts["Medium Risk"]))
r3.metric("Low Risk", int(risk_counts["Low Risk"]))

st.subheader("📈 Risk Distribution")
fig, ax = plt.subplots()
ax.pie(risk_counts.values, labels=risk_counts.index, autopct="%1.1f%%", startangle=90)
ax.axis("equal")
st.pyplot(fig)
plt.close(fig)

st.download_button(
    "⬇️ Download prediction results (CSV)",
    data=results.to_csv(index=False).encode("utf-8"),
    file_name="churn_predictions.csv",
    mime="text/csv",
)

 
