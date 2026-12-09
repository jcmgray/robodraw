# SciPy test skipped

Developer entry. The default test environment omits SciPy. The comparison
test uses `pytest.importorskip("scipy")` and skips when SciPy is missing.
