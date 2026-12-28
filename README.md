# Jazz Ontology

A knowledge graph of jazz musicians: who played with whom, who influenced whom, the bands they led, and a log of live shows heard at Smoke Jazz Club in New York. It is built on **RDF and OWL**, and every researched fact carries its source.

![The jazz ontology graph](images/jazz-ontology-graph.png)

## What's here

| Path | What it is |
|---|---|
| `jazz-ontology.ttl` | Everything in one Turtle file (ontology + data). Start here. |
| `ontology/jazz.ttl` | The OWL ontology (classes and properties) |
| `data/jazz-data.ttl` | Musicians, bands, recordings, shows and sources |
| `queries/*.rq` | Example SPARQL queries (start with the four `lesson-` files); their output is in `results/` |
| `tools/` | Python scripts: check and build, run a query, draw the graph |
| `viewer/index.html` | Interactive graph viewer (open with a local web server) |

## The model in brief

- **Classes:** Person, Ensemble, Instrument, Gig, Venue, Recording, Source. Musician and Listener are *defined* classes: OWL reasoning infers them from what a person does.
- **Properties:** `playedWith` (symmetric), `influencedBy` / `influenced`, `studiedWith` (a kind of influence) / `taught`, `memberOf`, `leaderOf`, `plays`, `performedAt`, `heldAt`, `billedAs`, `tributeTo`, `attended`, plus data properties such as `birthDate`, `hometown` and `date`.
- **Provenance:** each sourced statement is a plain triple plus an OWL 2 axiom annotation naming its source, an optional note, and a confidence (`inferred` or `tentative` when it is not directly stated):

```turtle
jz:cedar-walton jz:playedWith jz:john-coltrane .
[] a owl:Axiom ;
   owl:annotatedSource jz:cedar-walton ;
   owl:annotatedProperty jz:playedWith ;
   owl:annotatedTarget jz:john-coltrane ;
   jz:source src:aaj-walton-giant-steps ;
   rdfs:comment "Recorded Giant Steps rehearsal takes with Coltrane on April 1, 1959" .
```

## Run it

```bash
pip install -r requirements.txt
python tools/build.py              # check the data and write viewer/graph.json
python tools/build.py --reason     # also run OWL-RL reasoning
python tools/query.py queries/01-band-to-coltrane.rq
python tools/draw_graph.py         # redraw images/jazz-ontology-graph.png
```

Or load `jazz-ontology.ttl` into any triple store or into Protégé.

## SPARQL mini-lesson

Four queries from simple to complex, used in the article *The Power of Connections*. "I" is the listener, `jz:francis`. Run one with `python tools/query.py queries/lesson-1-sax-players.rq`.

### 1. Which saxophone players have I seen?

Triples chained by a shared variable, plus `DISTINCT` and `FILTER`.

```sparql
# Which saxophone players have I seen?
PREFIX jz:   <https://w3id.org/francis/jazz#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT DISTINCT ?name ?instrument
WHERE {
  jz:francis jz:attended ?show .
  ?player jz:performedAt ?show .
  ?player jz:plays ?horn .
  ?player rdfs:label ?name .
  ?horn rdfs:label ?instrument .
  FILTER(CONTAINS(?instrument, "saxophone"))
}
ORDER BY ?name
```

Result:

```
Bobby Watson | Alto saxophone
Caroline Davis | Alto saxophone
Eric Alexander | Tenor saxophone
George Coleman | Tenor saxophone
Jaleel Shaw | Alto saxophone
Melissa Aldana | Tenor saxophone
Myron Walden | Alto saxophone
Nicole Glover | Tenor saxophone
Ron Blake | Tenor saxophone
Vincent Herring | Alto saxophone
Wayne Escoffery | Tenor saxophone
```

### 2. Who played with John Coltrane?

The blank can go at either end of the triple. Only links recorded in the graph are found.

```sparql
# Who played with John Coltrane?
PREFIX jz:   <https://w3id.org/francis/jazz#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?name
WHERE {
  ?player jz:playedWith jz:john-coltrane .
  ?player rdfs:label ?name .
}
ORDER BY ?name
```

Result:

```
Cedar Walton
Elvin Jones
McCoy Tyner
```

### 3. Who have I heard most often?

Counting with `COUNT`, `GROUP BY`, `ORDER BY` and `LIMIT`.

```sparql
# Who have I heard most often?
PREFIX jz:   <https://w3id.org/francis/jazz#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?name (COUNT(?show) AS ?shows)
WHERE {
  jz:francis jz:attended ?show .
  ?player jz:performedAt ?show .
  ?player rdfs:label ?name .
}
GROUP BY ?name
ORDER BY DESC(?shows) ?name
LIMIT 5
```

Result:

```
Joe Farnsworth | 6
Vincent Herring | 5
Eric Alexander | 4
Eric Reed | 4
Orrin Evans | 4
```

### 4. How are the band members connected to John Coltrane?

Two steps through the person in the middle, `?x`. The more general version is `01-band-to-coltrane.rq` below.

```sparql
# How are the band members connected to John Coltrane?
PREFIX jz:   <https://w3id.org/francis/jazz#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?player ?connector
WHERE {
  # Who was on stage on Christmas Eve?
  ?p jz:performedAt jz:gig-2026-12-24-smoke-coltrane-turre .
  # Who has each of them played with?
  ?p jz:playedWith ?x .
  # Keep only the people who played with Coltrane
  ?x jz:playedWith jz:john-coltrane .
  # Swap the ids for readable names
  ?p rdfs:label ?player .
  ?x rdfs:label ?connector .
}
ORDER BY ?player ?connector
```

Result:

```
Eric Reed | Elvin Jones
Gerald Cannon | Cedar Walton
Gerald Cannon | Elvin Jones
Gerald Cannon | McCoy Tyner
Steve Turre | Cedar Walton
Steve Turre | McCoy Tyner
Vincent Herring | Cedar Walton
Willie Jones III | Cedar Walton
```

## More example queries

`playedWith` is symmetric, but each fact is stored once, so the queries follow it in both directions with `(jz:playedWith|^jz:playedWith)`.

### Show history: every show attended, with lineup

```sparql
# The listener's show log: every show attended, newest first, with venue and who played.
PREFIX jz:   <https://w3id.org/francis/jazz#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?date ?venue ?show (GROUP_CONCAT(DISTINCT ?musician; separator=", ") AS ?lineup)
WHERE {
  jz:francis jz:attended ?gig .
  ?gig jz:date ?date ; rdfs:label ?show ; jz:heldAt/rdfs:label ?venue .
  OPTIONAL { ?m jz:performedAt ?gig ; rdfs:label ?name . }
  BIND(COALESCE(?name, "(band not known)") AS ?musician)
}
GROUP BY ?date ?venue ?show
ORDER BY DESC(?date)
```

Result:

```
2026-12-24 | Smoke Jazz Club | Countdown 2027 Coltrane Festival: Steve Turre with the Countdown Festival Quartet featuring Vincent Herring & Eric Scott Reed at Smoke | Steve Turre, Willie Jones III, Vincent Herring, Eric Reed, Gerald Cannon
2026-11-25 | Smoke Jazz Club | Claffy Quintet at Smoke | Jaleel Shaw, Tyler Henderson, Bill Stewart, Benny Benack III, Alexander Claffy
2026-10-14 | Andy's Jazz Club | Late set at Andy's Jazz Club, Chicago (pianist to identify) | (band not known)
2026-10-09 | Smoke Jazz Club | Renee Rosnes Quartet "Monk's Sphere" at Smoke (Monk Festival) | Nicole Glover, David Wong, Carl Allen, Renee Rosnes
2026-07-23 | Blue Note Jazz Club | Christian McBride & Ursa Major at Blue Note | Ely Perlman, Michael King, Savannah Harris, Christian McBride, Nicole Glover
2026-06-24 | Smoke Jazz Club | Celebrating Sonny: Eric Alexander Quintet with Nicholas Payton at Smoke | David Kikoski, Nicholas Payton, Carl Allen, Eric Alexander, Alexander Claffy
2026-06-21 | Smoke Jazz Club | Terri Lyne Carrington's New Standards 2 at Smoke | Caroline Davis, Matt Brewer, Matthew Stevens, Orrin Evans, Terri Lyne Carrington
2026-05-23 | Smoke Jazz Club | Luciana Souza Trio at Smoke | Chico Pinheiro, Luciana Souza, Rogério Boccato
2025-12-24 | Smoke Jazz Club | Countdown 2026 Coltrane Festival III: Eddie Henderson plus the Vincent Herring Quintet feat. George Cables at Smoke | George Cables, John Webber, Eddie Henderson, Willie Jones III, Vincent Herring
2025-10-10 | Smoke Jazz Club | Monk Festival Week I: Orrin Evans, Melissa Aldana, Robert Hurst & Terri Lyne Carrington at Smoke | Robert Hurst, Melissa Aldana, Orrin Evans, Terri Lyne Carrington
2025-04-19 | Smoke Jazz Club | One for All with special guests: Jim Rotondi Celebration at Smoke | David Hazeltine, Peter Washington, Steve Davis, Eddie Henderson, Joe Farnsworth, Eric Alexander
2024-12-30 | Smoke Jazz Club | Coltrane Festival: Steve Turre with the Vincent Herring Quintet featuring George Cables at Smoke | Yasushi Nakamura, George Cables, Joe Farnsworth, Steve Turre, Vincent Herring
2024-12-20 | Smoke Jazz Club | Countdown 2025 Coltrane Festival: Eric Scott Reed Quintet feat. Nicholas Payton & Eric Alexander at Smoke | Peter Washington, Nicholas Payton, Joe Farnsworth, Eric Alexander, Eric Reed
2024-12-01 | Blue Note Jazz Club | John Scofield Quartet with Nicholas Payton at the Blue Note | Vicente Archer, Nicholas Payton, John Scofield, Bill Stewart
2023-12-30 | Smoke Jazz Club | Coltrane Festival: Milestones Sextet III with Buster Williams & Al Foster at Smoke | Wayne Escoffery, Buster Williams, Jeremy Pelt, Al Foster, Vincent Herring, Eric Reed
2023-12-28 | Smoke Jazz Club | Coltrane Festival Countdown 2024, Sextet II "Blue Train" with Eddie Henderson & Steve Davis at Smoke | Dezron Douglas, Steve Davis, Eddie Henderson, Joe Farnsworth, Vincent Herring, Eric Reed
2023-11-22 | Smoke Jazz Club | David Weiss Sextet at Smoke | Myron Walden, Ron Blake, Victor Gould, David Weiss
2023-06-01 | Smoke Jazz Club | George Coleman Quintet at Smoke | George Coleman Jr., Tadataka Unno, John Webber, George Coleman, Peter Bernstein
2023-03-12 | Birdland | Arturo O'Farrill & the Afro Latin Jazz Orchestra at Birdland | Arturo O'Farrill
2022-12-06 | Mezzrow | Joe Farnsworth at Mezzrow | Joe Farnsworth
2022-07-30 | Smoke Jazz Club | Bobby Watson Quartet at Smoke | Curtis Lundy, Victor Jones, Bobby Watson, Orrin Evans
2022-07-29 | Smoke Jazz Club | Bobby Watson Quartet at Smoke | Curtis Lundy, Victor Jones, Bobby Watson, Orrin Evans
2022-06-17 | Smoke Jazz Club | Jeremy Pelt and Joe Farnsworth at Smoke | Jeremy Pelt, Joe Farnsworth
2021-11-28 | Birdland | Arturo O'Farrill & the Afro Latin Jazz Orchestra at Birdland | Arturo O'Farrill
2019-12-26 | Smoke Jazz Club | Late set at Smoke (band to identify; attendance confirmed, no photos) | (band not known)
2016-12-22 | Smoke Jazz Club | Harold Mabern and Eric Alexander at Smoke | Harold Mabern, Eric Alexander
```

### Who connects the Christmas Eve 2026 band to John Coltrane?

```sparql
# Who connects each member of the Dec 24, 2026 band to John Coltrane?
# Two steps: band member -- played with --> X -- played with --> Coltrane.
# playedWith is symmetric in the ontology, but each fact is stored once, so we follow it both ways.
PREFIX jz:   <https://w3id.org/francis/jazz#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?player ?connector
WHERE {
  jz:gig-2026-12-24-smoke-coltrane-turre ^jz:performedAt ?p .
  ?p (jz:playedWith|^jz:playedWith) ?x .
  ?x (jz:playedWith|^jz:playedWith) jz:john-coltrane .
  ?p rdfs:label ?player . ?x rdfs:label ?connector .
}
ORDER BY ?player ?connector
```

Result:

```
Eric Reed | Elvin Jones
Gerald Cannon | Cedar Walton
Gerald Cannon | Elvin Jones
Gerald Cannon | McCoy Tyner
Steve Turre | Cedar Walton
Steve Turre | McCoy Tyner
Vincent Herring | Cedar Walton
Willie Jones III | Cedar Walton
```

### Who has played with two or more of that band?

```sparql
# Which musicians have played with two or more members of the Dec 24, 2026 band?
PREFIX jz:   <https://w3id.org/francis/jazz#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?name (COUNT(DISTINCT ?p) AS ?bandmates) (GROUP_CONCAT(DISTINCT ?pn; separator=", ") AS ?with)
WHERE {
  jz:gig-2026-12-24-smoke-coltrane-turre ^jz:performedAt ?p .
  ?p (jz:playedWith|^jz:playedWith) ?x .
  ?x a jz:Person ; rdfs:label ?name .
  ?p rdfs:label ?pn .
  FILTER NOT EXISTS { jz:gig-2026-12-24-smoke-coltrane-turre ^jz:performedAt ?x }
}
GROUP BY ?name
HAVING (COUNT(DISTINCT ?p) >= 2)
ORDER BY DESC(?bandmates) ?name
```

Result:

```
Cedar Walton | 4 | Steve Turre, Willie Jones III, Vincent Herring, Gerald Cannon
Elvin Jones | 2 | Eric Reed, Gerald Cannon
Freddie Hubbard | 2 | Vincent Herring, Eric Reed
Horace Silver | 2 | Willie Jones III, Vincent Herring
McCoy Tyner | 2 | Steve Turre, Gerald Cannon
Roy Hargrove | 2 | Willie Jones III, Gerald Cannon
Wynton Marsalis | 2 | Eric Reed, Gerald Cannon
```

### Every link for Gerald Cannon, with its source

```sparql
# Every recorded link for Gerald Cannon, with the source that backs it.
# Sources are attached to each statement with an OWL 2 axiom annotation.
PREFIX jz:   <https://w3id.org/francis/jazz#>
PREFIX owl:  <http://www.w3.org/2002/07/owl#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?relation ?other ?source
WHERE {
  ?ax a owl:Axiom ;
      owl:annotatedSource jz:gerald-cannon ;
      owl:annotatedProperty ?rel ;
      owl:annotatedTarget ?o ;
      jz:source ?s .
  ?o rdfs:label ?other . ?s rdfs:label ?source .
  BIND(STRAFTER(STR(?rel), "#") AS ?relation)
}
ORDER BY ?relation ?other
```

Result:

```
influencedBy | Buster Williams | Wikipedia: Gerald L. Cannon
influencedBy | Ray Brown | Wikipedia: Gerald L. Cannon
influencedBy | Ron Carter | Wikipedia: Gerald L. Cannon
influencedBy | Sam Jones | Wikipedia: Gerald L. Cannon
memberOf | Art Blakey and the Jazz Messengers | Wikipedia: Gerald L. Cannon
memberOf | Countdown Festival Quartet featuring Vincent Herring & Eric Scott Reed (Dec 2026) | Smoke Jazz Club: Countdown 2027 Coltrane Festival, Steve Turre with the Countdown Festival Quartet featuring Vincent Herring & Eric Scott Reed, Thu Dec 24, 2026
memberOf | Elvin Jones band | Wikipedia: Gerald L. Cannon
memberOf | McCoy Tyner Trio | Wikipedia: Gerald L. Cannon
memberOf | Roy Hargrove Quintet | Wikipedia: Gerald L. Cannon
playedWith | Abbey Lincoln | Wikipedia: Gerald L. Cannon
playedWith | Art Blakey | Wikipedia: Gerald L. Cannon
playedWith | Branford Marsalis | Wikipedia: Gerald L. Cannon
playedWith | Cedar Walton | Wikipedia: Gerald L. Cannon
playedWith | Dexter Gordon | Wikipedia: Gerald L. Cannon
playedWith | Elvin Jones | Wikipedia: Gerald L. Cannon
playedWith | Jimmy Smith | Wikipedia: Gerald L. Cannon
playedWith | Joe Lovano | Wikipedia: Gerald L. Cannon
playedWith | McCoy Tyner | Wikipedia: Gerald L. Cannon
playedWith | Pat Martino | Wikipedia: Gerald L. Cannon
playedWith | Roy Hargrove | Wikipedia: Gerald L. Cannon
playedWith | Stanley Turrentine | Wikipedia: Gerald L. Cannon
playedWith | Wynton Marsalis | Wikipedia: Gerald L. Cannon
studiedWith | Milt Hinton | Wikipedia: Gerald L. Cannon
```

### The Countdown 2027 Coltrane Festival, night by night

```sparql
# The Countdown 2027 Coltrane Festival at Smoke, night by night: who played beyond the house quartet?
PREFIX jz:   <https://w3id.org/francis/jazz#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?date (GROUP_CONCAT(?guest; separator=", ") AS ?guests)
WHERE {
  ?gig jz:tributeTo jz:john-coltrane ; jz:heldAt jz:smoke ;
       jz:billedAs jz:countdown-quartet-2026 ; jz:date ?date .
  ?g jz:performedAt ?gig ; rdfs:label ?guest .
  FILTER NOT EXISTS { ?g jz:memberOf jz:countdown-quartet-2026 }
}
GROUP BY ?date
ORDER BY ?date
```

Result:

```
2026-12-22 | Nicolas Bearde
2026-12-23 | Jeremy Pelt
2026-12-24 | Steve Turre
2026-12-25 | Eddie Henderson
2026-12-26 | Tia Fuller
2026-12-27 | Randy Brecker
```

### Influence and teaching chains behind the band

```sparql
# Influence and teaching chains: who influenced or taught the people who influenced the band?
# studiedWith is a subproperty of influencedBy; the path operator + follows chains of any length.
PREFIX jz:   <https://w3id.org/francis/jazz#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?player ?ancestor
WHERE {
  jz:gig-2026-12-24-smoke-coltrane-turre ^jz:performedAt ?p .
  ?p (jz:influencedBy|jz:studiedWith)+ ?a .
  ?p rdfs:label ?player . ?a rdfs:label ?ancestor .
}
ORDER BY ?player ?ancestor
```

Result:

```
Gerald Cannon | Buster Williams
Gerald Cannon | Milt Hinton
Gerald Cannon | Ray Brown
Gerald Cannon | Ron Carter
Gerald Cannon | Sam Jones
Steve Turre | Rahsaan Roland Kirk
Willie Jones III | Albert "Tootie" Heath
```

## Sources and limits

Facts come from the sources cited in the data: mostly Wikipedia, Smoke Jazz Club listings, and musicians' and labels' own pages. The graph covers the musicians around the shows logged here, so it is not a complete history of jazz. A missing link means nobody has recorded it yet, not that it never happened. Corrections with a source are welcome.

The namespace `https://w3id.org/francis/jazz#` is an identifier and does not resolve yet.

## License

- Ontology and data (`ontology/`, `data/`, `jazz-ontology.ttl`, `viewer/graph.json`, `images/`, `results/`): [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- Code and queries (`tools/`, `queries/`, `viewer/index.html`): MIT, see `LICENSE-CODE`

See `LICENSE` for details.
