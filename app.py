import streamlit as st
import pickle
import pandas as pd
import requests
import os

# ---------------------------------
# PAGE CONFIG
# ---------------------------------
st.set_page_config(page_title="Movie Recommender", layout="wide")
st.title("🎬 Movie Recommendation System")

# ---------------------------------
# LOAD DATA
# ---------------------------------
movies_dict = pickle.load(open('movies.pkl','rb'))
movies = pd.DataFrame(movies_dict)

similarity = pickle.load(open('similarity.pkl','rb'))

# ---------------------------------
# TMDB API KEY
# ---------------------------------
def load_tmdb_api_key():
    key = os.getenv("TMDB_API_KEY")
    if key:
        return key.strip()

    try:
        secret_key = st.secrets.get("TMDB_API_KEY")
        if secret_key:
            return str(secret_key).strip()
    except Exception:
        pass

    env_path = ".env"
    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as env_file:
            for line in env_file:
                raw = line.strip()
                if not raw or raw.startswith("#") or "=" not in raw:
                    continue
                var_name, var_value = raw.split("=", 1)
                if var_name.strip() == "TMDB_API_KEY":
                    return var_value.strip().strip('"').strip("'")

    return None


TMDB_API_KEY = load_tmdb_api_key()

# ---------------------------------
# FETCH POSTER FUNCTION
# ---------------------------------
@st.cache_data
def fetch_poster(movie_id):
    if not TMDB_API_KEY:
        return None

    max_retries = 2
    timeout = 15
    
    for attempt in range(max_retries):
        try:
            url = f"https://api.themoviedb.org/3/movie/{movie_id}?api_key={TMDB_API_KEY}"
            response = requests.get(url, timeout=timeout)

            if response.status_code == 200:
                data = response.json()
                poster_path = data.get('poster_path')

                if poster_path:
                    return f"https://image.tmdb.org/t/p/w500{poster_path}"
                else:
                    return None
            else:
                return None

        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError):
            if attempt == max_retries - 1:
                return None
            continue
        except Exception:
            return None
    
    return None


# ---------------------------------
# RECOMMEND FUNCTION
# ---------------------------------
def recommend(movie):
    movie_index = movies[movies['title'] == movie].index[0]
    distances = similarity[movie_index]

    movies_list = sorted(
        list(enumerate(distances)),
        reverse=True,
        key=lambda x: x[1]
    )

    recommended_movies = []
    recommended_posters = []

    for i in movies_list[1:51]:
        # 🔥 IMPORTANT FIX HERE
        movie_id = movies.iloc[i[0]]['id']   # <-- use 'id' NOT 'movie_id'
        poster = fetch_poster(movie_id)

        if poster:  # Skip movies without posters
            recommended_movies.append(movies.iloc[i[0]]['title'])
            recommended_posters.append(poster)

        if len(recommended_movies) == 5:
            break

    return recommended_movies, recommended_posters


# ---------------------------------
# UI DROPDOWN
# ---------------------------------
selected_movie = st.selectbox(
    "Select a movie",
    movies['title'].values,
    key="movie_selector",
    help="Choose a movie to get recommendations"
)

# ---------------------------------
# BUTTON
# ---------------------------------
if st.button("Recommend", key="recommend_button", help="Click to get movie recommendations"):
    if not TMDB_API_KEY:
        st.error("TMDB API key not found. Set TMDB_API_KEY in environment or Streamlit secrets.")
        st.stop()
    
    with st.spinner("Finding recommendations..."):
        names, posters = recommend(selected_movie)

    if names:
        cols = st.columns(len(names))

        for col, name, poster in zip(cols, names, posters):
            with col:
                st.text(name)
                if poster:
                    st.image(poster, use_container_width=True)
                else:
                    st.info("🎬")
    else:
        st.warning("No recommendations found. Try a different movie.")