# Axom

**Axom** is a typed declarative reasoning language.

It is used to describe entities, relations, facts, and rules, then ask what can be inferred from them.

Axom files use the `.ax` extension.

```text
Entity → Relation → Fact → Rule → Inference
```

---

# Quick start

Clone and enter the project:

```bash
git clone https://github.com/ajstourinho/axom.git
cd axom
```

Create a Python virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install lark
```

Make the Axom executable available:

```bash
chmod +x axom
```

Run an Axom file:

```bash
./axom examples/hello.ax
```

You can also run the interpreter directly:

```bash
python3 main.py examples/hello.ax
```

---

# Minimal example

```axom
type Person;

object John: Person;
object Mary: Person;

relation likes(person: Person, other: Person);

fact likes(John, Mary);

query likes(John, Mary);
query likes(Mary, John);
```

Output:

```text
query likes(John, Mary) [ATEMPORAL]: true
query likes(Mary, John) [ATEMPORAL]: unknown
```

This program declares:

```text
Person              a type
John, Mary          objects of type Person
likes               a relation between two people
likes(John, Mary)   a known fact
```

Axom can prove `likes(John, Mary)`.
Axom cannot prove `likes(Mary, John)`, so the result is `unknown`.

---

# Inference example

```axom
type Person;

object John: Person;
object Mary: Person;

relation parent(parent: Person, child: Person);
relation ancestor(ancestor: Person, descendant: Person);

fact parent(John, Mary);

rule ParentIsAncestor(parent: Person, child: Person) {
    when parent(parent, child) {
        infer ancestor(parent, child);
    }
}

query ancestor(John, Mary);
```

Output:

```text
query ancestor(John, Mary) [ATEMPORAL]: true
```

The rule says:

```text
if parent(parent, child) is true,
then ancestor(parent, child) is true.
```

Since Axom knows:

```axom
fact parent(John, Mary);
```

it derives:

```axom
ancestor(John, Mary)
```

---

# Explanation example

Axom can explain derived conclusions.

```axom
explain ancestor(John, Mary);
```

Output:

```text
explain ancestor(John, Mary) [ATEMPORAL]:
true
proof:
- inferred ancestor(John, Mary) by rule ParentIsAncestor
  - fact parent(John, Mary) [fact ATEMPORAL]
```

---

# Language basics

## Types

Types define categories.

```axom
type Person;
type Country;
type Crime;
```

A type does not create an object. It only declares a category that objects and relation arguments can use.

---

## Objects

Objects are named entities with a type.

```axom
object John: Person;
object Mary: Person;
```

The type must already be declared.

Valid:

```axom
type Person;
object John: Person;
```

Invalid:

```axom
object John: Person;
```

if `Person` was not declared.

---

## Relations

Relations define typed predicates.

```axom
relation killed(killer: Person, victim: Person);
```

A relation has:

```text
a name
argument roles
argument types
```

In this relation:

```axom
relation killed(killer: Person, victim: Person);
```

the first argument has role `killer`, and the second argument has role `victim`.

So this fact:

```axom
fact killed(John, Mary);
```

means:

```text
killer = John
victim = Mary
```

Relation calls are positional.

---

## Relation metadata

Relations may contain metadata.

```axom
relation killed(killer: Person, victim: Person) {
    closed;
    meaning "The killer caused the death of the victim.";
}
```

Supported metadata:

```axom
open;
closed;
meaning "...";
```

`meaning` is preserved by Axom and can be printed with `describe`.

---

# Open and closed relations

Axom distinguishes between open and closed relations.

## Open relation

```axom
relation guilty(person: Person) {
    open;
}
```

If Axom cannot prove `guilty(John)`, the result is:

```text
unknown
```

An open relation treats missing information as incomplete knowledge.

---

## Closed relation

```axom
relation imprisoned(person: Person) {
    closed;
}
```

A closed relation allows negation-as-failure.

```axom
not imprisoned(John)
```

means:

```text
Axom cannot prove imprisoned(John).
```

Closed relations are useful when the available facts are treated as complete for that relation.

---

# Facts

Facts assert known relation instances.

```axom
fact human(Mary);
fact killed(John, Mary);
```

Facts must respect relation types.

Example:

```axom
type Person;
type Country;

object John: Person;
object Brazil: Country;

relation human(person: Person);

fact human(John);
```

This is valid.

This is invalid:

```axom
fact human(Brazil);
```

because `Brazil` is a `Country`, not a `Person`.

---

# Explicit false facts

Axom supports explicit falsity.

```axom
fact false imprisoned(John);
```

This means:

```text
imprisoned(John) is known to be false.
```

This is different from `unknown`.

---

# Truth status

A query can return four statuses.

| Status     | Meaning                                           |
| ---------- | ------------------------------------------------- |
| `true`     | Axom can prove the predicate                      |
| `false`    | Axom can prove explicit falsity                   |
| `unknown`  | Axom can prove neither truth nor explicit falsity |
| `conflict` | Axom can prove both truth and explicit falsity    |

Example:

```axom
fact imprisoned(John);
fact false imprisoned(John);

query imprisoned(John);
```

Output:

```text
query imprisoned(John) [ATEMPORAL]: conflict
```

---

# Rules

Rules define inference.

```axom
rule Homicide(killer: Person, victim: Person) {
    when killed(killer, victim) and human(victim) {
        infer murderer(killer);
    }
}
```

A rule has:

```text
a name
typed variables
conditions
inferred conclusions
```

This rule means:

```text
For every killer: Person and victim: Person,
if killed(killer, victim) and human(victim),
then infer murderer(killer).
```

---

# Rule variables

Rule variables are declared in the rule header.

```axom
rule Homicide(killer: Person, victim: Person)
```

The same variable name refers to the same logical value.

```axom
when killed(killer, victim) and human(victim)
```

The `victim` in `human(victim)` is the same `victim` from `killed(killer, victim)`.

Correct:

```axom
rule Homicide(killer: Person, victim: Person) {
    when killed(killer, victim) and human(victim) {
        infer murderer(killer);
    }
}
```

Different meaning:

```axom
rule BadHomicide(killer: Person, victim: Person, person: Person) {
    when killed(killer, victim) and human(person) {
        infer murderer(killer);
    }
}
```

The second rule only requires some `person` to be human. It does not require the `victim` to be human.

---

# Anonymous variable

`_` is an anonymous variable.

```axom
rule Violent(killer: Person) {
    when killed(killer, _) {
        infer violent(killer);
    }
}
```

`_` means:

```text
some value exists here, but its identity is irrelevant.
```

Each `_` is independent.

---

# Conditions

Conditions are joined with `and`.

```axom
when killed(killer, victim) and human(victim)
```

Supported condition forms:

```axom
predicate(...)
not predicate(...)
```

Example:

```axom
rule JusticeFailure(person: Person) {
    when murderer(person) and not imprisoned(person) {
        infer unjust(person);
    }
}
```

`not` is negation-as-failure and is only valid for closed relations.

---

# Patterns

Patterns define reusable conditions.

```axom
pattern HumanKilling(killer: Person, victim: Person) {
    killed(killer, victim) and human(victim)
}
```

A pattern can be used inside a rule.

```axom
rule Homicide(killer: Person, victim: Person) {
    when HumanKilling(killer, victim) {
        infer murderer(killer);
    }
}
```

The pattern:

```axom
HumanKilling(killer, victim)
```

expands logically to:

```axom
killed(killer, victim) and human(victim)
```

Patterns make large rules easier to read.

---

# Queries

Queries ask whether a predicate can be proven.

```axom
query murderer(John);
```

Output:

```text
query murderer(John) [ATEMPORAL]: true
```

Queries use concrete objects.

Use `find` when the query contains variables.

---

# Find

`find` searches for values satisfying a predicate.

```axom
find murderer(person);
```

Output:

```text
find murderer(person) [ATEMPORAL]:
  person = John
```

Another example:

```axom
find killed(killer, victim);
```

Output:

```text
find killed(killer, victim) [ATEMPORAL]:
  killer = John, victim = Mary
```

---

# Explain

`explain` prints a proof tree.

```axom
explain murderer(John);
```

Output:

```text
explain murderer(John) [ATEMPORAL]:
true
proof:
- inferred murderer(John) by rule Homicide
  meaning: "A person who kills a human is inferred to be a murderer."
  - fact killed(John, Mary) [fact ATEMPORAL]
  - fact human(Mary) [fact ATEMPORAL]
```

---

# Describe

`describe` prints information about a relation, pattern, or rule.

```axom
describe killed;
describe HumanKilling;
describe Homicide;
```

Example output:

```text
relation killed(killer: Person, victim: Person)
mode: closed
meaning: The killer caused the death of the victim.
```

---

# Time

Facts are `ATEMPORAL` by default.

```axom
fact human(Mary);
```

Equivalent:

```axom
fact human(Mary) during ATEMPORAL;
```

Axom also supports point time, ranges, and always-true facts.

```axom
fact imprisoned(John) at 2027;
fact president(Alice) during [2020, 2024];
fact human(John) during ALWAYS;
fact identity(John, John) during ATEMPORAL;
```

Queries, finds, and explanations can include time.

```axom
query imprisoned(John) at 2027;
find president(person) at 2022;
explain imprisoned(John) at 2027;
```

---

# Complete example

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

Run:

```bash
./axom examples/advanced.ax
```

Expected output:

```text
relation killed(killer: Person, victim: Person)
mode: closed
meaning: The killer caused the death of the victim.

pattern HumanKilling(killer: Person, victim: Person)
condition: killed(killer, victim) and human(victim)

rule Homicide(killer: Person, victim: Person)
meaning: A person who kills a human is inferred to be a murderer.
when HumanKilling(killer, victim)
infer murderer(killer)

rule JusticeFailure(person: Person)
meaning: A murderer who is not imprisoned represents failed justice.
when murderer(person) and not imprisoned(person)
infer unjust(person)

query murderer(John) [ATEMPORAL]: true
query murderer(Mary) [ATEMPORAL]: unknown
query imprisoned(John) [ATEMPORAL]: false
query unjust(John) [ATEMPORAL]: true

find murderer(person) [ATEMPORAL]:
  person = John

find unjust(person) [ATEMPORAL]:
  person = John

explain unjust(John) [ATEMPORAL]:
true
proof:
- inferred unjust(John) by rule JusticeFailure
  meaning: "A murderer who is not imprisoned represents failed justice."
  - inferred murderer(John) by rule Homicide
    meaning: "A person who kills a human is inferred to be a murderer."
    - pattern HumanKilling: HumanKilling(John, Mary)
      - fact killed(John, Mary) [fact ATEMPORAL]
      - fact human(Mary) [fact ATEMPORAL]
  - not imprisoned(John)
```
