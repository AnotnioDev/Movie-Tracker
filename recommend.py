"""Movie recommendations from OpenAI, based on the user's ratings."""
import json
import os
import openai

MODEL = "gpt-4.1-mini"
TIMEOUT_SECONDS = 30


class RecommendError(Exception):
    """An expected recommendation-service failure."""


def build_prompt(rated_movies):
    """Write the prompt the model will see.

    rated_movies is a list of dicts with title, year, stars, review.
    We ask for JSON only, because free-form text is much harder to parse.
    """
    lines = []
    for movie in rated_movies:
        review = movie.get("review") or "no review"
        lines.append(f"- {movie['title']} ({movie.get('year') or 'year unknown'}): "
                     f"{movie['stars']} out of 5 stars. Review: {review}")
    ratings_text = "\n".join(lines)
    return (
        "You are a friendly film recommender. Here are the movies a person has "
        "watched and how they rated them:\n"
        f"{ratings_text}\n\n"
        "Recommend exactly five other movies they have not listed. Reply with a "
        "JSON array of five objects, each with the keys \"title\", \"year\" and "
        "\"reason\" (one sentence). Reply with the JSON array only, no other text "
        "and no code fences."
    )


def _call_model(prompt):
    """Send the prompt to OpenAI and return the model's text. Mocked in tests."""
    return openai.OpenAI(timeout=TIMEOUT_SECONDS).responses.create(
        model=MODEL, input=prompt).output_text


def _parse(text):
    """Turn the model's reply into a list of dicts, tolerating code fences."""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.startswith("json"):
            cleaned = cleaned[4:]
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise RecommendError("The model did not reply with valid JSON.") from exc
    if not isinstance(data, list) or not all(isinstance(item, dict)
                                             and isinstance(item.get("title"), str)
                                             for item in data):
        raise RecommendError("The model's JSON was not a list of movies.")
    return data


def get_recommendations(rated_movies) -> list[dict]:
    """Return up to five dicts of {title, year, reason} based on the ratings."""
    if not os.environ.get("OPENAI_API_KEY"):
        raise RecommendError("OPENAI_API_KEY is not set")
    prompt = build_prompt(rated_movies)
    try:
        reply = _call_model(prompt)
    except openai.OpenAIError as exc:
        raise RecommendError(f"OpenAI request failed: {exc.__class__.__name__}") from exc
    return _parse(reply)[:5]
