import streamlit as st

st.title("Hello, Streamlit!")
st.write("This is my first web app in pure Python.")

name = st.text_input("What is your name?")

if name:
    st.success(f"Welcome, {name}!")
