import time

from google import genai
from google.genai.errors import ClientError
from loguru import logger

from app.core.config import settings


class EmbeddingService:
    """
    Generates embeddings using Gemini Embedding API.

    Uses true batch embedding requests to reduce
    API calls and retries rate limits a bounded number
    of times.
    """

    MAX_ATTEMPTS = 3
    BASE_RETRY_DELAY_SECONDS = 1
    MAX_RETRY_DELAY_SECONDS = 8

    def __init__(self):
        self.client = genai.Client(
            api_key=settings.GOOGLE_API_KEY,
        )

    def generate_embeddings(
        self,
        texts: list[str],
    ) -> list[list[float]]:
        """
        Generate embeddings for multiple texts
        in a single Gemini API request.
        """

        for attempt in range(1, self.MAX_ATTEMPTS + 1):
            try:
                response = self.client.models.embed_content(
                    model=settings.EMBEDDING_MODEL,
                    contents=texts,
                )

                return [
                    embedding.values
                    for embedding in response.embeddings
                ]

            except ClientError as e:
                error_message = str(e)
                if (
                    "429" not in error_message
                    and "RESOURCE_EXHAUSTED" not in error_message
                ):
                    raise

                if attempt == self.MAX_ATTEMPTS:
                    raise

                delay = min(
                    self.BASE_RETRY_DELAY_SECONDS * 2 ** (attempt - 1),
                    self.MAX_RETRY_DELAY_SECONDS,
                )
                logger.warning(
                    "Gemini rate limit reached; retrying embedding request "
                    "({}/{}) in {} seconds.",
                    attempt,
                    self.MAX_ATTEMPTS,
                    delay,
                )
                time.sleep(delay)

        raise RuntimeError("Embedding request ended without a response.")

    def generate_embedding(
        self,
        text: str,
    ) -> list[float]:
        """
        Convenience method for generating a
        single embedding.
        """

        return self.generate_embeddings(
            [text]
        )[0]
