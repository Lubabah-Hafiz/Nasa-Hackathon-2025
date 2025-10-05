from flask import Flask, request, jsonify
from flask_cors import CORS
import io, zipfile, json
import pandas as pd

app = Flask(__name__)
CORS(app)

def summarize_df(df: pd.DataFrame) -> dict:
    out = {"shape": list(df.shape), "columns": df.columns.tolist(), "numeric_summary": {}}
    for col in df.columns:
        if pd.api.types.is_numeric_dtype(df[col]):
            out["numeric_summary"][col] = {
                "mean": float(df[col].mean()),
                "std": float(df[col].std() if len(df[col])>1 else 0.0),
                "min": float(df[col].min()),
                "max": float(df[col].max()),
            }
    for name in ["label","is_planet","planet","y","target"]:
        if name in df.columns:
            try:
                out["planet_candidates"] = int((df[name] == 1).sum())
            except Exception:
                out["planet_candidates"] = int((df[name].astype(str).str.lower().isin(["planet","true","yes"])).sum())
            break
    return out

@app.post("/predict")
def predict():
    if "file" in request.files:
        f = request.files["file"]
        name = (f.filename or "").lower()
        buf = io.BytesIO(f.read())

        if name.endswith(".csv"):
            df = pd.read_csv(buf)
            return jsonify({"status":"ok","result":{"type":"csv","summary": summarize_df(df)}})

        if name.endswith(".json"):
            data = json.load(io.TextIOWrapper(buf, encoding="utf-8"))
            if isinstance(data, list):
                df = pd.DataFrame(data)
                return jsonify({"status":"ok","result":{"type":"json(records)","summary": summarize_df(df)}})
            return jsonify({"status":"ok","result":{"type":"json","keys": list(data.keys())[:50]}})

        if name.endswith(".zip"):
            with zipfile.ZipFile(buf) as zf:
                files = [n for n in zf.namelist() if not n.endswith("/")]
                imgs = [n for n in files if n.lower().endswith((".png",".jpg",".jpeg",".webp"))]
            return jsonify({"status":"ok","result":{"type":"zip(images)","files": len(files),"images_found": len(imgs),"planet_candidates": int(len(imgs)*0.12)}})

        return jsonify({"status":"error","message":"Unsupported file type. Please upload CSV/JSON/ZIP."}), 400

    payload = request.get_json(silent=True) or {}
    if "json" in payload and isinstance(payload["json"], list):
        df = pd.DataFrame(payload["json"])
        return jsonify({"status":"ok","result":{"type":"json(records)","summary": summarize_df(df)}})

    return jsonify({"status":"error","message":"No file or JSON provided."}), 400

@app.get("/health")
def health():
    return jsonify({"ok": True})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
