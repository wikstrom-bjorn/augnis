# Augnis Research

Start here when taking over the research project. This is the working index, not a results paper.

## Research question

Can an explicit, revisable world model help a fixed language model transfer a mechanism across domains? Bisociation proposes a relation to transfer, prediction exposes it to a test, and the world model is revised when evidence contradicts it. AGI is the motivating question, not the outcome measure.

## Sources of record

- [Original protocol](PROTOCOL.md): historical post-pilot draft, not a preregistration.
- [Mechanism transfer research design](AGI-GAP.md): current hypothesis, controls, pilot audit and interpretation limits.
- [Pilot output](../forecasting_results.json): historical parser output, not raw responses. Do not mix it with new runs.

## Gates before a confirmatory run

- [x] Reproduce the historical parsing failure and document what the pilot can and cannot show.
- [ ] Integrate and verify a strict structured forecast contract in the research runner. A contract has been tested locally, but it is not part of the public benchmark yet. Legacy benchmarks remain exploratory.
- [ ] Build a runner that records the exact input, raw response, parse status and configuration, and compares conditions on matched tasks with coverage reported separately.
- [ ] Define a development fixture with machine-derived outcomes and a test reserve split by mechanism family. Include correct and deliberately broken mappings over the same factual inputs.
- [ ] Run a small local wiring check. Freeze hypotheses, primary contrast, effect threshold, dataset and analysis before opening the reserve split. Keep the freeze distinct from publication or external preregistration.

Run the contract check from the repo root: `python -m unittest discover -s tests -p test_research_forecast_contract.py`.
