# Axom

**Axom** is an experimental, typed, declarative reasoning language for modeling entities, relations, facts, rules, 
and logical consequences.

It is inspired by Prolog-style logic programming, but it aims to provide a more readable, explicit, and 
self-documenting syntax. Axom is not designed as a general-purpose imperative language. It is designed for 
structured reasoning: you describe what is true, define how new truths follow, and ask the system what can be 
proven.

At its core, Axom is about four ideas:

```text
Entity
Relation
Rule
Inference
```

A typical Axom program does not say “execute step 1, then step 2, then step 3.”
Instead, it says:

> These entities exist.
> These relations are meaningful.
> These facts are known.
> These rules define what follows.
> Now prove, find, or explain something.

---

## Example

```axom
type Person;

object John: Person;
object Mary: Person;

relation human(person: Person) {
    closed;
    meaning "The entity is a human person.";
}

relation killed(killer: Person, victim: Person) {
    closed;
    meaning "The killer caused the death of the victim.";
}

relation murderer(person: Person) {
    open;
    meaning "The person is classified as a murderer.";
}

pattern HumanKilling(killer: Person, victim: Person) {
    killed(killer, victim) and human(victim)
}

fact human(Mary);
fact killed(John, Mary);

rule Homicide(killer: Person, victim: Person) {
    meaning "A person who kills a human is inferred to be a murderer.";

    when HumanKilling(killer, victim) {
        infer murderer(killer);
    }
}

query murderer(John);
find murderer(person);
explain murderer(John);
```

Expected behavior:

```text
query murderer(John) [ATEMPORAL]: true

find murderer(person) [ATEMPORAL]:
  person = John

explain murderer(John) [ATEMPORAL]:
true
proof:
- inferred murderer(John) by rule Homicide
  meaning: "A person who kills a human is inferred to be a murderer."
  ...
```

---

## Why Axom?

Axom exists because many real-world domains are not naturally expressed as step-by-step programs.

Examples:

* legal systems;
* constitutions;
* ethical theories;
* institutional rules;
* political ideologies;
* social models;
* scientific taxonomies;
* fictional worlds;
* knowledge bases;
* expert systems;
* causal models;
* compliance systems.

In these domains, the central questions are often not procedural:

```text
What should the machine do next?
```

but logical:

```text
What follows from these assumptions?
Is this statement provable?
Which entities satisfy this relation?
Why was this conclusion derived?
Are there contradictions?
What remains unknown?
```

Axom is designed to make those questions explicit.

---

## Design goals

### 1. Readable logic

Axom should preserve the power of logical rules while avoiding the cryptic feel of traditional Prolog syntax.

Instead of Prolog-like notation:

```prolog
murderer(X) :- killed(X, Y), human(Y).
```

Axom writes:

```axom
rule Homicide(killer: Person, victim: Person) {
    when killed(killer, victim) and human(victim) {
        infer murderer(killer);
    }
}
```

The result is more verbose, but also more explicit, typed, and readable.

---

### 2. Typed reasoning

Axom is typed. Relations and rule variables have declared types.

```axom
type Person;

relation killed(killer: Person, victim: Person);
```

This allows Axom to reject invalid statements such as:

```axom
fact killed(John, Brazil);
```

if `Brazil` is not a `Person`.

---

### 3. Semantic self-documentation

Axom supports semantic annotations with `meaning`.

```axom
relation killed(killer: Person, victim: Person) {
    meaning "The killer caused the death of the victim.";
}
```

This is not merely a comment. It is metadata preserved by the language and usable in descriptions and 
explanations.

---

### 4. Explainable inference

A reasoning language should not only answer `true` or `false`.

It should be able to answer:

```text
Why?
```

Axom therefore supports:

```axom
explain murderer(John);
```

The goal is for every derived conclusion to be inspectable through a proof tree.

---

### 5. Open and closed knowledge

Axom distinguishes between relations where missing knowledge means “unknown” and relations where missing knowledge 
may be treated as negative evidence.

```axom
relation guilty(person: Person) {
    open;
}

relation imprisoned(person: Person) {
    closed;
}
```

An open relation follows open-world intuition:

```text
If Axom cannot prove guilty(John), the result is unknown.
```

A closed relation permits negation-as-failure:

```text
If Axom cannot prove imprisoned(John), then not imprisoned(John) can be used in rules.
```

---

## Installation

Axom currently runs as a Python prototype.

### Requirements

* Python 3.9+
* `lark`

### Setup

```bash
git clone https://github.com/ajstourinho/axom.git
cd axom

python3 -m venv .venv
source .venv/bin/activate

pip install lark
```

### Run directly with Python

```bash
python3 main.py examples/advanced.ax
```

### Optional: run with `axom`

Create an executable script called `axom` in the project root:

```bash
nano axom
```

Paste:

```bash
#!/bin/bash
DIR="$(cd "$(dirname "$0")" && pwd)"
"$DIR/.venv/bin/python" "$DIR/main.py" "$@"
```

Make it executable:

```bash
chmod +x axom
```

Run:

```bash
./axom examples/advanced.ax
```

To make it globally available from your terminal:

```bash
nano ~/.zshrc
```

Add:

```bash
export PATH="$HOME/Desktop/axom:$PATH"
```

Reload:

```bash
source ~/.zshrc
```

Then run:

```bash
axom examples/advanced.ax
```

---

## Project structure

```text
axom/
├── main.py
├── grammar.lark
├── examples/
│   ├── hello.ax
│   ├── homicide.ax
│   └── advanced.ax
├── README.md
└── .gitignore
```

### `main.py`

The interpreter and reasoning engine.

Responsibilities:

* parse Axom source files;
* build the internal program representation;
* validate types, relations, facts, rules, queries, and patterns;
* solve queries;
* find variable bindings;
* generate explanations.

### `grammar.lark`

The language grammar, written for the Lark parser.

### `examples/`

Example Axom programs.

---

## Language reference

### Types

Types define categories of entities.

```axom
type Person;
type Country;
type Crime;
```

A type does not create an entity. It only defines a category.

---

### Objects

Objects are concrete named entities.

```axom
object John: Person;
object Mary: Person;
```

Every object must have a declared type.

---

### Relations

Relations define typed predicates.

```axom
relation killed(killer: Person, victim: Person);
```

A relation can be understood as a set of tuples.

For example:

```axom
fact killed(John, Mary);
```

means:

```text
(John, Mary) ∈ killed
```

or, informally:

```text
John killed Mary.
```

Relations can have semantic metadata:

```axom
relation killed(killer: Person, victim: Person) {
    closed;
    meaning "The killer caused the death of the victim.";
}
```

---

### Relation roles

In this declaration:

```axom
relation killed(killer: Person, victim: Person);
```

`killer` and `victim` are relation roles.

They explain the meaning of each argument position.

```axom
killed(John, Mary)
```

means:

```text
killer = John
victim = Mary
```

At the moment, calls are positional. Named relation calls may be added later.

---

### Open relations

An open relation does not assume that missing facts are false.

```axom
relation guilty(person: Person) {
    open;
}
```

If Axom cannot prove:

```axom
guilty(John)
```

the result is:

```text
unknown
```

This is appropriate for incomplete knowledge domains.

---

### Closed relations

A closed relation allows negation-as-failure.

```axom
relation imprisoned(person: Person) {
    closed;
}
```

This means Axom may use:

```axom
not imprisoned(John)
```

when `imprisoned(John)` cannot be proven.

Closed relations are useful for domains where the known database is treated as complete.

---

### Facts

Facts assert known relation instances.

```axom
fact human(Mary);
fact killed(John, Mary);
```

Facts must respect the declared relation types.

Given:

```axom
relation killed(killer: Person, victim: Person);
```

this is valid:

```axom
fact killed(John, Mary);
```

but this is invalid if `Brazil` is not a `Person`:

```axom
fact killed(John, Brazil);
```

---

### Explicit falsity

Axom supports explicit false facts:

```axom
fact false imprisoned(John);
```

This means:

```text
It is explicitly known that imprisoned(John) is false.
```

This is different from merely failing to prove `imprisoned(John)`.

---

### Truth status

Axom queries can return four statuses:

```text
true
false
unknown
conflict
```

#### `true`

Axom can prove the predicate.

```text
query murderer(John): true
```

#### `false`

Axom can prove explicit falsity.

```text
query imprisoned(John): false
```

#### `unknown`

Axom can prove neither the predicate nor its explicit falsity.

```text
query murderer(Mary): unknown
```

#### `conflict`

Axom can prove both the predicate and its explicit falsity.

```text
query imprisoned(John): conflict
```

This is useful for inconsistent knowledge bases.

---

### Rules

Rules define inference.

```axom
rule Homicide(killer: Person, victim: Person) {
    when killed(killer, victim) and human(victim) {
        infer murderer(killer);
    }
}
```

This means:

```text
For all killer: Person and victim: Person,
if killed(killer, victim) and human(victim),
then murderer(killer).
```

---

### Typed rule variables

Rule variables are declared in the rule header:

```axom
rule Homicide(killer: Person, victim: Person)
```

Inside the rule body, the same variable name refers to the same logical variable.

```axom
when killed(killer, victim) and human(victim)
```

This means the `victim` in `human(victim)` is the same `victim` from `killed(killer, victim)`.

This is central to Axom’s logic.

---

### Variable identity

This rule is correct:

```axom
rule Homicide(killer: Person, victim: Person) {
    when killed(killer, victim) and human(victim) {
        infer murderer(killer);
    }
}
```

This rule means something different:

```axom
rule BadHomicide(killer: Person, victim: Person, person: Person) {
    when killed(killer, victim) and human(person) {
        infer murderer(killer);
    }
}
```

The second rule says:

```text
If killer killed victim and some person is human, infer murderer(killer).
```

It does not require the victim to be human.

Axom treats variable names logically. If two occurrences should refer to the same entity, they must use the same 
variable name.

---

### Anonymous variable

Axom supports `_` as an anonymous variable.

```axom
rule Violent(killer: Person) {
    when killed(killer, _) {
        infer violent(killer);
    }
}
```

`_` means:

```text
There exists some value here, but I do not care which one.
```

Every `_` occurrence is independent.

---

### Conditions

Rules may have multiple conditions joined by `and`.

```axom
when killed(killer, victim) and human(victim)
```

Currently supported:

```axom
predicate(...)
not predicate(...)
```

---

### Negation-as-failure

Axom supports `not` in rule conditions:

```axom
rule JusticeFailure(person: Person) {
    when murderer(person) and not imprisoned(person) {
        infer unjust(person);
    }
}
```

This means:

```text
If person is a murderer and Axom cannot prove that person is imprisoned,
infer unjust(person).
```

`not` is not the same as explicit falsity.

```axom
not imprisoned(John)
```

means:

```text
imprisoned(John) cannot be proven.
```

Whereas:

```axom
fact false imprisoned(John);
```

means:

```text
imprisoned(John) is explicitly false.
```

To keep reasoning disciplined, Axom only allows `not` on closed relations.

---

### Patterns

Patterns are reusable logical conditions.

```axom
pattern HumanKilling(killer: Person, victim: Person) {
    killed(killer, victim) and human(victim)
}
```

A pattern is not a fact.
A pattern is not a rule.
A pattern is a named condition abstraction.

It can be used inside a rule:

```axom
rule Homicide(killer: Person, victim: Person) {
    when HumanKilling(killer, victim) {
        infer murderer(killer);
    }
}
```

This improves readability and avoids repeating complex conditions.

Conceptually:

```axom
HumanKilling(killer, victim)
```

expands to:

```axom
killed(killer, victim) and human(victim)
```

---

### Queries

Queries ask whether a predicate can be proven.

```axom
query murderer(John);
```

Possible result:

```text
query murderer(John) [ATEMPORAL]: true
```

---

### Find

`find` searches for values satisfying a predicate.

```axom
find murderer(person);
```

Possible result:

```text
find murderer(person) [ATEMPORAL]:
  person = John
```

Another example:

```axom
find killed(killer, victim);
```

Possible result:

```text
killer = John, victim = Mary
```

This is one of the most Prolog-like parts of Axom, but with more readable syntax.

---

### Explain

`explain` asks Axom to produce a proof tree.

```axom
explain murderer(John);
```

Possible result:

```text
explain murderer(John) [ATEMPORAL]:
true
proof:
- inferred murderer(John) by rule Homicide
  meaning: "A person who kills a human is inferred to be a murderer."
  ...
```

The goal is for every non-trivial inference to be inspectable.

---

### Describe

`describe` prints information about a relation, pattern, or rule.

```axom
describe killed;
describe HumanKilling;
describe Homicide;
```

Example:

```text
relation killed(killer: Person, victim: Person)
mode: closed
meaning: The killer caused the death of the victim.
```

---

## Time

Axom has experimental support for temporal annotations.

### Atemporal facts

By default, facts are `ATEMPORAL`.

```axom
fact human(Mary);
```

Equivalent to:

```axom
fact human(Mary) during ATEMPORAL;
```

### Point time

```axom
fact imprisoned(John) at 2027;
```

### Time range

```axom
fact president(Alice) during [2020, 2024];
```

### Always

```axom
fact human(John) during ALWAYS;
```

### Atemporal

```axom
fact same(John, John) during ATEMPORAL;
```

Current time support is early and intentionally simple. More advanced temporal inference is planned.

---

## Full example

```axom
type Person;

object John: Person;
object Mary: Person;
object Alice: Person;

relation human(person: Person) {
    closed;
    meaning "The entity is a human person.";
}

relation killed(killer: Person, victim: Person) {
    closed;
    meaning "The killer caused the death of the victim.";
}

relation imprisoned(person: Person) {
    closed;
    meaning "The person is imprisoned.";
}

relation murderer(person: Person) {
    open;
    meaning "The person is classified as a murderer.";
}

relation unjust(person: Person) {
    open;
    meaning "The person represents a case of failed justice.";
}

pattern HumanKilling(killer: Person, victim: Person) {
    killed(killer, victim) and human(victim)
}

fact human(Mary);
fact human(Alice);

fact killed(John, Mary);

fact false imprisoned(John);

rule Homicide(killer: Person, victim: Person) {
    meaning "A person who kills a human is inferred to be a murderer.";

    when HumanKilling(killer, victim) {
        infer murderer(killer);
    }
}

rule JusticeFailure(person: Person) {
    meaning "A murderer who is not imprisoned represents failed justice.";

    when murderer(person) and not imprisoned(person) {
        infer unjust(person);
    }
}

describe killed;
describe HumanKilling;
describe Homicide;
describe JusticeFailure;

query murderer(John);
query murderer(Mary);
query imprisoned(John);
query unjust(John);

find murderer(person);
find unjust(person);

explain unjust(John);
```

---

## Internal model

Axom is currently implemented as a Python interpreter using Lark for parsing.

The language is moving toward a Prolog-like, query-driven reasoning model.

### Relations as sets of tuples

A relation can be understood mathematically as a set of tuples.

```axom
relation killed(killer: Person, victim: Person);
fact killed(John, Mary);
```

means:

```text
killed ⊆ Person × Person
(John, Mary) ∈ killed
```

Axom does not need to store this as a graph.

A binary relation can be visualized as a graph edge:

```text
John --killed--> Mary
```

but internally it is more general to treat relations as tables of tuples.

This matters because not every relation is binary.

```axom
relation transferred(sender: Person, receiver: Person, amount: Money);
```

That is a ternary relation, not a simple graph edge.

---

### Query-driven reasoning

Earlier versions of Axom used forward chaining:

```text
derive every possible fact, then answer queries
```

The current direction is query-driven reasoning:

```text
start with a query,
try to prove it from facts, patterns, and rules,
build a proof tree as needed.
```

This is closer to the spirit of Prolog.

For example:

```axom
query murderer(John);
```

Axom tries to prove:

```text
murderer(John)
```

It finds a rule whose conclusion can match that goal:

```axom
infer murderer(killer);
```

Then it binds:

```text
killer = John
```

and tries to prove the rule conditions:

```axom
HumanKilling(John, victim)
```

which expands to:

```axom
killed(John, victim) and human(victim)
```

If Axom finds:

```axom
fact killed(John, Mary);
fact human(Mary);
```

then the proof succeeds.

---

### Indexing

For efficiency, facts and rules are indexed by relation name.

Instead of scanning every fact in the program, Axom can look up facts relevant to the current goal.

Conceptually:

```python
facts_by_relation = {
    "human": [...],
    "killed": [...],
}

clauses_by_head = {
    "murderer": [...],
}
```

This is an important step toward a more efficient reasoning engine.

---

## Current feature list

Axom currently supports:

* typed entities;
* typed objects;
* typed relation declarations;
* relation role names;
* relation metadata with `meaning`;
* open and closed relation modes;
* facts;
* explicit false facts;
* typed rule variables;
* multiple conditions with `and`;
* reusable patterns;
* anonymous variable `_`;
* negation-as-failure for closed relations;
* query;
* find;
* explain;
* describe;
* basic proof trees;
* basic time annotations;
* four-valued query status: `true`, `false`, `unknown`, `conflict`.

---

## Current limitations

Axom is experimental. Important limitations remain:

### No full Prolog engine yet

Axom is inspired by Prolog, but it is not a complete Prolog implementation.

Missing features include:

* full unification over compound terms;
* cuts;
* arithmetic predicates;
* lists;
* built-in recursion handling;
* tabling;
* advanced backtracking controls.

### Limited recursion support

Recursive rules require careful handling. Future versions should add memoization or tabling to avoid infinite 
proof search.

### Early time support

Temporal annotations exist, but deeper temporal reasoning is still limited.

### No module system yet

There is no `import`, package system, or standard library yet.

### No realities/theories yet

The planned architecture of separate `reality` and `theory` blocks is not implemented yet.

### No counterfactual assumptions yet

Syntax such as:

```axom
assuming imprisoned(John) {
    query unjust(John);
}
```

is planned but not implemented.

### No named argument calls yet

Relation roles exist, but calls are still positional:

```axom
killed(John, Mary)
```

Future versions may support:

```axom
killed(killer = John, victim = Mary)
```

---

## Roadmap

### 1. Named argument calls

Support:

```axom
fact killed(killer = John, victim = Mary);
```

This would reduce errors in relations with many arguments.

---

### 2. Realities

A `reality` would define a set of facts under consideration.

```axom
reality CaseA {
    fact human(Mary);
    fact killed(John, Mary);
}
```

Queries could then be scoped:

```axom
query murderer(John) in CaseA;
```

---

### 3. Theories

A `theory` would group rules.

```axom
theory CriminalLaw {
    rule Homicide(killer: Person, victim: Person) {
        when killed(killer, victim) and human(victim) {
            infer murderer(killer);
        }
    }
}
```

A reality could use a theory:

```axom
reality CaseA using CriminalLaw {
    fact human(Mary);
    fact killed(John, Mary);
}
```

This would make Axom suitable for comparing different rule systems over the same facts.

---

### 4. Counterfactual assumptions

Counterfactual blocks would temporarily modify a reality.

```axom
assuming imprisoned(John) {
    query unjust(John);
}
```

Meaning:

```text
Temporarily add imprisoned(John), answer the query, then discard the assumption.
```

This would allow Axom to answer “what if?” questions.

---

### 5. Relation properties

Relations could declare mathematical properties:

```axom
relation sibling(a: Person, b: Person) {
    symmetric;
}

relation ancestor(a: Person, b: Person) {
    transitive;
}
```

Axom could then generate implicit rules from those properties.

---

### 6. Better proof search

Future engine improvements:

* memoization;
* tabling;
* cycle detection;
* dependency graphs;
* argument-position indexing;
* improved performance for recursive rules.

---

### 7. Standard library

Possible standard libraries:

```text
logic.identity
logic.equality
graph.basic
time.basic
norms.deontic
law.basic
ethics.basic
```

---

## VS Code syntax highlighting

A local VS Code extension can be used to highlight `.ax` files.

Suggested language identity:

```text
Axom
```

Suggested file extension:

```text
.ax
```

---

## Development

Run an example:

```bash
axom examples/advanced.ax
```

or:

```bash
python3 main.py examples/advanced.ax
```

Validate JSON files for a VS Code extension if needed:

```bash
python3 -m json.tool ~/.vscode/extensions/alexandre.axom-syntax-0.0.1/package.json
python3 -m json.tool ~/.vscode/extensions/alexandre.axom-syntax-0.0.1/language-configuration.json
python3 -m json.tool ~/.vscode/extensions/alexandre.axom-syntax-0.0.1/syntaxes/axom.tmLanguage.json
```

---

## Git usage

Initialize the repository:

```bash
git init
git add .
git commit -m "Initial Axom language prototype"
```

Add the remote:

```bash
git remote add origin https://github.com/ajstourinho/axom.git
git branch -M main
git push -u origin main
```

---

## Philosophy

Axom is based on a simple idea:

> Programming can be the act of declaring a world of meanings and asking what follows.

In imperative programming, the programmer controls execution.

In Axom, the programmer defines:

* what entities exist;
* what relations mean;
* what facts are known;
* what rules are valid;
* what conclusions should be inferred.

Then Axom searches for consequences.

This makes Axom especially suitable for domains where reasoning, justification, and structure matter more than 
procedural control.

---

## Status

Axom is early-stage and experimental.

The current implementation is a prototype intended for language design exploration, not production use.

The near-term goal is to build a small but coherent reasoning language with:

* readable syntax;
* typed relations;
* query-driven inference;
* proof explanations;
* explicit unknowns;
* semantic annotations;
* reusable logical patterns.

Long term, Axom may evolve into a compact language for modeling legal systems, ethical theories, institutional 
rules, knowledge bases, and structured worlds of meaning.

---

## License

No license has been selected yet.

