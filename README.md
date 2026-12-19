# SpaceX Falcon 9 landing success prediction
Edson Gomes Jr. | IBM Applied Data Science Capstone

## Reproduce locally
Use Python 3.12. Create an environment and install requirements:
```
python -m pip install -r requirements.txt
python collect.py
python analysis.py
python dashboard.py
```
Open http://127.0.0.1:8050 for the Dash app. The Folium map is results/launch_map.html; open it in a browser with network access for basemap tiles and CDN scripts. The two Plotly HTML exports are self-contained. The notebook Capstone_Reproduction.ipynb executes collection and analysis, displays computed tables and charts. Run it from the project root. The final presentation is maintained separately.

## Scope and interpretation
- Frozen IBM API response was fetched and normalized; linked records were supplied via IBM's historical prepared dataset (the live API ID enrichment was not rerun).
- Wikipedia table extraction was run on the retrieved page. The SQL lab uses the separate historical IBM SQL CSV, not the current wiki revision.
- EDA/ML: 90 launches, 83 encoded features. 60 successful landings; Class 0 groups failure with no attempt.
- SQL: 101 records, mission outcomes differ from landing outcomes.
- Folium/Dash: 56 records. Coordinate previews and static plots in the PDF are generated from the data, not screenshots of the UI. Actual interactive map and app are included. Distance is pad-to-pad; no verified coast/rail/highway proximity was calculated.
- Models trained using random_state=2 holdout, CV with seed 42; scaling inside the pipeline. Best CV accuracy KNN, test accuracy 83.3% for all four models. Accuracy is illustrative and not validated for real-world operational forecasting; future-feature leakage and temporal drift require additional review.
- Source data are downloaded directly from the official IBM sources and Wikipedia. No raw source datasets are redistributed here.
- The notebook preserves the actual calculated outputs; rerunning uses the current Wikipedia page for the scraping demonstration.

## Results
The 90-record EDA/modeling cohort includes 60 successful landings (66.7%). The 18-record test sample produced 83.3% accuracy for all four classifiers. KNN achieved the highest cross-validation accuracy, 84.8%.

## Repository contents
- `collect.py`: download IBM course datasets and extract Wikipedia table rows
- `analysis.py`: wrangling, EDA, SQL, mapping and model training
- `dashboard.py`: interactive Dash app
- `queries.sql`: SQL task queries
- `Capstone_Reproduction.ipynb`: executed analysis notebook
- `results/`: generated locally by `analysis.py`; charts and model metrics are also embedded in the notebook
- `SOURCES.md`: data provenance
