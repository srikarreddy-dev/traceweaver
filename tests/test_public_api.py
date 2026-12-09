from traceweaver import DuplicateSpanConflict, Span, TraceStore, __version__


def test_stable_public_imports_and_version():
    assert __version__ == "1.0.0"
    assert Span.__name__ == "Span"
    assert TraceStore.__name__ == "TraceStore"
    assert issubclass(DuplicateSpanConflict, ValueError)


def test_public_api_smoke(tmp_path):
    span = Span("public-trace", "root", "agent.run", 1, 2)
    with TraceStore(tmp_path / "public.db") as store:
        assert store.import_spans([span])["inserted"] == 1
        page, total = store.search_spans(trace_id_prefix="public")
        assert total == 1
        assert page[0] == span
        assert store.verify()["ok"]
