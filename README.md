# Intelligent JoSAA Preference Engine & Round Tracker

An end-to-end Machine Learning pipeline and counseling dashboard designed to optimize college choice-filling for India's Joint Seat Allocation Authority (JoSAA) engineering admissions.

Moving beyond static historical cutoffs, this engine uses **Random Forest ensemble variance** and **momentum-based feature engineering** to calculate true mathematical probabilities of admission, acting as a fully automated strategic counselor.

## Key Features

* ** Probabilistic Inference Engine:** Instead of binary "yes/no" classification, the engine calculates the standard deviation across 100 decision trees to measure AI uncertainty. It maps the student's rank to a Normal Distribution (Bell Curve) using Z-scores to output mathematically pure Win Probabilities.
* ** Momentum & Trend Analysis:** The data pipeline calculates year-over-year velocity, recent changes, and historical momentum to identify whether a branch is getting more competitive (Rising ↑) or relaxing (Falling ↓).
* ** Strategic Choice Builder:** Generates an actionable list of 50-80 choices, automatically categorizing them into **🟢 Safe Backups**, **⚡ Early Round Targets** (borderline matches with rising competition), and **🔭 Reach Watchlists**.
* ** Live Round Tracker:** A real-time decision engine that analyzes a student's current allotment against their target upgrade, issuing data-backed **FREEZE, FLOAT, or SLIDE** commands.
* ** One-Click Export:** Instantly download the highly-formatted, optimized choice list as a CSV for use during actual JoSAA portal entry.

## System Architecture

* **Frontend:** Streamlit (Python)
* **Backend API:** Flask (Python), Requests
* **Machine Learning:** Scikit-Learn (`RandomForestRegressor`, `LabelEncoder`), SciPy (`stats.norm.sf`), NumPy, Pandas
* **Database:** PostgreSQL, SQLAlchemy

## Local Setup & Installation

### 1. Prerequisites
* Python 3.9+
* PostgreSQL installed and running locally
* Your raw JoSAA cutoff database imported into Postgres

### 2. Clone & Install
```bash
git clone [https://github.com/YOUR_GITHUB_USERNAME/josaa-ml-predictor.git](https://github.com/YOUR_GITHUB_USERNAME/josaa-ml-predictor.git)
cd josaa-ml-predictor
python -m venv venv
source venv/bin/activate  # On Windows use: venv\Scripts\activate
pip install -r requirements.txt

3. Environment Variables (Security)
Never commit your database credentials. Create a .env file in the root directory:
DB_PASSWORD=your_postgres_password_here

4. Train the Models
Run the pipeline to engineer features, train the Random Forest model, and export the .pkl files:
python train_classifier.py 

5. Run the Application
You need two terminal windows to run the decoupled architecture.
Terminal 1 (Start the Flask API):
python api.py
Terminal 2 (Start the Streamlit UI):
streamlit run frontend.py

Roadmap
[x] Integrate Variance-based Probability Math

[ ] Build Live Round Freeze/Float Tracker

[ ] Phase 3: Integrate a Retrieval-Augmented Generation (RAG) LLM Chatbot to provide subjective counseling on campus culture, placements, and undervalued branches.

Contributing
Pull requests are welcome. For major changes, please open an issue first to discuss what you would like to change.