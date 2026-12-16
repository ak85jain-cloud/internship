1. Project Overview and Features

    A full-stack movie rental management application built with a FastAPI REST backend, a MySQL relational database (movie_rental_db), and a Streamlit web interface (streamlitUI.py).

Core Features

    Authentication & Role-Based Access Control (RBAC): User registration with bcrypt password hashing and HS256 JWT bearer tokens (POST /token) carrying user_id and clearence (admin or nonadmin).

    Public Catalog Browsing: Anyone can browse available and rented movies along with their ratings (GET /movies).
    
    Concurrency-Safe Movie Rentals & Returns: Authenticated users can rent and return movies by mov_id. Row-level locking (SELECT ... FOR UPDATE) inside explicit database transactions prevents two users from renting the same movie simultaneously.
    
    Personal Rental History: Authenticated users can inspect their own rental timestamps (GET /users/me/rentals).
    
    Admin Dashboard & Movie CRUD: Admin users (clearence = "admin") can add, update, and delete movies, as well as view registered users. The Streamlit UI dynamically displays the Admin Dashboard tab only for logged-in admin accounts.
2. Prerequisites and Dependencies
    
    Python: 3.11+ (tested on macOS with Python 3.15 in a local .venv)
    
    Database: MySQL Server 8.0+ (managed via MySQL Workbench or MySQL Shell)

    -Python Packages
        Install the required packages inside your virtual environment:
        
        1. 
        python -m venv .venv
        source .venv/bin/activate
        pip install fastapi uvicorn python-multipart pymysql bcrypt PyJWT python-dotenv pydantic streamlit requests

3. Initialize the movie_rental_db database and tables (users, movies, rentals) in MySQL:
    The Mysql script is given in this folder itself 

    Admin account cannot be created thru the register in the front ui 
    pls use the command in the MYSQL 
        USE movie_rental_db;
        UPDATE users SET clearence = 'admin' WHERE username = '<your_admin_username>';

4. Environment Configuration
    Both work_2.py and streamlitUI.py load configuration from my_env.env in the project directory (BASE_DIR / "my_env.env").  Please create your own my_env.env file from the my_en.env.example template that is give in the folder

5. Backend and Frontend Execution Commands
    for fastapi startup (work_2.py)
        uvicorn work_2:app --reload --host 127.0.0.1 --port 8000
    for streamlit startup(streamlitUI.py)
        streamlit run streamlitUI.py
        
6.
| Method | Endpoint | Access Level | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/Register` | Public | Registers a new user with `clearence = "nonadmin"` and a `bcrypt`-hashed password. |
| `POST` | `/token` | Public | Authenticates credentials (`OAuth2PasswordRequestForm`) and returns a JWT bearer token, username, and `clearence`. |
| `GET` | `/movies` | Public | Lists all movies ordered by `mov_id`, including name, rating (`0–10`), and availability status. |
| `GET` | `/users/me/rentals` | Authenticated (`nonadmin` / `admin`) | Returns the authenticated user's rental history ordered by `date_of_rent DESC`. |
| `POST` | `/movies/{mov_id}/rent` | Authenticated (`nonadmin` / `admin`) | Locks the target movie row (`FOR UPDATE`), marks `mov_status = FALSE`, and creates an open rental record. |
| `POST` | `/movies/{mov_id}/return` | Authenticated (`nonadmin` / `admin`) | Verifies the caller holds the active rental (`date_of_return IS NULL`), records `date_of_return`, and resets `mov_status = TRUE`. |
| `GET` | `/users` | Admin (`clearence == "admin"`) | Lists all registered users (`user_id`, `username`, `clearence`). |
| `POST` | `/movies/` | Admin (`clearence == "admin"`) | Adds a new movie with initial status `TRUE` (available). |
| `PATCH` | `/movies/{mov_id}` | Admin (`clearence == "admin"`) | Updates an existing movie's name and rating (`0–10`). |
| `DELETE` | `/movie/{mov_id}` | Admin (`clearence == "admin"`) | Deletes a movie by `mov_id` (returns `409 Conflict` if referenced by rental records). |



