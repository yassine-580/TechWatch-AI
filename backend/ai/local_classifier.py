import hashlib
import json
from pathlib import Path


class LocalArticleClassifier:

    CATEGORIES = {
        "Intelligence artificielle",
        "Cybersecurite",
        "Cloud Computing",
        "Developpement logiciel",
        "Data Science",
        "DevOps",
        "Reseaux et IoT",
        "Autre",
    }

    SUPPORTED_VERSIONS = {"v1", "v2", "v3"}

    def __init__(self, version="v3", artifacts_dir=None):

        if version not in self.SUPPORTED_VERSIONS:
            raise ValueError("Unsupported model version.")

        self.version = version

        self.artifacts_dir = (
            Path(artifacts_dir)
            if artifacts_dir is not None
            else Path(__file__).resolve().parents[2]
            / "machine_learning"
            / "artifacts"
        )

        self.model = None
        self.metadata = None

    def load(self):

        if self.model is not None:
            return

        import joblib
        import sklearn

        model_path = (
            self.artifacts_dir
            / f"techwatch_ml_{self.version}.joblib"
        )

        metadata_path = (
            self.artifacts_dir
            / f"techwatch_ml_{self.version}_metadata.json"
        )

        metadata = json.loads(
            metadata_path.read_text(encoding="utf-8")
        )

        actual_hash = hashlib.sha256(
            model_path.read_bytes()
        ).hexdigest()

        if actual_hash != metadata["model_sha256"]:
            raise ValueError("Model integrity verification failed.")

        if sklearn.__version__ != metadata["sklearn_version"]:
            raise RuntimeError("Incompatible scikit-learn version.")

        if metadata["model_version"] != self.version:
            raise ValueError("Invalid model metadata.")

        # Load only our trusted local model artifacts.
        model = joblib.load(model_path)

        if set(model.classes_) != self.CATEGORIES:
            raise ValueError("Invalid model categories.")

        self.metadata = metadata
        self.model = model

    def classify(self, title: str, content: str = "") -> dict:

        if not isinstance(title, str) or not title.strip():
            raise ValueError("Title is required.")

        if not isinstance(content, str):
            raise ValueError("Content must be a string.")

        self.load()

        text = (title.strip() + "\n" + content.strip()).strip()

        probabilities = self.model.predict_proba([text])[0]

        ranked = sorted(
            zip(self.model.classes_, probabilities),
            key=lambda item: item[1],
            reverse=True,
        )

        category, probability = ranked[0]

        return {
            "category": str(category),
            "probability": float(probability),
            "margin": float(probability - ranked[1][1]),
            "model_version": self.version,
            "classification_source": "local_ml",
            "probabilities": {
                str(label): float(score)
                for label, score in ranked
            },
        }
