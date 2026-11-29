import json
import httpx2
import pytest
import openai
import recommend

FIVE = [{"title": t, "year": "2000", "reason": "Because."}
        for t in ("Moon", "Arrival", "Gattaca", "Coherence", "Primer", "Extra")]


def test_parse_clean_and_fenced():
    assert recommend._parse('[{"title": "Moon"}]') == [{"title": "Moon"}]
    assert recommend._parse('```json\n[{"title": "Moon"}]\n```') == [{"title": "Moon"}]


@pytest.mark.parametrize("reply", ["Sure! Here are five films.", '{"title": "Moon"}', '[1, 2]',
                                   '[{"title": 42}]'])
def test_parse_rejects_bad_replies(reply):
    with pytest.raises(recommend.RecommendError):
        recommend._parse(reply)


def test_no_key_makes_no_request(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    def unexpected(prompt):
        raise AssertionError("No key must mean no request")
    monkeypatch.setattr(recommend, "_call_model", unexpected)
    with pytest.raises(recommend.RecommendError):
        recommend.get_recommendations([{"title": "Alien", "year": "1979", "stars": 5}])


def test_fake_reply_capped_at_five_and_errors_wrapped(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key-not-real")
    monkeypatch.setattr(recommend, "_call_model", lambda prompt: json.dumps(FIVE))
    assert len(recommend.get_recommendations([{"title": "Alien", "stars": 5}])) == 5
    def timeout(prompt):
        raise openai.APITimeoutError(request=httpx2.Request("POST", "https://example.invalid"))
    monkeypatch.setattr(recommend, "_call_model", timeout)
    with pytest.raises(recommend.RecommendError) as exc:
        recommend.get_recommendations([{"title": "Alien", "stars": 5}])
    assert "APITimeoutError" in str(exc.value)
