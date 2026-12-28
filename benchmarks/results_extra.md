## child-list and memory (N=100000 synthetic words, alphabet=18)
| nodes | internal nodes | mean children | max children | bytes/node | MiB total |
|---:|---:|---:|---:|---:|---:|
| 307102 | 221019 | 1.39 | 18 | 132 | 38.8 |

## complete(prefix='', k) at N=100000  (subtree = whole trie)
| k | time (ms) |
|---:|---:|
| 1 | 106.8 |
| 5 | 91.6 |
| 20 | 91.0 |
| 50 | 91.3 |
| 100 | 95.7 |

## complete(prefix, k=5) versus subtree size W
| prefix length | mean W | mean time (ms) | time per word (us) |
|---:|---:|---:|---:|
| 4 | 2 | 0.01 | 3.65 |
| 3 | 18 | 0.02 | 1.21 |
| 2 | 308 | 0.28 | 0.90 |
| 1 | 5550 | 4.18 | 0.75 |
| 0 | 100000 | 88.1 | 0.88 |

## suggest(word, k=5) versus word length L
| L (typo length = L-1) | candidates | time (ms) | time per candidate (us) | suggest_fuzzy d=2 (ms) |
|---:|---:|---:|---:|---:|
| 3 | 196 | 0.20 | 1.05 | 20.17 |
| 4 | 275 | 0.45 | 1.63 | 28.57 |
| 5 | 354 | 0.54 | 1.54 | 33.21 |
| 6 | 433 | 0.67 | 1.56 | 38.90 |
| 7 | 512 | 0.82 | 1.59 | 43.12 |
| 8 | 591 | 0.96 | 1.63 | 49.76 |
| 9 | 670 | 1.04 | 1.56 | 54.32 |

## Trie.fuzzy: fraction of nodes visited (typo length 5, N=100000)
| max distance | mean nodes visited | fraction of all nodes |
|---:|---:|---:|
| 1 | 2322 | 0.8% |
| 2 | 28692 | 9.3% |
