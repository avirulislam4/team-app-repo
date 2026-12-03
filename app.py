import os
import math
import psycopg2
from flask import Flask, request, jsonify, send_from_directory
from dotenv import load_dotenv

load_dotenv()

# The React build (frontend/dist) is served as static files from the site root.
FRONTEND_DIST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "frontend", "dist")
app = Flask(__name__, static_folder=FRONTEND_DIST, static_url_path="")

# ------------------------------------------------------------------
# Fitted v1 Model Parameters (from group7_v1_model, k=3 on 29 hires)
# ------------------------------------------------------------------
FEATURES = [
    "Asking Classmates",
    "Asking Someone You Already Know",
    "Asking Someone You've Worked With",
    "Instagram ISOs (\"In Search Of\")",
    "Word-of-mouth / Peer Recommendations",
]

# Feature means and population stds from the 29 training hires (StandardScaler)
SCALER_MEAN = [13 / 29, 18 / 29, 13 / 29, 11 / 29, 15 / 29]
SCALER_SCALE = [
    math.sqrt((13 / 29) * (16 / 29)),
    math.sqrt((18 / 29) * (11 / 29)),
    math.sqrt((13 / 29) * (16 / 29)),
    math.sqrt((11 / 29) * (18 / 29)),
    math.sqrt((15 / 29) * (14 / 29)),
]

# Fitted unscaled cluster centroids (in FEATURES order)
CENTROIDS = {
    "Segment 1": [0.0, 0.82, 0.55, 0.0, 0.0],
    "Segment 2": [0.5, 0.1, 0.0, 0.8, 0.8],
    "Segment 3": [1.0, 1.0, 0.88, 0.38, 0.88],
}

NAMES = {
    "Segment 1": "Trusted network",
    "Segment 2": "Open search",
    "Segment 3": "Scramble",
}

RECOMMENDATIONS = {
    "Segment 1": "Re-book: people they have worked with, and people those crew members recommend",
    "Segment 2": "Feed of new people who fit the role",
    "Segment 3": "Hand-picked shortlist of available, reviewed people",
}


def standardize(vec):
    return [(val - m) / s for val, m, s in zip(vec, SCALER_MEAN, SCALER_SCALE)]


def predict_segment(feature_values):
    """Assigns a producer's search-method profile to the nearest fitted centroid."""
    z_input = standardize(feature_values)
    best_seg = None
    best_dist = float("inf")

    for seg, center in CENTROIDS.items():
        z_center = standardize(center)
        dist = math.sqrt(sum((a - b) ** 2 for a, b in zip(z_input, z_center)))
        if dist < best_dist:
            best_dist = dist
            best_seg = seg

    return best_seg


def decide(feature_values):
    """Decision logic: hiring pattern -> discover page recommendation."""
    seg = predict_segment(feature_values)
    return {
        "segment": f"{seg} ({NAMES[seg]})",
        "recommendation": RECOMMENDATIONS[seg],
    }


# ------------------------------------------------------------------
# Database & Routes
# ------------------------------------------------------------------
def get_db_connection():
    return psycopg2.connect(os.getenv("DATABASE_URL"))


@app.route("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.route("/api/data")
def get_data():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT role_hired, would_hire_again FROM role_hires LIMIT 3;")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return jsonify([{"role_hired": r[0], "would_hire_again": r[1]} for r in rows])


@app.route("/api/predict", methods=["POST"])
def predict():
    data = request.get_json()
    values = [
        float(data.get("classmates", 0)),
        float(data.get("already_know", 0)),
        float(data.get("worked_before", 0)),
        float(data.get("insta_iso", 0)),
        float(data.get("peer_rec", 0)),
    ]
    return jsonify(decide(values))


if __name__ == "__main__":
    app.run(debug=True, port=5001)
