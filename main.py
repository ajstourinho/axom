from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Iterable
from lark import Lark, Transformer
import ast
import sys


Truth = str  # "true" or "false"
Term = str
Predicate = tuple[str, tuple[Term, ...]]
Bindings = dict[str, str]


class AxomError(Exception):
    pass


@dataclass(frozen=True)
class TypedArg:
    name: str
    type_name: str


@dataclass(frozen=True)
class Relation:
    name: str
    args: tuple[TypedArg, ...]
    meaning: Optional[str] = None
    closed: bool = False


@dataclass(frozen=True)
class Condition:
    predicate: Predicate
    naf: bool = False


@dataclass(frozen=True)
class Pattern:
    name: str
    args: tuple[TypedArg, ...]
    conditions: tuple[Condition, ...]


@dataclass(frozen=True)
class Rule:
    name: str
    variables: tuple[TypedArg, ...]
    conditions: tuple[Condition, ...]
    inferences: tuple[tuple[Truth, Predicate], ...]
    meaning: Optional[str] = None


@dataclass(frozen=True)
class TimeSpec:
    kind: str  # "ATEMPORAL", "ALWAYS", "POINT", "RANGE"
    start: Optional[int] = None
    end: Optional[int] = None


ATEMPORAL = TimeSpec("ATEMPORAL")
ALWAYS = TimeSpec("ALWAYS")


@dataclass(frozen=True)
class Fact:
    truth: Truth
    predicate: Predicate
    time: TimeSpec = ATEMPORAL


@dataclass(frozen=True)
class Proof:
    truth: Truth
    predicate: Predicate
    source: str
    rule_name: Optional[str] = None
    rule_meaning: Optional[str] = None
    children: tuple[Proof, ...] = ()
    absent: tuple[Predicate, ...] = ()


@dataclass(frozen=True)
class Solution:
    bindings: Bindings
    proof: Proof


@dataclass(frozen=True)
class Clause:
    truth: Truth
    head: Predicate
    body: tuple[Condition, ...]
    rule_name: str
    rule_meaning: Optional[str]


class AxomTransformer(Transformer):
    def statement(self, items):
        return items[0]

    def type_decl(self, items):
        return ("type", str(items[0]))

    def object_decl(self, items):
        return ("object", str(items[0]), str(items[1]))

    def typed_arg(self, items):
        return TypedArg(str(items[0]), str(items[1]))

    def typed_args(self, items):
        return tuple(items)

    def annotation(self, items):
        return ("meaning", ast.literal_eval(str(items[0])))

    def annotation_item(self, items):
        return items[0]

    def open_item(self, _items):
        return "open"

    def closed_item(self, _items):
        return "closed"

    def relation_end(self, items):
        metadata = {
            "meaning": None,
            "closed": False,
        }

        for item in items:
            if item == "open":
                metadata["closed"] = False
            elif item == "closed":
                metadata["closed"] = True
            elif isinstance(item, tuple) and item[0] == "meaning":
                metadata["meaning"] = item[1]

        return metadata

    def relation_decl(self, items):
        name = str(items[0])

        if len(items) == 2:
            args = tuple()
            metadata = items[1]
        else:
            args = items[1]
            metadata = items[2]

        return (
            "relation",
            Relation(
                name=name,
                args=args,
                meaning=metadata.get("meaning"),
                closed=metadata.get("closed", False),
            ),
        )

    def pattern_decl(self, items):
        name = str(items[0])

        if len(items) == 2:
            args = tuple()
            conditions = items[1]
        else:
            args = items[1]
            conditions = items[2]

        return ("pattern", Pattern(name, args, tuple(conditions)))

    def rule_decl(self, items):
        name = str(items[0])

        if len(items) == 2:
            variables = tuple()
            metadata, conditions, inferences = items[1]
        else:
            variables = items[1]
            metadata, conditions, inferences = items[2]

        return (
            "rule",
            Rule(
                name=name,
                variables=variables,
                conditions=tuple(conditions),
                inferences=tuple(inferences),
                meaning=metadata.get("meaning"),
            ),
        )

    def rule_body(self, items):
        metadata = {}
        conditions = []
        inferences = []

        for item in items:
            if isinstance(item, tuple) and item and item[0] == "meaning":
                metadata[item[0]] = item[1]
            elif isinstance(item, list):
                conditions = item
            else:
                inferences.append(item)

        return metadata, conditions, inferences

    def fact_decl(self, items):
        truth, predicate = items[0]
        time = items[1] if len(items) > 1 else ATEMPORAL
        return ("fact", Fact(truth, predicate, time))

    def query_decl(self, items):
        predicate = items[0]
        time = items[1] if len(items) > 1 else ATEMPORAL
        return ("query", predicate, time)

    def find_decl(self, items):
        predicate = items[0]
        time = items[1] if len(items) > 1 else ATEMPORAL
        return ("find", predicate, time)

    def explain_decl(self, items):
        predicate = items[0]
        time = items[1] if len(items) > 1 else ATEMPORAL
        return ("explain", predicate, time)

    def describe_decl(self, items):
        return ("describe", str(items[0]))

    def true_predicate(self, items):
        return ("true", items[0])

    def false_predicate(self, items):
        return ("false", items[0])

    def infer_stmt(self, items):
        return items[0]

    def condition(self, items):
        return list(items)

    def positive_condition(self, items):
        return Condition(items[0], naf=False)

    def naf_condition(self, items):
        return Condition(items[0], naf=True)

    def predicate(self, items):
        name = str(items[0])
        args = tuple(str(item) for item in items[1:])
        return name, args

    def term(self, items):
        return str(items[0])

    def time_at(self, items):
        value = int(str(items[0]))
        return TimeSpec("POINT", value, value)

    def time_range(self, items):
        start = int(str(items[0]))
        end = int(str(items[1]))

        if end < start:
            raise AxomError(f"invalid time range [{start}, {end}]")

        return TimeSpec("RANGE", start, end)

    def time_always(self, _items):
        return ALWAYS

    def time_atemporal(self, _items):
        return ATEMPORAL

    def NAME(self, token):
        return str(token)

    def INT(self, token):
        return str(token)


def is_variable(term: str) -> bool:
    return term != "_" and bool(term) and term[0].islower()


def is_anonymous(term: str) -> bool:
    return term == "_"


def variables_in(predicate: Predicate) -> set[str]:
    return {term for term in predicate[1] if is_variable(term)}


def format_predicate(predicate: Predicate) -> str:
    name, args = predicate
    return f"{name}({', '.join(args)})"


def format_truth_predicate(truth: Truth, predicate: Predicate) -> str:
    if truth == "true":
        return format_predicate(predicate)
    return f"false {format_predicate(predicate)}"


def format_time(time: TimeSpec) -> str:
    if time.kind == "ATEMPORAL":
        return "ATEMPORAL"
    if time.kind == "ALWAYS":
        return "ALWAYS"
    if time.kind == "POINT":
        return f"at {time.start}"
    if time.kind == "RANGE":
        return f"during [{time.start}, {time.end}]"
    return time.kind


def format_relation(relation: Relation) -> str:
    args = ", ".join(f"{arg.name}: {arg.type_name}" for arg in relation.args)
    return f"{relation.name}({args})"


def format_condition(condition: Condition) -> str:
    prefix = "not " if condition.naf else ""
    return prefix + format_predicate(condition.predicate)


def applies_at(fact_time: TimeSpec, query_time: TimeSpec) -> bool:
    if fact_time.kind in {"ATEMPORAL", "ALWAYS"}:
        return True

    if query_time.kind == "ATEMPORAL":
        return fact_time.kind == "ATEMPORAL"

    if query_time.kind == "ALWAYS":
        return fact_time.kind == "ALWAYS"

    if query_time.kind == "POINT":
        point = query_time.start

        if fact_time.kind == "POINT":
            return fact_time.start == point

        if fact_time.kind == "RANGE":
            return fact_time.start <= point <= fact_time.end

    if query_time.kind == "RANGE":
        if fact_time.kind == "POINT":
            return query_time.start <= fact_time.start <= query_time.end

        if fact_time.kind == "RANGE":
            return not (
                fact_time.end < query_time.start
                or fact_time.start > query_time.end
            )

    return False


def canonicalize_predicate(predicate: Predicate) -> Predicate:
    name, args = predicate
    counter = 0
    new_args = []

    for arg in args:
        if is_anonymous(arg):
            new_args.append(f"__anon_{counter}")
            counter += 1
        else:
            new_args.append(arg)

    return name, tuple(new_args)


def apply_bindings(predicate: Predicate, bindings: Bindings) -> Predicate:
    name, args = predicate
    resolved = []

    for arg in args:
        if is_anonymous(arg):
            resolved.append(arg)
        else:
            resolved.append(bindings.get(arg, arg))

    return name, tuple(resolved)


def merge_bindings(left: Bindings, right: Bindings) -> Optional[Bindings]:
    merged = dict(left)

    for key, value in right.items():
        if key in merged and merged[key] != value:
            return None

        merged[key] = value

    return merged


def unify(left: Predicate, right: Predicate, bindings: Optional[Bindings] = None) -> Optional[Bindings]:
    if bindings is None:
        bindings = {}

    left_name, left_args = left
    right_name, right_args = right

    if left_name != right_name:
        return None

    if len(left_args) != len(right_args):
        return None

    result = dict(bindings)

    for left_arg, right_arg in zip(left_args, right_args):
        if is_anonymous(left_arg) or is_anonymous(right_arg):
            continue

        left_bound = result.get(left_arg, left_arg) if is_variable(left_arg) else left_arg
        right_bound = result.get(right_arg, right_arg) if is_variable(right_arg) else right_arg

        if is_variable(left_bound):
            result[left_bound] = right_bound
        elif is_variable(right_bound):
            result[right_bound] = left_bound
        elif left_bound != right_bound:
            return None

    return result


def is_ground(predicate: Predicate) -> bool:
    return not any(is_variable(arg) or is_anonymous(arg) for arg in predicate[1])


class Program:
    def __init__(self) -> None:
        self.types: set[str] = set()
        self.objects: dict[str, str] = {}
        self.relations: dict[str, Relation] = {}
        self.patterns: dict[str, Pattern] = {}
        self.rules: dict[str, Rule] = {}

        self.facts: list[Fact] = []
        self.facts_by_relation: dict[tuple[Truth, str], list[Fact]] = {}

        self.clauses_by_head: dict[tuple[Truth, str], list[Clause]] = {}

        self.queries: list[tuple[Predicate, TimeSpec]] = []
        self.finds: list[tuple[Predicate, TimeSpec]] = []
        self.explanations: list[tuple[Predicate, TimeSpec]] = []
        self.descriptions: list[str] = []

    def add_fact(self, fact: Fact) -> None:
        self.facts.append(fact)
        key = (fact.truth, fact.predicate[0])
        self.facts_by_relation.setdefault(key, []).append(fact)

    def add_rule(self, rule: Rule) -> None:
        self.rules[rule.name] = rule

        for truth, head in rule.inferences:
            clause = Clause(
                truth=truth,
                head=head,
                body=rule.conditions,
                rule_name=rule.name,
                rule_meaning=rule.meaning,
            )

            self.clauses_by_head.setdefault((truth, head[0]), []).append(clause)


def relation_or_pattern_arity(program: Program, name: str) -> int:
    if name in program.relations:
        return len(program.relations[name].args)

    if name in program.patterns:
        return len(program.patterns[name].args)

    raise AxomError(f"{name} is neither a declared relation nor a pattern")


def expected_arg_types(program: Program, name: str) -> tuple[str, ...]:
    if name in program.relations:
        return tuple(arg.type_name for arg in program.relations[name].args)

    if name in program.patterns:
        return tuple(arg.type_name for arg in program.patterns[name].args)

    raise AxomError(f"{name} is neither a declared relation nor a pattern")


def validate_predicate(
    program: Program,
    predicate: Predicate,
    variable_types: Optional[dict[str, str]],
    allow_variables: bool,
    allow_patterns: bool,
    context: str,
) -> None:
    name, args = predicate

    if name in program.patterns:
        if not allow_patterns:
            raise AxomError(f"{context}: pattern {name} is not allowed here")
    elif name not in program.relations:
        raise AxomError(f"{context}: relation or pattern {name} is not declared")

    expected_types = expected_arg_types(program, name)

    if len(args) != len(expected_types):
        raise AxomError(
            f"{context}: {format_predicate(predicate)} has arity {len(args)}, "
            f"but {name} expects {len(expected_types)}"
        )

    if variable_types is None:
        variable_types = {}

    for term, expected_type in zip(args, expected_types):
        if is_anonymous(term):
            continue

        if is_variable(term):
            if not allow_variables:
                raise AxomError(f"{context}: variable {term} is not allowed here")

            previous = variable_types.get(term)

            if previous is not None and previous != expected_type:
                raise AxomError(
                    f"{context}: variable {term} used as both "
                    f"{previous} and {expected_type}"
                )

            variable_types[term] = expected_type
            continue

        if term not in program.objects:
            raise AxomError(f"{context}: object {term} is not declared")

        actual_type = program.objects[term]

        if actual_type != expected_type:
            raise AxomError(
                f"{context}: object {term} has type {actual_type}, "
                f"but {name} expects {expected_type}"
            )


def validate_program(program: Program) -> None:
    for object_name, type_name in program.objects.items():
        if type_name not in program.types:
            raise AxomError(f"object {object_name} uses undeclared type {type_name}")

    for relation in program.relations.values():
        for arg in relation.args:
            if arg.type_name not in program.types:
                raise AxomError(
                    f"relation {relation.name} uses undeclared type {arg.type_name}"
                )

    for pattern in program.patterns.values():
        variable_types = {arg.name: arg.type_name for arg in pattern.args}

        for arg in pattern.args:
            if arg.type_name not in program.types:
                raise AxomError(
                    f"pattern {pattern.name} uses undeclared type {arg.type_name}"
                )

        for condition in pattern.conditions:
            validate_predicate(
                program=program,
                predicate=condition.predicate,
                variable_types=variable_types,
                allow_variables=True,
                allow_patterns=True,
                context=f"pattern {pattern.name}",
            )

    for fact in program.facts:
        validate_predicate(
            program=program,
            predicate=fact.predicate,
            variable_types=None,
            allow_variables=False,
            allow_patterns=False,
            context="fact",
        )

    for rule in program.rules.values():
        variable_types = {arg.name: arg.type_name for arg in rule.variables}

        for arg in rule.variables:
            if arg.type_name not in program.types:
                raise AxomError(
                    f"rule {rule.name} uses undeclared type {arg.type_name}"
                )

        bound_variables: set[str] = set()

        for condition in rule.conditions:
            validate_predicate(
                program=program,
                predicate=condition.predicate,
                variable_types=variable_types,
                allow_variables=True,
                allow_patterns=True,
                context=f"rule {rule.name}",
            )

            vars_here = variables_in(condition.predicate)

            if condition.naf:
                unsafe = vars_here - bound_variables

                if unsafe:
                    raise AxomError(
                        f"rule {rule.name}: unsafe negation uses unbound variable(s): "
                        + ", ".join(sorted(unsafe))
                    )

                if condition.predicate[0] in program.relations:
                    relation = program.relations[condition.predicate[0]]

                    if not relation.closed:
                        raise AxomError(
                            f"rule {rule.name}: not {format_predicate(condition.predicate)} "
                            f"requires relation {relation.name} to be closed"
                        )

            else:
                bound_variables.update(vars_here)

        for truth, head in rule.inferences:
            validate_predicate(
                program=program,
                predicate=head,
                variable_types=variable_types,
                allow_variables=True,
                allow_patterns=False,
                context=f"rule {rule.name}",
            )

            unbound = variables_in(head) - bound_variables

            if unbound:
                raise AxomError(
                    f"rule {rule.name}: inference uses unbound variable(s): "
                    + ", ".join(sorted(unbound))
                )

    for predicate, _time in program.queries:
        validate_predicate(
            program=program,
            predicate=predicate,
            variable_types=None,
            allow_variables=False,
            allow_patterns=False,
            context="query",
        )

    for predicate, _time in program.explanations:
        validate_predicate(
            program=program,
            predicate=predicate,
            variable_types=None,
            allow_variables=False,
            allow_patterns=False,
            context="explain",
        )

    for predicate, _time in program.finds:
        variable_types: dict[str, str] = {}

        validate_predicate(
            program=program,
            predicate=predicate,
            variable_types=variable_types,
            allow_variables=True,
            allow_patterns=False,
            context="find",
        )


class Solver:
    def __init__(self, program: Program) -> None:
        self.program = program

    def solve_truth(
        self,
        truth: Truth,
        goal: Predicate,
        time: TimeSpec,
        bindings: Optional[Bindings] = None,
        depth: int = 0,
        visited: Optional[set[tuple[Truth, Predicate]]] = None,
    ) -> Iterable[Solution]:
        if bindings is None:
            bindings = {}

        if visited is None:
            visited = set()

        goal = apply_bindings(goal, bindings)
        visit_key = (truth, goal)

        if visit_key in visited:
            return

        next_visited = set(visited)
        next_visited.add(visit_key)

        # 1. Facts
        for fact in self.program.facts_by_relation.get((truth, goal[0]), []):
            if not applies_at(fact.time, time):
                continue

            fact_predicate = fact.predicate
            new_bindings = unify(goal, fact_predicate, bindings)

            if new_bindings is None:
                continue

            yield Solution(
                new_bindings,
                Proof(
                    truth=truth,
                    predicate=apply_bindings(goal, new_bindings),
                    source=f"fact {format_time(fact.time)}",
                ),
            )

        # 2. Patterns. Patterns are positive-only virtual predicates.
        if truth == "true" and goal[0] in self.program.patterns:
            pattern = self.program.patterns[goal[0]]
            pattern_head = (pattern.name, tuple(arg.name for arg in pattern.args))
            new_bindings = unify(pattern_head, goal, bindings)

            if new_bindings is not None:
                for solution in self.solve_conditions(
                    pattern.conditions,
                    time,
                    new_bindings,
                    depth + 1,
                    next_visited,
                ):
                    yield Solution(
                        solution.bindings,
                        Proof(
                            truth="true",
                            predicate=apply_bindings(goal, solution.bindings),
                            source=f"pattern {pattern.name}",
                            children=(solution.proof,),
                        ),
                    )

        # 3. Rules
        for clause in self.program.clauses_by_head.get((truth, goal[0]), []):
            new_bindings = unify(clause.head, goal, bindings)

            if new_bindings is None:
                continue

            for body_solution in self.solve_conditions(
                clause.body,
                time,
                new_bindings,
                depth + 1,
                next_visited,
            ):
                proven_head = apply_bindings(clause.head, body_solution.bindings)

                yield Solution(
                    body_solution.bindings,
                    Proof(
                        truth=truth,
                        predicate=proven_head,
                        source="rule",
                        rule_name=clause.rule_name,
                        rule_meaning=clause.rule_meaning,
                        children=(body_solution.proof,),
                    ),
                )

    def solve_conditions(
        self,
        conditions: tuple[Condition, ...],
        time: TimeSpec,
        bindings: Bindings,
        depth: int,
        visited: set[tuple[Truth, Predicate]],
    ) -> Iterable[Solution]:
        if not conditions:
            yield Solution(
                bindings,
                Proof(
                    truth="true",
                    predicate=("__body__", tuple()),
                    source="body",
                ),
            )
            return

        first = conditions[0]
        rest = conditions[1:]
        applied = apply_bindings(first.predicate, bindings)

        if first.naf:
            if not is_ground(applied):
                raise AxomError(
                    f"unsafe negation at runtime: {format_predicate(first.predicate)}"
                )

            positive_exists = any(
                self.solve_truth(
                    "true",
                    applied,
                    time,
                    bindings,
                    depth + 1,
                    visited,
                )
            )

            if positive_exists:
                return

            for rest_solution in self.solve_conditions(
                rest,
                time,
                bindings,
                depth + 1,
                visited,
            ):
                yield Solution(
                    rest_solution.bindings,
                    Proof(
                        truth="true",
                        predicate=("__not__", tuple()),
                        source="not",
                        absent=(applied,),
                        children=(rest_solution.proof,),
                    ),
                )

            return

        for first_solution in self.solve_truth(
            "true",
            applied,
            time,
            bindings,
            depth + 1,
            visited,
        ):
            for rest_solution in self.solve_conditions(
                rest,
                time,
                first_solution.bindings,
                depth + 1,
                visited,
            ):
                yield Solution(
                    rest_solution.bindings,
                    Proof(
                        truth="true",
                        predicate=("__and__", tuple()),
                        source="and",
                        children=(first_solution.proof, rest_solution.proof),
                    ),
                )

    def status(self, predicate: Predicate, time: TimeSpec) -> str:
        true_exists = any(self.solve_truth("true", predicate, time))
        false_exists = any(self.solve_truth("false", predicate, time))

        if true_exists and false_exists:
            return "conflict"
        if true_exists:
            return "true"
        if false_exists:
            return "false"
        return "unknown"

    def find(self, predicate: Predicate, time: TimeSpec) -> list[Bindings]:
        results = []

        for solution in self.solve_truth("true", predicate, time):
            bindings = {
                key: value
                for key, value in solution.bindings.items()
                if key in variables_in(predicate)
            }

            if bindings not in results:
                results.append(bindings)

        return results

    def explain(self, predicate: Predicate, time: TimeSpec) -> Optional[Proof]:
        for solution in self.solve_truth("true", predicate, time):
            return solution.proof

        return None


def print_proof(proof: Proof, depth: int = 0) -> None:
    indent = "  " * depth

    if proof.predicate[0] in {"__body__", "__and__"}:
        for child in proof.children:
            print_proof(child, depth)
        return

    if proof.predicate[0] == "__not__":
        for absent in proof.absent:
            print(f"{indent}- not {format_predicate(absent)}")
        for child in proof.children:
            print_proof(child, depth)
        return

    if proof.source.startswith("fact"):
        print(
            f"{indent}- fact {format_truth_predicate(proof.truth, proof.predicate)} "
            f"[{proof.source}]"
        )
        return

    if proof.source.startswith("pattern"):
        print(f"{indent}- pattern {proof.source}: {format_predicate(proof.predicate)}")
        for child in proof.children:
            print_proof(child, depth + 1)
        return

    if proof.source == "rule":
        print(
            f"{indent}- inferred {format_truth_predicate(proof.truth, proof.predicate)} "
            f"by rule {proof.rule_name}"
        )

        if proof.rule_meaning:
            print(f'{indent}  meaning: "{proof.rule_meaning}"')

        for child in proof.children:
            print_proof(child, depth + 1)


def load_program(filename: str):
    grammar_path = Path(__file__).resolve().parent / "grammar.lark"

    with open(grammar_path) as file:
        grammar = file.read()

    parser = Lark(
        grammar,
        start="start",
        parser="lalr",
        transformer=AxomTransformer(),
    )

    with open(filename) as file:
        source = file.read()

    return parser.parse(source)


def build_program(tree) -> Program:
    program = Program()

    for statement in tree.children:
        kind = statement[0]

        if kind == "type":
            program.types.add(statement[1])

        elif kind == "object":
            program.objects[statement[1]] = statement[2]

        elif kind == "relation":
            relation = statement[1]
            program.relations[relation.name] = relation

        elif kind == "pattern":
            pattern = statement[1]
            program.patterns[pattern.name] = pattern

        elif kind == "fact":
            program.add_fact(statement[1])

        elif kind == "rule":
            program.add_rule(statement[1])

        elif kind == "query":
            program.queries.append((statement[1], statement[2]))

        elif kind == "find":
            program.finds.append((statement[1], statement[2]))

        elif kind == "explain":
            program.explanations.append((statement[1], statement[2]))

        elif kind == "describe":
            program.descriptions.append(statement[1])

    return program


def describe(program: Program, name: str) -> None:
    if name in program.relations:
        relation = program.relations[name]
        status = "closed" if relation.closed else "open"
        print(f"relation {format_relation(relation)}")
        print(f"mode: {status}")
        print(f"meaning: {relation.meaning or '<none>'}")
        print()
        return

    if name in program.patterns:
        pattern = program.patterns[name]
        args = ", ".join(f"{arg.name}: {arg.type_name}" for arg in pattern.args)
        print(f"pattern {pattern.name}({args})")
        print("condition: " + " and ".join(format_condition(c) for c in pattern.conditions))
        print()
        return

    if name in program.rules:
        rule = program.rules[name]
        args = ", ".join(f"{arg.name}: {arg.type_name}" for arg in rule.variables)
        print(f"rule {rule.name}({args})")
        print(f"meaning: {rule.meaning or '<none>'}")
        print("when " + " and ".join(format_condition(c) for c in rule.conditions))

        for truth, predicate in rule.inferences:
            print(f"infer {format_truth_predicate(truth, predicate)}")

        print()
        return

    print(f"describe {name}: not found")
    print()


def main() -> None:
    if len(sys.argv) != 2:
        print("usage: axom <file.ax>")
        sys.exit(1)

    try:
        tree = load_program(sys.argv[1])
        program = build_program(tree)
        validate_program(program)

        solver = Solver(program)

        for name in program.descriptions:
            describe(program, name)

        for predicate, time in program.queries:
            print(
                f"query {format_predicate(predicate)} [{format_time(time)}]: "
                f"{solver.status(predicate, time)}"
            )

        for predicate, time in program.finds:
            print(f"find {format_predicate(predicate)} [{format_time(time)}]:")

            results = solver.find(predicate, time)

            if not results:
                print("  no results")
            else:
                for result in results:
                    if not result:
                        print("  true")
                    else:
                        formatted = ", ".join(f"{k} = {v}" for k, v in sorted(result.items()))
                        print(f"  {formatted}")

            print()

        for predicate, time in program.explanations:
            print(f"explain {format_predicate(predicate)} [{format_time(time)}]:")

            status = solver.status(predicate, time)
            print(status)

            if status in {"true", "conflict"}:
                proof = solver.explain(predicate, time)

                if proof:
                    print("proof:")
                    print_proof(proof)

            print()

    except AxomError as error:
        print(f"Axom error: {error}")
        sys.exit(1)


if __name__ == "__main__":
    main()