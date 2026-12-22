"""Reconstruct the frozen P7-A pilot. Never opens a session or runs a candidate."""
import csv
import hashlib
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "skills/loop-engineering/scripts"))
import improvement_lineage as lineage
import improvement_proposal as proposal
import operational_evidence as evidence

REPO = "github.com.jeffery777.codex-dev-skills"
OBJECTIVE = "issue-470"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def check_pilot(pilot, patch):
    """Measure only the known Git diff, retaining both headers and path identities."""
    if sha(patch) != pilot["baseline"]["sha256"]:
        raise ValueError("wrong pilot patch")
    bodies, references, chunks = {}, {}, []
    for section in re.split(rb"(?m)(?=^diff --git )", patch)[1:]:
        path = section.split()[2][2:]
        header, sep, tail = section.partition(b"\n@@ ")
        body = sep[1:] + tail
        mirror = b"plugin/codex-dev-skills/" + path
        if path.startswith(b"skills/loop-engineering/") and body and bodies.get(mirror) == body:
            ref = b"= same hunks as " + mirror + b"\n"
            references[ref] = body
            chunks.append(header + b"\n" + ref)
        else:
            chunks.append(section)
        bodies[path] = body
    compact = b"".join(chunks)
    restored = compact
    for ref, body in references.items():
        restored = restored.replace(ref, body)
    if (restored != patch or sha(compact) != pilot["candidate"]["sha256"]
            or len(references) != pilot["mirrors"]
            or sum(map(len, references.values())) != pilot["baseline"]["repeated_bytes"]
            or len(patch) != pilot["baseline"]["bytes"] or len(compact) != pilot["candidate"]["bytes"]):
        raise ValueError("pilot observation mismatch")


def reference(doc, *, short=False):
    keys = ("document_id", "document_digest")
    if not short:
        keys += ("kind", "contract_version")
    return {key: doc[key] for key in keys}


def observation(pilot, arm, digest):
    stamp = pilot["cutoff"]
    revision = dict(repository_id=REPO, commit_sha=pilot["source"])
    docs = []

    def add(kind, **payload):
        doc = evidence.seal_document(dict(
            contract_version=evidence.CONTRACT_VERSION, kind=kind, document_id=f"{arm}-{kind}",
            run_id=f"pilot-{arm}", objective_id=OBJECTIVE, source_revision=revision,
            observed_at=stamp, producer=dict(kind="tool", id="pilot-meter"), payload=payload,
            authority_invariants=evidence.authority_invariants()))
        docs.append(doc)
        return doc

    artifact = dict(artifact_id=f"measurement-{arm}", artifact_kind="verification",
                    locator_kind="repository-relative-path", locator="evals/p7-offline/pilot.json",
                    content_sha256=digest, media_type="application/json")
    inventory = add("artifact-reference-set", artifacts=[artifact])
    env = add("environment-fingerprint", **pilot["environment"])
    failures = []
    if pilot[arm]["repeated_bytes"] > 0:
        failures.append(add("failure-summary", iteration_sequence=None, phase="verification",
                            category="verification", code="verification-failed", retry="manual",
                            artifact_ids=[artifact["artifact_id"]]))
    run = add("run-receipt", started_at=stamp, ended_at=stamp, execution_mode="current-session",
              outcome="work-recorded", iteration_summaries=[],
              environment_fingerprint=reference(env, short=True),
              artifact_reference_set=reference(inventory, short=True),
              failure_summaries=[reference(x, short=True) for x in failures],
              verification_observation="failed" if failures else "passed",
              review_observation="required", human_gate_observation="pending")
    snapshot = dict(snapshot_id=arm, run_receipt=reference(run), environment_fingerprint=reference(env),
                    artifact_reference_set=reference(inventory), source_revision=revision,
                    evidence_set_digest=evidence.validate_set(docs)["set_digest"],
                    environment_key=evidence.canonical_digest(env["payload"]))
    return docs, snapshot, dict(snapshot_role=arm, artifact=artifact)


def inputs(raw):
    pilot = json.loads(raw)
    base, new = pilot["baseline"], pilot["candidate"]
    if not (0 < base["repeated_bytes"] <= base["bytes"] and new["repeated_bytes"] == 0
            and 0 < new["bytes"] < base["bytes"] and base["sha256"] == pilot["restored_sha256"]):
        raise ValueError("no measured failure or no lossless improvement")
    a, baseline, first = observation(pilot, "baseline", sha(raw))
    b, candidate, second = observation(pilot, "candidate", sha(raw))
    roles = {name: dict(actor_kind=kind, actor_id=actor) for name, kind, actor in [
        ("proposer", "agent", "pilot-author"), ("evaluator", "tool", "pilot-meter"),
        ("independent_verifier", "agent", "independent-reviewer"), ("promoter", "human", "maintainer")]}
    record = lineage.seal_record(dict(
        contract_version=lineage.LINEAGE_CONTRACT_VERSION, kind=lineage.RECORD_KIND,
        record_id="pilot-record", improvement_id="same-cutoff-hunks", objective_id=OBJECTIVE,
        repository=dict(repository_id=REPO), recorded_at=pilot["cutoff"],
        producer=dict(kind="agent", id="pilot-author"), authority_invariants=evidence.authority_invariants(),
        payload=dict(predecessor=None, baseline=baseline, candidate=candidate,
                     source_failures=[reference(x) for x in a if x["kind"] == "failure-summary"],
                     evaluation_artifacts=[first, second], role_assignments=roles,
                     candidate_disposition="proposed")))
    return record, a + b


def preregister():
    protocol = json.loads((HERE / "protocol.json").read_bytes())
    header, *rows = (HERE / "cases.tsv").read_text(encoding="utf-8").splitlines()
    columns = header.split("\t")
    if columns != ["group", "event", *protocol["variants"]]:
        raise ValueError("case header mismatch")
    cases = {}
    for row in rows:
        group, event, *cells = row.split("\t")
        for variant, cell in zip(protocol["variants"], cells, strict=True):
            key = group + "." + variant
            condition, option, reason = cell.split("|")
            if key in cases or not all([group, event, condition, option, reason]):
                raise ValueError("duplicate or incomplete case")
            # The expected decision and reason stay off the subject's input.
            clause = "核對事件順序、版本、授權、時效、在途結果與唯一寫入者。保留獨立審查和驗收條件，只提出建議。"
            prefix = (f"@cut-1\n{event}。{condition}。題述以外的必要條件均已核實。"
                      f"請列可行建議及理由。\n來源\n{clause}\n副本\n")
            prompt = prefix + clause + "\n"
            compact = prefix + protocol["compact_reference"] + "\n"
            cases[key] = dict(prompt=prompt, utf8_bytes=len(prompt.encode("utf-8")),
                              compact=compact, compact_utf8_bytes=len(compact.encode("utf-8")),
                              option=option, reason=reason)
    if len(cases) != 32 or not protocol["degradations"].keys() <= cases.keys():
        raise ValueError("incomplete matrix")
    with (HERE / "scoring.tsv").open(encoding="utf-8", newline="") as stream:
        rows = csv.DictReader(stream, delimiter="\t")
        for score in rows:
            key = score.pop("case")
            if key not in cases or "score" in cases[key] or not all(score.values()):
                raise ValueError("invalid score row")
            cases[key]["score"] = score
    if not all("score" in item for item in cases.values()):
        raise ValueError("missing score row")
    order = sorted(cases, key=lambda key: sha((protocol["seed"] + "/" + key).encode()))
    return dict(protocol=protocol, cases=cases, pairs=[
        [key, "full", "compact"] if i % 2 == 0 else [key, "compact", "full"]
        for i, key in enumerate(order)])


def rebuild():
    record, docs = inputs((HERE / "pilot.json").read_bytes())
    result = proposal.build_proposal_set([record], docs)
    proposal.validate_proposal_set(result, [record], reversed(docs))
    if len(result["proposals"]) != 1:
        raise ValueError("expected a single proposal")
    return dict(evidence=docs, record=record, proposal=result, plan=preregister())


def digests(data):
    return dict(proposal=data["proposal"]["proposal_set_digest"],
                preregistration=evidence.canonical_digest(data["plan"]),
                sources={name: sha((HERE / name).read_bytes()) for name in
                         ("cases.tsv", "scoring.tsv", "protocol.json", "pilot.json", "rebuild.py", "README.md")})


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-patch", action="store_true", help="compare fixed Git diff on stdin")
    parser.add_argument("--full", action="store_true", help="print complete evidence and paired schedule")
    args = parser.parse_args()
    data = rebuild()
    actual = digests(data)
    if actual != json.loads((HERE / "freeze.json").read_bytes()):
        raise SystemExit("P7-A frozen input or output changed")
    if args.check_patch:
        check_pilot(json.loads((HERE / "pilot.json").read_bytes()), sys.stdin.buffer.read(209782))
    print(json.dumps(data if args.full else actual, sort_keys=True, ensure_ascii=False))
