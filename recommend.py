"""A future extension boundary. No paid service is needed in Weeks 1 or 2.

The later lesson must choose an approved provider, model and output schema,
install its SDK deliberately, and test with a fake provider before live use.
Do not send student names, identifiers or personal comments to a service.
"""
class RecommendError(Exception):
    """An expected recommendation-service failure."""

def get_recommendations(rated_movies) -> list[dict]:
    """Future contract: up to five {title, year, reason} dictionaries.

    Input records contain title, year and stars. The later design must
    validate input and provider output, cap cost and handle failures.
    """
    raise NotImplementedError("Recommendations are a later project stage.")
