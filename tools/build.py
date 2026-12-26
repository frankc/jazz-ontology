#!/usr/bin/env python3
"""Load the ontology + data, check it, and write viewer/graph.json for the web viewer.

    pip install rdflib owlrl
    python tools/build.py            # check + build
    python tools/build.py --reason   # also run OWL-RL reasoning and report what it infers

The Turtle files are the source of truth. graph.json is generated; never edit it by hand.
"""
import json, sys
from pathlib import Path
from rdflib import Graph, Namespace, RDF, RDFS, OWL, Literal

ROOT = Path(__file__).resolve().parent.parent
JZ = Namespace("https://w3id.org/francis/jazz#")
SRC = Namespace("https://w3id.org/francis/jazz/source#")
TYPES = ["Person", "Ensemble", "Instrument", "Gig", "Venue", "Recording"]
RELS = ["plays", "playedWith", "influencedBy", "studiedWith", "memberOf", "leaderOf",
        "performedAt", "heldAt", "billedAs", "tributeTo", "attended"]
SHOW_RELS = {"performedAt", "heldAt", "billedAs", "tributeTo"}


def load():
    g = Graph()
    g.parse(ROOT / "ontology" / "jazz.ttl")
    for f in sorted((ROOT / "data").glob("*.ttl")):
        g.parse(f)
    return g


def local(u):
    return str(u).split("#", 1)[1]


def check(g):
    """Plain-Python checks that catch typos before they reach the viewer."""
    problems = []
    typed = {s for s, o in g.subject_objects(RDF.type) if str(o).startswith(str(JZ))}
    for rel in RELS:
        p = JZ[rel]
        dom, rng = g.value(p, RDFS.domain), g.value(p, RDFS.range)
        for s, o in g.subject_objects(p):
            for node in (s, o):
                if node not in typed:
                    problems.append(f"{local(node)} is used in '{rel}' but has no type (typo in an id?)")
            if dom == JZ.Person and (s, RDF.type, JZ.Person) not in g:
                problems.append(f"{local(s)} {rel} ...: subject should be a Person")
            if rng and rng != OWL.Thing and (o, RDF.type, rng) not in g and rng != JZ.Gig:
                problems.append(f"... {rel} {local(o)}: object should be a {local(rng)}")
    for s in typed:
        if (s, RDFS.label, None) not in g and (s, RDF.type, JZ.Source) not in g:
            problems.append(f"{local(s)} has no rdfs:label")
    for ax in g.subjects(RDF.type, OWL.Axiom):
        src = g.value(ax, JZ.source)
        if src is not None and (src, RDF.type, JZ.Source) not in g:
            problems.append(f"unknown source {src}")
    return sorted(set(problems))


def axioms(g):
    out = {}
    for ax in g.subjects(RDF.type, OWL.Axiom):
        key = (g.value(ax, OWL.annotatedSource), g.value(ax, OWL.annotatedProperty), g.value(ax, OWL.annotatedTarget))
        out[key] = {
            "source": [local(x) for x in g.objects(ax, JZ.source)],
            "note": str(g.value(ax, RDFS.comment) or ""),
            "confidence": str(g.value(ax, JZ.confidence) or ""),
        }
    return out


def to_json(g):
    ax = axioms(g)
    nodes = []
    for t in TYPES:
        for s in sorted(g.subjects(RDF.type, JZ[t])):
            n = {"id": local(s), "type": t, "label": str(g.value(s, RDFS.label))}
            for key, p in [("hometown", JZ.hometown), ("born", JZ.birthDate), ("died", JZ.deathDate),
                           ("alsoKnownAs", JZ.alsoKnownAs), ("nySince", JZ.nySceneSince), ("year", JZ.year),
                           ("date", JZ.date), ("dateLabel", JZ.dateLabel), ("sortKey", JZ.sortKey),
                           ("sets", JZ.sets), ("city", JZ.city), ("address", JZ.address),
                           ("note", RDFS.comment), ("backstory", JZ.backstory), ("confidence", JZ.confidence)]:
                v = g.value(s, p)
                if v is not None:
                    n[key] = v.toPython() if isinstance(v, Literal) and key in ("sets",) else str(v)
            if g.value(s, JZ.seenLive) is not None and g.value(s, JZ.seenLive).toPython():
                n["seen"] = True
            srcs = [local(x) for x in g.objects(s, JZ.source)]
            if srcs:
                n["source"] = srcs
            if t == "Gig":
                n["sortKey"] = n.get("date") or n.get("sortKey") or ""
            nodes.append(n)
    node_src = {n["id"]: n.get("source", []) for n in nodes}
    edges = []
    for rel in RELS:
        for s, o in sorted(g.subject_objects(JZ[rel])):
            e = {"from": local(s), "rel": rel, "to": local(o)}
            a = ax.get((s, JZ[rel], o))
            if a:
                if a["source"]: e["source"] = a["source"][0]
                if a["note"]: e["note"] = a["note"]
                if a["confidence"]: e["confidence"] = a["confidence"]
            if "source" not in e and rel in SHOW_RELS:
                gig = e["from"] if rel != "performedAt" else e["to"]
                if node_src.get(gig): e["source"] = node_src[gig][0]
            edges.append(e)
    sources = {local(s): {"title": str(g.value(s, RDFS.label)), "url": str(g.value(s, JZ.url))}
               for s in g.subjects(RDF.type, JZ.Source)}
    return {"meta": {"generatedFrom": "ontology/jazz.ttl + data/*.ttl"}, "sources": sources, "nodes": nodes, "edges": edges}


def reason(g):
    import owlrl
    before = len(g)
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(g)
    print(f"OWL-RL reasoning added {len(g) - before} triples. A few highlights:")
    musicians = sorted(str(g.value(s, RDFS.label)) for s in g.subjects(RDF.type, JZ.Musician))
    print(f"  inferred Musicians ({len(musicians)}): {', '.join(musicians)}")
    for s, o in g.subject_objects(JZ.taught):
        print(f"  inferred: {g.value(s, RDFS.label)} taught {g.value(o, RDFS.label)}")


if __name__ == "__main__":
    g = load()
    print(f"Loaded {len(g)} triples")
    probs = check(g)
    for p in probs:
        print("  PROBLEM:", p)
    data = to_json(g)
    out = ROOT / "viewer" / "graph.json"
    out.write_text(json.dumps(data, indent=1, ensure_ascii=False))
    print(f"Wrote {out.relative_to(ROOT)}: {len(data['nodes'])} nodes, {len(data['edges'])} links")
    if "--reason" in sys.argv:
        reason(g)
    sys.exit(1 if probs else 0)
