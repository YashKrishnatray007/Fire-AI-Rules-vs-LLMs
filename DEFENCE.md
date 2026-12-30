# Interview walkthrough

1. Start the demo. Set FY 2025–26 and enter “Salary 12.75 LPA age 35 no claims”. The new taxable income is ₹12 lakh. Increase salary to 12.85 LPA. The ₹10,000 excess limits tax before cess, giving ₹10,400. Open the trace and locate 87A relief.
2. Switch to FY 2024–25. Explain why the version is part of the request and why a stale schedule returns a valid-looking number. In run.py the change drill loads the old table against the next year’s fixtures. The measured replay time excludes reading legislation and reviewing code.
3. Remove age and show the clarifying question. Explain that free text needs explicit claim completeness, whereas omitted optional JSON fields mean zero by contract.
4. In Data quality select Complaint mismatch. Locate the frequency lookup in quality.py. Raising the minimum support reduces review noise but misses more rare pairs. Check the clean control as well as detection.
5. Switch to Status conflict. A status absent in closed-only training data is easy to flag. Real open requests can be perfectly legitimate. This confound is why the pipeline uses completion language.
6. Discuss scale using the measured throughput in RESULTS_B.md. The key bottlenecks beyond this demo are tenant-specific contracts, source I/O, cross-batch identity and review volume. A single batch-level schema incident can account for 100 changed rows. Compare per-issue rates before citing overall recall.

## Questions worth practicing

**Why report both fixed and broader faults?** A mismatch injector that keeps using two common descriptors makes the reverse index look unusually strong. In the sensitivity table, compare the 5% category row with the fixed pattern and discuss legitimate pairings. A fair next test would reserve unseen months and ask reviewers to label conflicts.

**Why did alert volume rise after a detector change?** More permissive rules catch additional faults but can also flag ordinary rows. Compare the number of extra reviews to the expected cost of missed errors. A single missing descriptor in 100 rows should rarely page an analyst.

**How would you demonstrate a live schema change?** Download the sample CSV and audit it once. Rename agency to department in a copy. The schema gate should reject the upload before interpreting row values. Add an explicit versioned alias only for the intended customer.

**What is verified about Gemini?** The offline tests exercise request handling and response replay using a mock. Check ASSIGNMENT_AUDIT.md for the number of real responses. Only a real run supplies model accuracy, latency and stochasticity evidence. Do not infer those metrics from a mock.

## Live change practice

- Add one synthetic case just above a rebate threshold, calculate the expected amount first and add it to project_a/test_tax.py. Run python -m unittest -v.
- Change the agency null-spike threshold in quality.py and rerun python run.py. Compare missed incidents and control alerts.
- For a new FY, keep historical tables immutable, add the new schedule and explicit validation, then update fixture generation, language support, CLI and demo choices. A change to deduction eligibility may require interpreter changes too.
