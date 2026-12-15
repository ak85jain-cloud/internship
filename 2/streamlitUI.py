import requests
import streamlit as st

API_URL = "http://127.0.0.1:8000"

st.title("Movie Rental ")

if "page" not in st.session_state:
    st.session_state["page"] = "Home"

if "logged_in" not in st.session_state:
    st.session_state["logged_in"] = False

if "username" not in st.session_state:
    st.session_state["username"] = ""

if "token" not in st.session_state:
    st.session_state["token"] = ""


def auth_headers() -> dict[str, str]:
    if st.session_state["token"]:
        return {"Authorization": f"Bearer {st.session_state['token']}"}
    return {}


# Top buttons
col1, col2, col3, col4, col5 = st.columns(5)

with col1:
    if st.button("Home"):
        st.session_state["page"] = "Home"

with col2:
    if st.button("Login"):
        st.session_state["page"] = "Login"

with col3:
    if st.button("Register"):
        st.session_state["page"] = "Register"

with col4:
    if st.button("User Actions"):
        st.session_state["page"] = "User Actions"

with col5:
    if st.button("Admin Dashboard"):
        st.session_state["page"] = "Admin Dashboard"


# HOME
if st.session_state["page"] == "Home":
    st.header("Available Movies")
    if st.session_state["logged_in"]:
        st.info(f"Signed in as: {st.session_state['username']}")
    else:
        st.write("Browse movies below, or log in / register to rent and return.")

    try:
        res = requests.get(f"{API_URL}/movies", timeout=5)
        if res.status_code == 200:
            movies_list = res.json()
            if not movies_list:
                st.warning("No movies found in the database yet.")
            else:
                for m in movies_list:
                    status_label = "Rented"
                    if m.get("mov_status") == True:
                        status_label="avalable"
                    st.write(
                        f"**{m.get('mov_name')}** — Rating: `{m.get('mov_Rating')}` — Status: `{status_label}`"
                    )
        else:
            st.error(f"Could not fetch movies ({res.status_code}): {res.text}")
    except requests.RequestException as exc:
        st.error(f"Cannot reach FastAPI backend: {exc}")


#LOGIN
elif st.session_state["page"] == "Login":
    st.header("Login Page")

    if not st.session_state["logged_in"]:
        with st.form("login"):
            username = st.text_input("Enter username")
            password = st.text_input("Enter password", type="password")
            submit = st.form_submit_button("login")

            if submit:
                if username.strip() == "" or password == "":
                    st.error("Please fill all fields")
                else:
                    try:
                        response = requests.post(
                            f"{API_URL}/login_by_user",
                            data={
                                "username": username.strip(),
                                "password": password,
                            },
                            timeout=5,
                        )
                        if response.status_code == 200:
                            data = response.json()
                            st.session_state["logged_in"] = True
                            st.session_state["username"] = data.get("user", username.strip())
                            st.session_state["token"] = data.get("access_token", "")
                            st.success(data.get("message", "Login successful!"))
                            st.rerun()
                        else:
                            st.error(f"Login failed ({response.status_code}): {response.text}")
                    except requests.RequestException as exc:
                        st.error(f"Cannot reach FastAPI backend: {exc}")
    else:
        st.success(f"Logged in as {st.session_state['username']}")
        if st.button("Logout"):
            st.session_state["logged_in"] = False
            st.session_state["username"] = ""
            st.session_state["token"] = ""
            st.rerun()


# REGISTERATIOn
elif st.session_state["page"] == "Register":
    st.header("Register User")

    with st.form("Create user"):
        username = st.text_input("Enter username")
        password = st.text_input("Enter password", type="password")
        clearence = st.text_input("Enter Clearence")
        submit = st.form_submit_button("Register")

        if submit:
            if username.strip() == "" or clearence.strip() == "" or password == "":
                st.error("Please fill all required fields (username, password, clearence)")
            else:
                try:
                    response = requests.post(
                        f"{API_URL}/user",
                        json={
                            "username": username.strip(),
                            "password": password,
                            "clearence": clearence.strip(),
                             },
                        timeout=5,
                    )
                    if response.status_code == 200:
                        st.success("Registration successful!")
                        st.json(response.json())
                    else:
                        st.error(f"Registration failed ({response.status_code}): {response.text}")
                except requests.RequestException as exc:
                    st.error(f"Cannot reach FastAPI backend: {exc}")


# user powers
elif st.session_state["page"] == "User Actions":
    st.header("User (Rent / Return)")

    if not st.session_state["logged_in"]:
        st.warning("Please log in first on the Login page to rent or return movies.")
    else:
        st.info(f"Acting as: {st.session_state['username']}")

        mov_name = st.text_input("Movie name")
        c_rent, c_return = st.columns(2)

        with c_rent:
            if st.button("Rent Movie"):
                if mov_name.strip() == "":
                    st.error("Enter a movie name.")
                else:
                    try:
                        res = requests.post(
                            f"{API_URL}/rent",
                            params={"mov_name": mov_name.strip()},
                            headers=auth_headers(),
                            timeout=5,
                        )
                        if res.status_code == 200:
                            st.success("Movie rented!")
                            st.json(res.json())
                        else:
                            st.error(f"Rent failed ({res.status_code}): {res.text}")
                    except requests.RequestException as exc:
                        st.error(f"Cannot reach FastAPI backend: {exc}")

        with c_return:
            if st.button("Return Movie"):
                if mov_name.strip() == "":
                    st.error("Enter a movie name.")
                else:
                    try:
                        res = requests.post(
                            f"{API_URL}/return",
                            params={"mov_name": mov_name.strip()},
                            headers=auth_headers(),
                            timeout=5,
                        )
                        if res.status_code == 200:
                            st.success("Movie returned!")
                            st.json(res.json())
                        else:
                            st.error(f"Return failed ({res.status_code}): {res.text}")
                    except requests.RequestException as exc:
                        st.error(f"Cannot reach FastAPI backend: {exc}")

        st.subheader("My Active Rentals")
        if st.button("Refresh Active Rentals"):
            try:
                res = requests.get(
                    f"{API_URL}/users/{st.session_state['username']}/rentals",
                    timeout=5,
                )
                if res.status_code == 200:
                    st.json(res.json())
                else:
                    st.error(f"Error ({res.status_code}): {res.text}")
            except requests.RequestException as exc:
                st.error(f"Cannot reach FastAPI backend: {exc}")


# Admin 
elif st.session_state["page"] == "Admin Dashboard":
    st.header("Admin Dashboard")

    if not st.session_state["logged_in"]:
        st.warning("Please log in with an admin account first.")
    else:
        st.subheader("Add Movie")
        with st.form("add_movie_form"):
            new_mov_name = st.text_input("Movie Name")
            new_mov_rating = st.number_input("Movie Rating", min_value=0, max_value=10, step=1, value=8)
            add_submit = st.form_submit_button("Create Movie")

            if add_submit:
                if new_mov_name.strip() == "":
                    st.error("Movie name cannot be empty.")
                else:
                    try:
                        res = requests.post(
                            f"{API_URL}/moviecreate",
                            json={
                                "mov_name": new_mov_name.strip(),
                                "mov_Rating": int(new_mov_rating),
                            },
                            headers=auth_headers(),
                            timeout=5,
                        )
                        if res.status_code == 200:
                            st.success("Movie created!")
                            st.json(res.json())
                        else:
                            st.error(f"Create failed ({res.status_code}): {res.text}")
                    except requests.RequestException as exc:
                        st.error(f"Cannot reach FastAPI backend: {exc}")

        st.subheader("Update Movie")
        with st.form("update_movie_form"):
            old_name = st.text_input("Current Movie Name")
            updated_name = st.text_input("New Movie Name")
            updated_rating = st.number_input("New Rating", min_value=0, max_value=10, step=1, value=8)
            upd_submit = st.form_submit_button("Update Movie")

            if upd_submit:
                if old_name.strip() == "" or updated_name.strip() == "":
                    st.error("Both current and new movie names are required.")
                else:
                    try:
                        res = requests.patch(
                            f"{API_URL}/movies/{old_name.strip()}",
                            json={
                                "name": updated_name.strip(),
                                "rating": int(updated_rating),
                            },
                            headers=auth_headers(),
                            timeout=5,
                        )
                        if res.status_code == 200:
                            st.success("Movie updated!")
                            st.json(res.json())
                        else:
                            st.error(f"Update failed ({res.status_code}): {res.text}")
                    except requests.RequestException as exc:
                        st.error(f"Cannot reach FastAPI backend: {exc}")

        st.subheader("Delete Movie")
        del_name = st.text_input("Movie Name to Delete")
        if st.button("Delete Movie"):
            if del_name.strip() == "":
                st.error("Enter a movie name to delete.")
            else:
                try:
                    res = requests.delete(
                        f"{API_URL}/movie/{del_name.strip()}",
                        headers=auth_headers(),
                        timeout=5,
                    )
                    if res.status_code == 200:
                        st.success("Movie deleted!")
                        st.json(res.json())
                    else:
                        st.error(f"Delete failed ({res.status_code}): {res.text}")
                except requests.RequestException as exc:
                    st.error(f"Cannot reach FastAPI backend: {exc}")

        st.subheader("Rental History")
        if st.button("Load Rental History"):
            try:
                res = requests.get(f"{API_URL}/rental-history", timeout=5)
                if res.status_code == 200:
                    st.json(res.json())
                else:
                    st.error(f"Error ({res.status_code}): {res.text}")
            except requests.RequestException as exc:
                st.error(f"Cannot reach FastAPI backend: {exc}")
