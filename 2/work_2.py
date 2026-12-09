from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()


#template for creating users
class user(BaseModel):
    username: str 
    clearence: str 
    Email:str = "nil"
    phone_no:int= 0 
    password:str=""


users = []


user_rentals: dict[str, list[str]] = {}


#get list of movies
@app.get("/movies")
def get_movies():
    return movies


#get list of rentals 
@app.get("/users/{username}/rentals")
def get_user_rentals(username: str):
  if username not in user_rentals:
    raise HTTPException(status_code=404, detail="User not found")
  return {
      "username": username,
      "rented_movies": user_rentals[username],
  }


#to create users
@app.post("/user")
def create_user(new_user:user):
    users.append(new_user)
    user_rentals[new_user.username]=[]
    return{"message":"user created",
           "user":new_user}


#for getting a list of users
@app.get("/users")
def get_users():
    return users


#login for users
class login_by_user(BaseModel):
    username:str
    password:str


#post for user login
@app.post("/login_by_user")
def login(user:login_by_user):
    found_user = None
    for x in users:
        if x.username == user.username:
            found_user = x 
            break
    if found_user==None:
            raise HTTPException(status_code=400,detail="bad request")
    if found_user.password!=user.password:
        raise HTTPException(status_code=401,detail = "Incorrect password")
    return{"message":"Login done",
           "user:":user.username}


#movi template
class movie(BaseModel):
    mov_name:str
    mov_Rating:int


#list of movies
movies=[]


#admin acess code
def Require_admin(username:str)->None:
    found_user = None
    for x in users:
        if x.username == username:
            found_user = x 
            break
    if found_user==None:
        raise HTTPException(status_code=400,detail="bad request")
    if found_user.clearence != "admin":
        raise HTTPException(status_code=404,detail= "UNauthorized access admin powers req")


#admin powers delete add update read

    #to upload movies
@app.post("/movie")
def upload_movie(new_movie:movie,username:str):
    Require_admin(username)
    movies.append(new_movie)
    return{"movie added":new_movie,}


    #to delete movies 
@app.delete("/movie/{mov_name}")
def Delete_movie(mov_name:str,username:str):
    Require_admin(username)

    for m in movies:
        if m.mov_name == mov_name:
            movies.remove(m)
            return {"message": "movie deleted", "mov_name": mov_name}
        
    raise HTTPException(status_code=404, detail="Movie not found")
        


    #class for movie update
class movieupdate(BaseModel):
    name: str | None = None
    rating: int | None = None


    #to update movie rating
@app.patch("/movies/{mov_name}")
def Update_movie_rating(mov_name:str,updated_Rating:movieupdate,username:str):
    Require_admin(username)
    current_movie = None
    for m in movies:
        if m.mov_name == mov_name:
            current_movie = m
            break
    if current_movie == None:
        raise HTTPException(status_code=404,detail="movie not found")
            
    new_rate= updated_Rating.model_dump(exclude_unset=True) 
    current_movie.mov_Rating=new_rate["rating"]
    return{"message":"movie updated"}

#user module
    #renting 
@app.post("/rent")
def renting(username:str,mov_name:str):
    curr_user= None
    for x in users:
        if x.username==username:
            curr_user= x
            break
    if curr_user==None:
        raise HTTPException(status_code=404,detail="user not found")
    current_movie =None
    for x in movies:
        if x.mov_name==mov_name:
            current_movie= x
            break
    if current_movie==None:
        raise HTTPException(status_code=404,detail="movie not found")
    user_rentals[curr_user.username].append(mov_name)
    return{
            "movie":mov_name,
            "rented by":curr_user.username
        }






@app.post("/return")
def returning(username:str,mov_name:str):
    curr_user= None
    for x in users:
        if x.username==username:
            curr_user= x
            break
    if curr_user==None:
        raise HTTPException(status_code=404,detail="user not found")
    if mov_name not in user_rentals[curr_user.username]:
        raise HTTPException(status_code=400,detail="bad request")
    user_rentals[curr_user.username].remove(mov_name)
    return{"message":"movie returned",
            "movie":mov_name,
            "returned by":curr_user.username
        }




