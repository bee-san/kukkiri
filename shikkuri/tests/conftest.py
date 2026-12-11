import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from shikkuri.corpus import Corpus, Entry  # noqa: E402


@pytest.fixture
def tiny_corpus() -> Corpus:
    """A corpus with two headwords and one NINJAL sentence, for tests that don't need the real one."""
    return Corpus(
        entries={"のに": Entry("のに", {"ninjal_bunkei"}), "ても": Entry("ても", {"ninjal_bunkei"})},
        sentences={"ninjal_bunkei": {"高いのに買った。": [["高", "たか"], ["いのに", ""], ["買", "か"], ["った。", ""]]},
                   "dojg": {"安くても買わない。": [["安くても買わない。", ""]]}},
    )


def real_corpus_path():
    p = ROOT / "data" / "corpus.json.gz"
    return p if p.exists() else None
