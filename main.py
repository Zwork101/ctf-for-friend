from flask import Flask, abort, flash, redirect, render_template, request, session, url_for
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from itsdangerous.serializer import Serializer
from urllib.parse import quote, unquote

from db import Base, Flag, User

app = Flask(__name__)
engine = create_engine("sqlite:///my.db")

TOKEN = "MY SUPER EPIC ANDCOOL SECRET KEYEEYEYEY"
signer = Serializer(TOKEN)

def verify(endpoint: str) -> str:
    return signer.dumps(endpoint)

def check(signed_end: str) -> bool:
    path = request.environ["RAW_URI"].split("?")[0]
    print(request.path)
    print(request.environ)
    print(signer.loads(signed_end), path)
    return signer.loads(signed_end) == path

@app.route("/flags/<username>", methods=["POST"])
def new_flag(username: str):
    signed = request.args.get("verify")
    if not signed or not check(signed):
        return abort(403)

    header = request.form.get("header")
    content = request.form.get("content")

    if not header or not content:
        return abort(400)

    with Session(engine) as db_session:
        user = db_session.scalar(select(User).where(User.username == username))
        if user is None:
            return abort(404)

        flag = Flag(
            header=header,
            content=content,
            user_creator=user.id
        )
        db_session.add(flag)
        db_session.commit()

    return redirect(f"/users/{username}?verify={verify(f"/users/{username}")}")

@app.route("/users/<username>/<flag>")
def flag(username: str, flag: str):
    signed = request.args.get("verify")
    if not signed or not check(signed):
        return abort(403)

    with Session(engine) as db_session:
        flag = db_session.scalar(select(Flag).where(Flag.id == flag))

        if not flag:
            return abort(404)
        return flag.content


@app.route("/users/<username>")
def profile(username: str) -> str:
    signed = request.args.get("verify")
    print(signed)
    if not signed or not check(signed):
        return abort(403)

    with Session(engine) as db_session:
        user = db_session.scalar(
            select(User).where(User.username == username)
        )
        
        return render_template("flags.html", user=user, flags = user.flags, verify=verify)

@app.route("/login", methods=["POST"])
def login_user():
    username = request.form.get("username")
    password = request.form.get("password")
    if not username or not password:
        flash("Please enter a username and password")
        return redirect(
            url_for("index")
        )
    
    with Session(engine) as db_session:
        user = db_session.scalar(
            select(User).where(User.username == username)
        )
        if user is None:
            flash("Unable to find that user.")
            return redirect(
                url_for("index")
            )
        elif user.password != password:
            flash("Invalid password.")
            return redirect(
                url_for("index")
            )

    print(verify(f"/users/{username}"))
    return redirect(f"/users/{username}?verify={quote(verify(f"/users/{username}"))}")

@app.route("/create", methods=["POST"])
def create_user():
    username = request.form.get("username")
    password = request.form.get("password")

    if not username or not password:
        flash("Please enter a username and password")
        return redirect(
            url_for("index")
        )

    if "password" in password.lower():
        flash("Sorry, that password is already taken.")
        return redirect(
            url_for("index")
        )

    if "." in username or "/" in username:
        flash("Username contains invalid characters.")
        return redirect(
            url_for("index")
        )
    
    with Session(engine) as db_session:
        existing = db_session.scalar(
            select(User).where(User.username == username)
        )
        print(existing)
        if existing:
            flash("That username is already taken.")
            return redirect(
                url_for("index")
            )
        db_session.add(
            User(
                username=username,
                password=password
            )
        )
        db_session.commit()

    return redirect(f"/users/{username}?verify={verify(f"/users/{username}")}")


@app.route("/")
def index():
    with Session(engine) as db_session:
        users = db_session.scalars(select(User)).all()

        return render_template("index.html", users=users)

app.config["SECRET_KEY"] = TOKEN

if __name__ == "__main__":
    Base.metadata.create_all(engine)
    app.run("0.0.0.0", 8080)
