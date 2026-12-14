# Blockchain Transaction Costs — Methodology Notes (Recovery in Progress)

Research question: how do transaction fees respond to network congestion,
and what does that imply for the cost of using public blockchains for
small-value payments?

Method (rebuilt): daily aggregate series of congestion (pending
transactions) and median fee; log-log regression estimates the fee
elasticity with respect to congestion; decile tabulation checks the
nonparametric shape. Implementation: `src/fincrime_research/blockchain_costs.py`.

Data status: the current series is **synthetic**, generated from a
documented congestion process for method demonstration. It will be
replaced by a public aggregate series (with source register) or recovered
original data before any empirical statement is made.
