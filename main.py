from flask import Flask, render_template, redirect, url_for, request
from flask_bootstrap import Bootstrap5
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import Integer, String, Float
from flask_wtf import FlaskForm
from wtforms import StringField, SubmitField
from wtforms.validators import DataRequired
import requests
import os

API_KEY = os.environ.get("API_KEY")

class Base(DeclarativeBase):
    pass


app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get("SECRET_KEY")
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///movies-list.db'

db = SQLAlchemy(model_class=Base)
db.init_app(app)
Bootstrap5(app)


# CREATE DB
class Movie(db.Model):
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(250), nullable=False, unique=True)
    year: Mapped[str] = mapped_column(String(250), nullable=False)
    description: Mapped[str] = mapped_column(String(250), nullable=False)
    rating: Mapped[float] = mapped_column(Float, nullable=False)
    ranking: Mapped[int] = mapped_column(Integer, nullable=False)
    review: Mapped[str] = mapped_column(String, nullable=False)
    img_url: Mapped[str] = mapped_column(String(250), nullable=False)


# CREATE TABLE
with app.app_context():
    db.create_all()


class Form(FlaskForm):
    rating = StringField(label="Your Rating Out of 10 e.g. 7.5", validators=[DataRequired()])
    review = StringField(label="Your Review", validators=[DataRequired()])
    submit = SubmitField(label="Done")


class MovieTitle(FlaskForm):
    title = StringField(label="Movie Title")
    sumit = SubmitField(label="Add Movie")


@app.route('/')
def home():
    all_movies = db.session.execute(db.select(Movie).order_by(Movie.rating)).scalars()
    return render_template("index.html", all_movies=all_movies)


@app.route('/edit/<int:id>', methods=["POST", "GET"])
def edit(id):
    form = Form()
    if form.validate_on_submit():
        new_rating = form.rating.data
        new_review = form.review.data
        movie_to_update = db.get_or_404(Movie, id)
        movie_to_update.rating = new_rating
        movie_to_update.review = new_review
        db.session.commit()

        return redirect(url_for('home'))

    return render_template("edit.html", form=form)


@app.route('/delete/<int:id>')
def delete(id):
    movie_to_delete = db.get_or_404(Movie, id)
    db.session.delete(movie_to_delete)
    db.session.commit()

    return redirect(url_for('home'))


@app.route('/add', methods=["GET", "POST"])
def add():
    form = MovieTitle()
    if form.validate_on_submit():
        movie_title = form.title.data

        parameter = {
            'query': movie_title,
            "api_key": API_KEY,
        }

        response = requests.get('https://api.themoviedb.org/3/search/movie', params=parameter)
        response.raise_for_status()

        return render_template('select.html', list_of_movie=response.json()['results'])
    return render_template('add.html', form=form)


@app.route('/add-movie/<path:name>')
def add_movie(name):
    movie = eval(name)

    new_movie = Movie(
        title=movie['title'],
        year=movie['release_date'],
        description=movie['overview'],
        rating=round(float(movie['vote_average']),1),
        ranking="",
        review="",
        img_url="https://image.tmdb.org/t/p/w500"+movie['poster_path']
    )
    db.session.add(new_movie)
    db.session.commit()
    return redirect(url_for('home'))


if __name__ == '__main__':
    app.run(debug=True)
