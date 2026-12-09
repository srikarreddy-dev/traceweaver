import json

from traceweaver.store_cli import main


def test_store_cli_end_to_end(tmp_path, capsys):
    database = tmp_path / "traceweaver.db"
    source = tmp_path / "input.jsonl"
    source.write_text(
        json.dumps({"trace_id": "trace-1", "span_id": "root", "name": "agent.run",
                    "start_ns": 100, "end_ns": 300, "attributes": {}}) + "\n"
        + json.dumps({"trace_id": "trace-1", "span_id": "tool", "name": "lookup",
                      "parent_span_id": "root", "start_ns": 150, "end_ns": 250,
                      "status": "error", "kind": "tool", "attributes": {}}) + "\n",
        encoding="utf-8",
    )
    assert main(["init", str(database)]) == 0
    capsys.readouterr()
    assert main(["import", str(database), str(source)]) == 0
    imported = json.loads(capsys.readouterr().out)
    assert imported["inserted"] == 2
    assert imported["trace_count"] == 1
    assert main(["search", str(database), "--kind", "tool"]) == 0
    search = json.loads(capsys.readouterr().out)
    assert search["total"] == 1
    assert search["results"][0]["span_id"] == "tool"
    assert main(["traces", str(database)]) == 0
    assert json.loads(capsys.readouterr().out)["total"] == 1
    assert main(["show", str(database), "trace-1"]) == 0
    assert len(json.loads(capsys.readouterr().out)) == 2
    output = tmp_path / "export.jsonl"
    assert main(["export", str(database), "--output", str(output)]) == 0
    capsys.readouterr()
    assert len(output.read_text(encoding="utf-8").splitlines()) == 2
    assert main(["check", str(database)]) == 0
    assert json.loads(capsys.readouterr().out)["integrity"] == "ok"
    assert main(["export", str(database)]) == 0
    exported = capsys.readouterr()
    assert len(exported.out.splitlines()) == 2
    assert all("trace_id" in json.loads(line) for line in exported.out.splitlines())
    assert "Exported spans to stdout" in exported.err
