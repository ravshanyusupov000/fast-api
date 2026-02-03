from fastapi import FastAPI, Depends, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from typing import List

import models
import schemas
from database import engine, get_db

app = FastAPI(title="Blog site with FastAPI")

templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="static"), name="static")
from fastapi.responses import HTMLResponse

@app.get("/", response_class=HTMLResponse)
def home(request: Request, db: Session = Depends(get_db)):
    posts = db.query(models.Post).order_by(models.Post.created_at.desc()).all()
    return templates.TemplateResponse(
        "home.html",
        {
            "request": request,
            "posts": posts
        }
    )


@app.on_event("startup")
def on_startup():
    # DB tables create (agar yo‘q bo‘lsa)
    models.Base.metadata.create_all(bind=engine)


def get_user_key(request: Request) -> str:
    user_key = request.cookies.get("user_key")
    if user_key:
        return user_key
    return f"{request.client.host}:{request.headers.get('user-agent', '')}"


@app.get("/", response_class=HTMLResponse)
def home(request: Request, db: Session = Depends(get_db)):
    posts = db.query(models.Post).order_by(models.Post.created_at.desc()).all()
    return templates.TemplateResponse("home.html", {"request": request, "posts": posts})


@app.get("/post/{post_id}", response_class=HTMLResponse)
def view_post(request: Request, post_id: int, db: Session = Depends(get_db)):
    post = db.query(models.Post).filter(models.Post.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post topilmadi")
    return templates.TemplateResponse("post.html", {"request": request, "post": post})


@app.get("/create", response_class=HTMLResponse)
def create_page(request: Request):
    return templates.TemplateResponse("create.html", {"request": request})


@app.post("/create")
def create_post(
    title: str = Form(...),
    content: str = Form(...),
    author: str = Form(...),
    db: Session = Depends(get_db)
):
    new_post = models.Post(title=title, content=content, author=author)
    db.add(new_post)
    db.commit()
    db.refresh(new_post)
    return RedirectResponse(url="/", status_code=303)


@app.post("/delete/{post_id}")
def delete_post(post_id: int, db: Session = Depends(get_db)):
    post = db.query(models.Post).filter(models.Post.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post topilmadi")

    db.delete(post)
    db.commit()
    return RedirectResponse(url="/", status_code=303)


@app.post("/like/{post_id}")
def like_post(request: Request, post_id: int, db: Session = Depends(get_db)):
    user_key = get_user_key(request)

    post = db.query(models.Post).filter(models.Post.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post topilmadi")

    existing = db.query(models.PostVote).filter(models.PostVote.post_id == post_id,models.PostVote.user_key == user_key).first()

    if existing:
        return RedirectResponse(url=f"/post/{post_id}", status_code=303)

    post.likes += 1
    db.add(models.PostVote(post_id=post_id, user_key=user_key, value=1))
    db.commit()

    response = RedirectResponse(url=f"/post/{post_id}", status_code=303)
    response.set_cookie("user_key", user_key, max_age=60 * 60 * 24 * 365)
    return response


@app.post("/dislike/{post_id}")
def dislike_post(request: Request, post_id: int, db: Session = Depends(get_db)):
    user_key = get_user_key(request)

    post = db.query(models.Post).filter(models.Post.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post topilmadi")

    existing = db.query(models.PostVote).filter(
        models.PostVote.post_id == post_id,
        models.PostVote.user_key == user_key
    ).first()

    if existing:
        return RedirectResponse(url=f"/post/{post_id}", status_code=303)

    post.dislikes += 1
    db.add(models.PostVote(post_id=post_id, user_key=user_key, value=-1))
    db.commit()

    response = RedirectResponse(url=f"/post/{post_id}", status_code=303)
    response.set_cookie("user_key", user_key, max_age=60 * 60 * 24 * 365)
    return response


@app.get("/api/posts", response_model=List[schemas.PostResponse])
def get_posts(db: Session = Depends(get_db)):
    return db.query(models.Post).all()

@app.get("/ping")
def ping():
    return {"status": "ok"}
