from flask import Flask, request, jsonify, render_template

app = Flask(__name__)

# Mock recommendation function
def recommend_movies(favorite_movie):
    return [
        {"title": "Inception", "poster": "poster1.jpg", "genre": "Sci-Fi"},
        {"title": "Interstellar", "poster": "poster2.jpg", "genre": "Sci-Fi"},
    ]

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/recommend", methods=["POST"])
def recommend():
    data = request.json
    favorite_movie = data.get("favoriteMovie")
    recommendations = recommend_movies(favorite_movie)
    return jsonify(recommendations)

if __name__ == "__main__":
    app.run(debug=True)
