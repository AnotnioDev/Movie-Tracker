import db, tmdb
for movie in db.get_saved_movies():
    genres = tmdb.get_movie(movie["tmdb_id"])["genres"]
    db.save_genres(movie["tmdb_id"], genres)
    print(movie["title"], [g["name"] for g in genres])
