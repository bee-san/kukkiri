"""The coverage counts kept in a curriculum's `sentence_stats`."""

from __future__ import annotations

from kukkiri.jp import strip_html

FIELDS = {
    "with_sentence": "sentence",
    "with_sentence_audio": "sentence_audio",
    "with_expression_audio": "expression_audio",
    "with_picture": "picture",
    "with_sentence_grammar": "sentence_grammar",
}


def count_fields(curriculum: dict) -> None:
    """Recount the `sentence_stats` that tools after the sentence choice change (sentences,
    audio, pictures, grammar notes) from the cards themselves."""
    vocab = [x for x in curriculum["items"] if x["kind"] == "vocab"]
    stats = curriculum.setdefault("sentence_stats", {})
    stats["total_vocab"] = len(vocab)
    for key, field in FIELDS.items():
        stats[key] = sum(1 for x in vocab if x.get(field))
    lengths = [len(strip_html(x["sentence"])) for x in vocab if x.get("sentence")]
    stats["avg_sentence_length"] = round(sum(lengths) / len(lengths), 1) if lengths else 0.0
