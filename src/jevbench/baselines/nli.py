"""NLI faithfulness baselines for A5.

- `DeBERTaNLI`: a general entailment model (DeBERTa-v3 fine-tuned on MNLI/ANLI). The
  entailment probability is p(supported).
- `HHEMScorer`: Vectara's HHEM-2.1-Open, a model trained specifically for hallucination
  detection. Its score is already p(consistent). It is the task-specific reference and
  its cost is reported as GPU time, not API spend.
"""

import math

import torch

DEBERTA_MODEL = "MoritzLaurer/DeBERTa-v3-large-mnli-fever-anli-ling-wanli"
HHEM_MODEL = "vectara/hallucination_evaluation_model"
ENTAILMENT_INDEX = 0  # label order for the DeBERTa MNLI head: entailment, neutral, contradiction


def _device() -> torch.device:
    if torch.backends.mps.is_available():
        return torch.device("mps")
    if torch.cuda.is_available():
        return torch.device("cuda")
    return torch.device("cpu")


class DeBERTaNLI:
    def __init__(self, model_name: str = DEBERTA_MODEL) -> None:
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        self.device = _device()
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        self.model = AutoModelForSequenceClassification.from_pretrained(model_name).to(self.device).eval()

    def support_probability(self, premise: str, hypothesis: str) -> float:
        inputs = self.tokenizer(premise, hypothesis, return_tensors="pt", truncation=True,
                                max_length=512).to(self.device)
        with torch.no_grad():
            logits = self.model(**inputs).logits[0]
        probs = torch.softmax(logits, dim=-1)
        return float(probs[ENTAILMENT_INDEX])


class HHEMScorer:
    def __init__(self, model_name: str = HHEM_MODEL) -> None:
        from transformers import AutoModelForSequenceClassification

        self.device = _device()
        self.model = AutoModelForSequenceClassification.from_pretrained(
            model_name, trust_remote_code=True
        ).to(self.device).eval()

    def support_probability(self, premise: str, hypothesis: str) -> float:
        with torch.no_grad():
            score = self.model.predict([(premise, hypothesis)])
        value = float(score[0] if hasattr(score, "__getitem__") else score)
        return 1.0 / (1.0 + math.exp(-value)) if not 0.0 <= value <= 1.0 else value
