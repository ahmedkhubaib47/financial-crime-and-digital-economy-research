# Contributing

Contributions and corrections are welcome through GitHub issues and
pull requests.

- Keep public-data, synthetic, and model-based results clearly
  separated and labeled; never present synthetic or scenario output
  as an empirical finding.
- Cite the primary source (with URL and access date) for every
  external figure, and do not add confidential, proprietary, or
  personal data.
- Keep the public-data program and the synthetic survey demonstration separate, and record recovery status honestly in `docs/recovery_log.md`.
- Run the test suite before submitting:
  `python -m unittest discover -s tests -v`.
- Use American spelling and keep claims proportional to the evidence
  in `results/`.
