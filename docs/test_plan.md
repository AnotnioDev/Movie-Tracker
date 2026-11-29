# Test plan

| Id | Type | Input | Expected | Test that checks it | Actual |
|----|------|-------|----------|---------------------|--------|
| B1 | boundary | rate with stars 1, then 5 | both accepted | test_rate_boundaries | Pass |
| B2 | boundary | rate with stars 0, then 6 | both rejected with the message | test_rate_boundaries | Pass |
| A1 | abnormal | rate with stars "abc", then nothing | rejected, 400, page re-shown | test_rate_rejects_abc_and_nothing | Pass |
| P1 | path | save the same movie twice | one row in movies | test_save_twice_does_not_duplicate | Pass |
| P2 | path | search with a blank query | form shown, no request sent | test_blank_search_has_form, learning_tests/test_p2_search.py::test_blank_search_avoids_helper | Pass |
| P3 | path | delete a rated movie | movie and its rating both gone | test_status_and_delete_cascade | Pass |
| A2 | abnormal | GET /movie/999999 | 404 page, not a stack trace | test_unknown_movie_404 | Pass |
| A3 | abnormal | search with the wrong TMDb key | message on the page, status 200 | test_search_tmdb_error_is_shown_not_500 | Pass |
