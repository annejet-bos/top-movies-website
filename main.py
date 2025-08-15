from flask import Flask, render_template, redirect, url_for, request
from flask_bootstrap import Bootstrap5
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import Integer, String, Float
from flask_wtf import FlaskForm
from wtforms import StringField, SubmitField, FloatField
from wtforms.validators import DataRequired
import requests

API_TOKEN = "eyJhbGciOiJIUzI1NiJ9.eyJhdWQiOiJlZjdkMDEyYjRmYzhkN2UyOGExZDRmMTk2ZTc5Y2MyNiIsIm5iZiI6MTc1NDY0MjQ2MC4yNTIsInN1YiI6IjY4OTViODFjYTA0NDQwZGU4ZDI4YThjYyIsInNjb3BlcyI6WyJhcGlfcmVhZCJdLCJ2ZXJzaW9uIjoxfQ.BMvOTaLOfKlmvl9uVxroXwiVKiHeVtiK9P7l3zdAbwM"
API_KEY = "ef7d012b4fc8d7e28a1d4f196e79cc26"

API_URL = "https://api.themoviedb.org/3/search/movie"
headers =  {
    "accept": "application/json",
    "Authorization": "Bearer eyJhbGciOiJIUzI1NiJ9.eyJhdWQiOiJlZjdkMDEyYjRmYzhkN2UyOGExZDRmMTk2ZTc5Y2MyNiIsIm5iZiI6MTc1NDY0MjQ2MC4yNTIsInN1YiI6IjY4OTViODFjYTA0NDQwZGU4ZDI4YThjYyIsInNjb3BlcyI6WyJhcGlfcmVhZCJdLCJ2ZXJzaW9uIjoxfQ.BMvOTaLOfKlmvl9uVxroXwiVKiHeVtiK9P7l3zdAbwM"
}



app = Flask(__name__)
app.config['SECRET_KEY'] = '8BYkEfBA6O6donzWlSihBXox7C0sKR6b'
Bootstrap5(app)

# CREATE DB
class Base(DeclarativeBase):
    pass

app.config['SQLALCHEMY_DATABASE_URI'] = "sqlite:///movies.db"

# Create the extension
db = SQLAlchemy(model_class=Base)

# Initialise the app with the extension
db.init_app(app)


# CREATE TABLE
class Movie(db.Model):
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(250), unique=True, nullable=False)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    description: Mapped[str] = mapped_column(String(500), nullable=False)
    rating: Mapped[float] = mapped_column(Float, nullable=True)
    ranking: Mapped[int] = mapped_column(Integer, nullable=True)
    review: Mapped[str] = mapped_column(String(250), nullable=True)
    img_url: Mapped[str] = mapped_column(String(250), nullable=True)

with app.app_context():
    db.create_all()


class RateMovieForm(FlaskForm):
    rating = FloatField('Your rating out of 10 e.g. 7.5', validators=[DataRequired()])
    review = StringField('Your review', validators=[DataRequired()])
    done = SubmitField('Done')


class AddMovieForm(FlaskForm):
    title = StringField('Movie Title', validators=[DataRequired()])
    add = SubmitField('Add Movie')


@app.route("/")
def home():
    result = db.session.execute(db.select(Movie).order_by(Movie.rating.desc()))
    all_movies = result.scalars().all()
    rank = 1
    for movie in all_movies:
        movie.ranking = rank
        rank += 1
        db.session.commit()
    all_movies = db.session.execute(db.select(Movie).order_by(Movie.ranking.desc())).scalars()
    return render_template("index.html", movies = all_movies)

@app.route('/edit', methods=['GET', 'POST'])
def edit():
    form = RateMovieForm()
    movie_id = request.args.get('id')
    movie_to_update = db.get_or_404(Movie, movie_id)

    if form.validate_on_submit():
        movie_to_update.rating = float(form.rating.data)
        movie_to_update.review = form.review.data
        db.session.commit()
        return redirect(url_for('home'))
    return render_template('edit.html', form=form, movie=movie_to_update)


@app.route('/delete')
def delete():
    movie_id = request.args.get('id')
    movie_to_delete = db.get_or_404(Movie, movie_id)

    db.session.delete(movie_to_delete)
    db.session.commit()
    return redirect(url_for('home'))


@app.route('/add', methods=['GET', 'POST'])
def add():
    form = AddMovieForm()

    if form.validate_on_submit():
        movie_to_find = form.title.data
        params = {
            'query': movie_to_find
        }
        response = requests.get(API_URL, params=params, headers=headers)
        results = response.json()['results']

        return render_template('select.html', results = results)
    return render_template('add.html', form=form)


@app.route('/find')
def find():
    movie_id = request.args.get('id')

    if movie_id:
        DETAILS_URL = f"https://api.themoviedb.org/3/movie/{movie_id}?language=en-US"

        response = requests.get(DETAILS_URL, headers=headers)
        results = response.json()
        new_movie = Movie(
            title = results['title'],
            img_url = f"https://image.tmdb.org/t/p/original{results['poster_path']}",
            year = results['release_date'].split('-')[0],
            description = results['overview'],
        )
        db.session.add(new_movie)
        db.session.commit()
        return redirect(url_for('edit', id=new_movie.id))

if __name__ == '__main__':
    app.run(debug=True)
