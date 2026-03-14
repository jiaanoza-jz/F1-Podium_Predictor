# F1 Podium Predictor 🏎️

This project is a machine learning model that analyzes historical Formula 1 data to predict the probability of a driver finishing on the podium (Top 3) in a given race.

---

## 🚀 Live Demo

The application is deployed on Render and is fully interactive.

*[Check out the live app here!👈](https://f1-podium-predictor-app-32kp.onrender.com/)*

---

## 🎯 Project Objective

Formula1 race outcomes are notoriously difficult to predict, with complex variables like driver skill, car performance, grid position, and real-time strategy all interacting.

The goal of this project was to build and validate a reliable model that can quantify a driver's true chance of success for a specific race, providing a useful tool for fans, fantasy leagues, and analysts.

---

## 💡 Methodology & Key Decisions

This project wasn't just about fitting a model; it was about making key decisions to build a robust and accurate predictor.

### 1. Smart Feature Engineering
This was the most critical step. Instead of just using static data like `grid` position, we engineered new features to give the model "wisdom" about a driver's and team's recent performance.

The key predictive features include:
* `grid`: The driver's starting position.
* `last_season_driver_pct`: The driver's podium % from the entire previous year.
* `last_season_constructor_pct`: The team's podium % from the entire previous year.
* `this_season_driver_pct`: A rolling average of the driver's podiums so far this season (a "hot streak" metric).
* `this_season_constructor_pct`: A rolling average of the team's podiums so far this season.

### 2. Solving the Right Problem (A/B Test)
* **Failed Experiment:** We first tried a multi-class classifier to predict the *exact* position (P1, P2, P3, etc.). This model performed poorly (48% accuracy) as it was too complex.
* **Successful Pivot:** We pivoted to a **Binary Classifier (Random Forest)** to predict a Yes/No outcome: "Will this driver get a podium?". This was far more stable and accurate.

### 3. Handling Imbalanced Data
The dataset is naturally imbalanced (far more non-podiums than podiums). We solved this by setting the `class_weight='balanced'` parameter in our Random Forest model. This forces the model to pay extra attention to the rare "Podium" cases, which dramatically improved our Recall score.

### 4. Robust Time-Series Validation
You cannot use a simple `train_test_split` on time-series data. We used a strict chronological split to prevent the model from "seeing the future".
* **Training Set:** All data from 1983 - 2017.
* **Test Set:** All unseen data from 2018 - 2024.

---

## 📊 Model Performance

The final model was evaluated on the 2018-2024 test set.

| Metric | Score | Why it Matters |
| :--- | :--- | :--- |
| **AUC-ROC** | **92.43%** | Our primary score. Shows the model is excellent at distinguishing between a podium finisher and a non-podium finisher. |
| **Podium (1) Recall** | **86%** | Our most relevant *business metric*. This means **our model successfully found 86% of all actual podium finishers** in the test data. |
| **Accuracy** | **86%** | The overall percentage of correct predictions. |

---

## 🛠️ Tech Stack

* **Dataset:** Kaggle's "Formula 1 World Championship (1950-2024)" Dataset
* **Backend & Model:** Python, Pandas, Scikit-learn, NumPy, Uvicorn, FastAPI
* **Frontend & API:** React, JavaScript (JSX), Tailwind CSS, Chart.js, Axios
* **Deployment:** Render

---

## 🔮 Future Scope

This model provides a strong foundation. Future improvements could include:
* **Integrate Live Data:** Adding real-time weather (Wet/Dry) and track evolution data, which is a major factor not currently in the model.
* **Full Automation:** Replacing the static CSVs by connecting the model to a live F1 API to automatically pull the latest qualifying results and driver stats.
