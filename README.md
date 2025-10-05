# A World Away – Complete Project (Working)

## Assets to add
- assets/videos/intro_video.mp4
- assets/videos/training_video.mp4
- assets/images/background.png

## Run backend
```
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py  # http://localhost:5000
```

## Frontend
Open index.html in a live server / preview.

## Flow
- Begin Journey → plays intro video → when ends → Main Menu
- See Training → plays training video → back on end or Back button
- Test Data → upload CSV/JSON/ZIP or paste JSON → spinner → shows summary from /predict
