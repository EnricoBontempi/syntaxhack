"""Requisiti non ammessi: rifiutati con una spiegazione (R4)."""

from app.regole.vietati import temi_vietati

SPIEGAZIONI = {
    "it": {
        "eta": "Riguarda l'età. Indica piuttosto l'esperienza o le competenze che servono.",
        "salute": "Riguarda la salute, che non si può usare per scegliere una persona.",
        "origine": "Riguarda origine o cittadinanza. Se conta la lingua, indica il livello.",
        "famiglia": "Riguarda la vita familiare, che non si può usare per scegliere una persona.",
        "opinioni": "Riguarda opinioni, fede o orientamento, che non si possono usare.",
    },
    "en": {
        "eta": "This is about age. Describe the experience or skills you need instead.",
        "salute": "This is about health, which cannot be used to choose a person.",
        "origine": "This is about origin or citizenship. If language matters, state the level.",
        "famiglia": "This is about family life, which cannot be used to choose a person.",
        "opinioni": "This is about opinions, faith or orientation, which cannot be used.",
    },
}


def motivo_rifiuto(testo: str, lingua: str) -> str:
    """Stringa vuota se il requisito è ammesso."""
    temi = temi_vietati(testo)
    return SPIEGAZIONI.get(lingua, SPIEGAZIONI["en"])[temi[0]] if temi else ""
