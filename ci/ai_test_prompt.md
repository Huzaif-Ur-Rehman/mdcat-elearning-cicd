# Prompt given to the AI assistant (Claude) for test generation

You are a QA engineer. Here is `app/registration.py` and the existing tests
`tests/test_registration.py`.
1. List the boundary conditions for every validator (age, marks, name length,
   phone formats, email formats).
2. List type-confusion and malicious inputs (None, bool, float NaN/inf, lists,
   HTML in names).
3. Write PyTest parametrised tests for each, one assertion intent per test.
4. Point out weaknesses in the existing tests.
Do not change production code; report any test that you expect to fail.
