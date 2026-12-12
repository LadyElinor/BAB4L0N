"""Explain the consequences of dated reports within an existing review."""


def explain(report):
    from geometric_reasoner import solve

    delivery = report["delivery"]
    credit = [
        "Award is a settlement.",
        "If a settlement is credited then it is a verifiedcredit.",
    ]
    if delivery["status"] == "credited_in_fixture":
        credit.append("Award is credited.")
    result = solve(" ".join(credit + ["True or false: Award is a verifiedcredit."]))
    cases = {}
    for case, assessment in report["inquiry"]["finding_assessments"].items():
        by_tick = {}
        for row in assessment["records"]:
            if row["within_declared_assignment"]:
                by_tick.setdefault(row["at"], []).append(row)
        cases[case] = []
        for tick, rows in sorted(by_tick.items()):
            clauses = [
                "File is a review.",
                "If a review is owed then it is a correctioncandidate.",
            ]
            origins = {}
            for row in rows:
                if row["reported"] == "inconclusive":
                    continue
                clauses.append(
                    "File is owed."
                    if row["reported"] == "correction-owed"
                    else "File is not owed."
                )
                origins[len(clauses)] = row["record"]
            question = "True or false: File is a correctioncandidate."
            cases[case].append(
                {
                    "at": tick,
                    "premise_records": origins,
                    "correction": solve(
                        " ".join(clauses + [question]), investigate=True
                    ),
                }
            )
    return {
        "credit": result,
        "posting_records": delivery["posting_records"],
        "register_digest": delivery["register_digest"],
        "assessments": cases,
    }
