
import os
import streamlit as st
from dotenv import load_dotenv

# Load credentials from .env file
load_dotenv()


def admin_login():

    # Get admin credentials
    correct_username = os.getenv("ADMIN_USERNAME")
    correct_password = os.getenv("ADMIN_PASSWORD")

    # Initialize login session
    if "admin_logged_in" not in st.session_state:
        st.session_state.admin_logged_in = False

    # Display login form
    if not st.session_state.admin_logged_in:

        st.subheader("🔐 Admin Login")

        with st.form("admin_login_form"):

            username = st.text_input(
                "Admin Username"
            )

            password = st.text_input(
                "Admin Password",
                type="password"
            )

            login_button = st.form_submit_button(
                "Login",
                use_container_width=True
            )

        if login_button:

            if not correct_username or not correct_password:

                st.error(
                    "Admin credentials are not configured. "
                    "Please check your .env file."
                )

            elif (
                username == correct_username
                and password == correct_password
            ):

                st.session_state.admin_logged_in = True

                st.success("Admin login successful!")

                st.rerun()

            else:

                st.error("Invalid username or password.")

        return False

    # Admin is logged in
    st.sidebar.success("Admin logged in")

    if st.sidebar.button("Admin Logout"):

        st.session_state.admin_logged_in = False

        st.rerun()

    return True
