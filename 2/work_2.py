import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / "my_env.env")

from datetime import UTC, datetime, timedelta

import bcrypt
import jwt
import pymysql
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel, Field
from pymysql.cursors import DictCursor

app = FastAPI()

SECRET_KEY=os.getenv("SECRET_KEY","dev-only-change-in-production")
ALGORITHM = "HS256"
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

def get_db():
    conn = pymysql.connect(
        host=os.getenv("MYSQL_HOST", "localhost"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        user=os.getenv("MYSQL_USER", "root"),
        password=os.getenv("MYSQL_PASSWORD", ""),
        database=os.getenv("MYSQL_DATABASE", "movie_rental_db"),
        cursorclass=DictCursor,
        autocommit=False,
    )
    try:
        yield conn
    finally:
        conn.close()


#all BaseClasses
class user(BaseModel):
    username: str 
    password:str =Field(min_length=8, max_length=128)


class rental_block(BaseModel):
    person_name:str
    name_of_movie: str
    date_of_rent:datetime
    date_of_return:datetime| None=None

class login_by_user(BaseModel):
    username:str
    password:str

class moviecreate(BaseModel):
    mov_name:str
    mov_Rating:int = Field(ge=0, le=10)

class movie(BaseModel):
    mov_name:str
    mov_Rating:int = Field(ge=0, le=10)
    mov_status:bool=True

class movieupdate(BaseModel):
    name: str 
    rating: int = Field(ge=0, le=10)

#token and password
def create_access_token(userWhole:dict)->str:
    payload={
        "sub":str(userWhole["user_id"]),
        "role":userWhole["clearence"],
        "exp": datetime.now(UTC) + timedelta(minutes=30)
            }
    token = jwt.encode(payload,SECRET_KEY,algorithm=ALGORITHM)
    return token

def Get_current_user(token:str = Depends(oauth2_scheme),db=Depends(get_db))->dict:  # noqa: B008
    cred_error = HTTPException(status_code=401,detail="notauthorized")
    try:
        decode_data=jwt.decode(token,SECRET_KEY,algorithms=[ALGORITHM])
        user_id:str|None = decode_data.get("sub")
        if not user_id:
            raise cred_error
    except jwt.ExpiredSignatureError:
        print("token expired")
        raise cred_error
    except jwt.InvalidTokenError:
       print("Token was changed ie invalid now")
       raise cred_error
    with db.cursor() as cursor:
            cursor.execute(
                """
                SELECT user_id, username, password_hash,clearence
                FROM users
                WHERE user_id = %s
                """,
                (user_id,),
            )
            found_user = cursor.fetchone()
    
    if not found_user:
            raise HTTPException(status_code=401,detail="notauthorized")
    return found_user
    
def hash_pw(plain_password:str)->str:
    salt = bcrypt.gensalt()
    hashed_copy = bcrypt.hashpw(plain_password.encode("utf-8"),salt)
    return hashed_copy.decode("utf-8")

def verify_pw(plain_password: str, stored_hash: str) -> bool:
    return bcrypt.checkpw(
        plain_password.encode("utf-8"),
        stored_hash.encode("utf-8"),
    )


#only admin tasks
def Require_admin(current_user = Depends(Get_current_user))-> dict:  # noqa: B008
    if current_user["clearence"]!= "admin":    #special code require for admin access
        raise HTTPException(status_code=403,detail= "UNauthorized access admin powers req")
    return current_user

# @app.get("/users/{username}/rentals")
# def get_user_rentals(current_user= Depends(Get_current_user),db=Depends(get_db)):  
#     with db.cursor() as cursor:
#         cursor.execute(
#             """
#             SELECT user_id
#             FROM users
#             WHERE user_id = %s
#             """,
#             (current_user["user_id"],),
#                         )
#         if cursor.fetchone()==None:
#                 raise HTTPException(status_code=404, detail="User not found")
#     with db.cursor() as cursor:
#             cursor.execute( 
#                         """
#                         SELECT name_of_movie
#                         FROM rentals
#                         WHERE person_id=%s AND date_of_return IS NULL
#                         ORDER BY id ASC
#                         """,
#                         (current_user["user_id"],),
#             )
#             active_rentals= [row["name_of_movie"] for row in cursor.fetchall()]
#     return{
#             "user id":current_user["user_id"],
#             "active titles":active_rentals
#         }

@app.get("/users")
def get_users(db=Depends(get_db),current_user = Depends(Require_admin)):  # noqa: B008
    with db.cursor() as cursor:
        cursor.execute(
            """
            SELECT user_id,username,clearence
            FROM users
            ORDER BY user_id ASC
            """
        )
    return cursor.fetchall()

@app.post("/movies/")
def upload_movie(new_movie:moviecreate,admin_user=Depends(Require_admin),db=Depends(get_db)):  # noqa: B008
    try:
        with db.cursor() as cursor:
            cursor.execute("""
                            INSERT INTO movies (mov_name,mov_rating,mov_status)
                            VALUES(%s,%s,TRUE)
                            """,
                            (new_movie.mov_name,new_movie.mov_Rating),
                            )
        db.commit()
    except pymysql.err.IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="already exists")
    return{"movie added":new_movie.mov_name,
           "movie added by":admin_user["username"],
           "user ID":admin_user["user_id"]}

@app.delete("/movie/{mov_id}")
def Delete_movie(mov_id: int, admin_user=Depends(Require_admin), db=Depends(get_db)):  # noqa: B008
    try:
        with db.cursor() as cursor:
            cursor.execute(
                """
                SELECT mov_name
                FROM movies
                WHERE mov_id = %s
                """,
                (mov_id,),
            )
            movie_row = cursor.fetchone()
            if not movie_row:
                raise HTTPException(status_code=404, detail="Movie not found")

            cursor.execute(
                """
                DELETE FROM movies
                WHERE mov_id = %s
                """,
                (mov_id,),
            )
        db.commit()
    except HTTPException:
        raise
    except pymysql.err.IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Movie is rented")

    return {
        "movie Deleted": movie_row["mov_name"],
        "movie id": mov_id,
        "movie Deleted by": admin_user["username"],
    }

        
@app.patch("/movies/{mov_id}")
def Update_movie_rating(mov_id:int,updated_movie:movieupdate,admin_user=Depends(Require_admin),db=Depends(get_db)):  # noqa: B008
    try:
        with db.cursor() as cursor:
               cursor.execute(
                   """
                   UPDATE movies
                   SET mov_name = %s, mov_rating = %s
                   WHERE mov_id = %s
                   """,
                   (updated_movie.name, updated_movie.rating,mov_id),
               )
        if cursor.rowcount == 0:
                db.rollback()
                raise HTTPException(status_code=404, detail="movie not found")
        db.commit()
    except pymysql.err.IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Target movie name already exists")
    except pymysql.err.OperationalError as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Invalid movie data: {exc}")
    return {"movie id":mov_id,
            "message": " updated"}

   
@app.get("/users/me/rentals", response_model=list[rental_block])
def get_rental_history(db=Depends(get_db),user=Depends(Get_current_user)):  # noqa: B008
        with db.cursor() as cursor:
                   cursor.execute(
                       """
                       SELECT person_id,person_name,name_of_movie,date_of_rent,date_of_return
                       FROM rentals
                       WHERE person_id =%s
                       ORDER BY date_of_rent DESC
                       """,
                       (user["user_id"],)
                   )
        return cursor.fetchall()


#user can do 
@app.post("/movies/{mov_name}/rent")
def renting(mov_name:str,current_user: dict =Depends(Get_current_user),db=Depends(get_db)):  # noqa: B008
    renting_time = datetime.now (UTC) 
    with db.cursor() as cursor:
        cursor.execute(
                """
                SELECT mov_id,mov_name, mov_status
                FROM movies
                WHERE mov_name = %s
                FOR UPDATE
                """,
                (mov_name,),
                        )
        current_movie = cursor.fetchone()
        if not current_movie:
            db.rollback()
            raise HTTPException(status_code=404, detail="movie not found")
        if not bool (current_movie["mov_status"]):
            db.rollback()
            raise HTTPException(status_code=422,
                            detail="movie already rented by other")
    with db.cursor() as cursor:
            cursor.execute(
                    """
                    UPDATE movies
                    SET mov_status = FALSE
                    WHERE mov_id = %s
                    """ ,
                    (current_movie["mov_id"],),
                            )
            cursor.execute(
                    """
                    INSERT INTO rentals(person_id,person_name,name_of_movie,date_of_rent,date_of_return,mov_issued_id)
                    VALUE(%s,%s, %s, %s, NULL,%s)
                    """,
                    (current_user["user_id"],current_user["username"],current_movie["mov_name"],renting_time,current_movie["mov_id"]),
                            )
            db.commit()
    return{"movie name":current_movie["mov_name"],
           "rented by":current_user["username"],
           "rented on":renting_time}

@app.post("/movies/{mov_name}/return")
def returning(mov_name:str,current_user=Depends(Get_current_user),db=Depends(get_db)):  # noqa: B008
    renturning_time = datetime.now(UTC)  
    with db.cursor() as cursor:
        cursor.execute(
                    """
                    SELECT mov_id,mov_name,mov_status
                    FROM movies
                    WHERE mov_name = %s
                    FOR UPDATE
                    """,
                    (mov_name,),
                            )
        current_movie = cursor.fetchone()
        if not current_movie:
                db.rollback()
                raise HTTPException(status_code=404, detail="movie not found")
        if bool (current_movie["mov_status"]):
                db.rollback()
                raise HTTPException(status_code=422,
                                detail="movie not rented by user")
        cursor.execute(
                    """
                    UPDATE rentals
                    SET date_of_return = %s
                    WHERE person_id = %s
                    AND name_of_movie = %s
                    AND date_of_return IS NULL
                    """,
                    (renturning_time,current_user["user_id"], current_movie["mov_name"]),
                )
        if cursor.rowcount == 0:
            db.rollback()
            raise HTTPException(
                status_code=422,
                detail="movie not rented by user",
            )
        with db.cursor() as cursor:
                cursor.execute(
                        """
                        UPDATE movies
                        SET mov_status = TRUE
                        WHERE mov_id = %s
                        """,
                        (current_movie["mov_id"],),
                )
        db.commit()
        
        return {
                "message": "movie returned",
                "movie": mov_name,
                "returned by": current_user["username"],
            }

    
# common both can do 
@app.get("/movies", response_model=list[movie])
def get_movies(db=Depends(get_db)):  # noqa: B008
    with db.cursor() as cursor:
        cursor.execute(
            """
            SELECT mov_name, mov_rating AS mov_Rating, mov_status
            FROM movies
            ORDER BY mov_id ASC
            """
        )
        rows = cursor.fetchall()
    return [
        movie(
            mov_name=r["mov_name"],
            mov_Rating=r["mov_Rating"],
            mov_status=bool(r["mov_status"]),
        )
        for r in rows
    ]


#user creation and loginby that user 
@app.post("/Register")
def create_user(new_user:user,db=Depends(get_db)):  # noqa: B008
    t_pass=new_user.password
    default_clearence = "nonadmin"
    new_user.password=hash_pw(t_pass)   
    try:
        with db.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO users (username, clearence, password_hash)
                VALUES (%s, %s, %s)
                """,
                (
                    new_user.username,
                    default_clearence,
                    new_user.password,
                ),
            )
            db.commit()
    except pymysql.err.IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Username already exists")

    return {
        "message": "user created",
        "user": {
            "username": new_user.username,
            "clearence": default_clearence,
        },
    }

@app.post("/token")
def login(credentials:OAuth2PasswordRequestForm=Depends(),db=Depends(get_db)):  # noqa: B008
    with db.cursor() as cursor:
        cursor.execute("""
            SELECT user_id,username,clearence,password_hash
            FROM users
            WHERE username=%s
            """,
            (credentials.username,),
        )
        found_user=cursor.fetchone()
    if found_user is None:
            raise HTTPException(status_code=400,detail="bad request")
    if not verify_pw(credentials.password,found_user["password_hash"]):
        raise HTTPException(status_code=401,detail="unauthorized")
    access_T= create_access_token(found_user)
    return {
    "access_token": access_T,
    "token_type": "bearer",
    "message": "Login done",
    "user": found_user["username"],
}