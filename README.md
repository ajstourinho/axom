# Axom

**Axom** is a typed declarative reasoning language.

Axom programs describe entities, relations, facts, and rules. The interpreter then answers queries, searches for matching values, and explains inferred conclusions.

Axom files use the `.ax` extension.

```text
Entity → Relation → Fact → Rule → Inference
```

---

# Quick start

Clone the repository and enter the project:

```bash
git clone https://github.com/ajstourinho/axom.git
cd axom
```

Create a Python environment and install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install lark
```

Run an Axom file:

```bash
chmod +x axom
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
query likes(John, Mary) in Main [ATEMPORAL]: true
query likes(Mary, John) in Main [ATEMPORAL]: unknown
```

The program declares a type, two objects, a relation, one known fact, and two queries.

Axom can prove `likes(John, Mary)`. It cannot prove `likes(Mary, John)`, so the result is `unknown`.

`Main` is the default reality used when no explicit reality is selected.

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
explain ancestor(John, Mary);
```

Output:

```text
query ancestor(John, Mary) in Main [ATEMPORAL]: true

explain ancestor(John, Mary) in Main [ATEMPORAL]:
true
proof true:
- inferred ancestor(John, Mary) by rule ParentIsAncestor
  - fact parent(John, Mary) [fact ATEMPORAL]
```

The rule says that if `parent(parent, child)` is true, then `ancestor(parent, child)` is inferred.

---

# Language reference

## Types

Types define categories of objects.

```axom
type Person;
type Country;
type Crime;
```

A type declaration does not create an object. It only declares a category that objects and relation arguments can use.

---

## Objects

Objects are named entities with a type.

```axom
object John: Person;
object Mary: Person;
```

The type must already be declared.

```axom
type Person;
object John: Person;
```

---

## Relations

Relations define typed predicates.

```axom
relation killed(killer: Person, victim: Person);
```

A relation declaration specifies the relation name, argument roles, and argument types.

In this declaration:

```axom
relation killed(killer: Person, victim: Person);
```

`killer` is the role of the first argument and `victim` is the role of the second argument.

This fact:

```axom
fact killed(John, Mary);
```

means:

```text
killer = John
victim = Mary
```

Relation calls are positional by default.

---

## Named argument calls

Named argument calls use relation roles explicitly.

```axom
fact killed(killer = John, victim = Mary);
```

Named arguments can be written in any order.

```axom
fact killed(victim = Mary, killer = John);
```

This is equivalent to:

```axom
fact killed(John, Mary);
```

Do not mix positional and named arguments in the same call.

Valid:

```axom
fact killed(killer = John, victim = Mary);
```

Invalid:

```axom
fact killed(John, victim = Mary);
```

---

## Relation metadata

Relations can include metadata and properties.

```axom
relation killed(killer: Person, victim: Person) {
    closed;
    meaning "The killer caused the death of the victim.";
}
```

Supported relation metadata:

```axom
open;
closed;
meaning "...";
symmetric;
transitive;
inverseOf relationName;
```

`meaning` is printed by `describe` and included in proof output when available.

---

# Open and closed relations

Axom has two ways to treat missing information.

## Open relations

Use `open` when missing information should remain `unknown`.

```axom
type Person;

object John: Person;

relation guilty(person: Person) {
    open;
}

query guilty(John);
```

Output:

```text
query guilty(John) in Main [ATEMPORAL]: unknown
```

Axom returns `unknown` because no fact or rule proves `guilty(John)`.

---

## Closed relations

Use `closed` when the known facts are treated as complete for that relation inside `not` conditions.

```axom
type Person;

object John: Person;

relation imprisoned(person: Person) {
    closed;
}

query imprisoned(John);
```

Output:

```text
query imprisoned(John) in Main [ATEMPORAL]: unknown
```

A direct query still returns `unknown` unless Axom can prove truth or explicit falsity.

The difference is that closed relations can be used with `not` in rules.

```axom
type Person;

object John: Person;

relation murderer(person: Person) {
    open;
}

relation imprisoned(person: Person) {
    closed;
}

relation unjust(person: Person) {
    open;
}

fact murderer(John);

rule JusticeFailure(person: Person) {
    when murderer(person) and not imprisoned(person) {
        infer unjust(person);
    }
}

query unjust(John);
```

Output:

```text
query unjust(John) in Main [ATEMPORAL]: true
```

`not imprisoned(John)` succeeds because `imprisoned` is closed and Axom cannot prove `imprisoned(John)`.

To make a direct query return `false`, use an explicit false fact.

```axom
fact false imprisoned(John);
query imprisoned(John);
```

Output:

```text
query imprisoned(John) in Main [ATEMPORAL]: false
```

---

# Facts

Facts assert known relation instances.

```axom
fact human(Mary);
fact killed(John, Mary);
```

Facts must respect relation types.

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

This means that `imprisoned(John)` is known to be false.

Explicit falsity is different from `unknown`.

---

# Truth status

A query returns one of four statuses.

| Status | Meaning |
|---|---|
| `true` | Axom can prove the predicate |
| `false` | Axom can prove explicit falsity |
| `unknown` | Axom can prove neither truth nor explicit falsity |
| `conflict` | Axom can prove both truth and explicit falsity |

Example:

```axom
type Person;
object John: Person;

relation imprisoned(person: Person);

fact imprisoned(John);
fact false imprisoned(John);

query imprisoned(John);
```

Output:

```text
query imprisoned(John) in Main [ATEMPORAL]: conflict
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

A rule has a name, typed variables, conditions, and inferred conclusions.

This rule means:

```text
For every killer: Person and victim: Person,
if killed(killer, victim) and human(victim),
infer murderer(killer).
```

Rule variables are declared in the rule header.

```axom
rule Homicide(killer: Person, victim: Person)
```

The same variable name refers to the same logical value.

```axom
when killed(killer, victim) and human(victim)
```

The `victim` in `human(victim)` is the same `victim` from `killed(killer, victim)`.

---

# Conditions: `and`, `or`, and `not`

Conditions can use `and` and `or`.

```axom
rule Mortal(person: Person) {
    when human(person) or animal(person) {
        infer mortal(person);
    }
}
```

`and` binds tighter than `or`.

```axom
when a(x) and b(x) or c(x)
```

is interpreted as:

```text
(a(x) and b(x)) or c(x)
```

`not` is negation-as-failure and can only be used with closed relations.

```axom
rule JusticeFailure(person: Person) {
    when murderer(person) and not imprisoned(person) {
        infer unjust(person);
    }
}
```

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

`_` means that some value exists in that position, but its identity is irrelevant.

Each `_` is independent.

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

The pattern call:

```axom
HumanKilling(killer, victim)
```

expands logically to:

```axom
killed(killer, victim) and human(victim)
```

---

# Queries

Queries ask whether a concrete predicate can be proven.

```axom
query murderer(John);
```

Output:

```text
query murderer(John) in Main [ATEMPORAL]: true
```

Queries require concrete objects. Use `find` when variables are needed.

---

# Find

`find` searches for values that satisfy a predicate.

```axom
find murderer(person);
```

Output:

```text
find murderer(person) in Main [ATEMPORAL]:
  person = John
```

Another example:

```axom
find killed(killer, victim);
```

Output:

```text
find killed(killer, victim) in Main [ATEMPORAL]:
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
explain murderer(John) in Main [ATEMPORAL]:
true
proof true:
- inferred murderer(John) by rule Homicide
  meaning: "A person who kills a human is inferred to be a murderer."
  - fact killed(John, Mary) [fact ATEMPORAL]
  - fact human(Mary) [fact ATEMPORAL]
```

---

# Describe

`describe` prints information about a relation, pattern, rule, reality, or theory.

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

# Relation properties

Axom supports relation properties for binary relations.

## Symmetric

```axom
type Person;

object John: Person;
object Mary: Person;

relation sibling(a: Person, b: Person) {
    symmetric;
}

fact sibling(John, Mary);

query sibling(Mary, John);
```

Output:

```text
query sibling(Mary, John) in Main [ATEMPORAL]: true
```

If `sibling(John, Mary)` is true, Axom infers `sibling(Mary, John)`.

---

## Transitive

```axom
type Person;

object John: Person;
object Mary: Person;
object Alice: Person;

relation ancestor(a: Person, b: Person) {
    transitive;
}

fact ancestor(John, Mary);
fact ancestor(Mary, Alice);

query ancestor(John, Alice);
```

Output:

```text
query ancestor(John, Alice) in Main [ATEMPORAL]: true
```

If `ancestor(John, Mary)` and `ancestor(Mary, Alice)` are true, Axom infers `ancestor(John, Alice)`.

---

## inverseOf

```axom
type Person;

object John: Person;
object Mary: Person;

relation parent(parent: Person, child: Person);

relation child(child: Person, parent: Person) {
    inverseOf parent;
}

fact parent(John, Mary);

query child(Mary, John);
```

Output:

```text
query child(Mary, John) in Main [ATEMPORAL]: true
```

If `parent(John, Mary)` is true, Axom infers `child(Mary, John)`.

---

# Realities

A `reality` defines a named set of facts.

```axom
type Person;

object John: Person;
object Mary: Person;

relation human(person: Person);
relation killed(killer: Person, victim: Person);
relation murderer(person: Person);

rule Homicide(killer: Person, victim: Person) {
    when killed(killer, victim) and human(victim) {
        infer murderer(killer);
    }
}

reality CaseA {
    fact human(Mary);
    fact killed(John, Mary);
}

reality CaseB {
    fact human(Mary);
}

query murderer(John) in CaseA;
query murderer(John) in CaseB;
```

Output:

```text
query murderer(John) in CaseA [ATEMPORAL]: true
query murderer(John) in CaseB [ATEMPORAL]: unknown
```

The same rule is evaluated against different facts in different realities.

---

# Theories

A `theory` groups patterns and rules.

```axom
theory CriminalLaw {
    rule Homicide(killer: Person, victim: Person) {
        when killed(killer, victim) and human(victim) {
            infer murderer(killer);
        }
    }
}
```

A reality can use one or more theories.

```axom
reality CaseA using CriminalLaw {
    fact human(Mary);
    fact killed(John, Mary);
}

query murderer(John) in CaseA;
```

Global rules apply everywhere. Rules inside a theory apply only to realities that use that theory.

---

# Assuming blocks

`assuming` temporarily adds facts to a reality for the actions inside the block.

```axom
assuming imprisoned(John) in CaseA {
    query unjust(John);
    query imprisoned(John);
}
```

The assumption is only used inside the block. It does not permanently modify the reality.

Multiple assumptions can be written with a block.

```axom
assuming {
    fact imprisoned(John);
    fact false murderer(John);
} in CaseA {
    query unjust(John);
    query imprisoned(John);
    query murderer(John);
}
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

# Imports

Use `import` to include another Axom file.

```axom
import "common.ax";
```

Import paths are relative to the file that contains the import.

Imported statements are loaded before the rest of the current file.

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

relation animal(animal: Person) {
    closed;
}

relation killed(killer: Person, victim: Person) {
    closed;
    meaning "The killer caused the death of the victim.";
}

relation imprisoned(person: Person) {
    closed;
}

relation murderer(person: Person) {
    open;
}

relation unjust(person: Person) {
    open;
}

relation mortal(person: Person) {
    open;
}

pattern HumanKilling(killer: Person, victim: Person) {
    killed(killer, victim) and human(victim)
}

theory CriminalLaw {
    rule Homicide(killer: Person, victim: Person) {
        meaning "A person who kills a human is inferred to be a murderer.";

        when HumanKilling(killer, victim) {
            infer murderer(killer);
        }
    }

    rule JusticeFailure(person: Person) {
        when murderer(person) and not imprisoned(person) {
            infer unjust(person);
        }
    }

    rule Mortality(person: Person) {
        when human(person) or animal(person) {
            infer mortal(person);
        }
    }
}

reality CaseA using CriminalLaw {
    fact human(Mary);
    fact human(Alice);
    fact killed(victim = Mary, killer = John);
}

query murderer(John) in CaseA;
query unjust(John) in CaseA;
find mortal(person) in CaseA;
explain unjust(John) in CaseA;

assuming imprisoned(John) in CaseA {
    query unjust(John);
    query imprisoned(John);
}
```

Run:

```bash
./axom examples/advanced.ax
```
