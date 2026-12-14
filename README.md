# SharedPoolRoute

A Python 3 standard-library solver and execution simulator for synthetic constant-product markets. Run commands from the extracted directory.

    python examples.py
    python -m unittest discover -v
    python run.py --seed 872 --orders 20000 --ledger fills.jsonl

## Order and execution model

An order supplies an input amount, its destination, an ordered list of candidate pool paths, and a fixed cost per active path in destination token units. The full amount must execute, even when the best net result is negative. Each nonzero allocation walks its entire route in the supplied order. Later routes see every earlier reserve update, including updates in the opposite direction. Route permutation, simultaneous clearing and path discovery are separate problems. Order.validate rejects cyclic or disconnected paths. Gas is credited to a destination-token account and the trader wallet records signed deltas.

A hop with reserves x,y, input a and basis-point fee f returns y*a*(10000-f)/(10000*x+a*(10000-f)). Integer execution floors each hop. The pool retains the full input. The simulator checks both positive reserves and nondecreasing pool products before committing all changes. Token totals include the wallet and gas account. Each JSONL fill records its sequence, allocation, net output, certified upper bound, gap and closing balances for touched pools. Recreate the corresponding order with the same seed.

## Optimisation

solve enumerates up to eight-route supports and prunes allocation boxes by objective bound. It tightens each box with the input budget, evaluates a feasible allocation, and bisects the widest free coordinate of the most promising remaining box. Integer supports have minimum size one. Continuous boxes include support boundaries; boundary points with a zero quantity are also represented under smaller supports with their actual gas cost.

The enclosure for a hop uses monotonicity of output in input size, input reserve and output reserve. Both reserve intervals are updated before the next hop; dropping dependencies widens the enclosure. The output-side lower reserve is bounded directly by its post-swap rational expression. The upper objective subtracts the active support's fixed costs. The maximum live upper bound and best feasible net value give the reported gap. Node limits preserve both numbers.

Use solve(book, order, integer=False, tolerance=Fraction(1,100), node_limit=10000) for continuous splitting. The unit of tolerance is the output token. Rational interval arithmetic certifies an enclosure. A positive gap is an approximation; a zero gap is a proof for the specified order model. There is no general symbolic continuous optimiser in this version. Integer zero-gap results apply to the per-hop floor execution model.

## Reference markets

With two identical 100/100 pools, no percentage fee and a gas charge of two per route, a four-unit order uses one pool. A 100-unit order splits 50/50. With continuous amounts, symmetry and strict concavity give an exact net optimum of 188/3 for that larger order.

The shared-prefix example sends two 30-unit allocations through the same 100/100 input pool before using separate identical output pools. At the initial reserves both routes quote 18. After the first executes the second returns 12. Joint gross output is 30.

The independent integer oracle enumerates weak compositions and calculates outputs by rounding the remaining output reserve upward. The 256 frozen small graphs have three routes, heterogeneous fees and a common edge used in opposite directions. The replay fixture uses 24 tokens, 60 pools, 20,000 sequential orders, two candidates per order and sizes of 4 through 24 input units. Its runtime characterises this modest split search. It does not measure difficult eight-route or large-notional optimisation.

## Reproduction

The default replay has a per-order maximum integer gap of zero. The SHA-256 digest of the exact JSONL fill stream for seed 872 is 0547894d0b00268bd1bb4a534d5d8b2c17cf8b92da996ad7c4e161445ec410cc. The default run verifies token balance on every fill and checks the closing market against the initial reserves. Running without --ledger computes the same digest without writing fills.
