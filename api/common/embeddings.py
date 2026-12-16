import hashlib
import logging
import math
import random
import threading
from typing import TYPE_CHECKING

from common.config import settings
from common.exceptions import InternalServerError

if TYPE_CHECKING:
    from sentence_transformers import SentenceTransformer

log = logging.getLogger(__name__)

_model: SentenceTransformer | None = None
_model_lock = threading.Lock()


def _get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        with _model_lock:
            if _model is None:
                # Imported lazily: torch is heavy and only needed when embedding
                from sentence_transformers import SentenceTransformer

                log.info("Loading embedding model %s", settings.embedding_model_name)
                try:
                    _model = SentenceTransformer(
                        settings.embedding_model_name,
                        truncate_dim=settings.embedding_dimensions,
                    )
                except Exception as exc:
                    log.exception(
                        "Failed to load embedding model %s",
                        settings.embedding_model_name,
                    )
                    raise InternalServerError(
                        f"Could not load the embedding model "
                        f"'{settings.embedding_model_name}'. It may have failed to "
                        "download (check network access to the model hub, or "
                        "pre-download it into the local cache) or the model name "
                        "may be invalid."
                    ) from exc
    return _model


def _mock_embedding(text: str) -> list[float]:
    """A unit vector seeded from the text: the same text always gets the same
    vector, so a semantic search for an exact name still finds it."""
    seed = int.from_bytes(hashlib.sha256(text.encode("utf-8")).digest()[:8], "big")
    rng = random.Random(seed)
    vector = [rng.gauss(0.0, 1.0) for _ in range(settings.embedding_dimensions)]
    norm = math.sqrt(sum(x * x for x in vector))
    return [x / norm for x in vector]


def embed_text(text: str) -> list[float]:
    """Embed a single string with the configured sentence-transformers model."""
    if settings.embedding_mock:
        return _mock_embedding(text)
    vector = _get_model().encode(text, convert_to_numpy=True, show_progress_bar=False)
    return [float(x) for x in vector]


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Embed many strings at once, which is much faster than calling embed_text in a loop."""
    if settings.embedding_mock:
        return [_mock_embedding(text) for text in texts]
    vectors = _get_model().encode(texts, convert_to_numpy=True, show_progress_bar=False)
    return [[float(x) for x in vector] for vector in vectors]
