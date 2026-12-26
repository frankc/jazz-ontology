#!/usr/bin/env python3
"""Run a SPARQL file against the ontology + data.   python tools/query.py queries/connectors.rq"""
import sys
from build import load
g = load()
for row in g.query(open(sys.argv[1]).read()):
    print(" | ".join("" if v is None else str(v) for v in row))
