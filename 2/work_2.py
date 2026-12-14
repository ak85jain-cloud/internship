import os
from datetime import UTC, datetime, timedelta

import bcrypt
import jwt
import pymysql
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel, Field
from pymysql.cursors import DictCursor

app = FastAPI()


SECRET_KEY="my secret keykkkkkkkkkkkkkkkkkkk"
ALGORITHM = "HS256"
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login_by_user")


def get_db():
    conn = pymysql.connect(
        host=os.getenv("MYSQL_HOST", "localhost"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        user=os.getenv("MYSQL_USER", "root"),
        password=os.getenv("MYSQL_PASSWORD","1040"),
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
    clearence: str
    password:str=""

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
        "sub":userWhole["username"],
        "role":userWhole["clearence"],
        "exp": datetime.now(UTC) + timedelta(minutes=30)
            }
    token = jwt.encode(payload,SECRET_KEY,algorithm=ALGORITHM)
    return token

def Get_current_user(token:str = Depends(oauth2_scheme),db=Depends(get_db))->dict:  # noqa: B008
    
    try:
        decode_data=jwt.decode(token,SECRET_KEY,algorithms=[ALGORITHM])
        username:str|None = decode_data.get("sub")
        if not username:
            raise HTTPException(status_code=401,detail="notauthorized.  4")
    except jwt.ExpiredSignatureError:
        print("token expired")
        raise HTTPException(status_code=401,detail="notauthorized.  3")
    except jwt.InvalidTokenError:
       print("Token was changed ie invalid now")
       raise HTTPException(status_code=401,detail="notauthorized.  2")
    with db.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, username, password_hash,clearence
                FROM users
                WHERE username = %s
                """,
                (username,),
            )
            found_user = cursor.fetchone()
    
    if not found_user:
            raise HTTPException(status_code=401,detail="notauthorized.   1")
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
    if current_user["clearence"]!= "ABCDEF":    #special code require for admin access
        raise HTTPException(status_code=403,detail= "UNauthorized access admin powers req")
    return current_user

@app.get("/users/{username}/rentals")
def get_user_rentals(username: str,db=Depends(get_db)):  # noqa: B008
    with db.cursor() as cursor:
        cursor.execute(
            """
            SELECT username
            FROM users
            WHERE username = %s
            """,
            (username,),
                        )
        if cursor.fetchone()==None:
                raise HTTPException(status_code=404, detail="User not found")
    with db.cursor() as cursor:
            cursor.execute( 
                        """
                        SELECT name_of_movie
                        FROM rentals
                        WHERE person_name=%s AND date_of_return IS NULL
                        ORDER BY id ASC
                        """,
                        (username,),
            )
            active_rentals= [row["name_of_movie"] for row in cursor.fetchall()]
    return{
            "username":username,
            "active titles":active_rentals
        }

@app.get("/users")
def get_users(db=Depends(get_db)):  # noqa: B008
    with db.cursor() as cursor:
        cursor.execute(
            """
            SELECT username,clearence
            FROM users
            ORDER BY id ASC
            """
        )
    return cursor.fetchall()

@app.post("/moviecreate")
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
           "movie added by":admin_user["username"]}

@app.delete("/movie/{mov_name}")
def Delete_movie(mov_name:str,admin_user=Depends(Require_admin),db=Depends(get_db)):  # noqa: B008
    try:
        with db.cursor() as cursor:
            cursor.execute("""
                                DELETE FROM movies
                                WHERE (mov_name=%s)
                                """,
                                (mov_name,),
                                )
            if cursor.rowcount==0:
                raise HTTPException(status_code=404, detail="Movie not found")
            db.commit()
    except pymysql.err.IntegrityError:
            db.rollback()
            raise HTTPException(status_code=409, detail="Movie is rented")
    cursor.execute(
            """
            DELETE FROM movies
            WHERE mov_name = %s
            """,
            (mov_name,),
        )
    db.commit()
    return{"movie Deleted":mov_name,
               "movie Deleted by":admin_user["username"]}
        
@app.patch("/movies/{mov_name}")
def Update_movie_rating(mov_name:str,updated_movie:movieupdate,admin_user=Depends(Require_admin),db=Depends(get_db)):  # noqa: B008
    try:
        with db.cursor() as cursor:
               cursor.execute(
                   """
                   UPDATE movies
                   SET mov_name = %s, mov_rating = %s
                   WHERE mov_name = %s
                   """,
                   (updated_movie.name, updated_movie.rating, mov_name),
               )
        if cursor.rowcount == 0:
                raise HTTPException(status_code=404, detail="movie not found")
        db.commit()
    except pymysql.err.IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Target movie name already exists")
    except pymysql.err.OperationalError as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Invalid movie data: {exc}")
    return {"message": "movie updated"}

   
@app.get("/rental-history", response_model=list[rental_block])
def get_rental_history(db=Depends(get_db)):  # noqa: B008
        with db.cursor() as cursor:
                   cursor.execute(
                       """
                       SELECT person_name,name_of_movie,date_of_rent,date_of_return
                       FROM rentals
                       ORDER BY id ASC
                       """,
                   )
        return cursor.fetchall()


#user can do 
@app.post("/rent")
def renting(mov_name:str,current_user: dict =Depends(Get_current_user),db=Depends(get_db)):  # noqa: B008
    renting_time = datetime.now (UTC) 
    username=current_user["username"]  
    with db.cursor() as cursor:
        cursor.execute(
                """
                SELECT mov_name, mov_status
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
                    WHERE mov_name = %s
                    """ ,
                    (mov_name,),
                            )
            cursor.execute(
                    """
                    INSERT INTO rentals(person_name,name_of_movie,date_of_rent,date_of_return)
                    VALUE(%s, %s, %s, NULL)
                    """,
                    (username,mov_name,renting_time),
                            )
            db.commit()
    return{"movie name": mov_name,
           "rented by":username,
           "rented on":renting_time}

@app.post("/return")
def returning(mov_name:str,current_user=Depends(Get_current_user),db=Depends(get_db)):  # noqa: B008
    renturning_time = datetime.now(UTC)  
    username=current_user["username"]  
    with db.cursor() as cursor:
        cursor.execute(
                    """
                    SELECT mov_name,mov_status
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
                    WHERE person_name = %s
                      AND name_of_movie = %s
                      AND date_of_return IS NULL
                    """,
                    (renturning_time, username, mov_name),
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
                        WHERE mov_name = %s
                        """,
                        (mov_name,),
                )
        db.commit()
        
        return {
                "message": "movie returned",
                "movie": mov_name,
                "returned by": username,
            }

    
# common both can do 
@app.get("/movies", response_model=list[movie])
def get_movies(db=Depends(get_db)):  # noqa: B008
    with db.cursor() as cursor:
        cursor.execute(
            """
            SELECT mov_name, mov_rating AS mov_Rating, mov_status
            FROM movies
            ORDER BY id ASC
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
@app.post("/user")
def create_user(new_user:user,db=Depends(get_db)):  # noqa: B008
    t_pass=new_user.password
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
                    new_user.clearence,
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
            "clearence": new_user.clearence,
        },
    }

@app.post("/login_by_user")
def login(credentials:OAuth2PasswordRequestForm=Depends(),db=Depends(get_db)):  # noqa: B008
    with db.cursor() as cursor:
        cursor.execute("""
            SELECT username,clearence,password_hash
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




