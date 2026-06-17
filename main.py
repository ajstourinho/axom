from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, Iterable, Any
from lark import Lark, Transformer, UnexpectedInput
import ast
import sys


Truth = str  # "true" or "false"
Term = str
Bindings = dict[str, str]


class AxomError(Exception):
    pass


# -----------------------------
# Core data model
# -----------------------------


@dataclass(frozen=True)
class TypedArg:
    name: str
    type_name: str


@dataclass(frozen=True)
class CallArg:
    role: Optional[str]
    term: str


@dataclass(frozen=True)
class RawPredicate:
    name: str
    args: tuple[CallArg, ...]


@dataclass(frozen=True)
class Predicate:
    name: str
    args: tuple[str, ...]


@dataclass(frozen=True)
class TimeSpec:
    kind: str  # "ATEMPORAL", "ALWAYS", "POINT", "RANGE"
    start: Optional[int] = None
    end: Optional[int] = None


ATEMPORAL = TimeSpec("ATEMPORAL")
ALWAYS = TimeSpec("ALWAYS")


@dataclass(frozen=True)
class Relation:
    name: str
    args: tuple[TypedArg, ...]
    meaning: Optional[str] = None
    closed: bool = False
    symmetric: bool = False
    transitive: bool = False
    inverse_of: Optional[str] = None


@dataclass(frozen=True)
class Fact:
    truth: Truth
    predicate: Predicate
    time: TimeSpec = ATEMPORAL


@dataclass(frozen=True)
class RawFact:
    truth: Truth
    predicate: RawPredicate
    time: TimeSpec = ATEMPORAL


@dataclass(frozen=True)
class Atom:
    predicate: Predicate
    naf: bool = False


@dataclass(frozen=True)
class RawAtom:
    predicate: RawPredicate
    naf: bool = False


@dataclass(frozen=True)
class AndExpr:
    items: tuple[Any, ...]


@dataclass(frozen=True)
class OrExpr:
    items: tuple[Any, ...]


ConditionExpr = Atom | AndExpr | OrExpr
RawConditionExpr = RawAtom | AndExpr | OrExpr


@dataclass(frozen=True)
class Pattern:
    name: str
    args: tuple[TypedArg, ...]
    condition: ConditionExpr


@dataclass(frozen=True)
class RawPattern:
    name: str
    args: tuple[TypedArg, ...]
    condition: RawConditionExpr


@dataclass(frozen=True)
class Rule:
    name: str
    variables: tuple[TypedArg, ...]
    condition: ConditionExpr
    inferences: tuple[tuple[Truth, Predicate], ...]
    meaning: Optional[str] = None


@dataclass(frozen=True)
class RawRule:
    name: str
    variables: tuple[TypedArg, ...]
    condition: RawConditionExpr
    inferences: tuple[tuple[Truth, RawPredicate], ...]
    meaning: Optional[str] = None


@dataclass(frozen=True)
class Theory:
    name: str
    patterns: dict[str, Pattern] = field(default_factory=dict)
    rules: dict[str, Rule] = field(default_factory=dict)


@dataclass(frozen=True)
class RawTheory:
    name: str
    patterns: dict[str, RawPattern] = field(default_factory=dict)
    rules: dict[str, RawRule] = field(default_factory=dict)


@dataclass(frozen=True)
class Reality:
    name: str
    using: tuple[str, ...] = tuple()
    facts: tuple[Fact, ...] = tuple()


@dataclass(frozen=True)
class RawReality:
    name: str
    using: tuple[str, ...] = tuple()
    facts: tuple[RawFact, ...] = tuple()


@dataclass(frozen=True)
class Action:
    kind: str  # "query", "find", "explain"
    predicate: Predicate
    time: TimeSpec = ATEMPORAL
    reality: Optional[str] = None


@dataclass(frozen=True)
class RawAction:
    kind: str
    predicate: RawPredicate
    time: TimeSpec = ATEMPORAL
    reality: Optional[str] = None


@dataclass(frozen=True)
class AssumingBlock:
    assumptions: tuple[Fact, ...]
    base_reality: str
    actions: tuple[Action, ...]


@dataclass(frozen=True)
class RawAssumingBlock:
    assumptions: tuple[RawFact, ...]
    base_reality: str
    actions: tuple[RawAction, ...]


@dataclass(frozen=True)
class Proof:
    truth: Truth
    predicate: Predicate
    source: str
    meaning: Optional[str] = None
    children: tuple["Proof", ...] = tuple()
    absent: tuple[Predicate, ...] = tuple()


@dataclass(frozen=True)
class FactKey:
    truth: Truth
    predicate: Predicate


@dataclass(frozen=True)
class EvalContext:
    bindings: Bindings
    proofs: tuple[Proof, ...] = tuple()
    absent: tuple[Predicate, ...] = tuple()


class RawProgram:
    def __init__(self) -> None:
        self.types: set[str] = set()
        self.objects: dict[str, str] = {}
        self.relations: dict[str, Relation] = {}
        self.global_patterns: dict[str, RawPattern] = {}
        self.global_rules: dict[str, RawRule] = {}
        self.theories: dict[str, RawTheory] = {}
        self.realities: dict[str, RawReality] = {}
        self.main_facts: list[RawFact] = []
        self.actions: list[RawAction] = []
        self.assuming_blocks: list[RawAssumingBlock] = []
        self.descriptions: list[str] = []


class Program:
    def __init__(self) -> None:
        self.types: set[str] = set()
        self.objects: dict[str, str] = {}
        self.relations: dict[str, Relation] = {}
        self.global_patterns: dict[str, Pattern] = {}
        self.global_rules: dict[str, Rule] = {}
        self.theories: dict[str, Theory] = {}
        self.realities: dict[str, Reality] = {}
        self.actions: list[Action] = []
        self.assuming_blocks: list[AssumingBlock] = []
        self.descriptions: list[str] = []


# -----------------------------
# Parser transformer
# -----------------------------


class AxomTransformer(Transformer):
    def statement(self, items):
        return items[0]

    def import_decl(self, items):
        return ("import", ast.literal_eval(str(items[0])))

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
        return ("open", True)

    def closed_item(self, _items):
        return ("closed", True)

    def symmetric_item(self, _items):
        return ("symmetric", True)

    def transitive_item(self, _items):
        return ("transitive", True)

    def inverse_item(self, items):
        return ("inverseOf", str(items[-1]))

    def relation_end(self, items):
        metadata = {
            "meaning": None,
            "closed": False,
            "symmetric": False,
            "transitive": False,
            "inverseOf": None,
        }

        for key, value in items:
            if key == "open":
                metadata["closed"] = False
            elif key == "closed":
                metadata["closed"] = True
            elif key == "meaning":
                metadata["meaning"] = value
            elif key == "symmetric":
                metadata["symmetric"] = True
            elif key == "transitive":
                metadata["transitive"] = True
            elif key == "inverseOf":
                metadata["inverseOf"] = value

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
                meaning=metadata["meaning"],
                closed=metadata["closed"],
                symmetric=metadata["symmetric"],
                transitive=metadata["transitive"],
                inverse_of=metadata["inverseOf"],
            ),
        )

    def positional_arg(self, items):
        return CallArg(None, str(items[0]))

    def named_arg(self, items):
        return CallArg(str(items[0]), str(items[1]))

    def call_args(self, items):
        return tuple(items)

    def predicate(self, items):
        name = str(items[0])
        args = items[1] if len(items) > 1 else tuple()
        return RawPredicate(name, args)

    def true_predicate(self, items):
        return ("true", items[0])

    def false_predicate(self, items):
        return ("false", items[0])

    def fact_decl(self, items):
        truth, predicate = items[0]
        time = items[1] if len(items) > 1 else ATEMPORAL
        return ("fact", RawFact(truth, predicate, time))

    def query_decl(self, items):
        predicate = items[0]
        time = ATEMPORAL
        reality = None

        for item in items[1:]:
            if isinstance(item, TimeSpec):
                time = item
            elif isinstance(item, tuple) and item[0] == "in":
                reality = item[1]

        return ("query", RawAction("query", predicate, time, reality))

    def find_decl(self, items):
        predicate = items[0]
        time = ATEMPORAL
        reality = None

        for item in items[1:]:
            if isinstance(item, TimeSpec):
                time = item
            elif isinstance(item, tuple) and item[0] == "in":
                reality = item[1]

        return ("find", RawAction("find", predicate, time, reality))

    def explain_decl(self, items):
        predicate = items[0]
        time = ATEMPORAL
        reality = None

        for item in items[1:]:
            if isinstance(item, TimeSpec):
                time = item
            elif isinstance(item, tuple) and item[0] == "in":
                reality = item[1]

        return ("explain", RawAction("explain", predicate, time, reality))

    def in_clause(self, items):
        return ("in", str(items[0]))

    def describe_decl(self, items):
        return ("describe", str(items[0]))

    def positive_condition(self, items):
        return RawAtom(items[0], naf=False)

    def naf_condition(self, items):
        return RawAtom(items[0], naf=True)

    def and_expr(self, items):
        if len(items) == 1:
            return items[0]
        return AndExpr(tuple(items))

    def or_expr(self, items):
        if len(items) == 1:
            return items[0]
        return OrExpr(tuple(items))

    def condition(self, items):
        return items[0]

    def pattern_decl(self, items):
        name = str(items[0])
        if len(items) == 2:
            args = tuple()
            condition = items[1]
        else:
            args = items[1]
            condition = items[2]
        return ("pattern", RawPattern(name, args, condition))

    def infer_stmt(self, items):
        return items[0]

    def rule_body(self, items):
        meaning = None
        condition = None
        inferences = []

        for item in items:
            if isinstance(item, tuple) and item and item[0] == "meaning":
                meaning = item[1]
            elif isinstance(item, (RawAtom, AndExpr, OrExpr)):
                condition = item
            else:
                inferences.append(item)

        if condition is None:
            raise AxomError("rule body is missing when condition")

        return meaning, condition, tuple(inferences)

    def rule_decl(self, items):
        name = str(items[0])
        if len(items) == 2:
            variables = tuple()
            meaning, condition, inferences = items[1]
        else:
            variables = items[1]
            meaning, condition, inferences = items[2]

        return ("rule", RawRule(name, variables, condition, inferences, meaning))

    def theory_statement(self, items):
        return items[0]

    def theory_decl(self, items):
        name = str(items[0])
        patterns: dict[str, RawPattern] = {}
        rules: dict[str, RawRule] = {}

        for kind, value in items[1:]:
            if kind == "pattern":
                patterns[value.name] = value
            elif kind == "rule":
                rules[value.name] = value

        return ("theory", RawTheory(name, patterns, rules))

    def using_clause(self, items):
        return tuple(str(item) for item in items)

    def reality_statement(self, items):
        return items[0]

    def reality_decl(self, items):
        name = str(items[0])
        using: tuple[str, ...] = tuple()
        facts: list[RawFact] = []

        for item in items[1:]:
            if isinstance(item, tuple) and item and item[0] == "fact":
                facts.append(item[1])
            elif isinstance(item, tuple):
                using = item

        return ("reality", RawReality(name, using, tuple(facts)))

    def single_assumption(self, items):
        truth, predicate = items[0]
        time = items[1] if len(items) > 1 else ATEMPORAL
        return (RawFact(truth, predicate, time),)

    def assumption_fact(self, items):
        truth, predicate = items[0]
        time = items[1] if len(items) > 1 else ATEMPORAL
        return RawFact(truth, predicate, time)

    def multi_assumption(self, items):
        return tuple(items)

    def scoped_action(self, items):
        return items[0][1]

    def assuming_decl(self, items):
        assumptions = items[0]
        base_reality = str(items[1])
        actions = tuple(items[2:])
        return ("assuming", RawAssumingBlock(assumptions, base_reality, actions))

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


# -----------------------------
# Formatting and utilities
# -----------------------------


def is_variable(term: str) -> bool:
    return term != "_" and bool(term) and term[0].islower()


def is_anonymous(term: str) -> bool:
    return term == "_"


def variables_in(predicate: Predicate) -> set[str]:
    return {term for term in predicate.args if is_variable(term)}


def variables_in_raw(predicate: RawPredicate) -> set[str]:
    return {arg.term for arg in predicate.args if is_variable(arg.term)}


def format_predicate(predicate: Predicate) -> str:
    return f"{predicate.name}({', '.join(predicate.args)})"


def format_raw_predicate(predicate: RawPredicate) -> str:
    parts = []
    for arg in predicate.args:
        if arg.role is None:
            parts.append(arg.term)
        else:
            parts.append(f"{arg.role} = {arg.term}")
    return f"{predicate.name}({', '.join(parts)})"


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


def format_expr(expr: ConditionExpr) -> str:
    if isinstance(expr, Atom):
        prefix = "not " if expr.naf else ""
        return prefix + format_predicate(expr.predicate)
    if isinstance(expr, AndExpr):
        return " and ".join(format_expr(item) for item in expr.items)
    if isinstance(expr, OrExpr):
        return " or ".join(format_expr(item) for item in expr.items)
    return str(expr)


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
            return not (fact_time.end < query_time.start or fact_time.start > query_time.end)

    return False


def resolve_binding(term: str, bindings: Bindings) -> str:
    seen: set[str] = set()
    while is_variable(term) and term in bindings and bindings[term] != term and term not in seen:
        seen.add(term)
        term = bindings[term]
    return term


def apply_bindings(predicate: Predicate, bindings: Bindings) -> Predicate:
    resolved = []
    for arg in predicate.args:
        if is_anonymous(arg):
            resolved.append(arg)
        else:
            resolved.append(resolve_binding(arg, bindings))
    return Predicate(predicate.name, tuple(resolved))


def is_ground(predicate: Predicate) -> bool:
    return all(not is_variable(arg) and not is_anonymous(arg) for arg in predicate.args)


def merge_bindings(left: Bindings, right: Bindings) -> Optional[Bindings]:
    result = dict(left)
    for key, value in right.items():
        if key in result and result[key] != value:
            return None
        result[key] = value
    return result


def unify_pattern_with_ground(pattern: Predicate, ground: Predicate, bindings: Optional[Bindings] = None) -> Optional[Bindings]:
    if bindings is None:
        bindings = {}

    if pattern.name != ground.name or len(pattern.args) != len(ground.args):
        return None

    result = dict(bindings)

    for left, right in zip(pattern.args, ground.args):
        if is_anonymous(left):
            continue

        if is_variable(left):
            bound = result.get(left)
            if bound is None or bound == left:
                result[left] = right
            elif resolve_binding(bound, result) != right:
                return None
        elif left != right:
            return None

    return result


def unify_patterns(left: Predicate, right: Predicate, bindings: Optional[Bindings] = None) -> Optional[Bindings]:
    if bindings is None:
        bindings = {}

    if left.name != right.name or len(left.args) != len(right.args):
        return None

    result = dict(bindings)

    def resolve(term: str) -> str:
        while is_variable(term) and term in result and result[term] != term:
            term = result[term]
        return term

    for a, b in zip(left.args, right.args):
        if is_anonymous(a) or is_anonymous(b):
            continue

        a = resolve(a)
        b = resolve(b)

        if is_variable(a):
            if a != b:
                result[a] = b
        elif is_variable(b):
            if a != b:
                result[b] = a
        elif a != b:
            return None

    return result


# -----------------------------
# Loading and flattening imports
# -----------------------------


def parse_file(path: Path) -> list[tuple]:
    grammar_path = Path(__file__).resolve().parent / "grammar.lark"
    if not grammar_path.exists():
        grammar_path = Path.cwd() / "grammar.lark"

    with open(grammar_path, encoding="utf-8") as file:
        grammar = file.read()

    parser = Lark(grammar, start="start", parser="lalr", transformer=AxomTransformer())

    with open(path, encoding="utf-8") as file:
        source = file.read()

    try:
        tree = parser.parse(source)
    except UnexpectedInput as error:
        raise AxomError(str(error)) from error

    return list(tree.children)


def load_statements(filename: str) -> list[tuple]:
    root = Path(filename).resolve()
    visited: set[Path] = set()

    def load(path: Path) -> list[tuple]:
        path = path.resolve()
        if path in visited:
            return []
        visited.add(path)

        statements = []
        for statement in parse_file(path):
            if statement[0] == "import":
                import_path = (path.parent / statement[1]).resolve()
                statements.extend(load(import_path))
            else:
                statements.append(statement)
        return statements

    return load(root)


# -----------------------------
# Program building and validation
# -----------------------------


def add_unique(mapping: dict, key: str, value: Any, kind: str) -> None:
    if key in mapping:
        raise AxomError(f"duplicate {kind}: {key}")
    mapping[key] = value


def build_raw_program(statements: list[tuple]) -> RawProgram:
    program = RawProgram()

    for statement in statements:
        kind = statement[0]

        if kind == "type":
            if statement[1] in program.types:
                raise AxomError(f"duplicate type: {statement[1]}")
            program.types.add(statement[1])

        elif kind == "object":
            add_unique(program.objects, statement[1], statement[2], "object")

        elif kind == "relation":
            relation = statement[1]
            add_unique(program.relations, relation.name, relation, "relation")

        elif kind == "pattern":
            pattern = statement[1]
            add_unique(program.global_patterns, pattern.name, pattern, "pattern")

        elif kind == "rule":
            rule = statement[1]
            add_unique(program.global_rules, rule.name, rule, "rule")

        elif kind == "theory":
            theory = statement[1]
            add_unique(program.theories, theory.name, theory, "theory")

        elif kind == "reality":
            reality = statement[1]
            add_unique(program.realities, reality.name, reality, "reality")

        elif kind == "fact":
            program.main_facts.append(statement[1])

        elif kind in {"query", "find", "explain"}:
            program.actions.append(statement[1])

        elif kind == "describe":
            program.descriptions.append(statement[1])

        elif kind == "assuming":
            program.assuming_blocks.append(statement[1])

    return program


def signature_for(program: RawProgram | Program, name: str, allow_patterns: bool = True) -> tuple[TypedArg, ...]:
    if name in program.relations:
        return program.relations[name].args

    if allow_patterns:
        if isinstance(program, RawProgram):
            if name in program.global_patterns:
                return program.global_patterns[name].args
            for theory in program.theories.values():
                if name in theory.patterns:
                    return theory.patterns[name].args
        else:
            if name in program.global_patterns:
                return program.global_patterns[name].args
            for theory in program.theories.values():
                if name in theory.patterns:
                    return theory.patterns[name].args

    raise AxomError(f"unknown relation or pattern: {name}")


def normalize_predicate(
    raw: RawPredicate,
    program: RawProgram,
    *,
    allow_patterns: bool,
    context: str,
) -> Predicate:
    name = raw.name

    if name not in program.relations:
        pattern_exists = allow_patterns and (
            name in program.global_patterns or any(name in t.patterns for t in program.theories.values())
        )
        if not pattern_exists:
            raise AxomError(f"{context}: {name} is not a declared relation or pattern")

    signature = signature_for(program, name, allow_patterns=allow_patterns)

    if len(raw.args) != len(signature):
        raise AxomError(
            f"{context}: {format_raw_predicate(raw)} has arity {len(raw.args)}, "
            f"but {name} expects {len(signature)}"
        )

    has_named = any(arg.role is not None for arg in raw.args)
    has_positional = any(arg.role is None for arg in raw.args)

    if has_named and has_positional:
        raise AxomError(f"{context}: cannot mix positional and named arguments in {format_raw_predicate(raw)}")

    if not has_named:
        return Predicate(name, tuple(arg.term for arg in raw.args))

    expected_roles = [arg.name for arg in signature]
    role_to_term: dict[str, str] = {}

    for arg in raw.args:
        assert arg.role is not None
        if arg.role not in expected_roles:
            raise AxomError(f"{context}: {name} has no argument role named {arg.role}")
        if arg.role in role_to_term:
            raise AxomError(f"{context}: duplicate named argument {arg.role} in {format_raw_predicate(raw)}")
        role_to_term[arg.role] = arg.term

    missing = [role for role in expected_roles if role not in role_to_term]
    if missing:
        raise AxomError(f"{context}: missing named argument(s) for {name}: {', '.join(missing)}")

    return Predicate(name, tuple(role_to_term[role] for role in expected_roles))


def normalize_expr(raw: RawConditionExpr, program: RawProgram, context: str) -> ConditionExpr:
    if isinstance(raw, RawAtom):
        return Atom(
            normalize_predicate(raw.predicate, program, allow_patterns=True, context=context),
            naf=raw.naf,
        )
    if isinstance(raw, AndExpr):
        return AndExpr(tuple(normalize_expr(item, program, context) for item in raw.items))
    if isinstance(raw, OrExpr):
        return OrExpr(tuple(normalize_expr(item, program, context) for item in raw.items))
    raise AxomError(f"{context}: invalid condition expression")


def type_check_predicate(
    predicate: Predicate,
    program: Program,
    variable_types: Optional[dict[str, str]],
    *,
    allow_variables: bool,
    allow_patterns: bool,
    require_declared_variables: bool,
    context: str,
) -> None:
    if predicate.name in program.relations:
        signature = program.relations[predicate.name].args
    elif allow_patterns and predicate.name in program.global_patterns:
        signature = program.global_patterns[predicate.name].args
    elif allow_patterns and any(predicate.name in t.patterns for t in program.theories.values()):
        signature = next(t.patterns[predicate.name].args for t in program.theories.values() if predicate.name in t.patterns)
    else:
        raise AxomError(f"{context}: unknown relation or pattern {predicate.name}")

    if len(predicate.args) != len(signature):
        raise AxomError(
            f"{context}: {format_predicate(predicate)} has arity {len(predicate.args)}, "
            f"but {predicate.name} expects {len(signature)}"
        )

    if variable_types is None:
        variable_types = {}

    for term, expected in zip(predicate.args, signature):
        if is_anonymous(term):
            continue

        if is_variable(term):
            if not allow_variables:
                raise AxomError(f"{context}: variable {term} is not allowed here")

            previous = variable_types.get(term)
            if require_declared_variables and previous is None:
                raise AxomError(f"{context}: variable {term} is not declared")

            if previous is not None and previous != expected.type_name:
                raise AxomError(
                    f"{context}: variable {term} used as both {previous} and {expected.type_name}"
                )

            variable_types[term] = expected.type_name
            continue

        if term not in program.objects:
            raise AxomError(f"{context}: object {term} is not declared")

        actual = program.objects[term]
        if actual != expected.type_name:
            raise AxomError(
                f"{context}: object {term} has type {actual}, but {predicate.name} expects {expected.type_name}"
            )


def expr_atoms(expr: ConditionExpr) -> Iterable[Atom]:
    if isinstance(expr, Atom):
        yield expr
    elif isinstance(expr, (AndExpr, OrExpr)):
        for item in expr.items:
            yield from expr_atoms(item)


def expr_branch_bound_sets(expr: ConditionExpr, initially_bound: set[str]) -> list[set[str]]:
    if isinstance(expr, Atom):
        if expr.naf:
            return [set(initially_bound)]
        return [set(initially_bound) | variables_in(expr.predicate)]

    if isinstance(expr, AndExpr):
        states = [set(initially_bound)]
        for item in expr.items:
            next_states: list[set[str]] = []
            for state in states:
                next_states.extend(expr_branch_bound_sets(item, state))
            states = next_states
        return states

    if isinstance(expr, OrExpr):
        states = []
        for item in expr.items:
            states.extend(expr_branch_bound_sets(item, set(initially_bound)))
        return states

    return [set(initially_bound)]


def validate_expr_safety(expr: ConditionExpr, program: Program, declared: dict[str, str], context: str) -> None:
    def validate(expr: ConditionExpr, bound: set[str]) -> list[set[str]]:
        if isinstance(expr, Atom):
            type_check_predicate(
                expr.predicate,
                program,
                declared,
                allow_variables=True,
                allow_patterns=True,
                require_declared_variables=True,
                context=context,
            )

            vars_here = variables_in(expr.predicate)

            if expr.naf:
                unsafe = vars_here - bound
                if unsafe:
                    raise AxomError(
                        f"{context}: unsafe negation uses unbound variable(s): {', '.join(sorted(unsafe))}"
                    )

                if expr.predicate.name in program.relations:
                    relation = program.relations[expr.predicate.name]
                    if not relation.closed:
                        raise AxomError(
                            f"{context}: not {format_predicate(expr.predicate)} requires relation {relation.name} to be closed"
                        )
                else:
                    raise AxomError(f"{context}: not cannot be used with pattern {expr.predicate.name}")

                return [set(bound)]

            return [set(bound) | vars_here]

        if isinstance(expr, AndExpr):
            states = [set(bound)]
            for item in expr.items:
                next_states: list[set[str]] = []
                for state in states:
                    next_states.extend(validate(item, state))
                states = next_states
            return states

        if isinstance(expr, OrExpr):
            states = []
            for item in expr.items:
                states.extend(validate(item, set(bound)))
            return states

        raise AxomError(f"{context}: invalid expression")

    validate(expr, set())


def normalize_rule(raw: RawRule, raw_program: RawProgram, program: Program, context: str) -> Rule:
    variable_types = {arg.name: arg.type_name for arg in raw.variables}

    if len(variable_types) != len(raw.variables):
        raise AxomError(f"{context}: duplicate rule variable")

    for arg in raw.variables:
        if arg.type_name not in program.types:
            raise AxomError(f"{context}: variable {arg.name} uses undeclared type {arg.type_name}")
        if not is_variable(arg.name):
            raise AxomError(f"{context}: rule variable {arg.name} must start with lowercase")

    condition = normalize_expr(raw.condition, raw_program, context)
    declared = dict(variable_types)

    validate_expr_safety(condition, program, declared, context)

    branch_bound_sets = expr_branch_bound_sets(condition, set())
    inferences: list[tuple[Truth, Predicate]] = []

    for truth, raw_head in raw.inferences:
        head = normalize_predicate(raw_head, raw_program, allow_patterns=False, context=context)
        type_check_predicate(
            head,
            program,
            declared,
            allow_variables=True,
            allow_patterns=False,
            require_declared_variables=True,
            context=context,
        )

        head_vars = variables_in(head)
        for bound in branch_bound_sets:
            unbound = head_vars - bound
            if unbound:
                raise AxomError(
                    f"{context}: inference uses variable(s) not bound on every branch: {', '.join(sorted(unbound))}"
                )

        inferences.append((truth, head))

    return Rule(raw.name, raw.variables, condition, tuple(inferences), raw.meaning)


def normalize_pattern(raw: RawPattern, raw_program: RawProgram, program: Program, context: str) -> Pattern:
    variable_types = {arg.name: arg.type_name for arg in raw.args}

    if len(variable_types) != len(raw.args):
        raise AxomError(f"{context}: duplicate pattern variable")

    for arg in raw.args:
        if arg.type_name not in program.types:
            raise AxomError(f"{context}: pattern variable {arg.name} uses undeclared type {arg.type_name}")
        if not is_variable(arg.name):
            raise AxomError(f"{context}: pattern variable {arg.name} must start with lowercase")

    condition = normalize_expr(raw.condition, raw_program, context)
    declared = dict(variable_types)

    validate_expr_safety(condition, program, declared, context)

    return Pattern(raw.name, raw.args, condition)


def validate_relation_properties(program: Program) -> None:
    for relation in program.relations.values():
        if relation.symmetric:
            if len(relation.args) != 2:
                raise AxomError(f"relation {relation.name}: symmetric requires arity 2")
            if relation.args[0].type_name != relation.args[1].type_name:
                raise AxomError(f"relation {relation.name}: symmetric requires both arguments to have the same type")

        if relation.transitive:
            if len(relation.args) != 2:
                raise AxomError(f"relation {relation.name}: transitive requires arity 2")
            if relation.args[0].type_name != relation.args[1].type_name:
                raise AxomError(f"relation {relation.name}: transitive requires both arguments to have the same type")

        if relation.inverse_of is not None:
            if len(relation.args) != 2:
                raise AxomError(f"relation {relation.name}: inverseOf requires arity 2")
            if relation.inverse_of not in program.relations:
                raise AxomError(f"relation {relation.name}: inverseOf target {relation.inverse_of} is not declared")
            other = program.relations[relation.inverse_of]
            if len(other.args) != 2:
                raise AxomError(f"relation {relation.name}: inverseOf target {other.name} must have arity 2")
            if relation.args[0].type_name != other.args[1].type_name or relation.args[1].type_name != other.args[0].type_name:
                raise AxomError(
                    f"relation {relation.name}: inverseOf {other.name} requires reversed argument types"
                )


def synthetic_property_rules(program: Program) -> dict[str, Rule]:
    rules: dict[str, Rule] = {}

    for relation in program.relations.values():
        if relation.symmetric:
            t = relation.args[0].type_name
            x = TypedArg("x", t)
            y = TypedArg("y", t)
            name = f"__symmetric_{relation.name}"
            rules[name] = Rule(
                name=name,
                variables=(x, y),
                condition=Atom(Predicate(relation.name, ("y", "x"))),
                inferences=(("true", Predicate(relation.name, ("x", "y"))),),
                meaning=f"{relation.name} is symmetric.",
            )

        if relation.transitive:
            t = relation.args[0].type_name
            x = TypedArg("x", t)
            y = TypedArg("y", t)
            z = TypedArg("z", t)
            name = f"__transitive_{relation.name}"
            rules[name] = Rule(
                name=name,
                variables=(x, y, z),
                condition=AndExpr((
                    Atom(Predicate(relation.name, ("x", "y"))),
                    Atom(Predicate(relation.name, ("y", "z"))),
                )),
                inferences=(("true", Predicate(relation.name, ("x", "z"))),),
                meaning=f"{relation.name} is transitive.",
            )

        if relation.inverse_of:
            other = program.relations[relation.inverse_of]
            x = TypedArg("x", relation.args[0].type_name)
            y = TypedArg("y", relation.args[1].type_name)

            name1 = f"__inverse_{relation.name}_from_{other.name}"
            rules[name1] = Rule(
                name=name1,
                variables=(x, y),
                condition=Atom(Predicate(other.name, ("y", "x"))),
                inferences=(("true", Predicate(relation.name, ("x", "y"))),),
                meaning=f"{relation.name} is the inverse of {other.name}.",
            )

            name2 = f"__inverse_{other.name}_from_{relation.name}"
            if name2 not in rules:
                rules[name2] = Rule(
                    name=name2,
                    variables=(x, y),
                    condition=Atom(Predicate(relation.name, ("x", "y"))),
                    inferences=(("true", Predicate(other.name, ("y", "x"))),),
                    meaning=f"{other.name} is the inverse of {relation.name}.",
                )

    return rules


def normalize_program(raw: RawProgram) -> Program:
    program = Program()
    program.types = set(raw.types)
    program.objects = dict(raw.objects)
    program.relations = dict(raw.relations)
    program.descriptions = list(raw.descriptions)

    # Validate object/type declarations.
    for object_name, type_name in program.objects.items():
        if type_name not in program.types:
            raise AxomError(f"object {object_name} uses undeclared type {type_name}")

    for relation in program.relations.values():
        seen_roles = set()
        for arg in relation.args:
            if arg.type_name not in program.types:
                raise AxomError(f"relation {relation.name} uses undeclared type {arg.type_name}")
            if arg.name in seen_roles:
                raise AxomError(f"relation {relation.name} has duplicate role {arg.name}")
            seen_roles.add(arg.name)

    # Prepare empty patterns/rules to make signatures available during normalization.
    for name, raw_pattern in raw.global_patterns.items():
        program.global_patterns[name] = Pattern(raw_pattern.name, raw_pattern.args, Atom(Predicate("__placeholder__", tuple())))

    for theory_name, raw_theory in raw.theories.items():
        program.theories[theory_name] = Theory(theory_name, {}, {})
        for name, raw_pattern in raw_theory.patterns.items():
            program.theories[theory_name].patterns[name] = Pattern(
                raw_pattern.name,
                raw_pattern.args,
                Atom(Predicate("__placeholder__", tuple())),
            )

    validate_relation_properties(program)

    # Normalize patterns.
    program.global_patterns = {
        name: normalize_pattern(pattern, raw, program, f"pattern {name}")
        for name, pattern in raw.global_patterns.items()
    }

    for theory_name, raw_theory in raw.theories.items():
        patterns = {
            name: normalize_pattern(pattern, raw, program, f"theory {theory_name} pattern {name}")
            for name, pattern in raw_theory.patterns.items()
        }
        program.theories[theory_name] = Theory(theory_name, patterns, {})

    # Normalize rules.
    program.global_rules = {
        name: normalize_rule(rule, raw, program, f"rule {name}")
        for name, rule in raw.global_rules.items()
    }

    for theory_name, raw_theory in raw.theories.items():
        rules = {
            name: normalize_rule(rule, raw, program, f"theory {theory_name} rule {name}")
            for name, rule in raw_theory.rules.items()
        }
        program.theories[theory_name] = Theory(theory_name, program.theories[theory_name].patterns, rules)

    # Add synthetic property rules globally.
    for name, rule in synthetic_property_rules(program).items():
        if name not in program.global_rules:
            program.global_rules[name] = rule

    def normalize_fact(raw_fact: RawFact, context: str) -> Fact:
        predicate = normalize_predicate(raw_fact.predicate, raw, allow_patterns=False, context=context)
        type_check_predicate(
            predicate,
            program,
            variable_types=None,
            allow_variables=False,
            allow_patterns=False,
            require_declared_variables=False,
            context=context,
        )
        return Fact(raw_fact.truth, predicate, raw_fact.time)

    main_facts = tuple(normalize_fact(fact, "fact") for fact in raw.main_facts)
    program.realities["Main"] = Reality("Main", tuple(), main_facts)

    for name, raw_reality in raw.realities.items():
        if name == "Main":
            raise AxomError("Main is a reserved reality name")
        for theory_name in raw_reality.using:
            if theory_name not in program.theories:
                raise AxomError(f"reality {name} uses undeclared theory {theory_name}")
        facts = tuple(normalize_fact(fact, f"reality {name} fact") for fact in raw_reality.facts)
        program.realities[name] = Reality(name, raw_reality.using, facts)

    def normalize_action(raw_action: RawAction, context: str) -> Action:
        predicate = normalize_predicate(raw_action.predicate, raw, allow_patterns=False, context=context)
        allow_variables = raw_action.kind == "find"
        type_check_predicate(
            predicate,
            program,
            variable_types={},
            allow_variables=allow_variables,
            allow_patterns=False,
            require_declared_variables=False,
            context=context,
        )
        if raw_action.kind in {"query", "explain"} and not is_ground(predicate):
            raise AxomError(f"{context}: {raw_action.kind} requires concrete objects; use find for variables")
        if raw_action.reality is not None and raw_action.reality not in program.realities:
            raise AxomError(f"{context}: unknown reality {raw_action.reality}")
        return Action(raw_action.kind, predicate, raw_action.time, raw_action.reality)

    program.actions = [normalize_action(action, action.kind) for action in raw.actions]

    for raw_block in raw.assuming_blocks:
        if raw_block.base_reality not in program.realities:
            raise AxomError(f"assuming: unknown reality {raw_block.base_reality}")
        assumptions = tuple(normalize_fact(fact, "assuming fact") for fact in raw_block.assumptions)
        actions = tuple(normalize_action(action, "assuming action") for action in raw_block.actions)
        program.assuming_blocks.append(AssumingBlock(assumptions, raw_block.base_reality, actions))

    return program


# -----------------------------
# Evaluator
# -----------------------------


class Evaluation:
    def __init__(self, facts: set[FactKey], origins: dict[FactKey, Proof]) -> None:
        self.facts = facts
        self.origins = origins
        self.index: dict[tuple[Truth, str], list[Predicate]] = {}
        self.rebuild_index()

    def rebuild_index(self) -> None:
        self.index = {}
        for key in self.facts:
            self.index.setdefault((key.truth, key.predicate.name), []).append(key.predicate)

    def has(self, truth: Truth, predicate: Predicate) -> bool:
        return FactKey(truth, predicate) in self.facts

    def add(self, truth: Truth, predicate: Predicate, proof: Proof) -> bool:
        key = FactKey(truth, predicate)
        if key in self.facts:
            return False
        self.facts.add(key)
        self.origins[key] = proof
        return True


class Engine:
    def __init__(self, program: Program) -> None:
        self.program = program

    def scope(self, reality_name: str) -> tuple[dict[str, Pattern], dict[str, Rule], Reality]:
        if reality_name not in self.program.realities:
            raise AxomError(f"unknown reality {reality_name}")

        reality = self.program.realities[reality_name]
        patterns = dict(self.program.global_patterns)
        rules = dict(self.program.global_rules)

        for theory_name in reality.using:
            theory = self.program.theories[theory_name]
            for name, pattern in theory.patterns.items():
                if name in patterns:
                    raise AxomError(f"reality {reality_name}: duplicate pattern in scope: {name}")
                patterns[name] = pattern
            for name, rule in theory.rules.items():
                if name in rules:
                    raise AxomError(f"reality {reality_name}: duplicate rule in scope: {name}")
                rules[name] = rule

        return patterns, rules, reality

    def evaluate(self, reality_name: str, time: TimeSpec, extra_facts: tuple[Fact, ...] = tuple()) -> Evaluation:
        patterns, rules, reality = self.scope(reality_name)

        facts: set[FactKey] = set()
        origins: dict[FactKey, Proof] = {}

        for fact in tuple(reality.facts) + tuple(extra_facts):
            if not applies_at(fact.time, time):
                continue
            key = FactKey(fact.truth, fact.predicate)
            facts.add(key)
            origins[key] = Proof(
                truth=fact.truth,
                predicate=fact.predicate,
                source=f"fact {format_time(fact.time)}",
            )

        evaluation = Evaluation(facts, origins)

        changed = True
        while changed:
            changed = False
            evaluation.rebuild_index()

            for rule in rules.values():
                for context in self.eval_expr(rule.condition, patterns, evaluation, {}):
                    for truth, head in rule.inferences:
                        grounded = apply_bindings(head, context.bindings)
                        if not is_ground(grounded):
                            continue

                        proof = Proof(
                            truth=truth,
                            predicate=grounded,
                            source=f"rule {rule.name}",
                            meaning=rule.meaning,
                            children=context.proofs,
                            absent=context.absent,
                        )

                        if evaluation.add(truth, grounded, proof):
                            changed = True

        evaluation.rebuild_index()
        return evaluation

    def eval_expr(
        self,
        expr: ConditionExpr,
        patterns: dict[str, Pattern],
        evaluation: Evaluation,
        bindings: Bindings,
    ) -> Iterable[EvalContext]:
        if isinstance(expr, Atom):
            yield from self.eval_atom(expr, patterns, evaluation, bindings)
            return

        if isinstance(expr, AndExpr):
            contexts = [EvalContext(bindings)]
            for item in expr.items:
                next_contexts: list[EvalContext] = []
                for context in contexts:
                    for item_context in self.eval_expr(item, patterns, evaluation, context.bindings):
                        merged_bindings = merge_bindings(context.bindings, item_context.bindings)
                        if merged_bindings is None:
                            continue
                        next_contexts.append(
                            EvalContext(
                                merged_bindings,
                                context.proofs + item_context.proofs,
                                context.absent + item_context.absent,
                            )
                        )
                contexts = next_contexts
            yield from contexts
            return

        if isinstance(expr, OrExpr):
            seen: set[tuple[tuple[tuple[str, str], ...], tuple[Predicate, ...]]] = set()
            for item in expr.items:
                for context in self.eval_expr(item, patterns, evaluation, dict(bindings)):
                    key = (tuple(sorted(context.bindings.items())), context.absent)
                    if key in seen:
                        continue
                    seen.add(key)
                    yield context
            return

    def eval_atom(
        self,
        atom: Atom,
        patterns: dict[str, Pattern],
        evaluation: Evaluation,
        bindings: Bindings,
    ) -> Iterable[EvalContext]:
        predicate = apply_bindings(atom.predicate, bindings)

        if atom.naf:
            if not is_ground(predicate):
                raise AxomError(f"unsafe negation at runtime: {format_predicate(predicate)}")
            if evaluation.has("true", predicate):
                return
            yield EvalContext(dict(bindings), tuple(), (predicate,))
            return

        if predicate.name in patterns:
            pattern = patterns[predicate.name]
            pattern_head = Predicate(pattern.name, tuple(arg.name for arg in pattern.args))
            base_bindings = unify_patterns(pattern_head, predicate, bindings)
            if base_bindings is None:
                return
            for context in self.eval_expr(pattern.condition, patterns, evaluation, base_bindings):
                grounded = apply_bindings(predicate, context.bindings)
                proof = Proof(
                    truth="true",
                    predicate=grounded,
                    source=f"pattern {pattern.name}",
                    children=context.proofs,
                    absent=context.absent,
                )
                yield EvalContext(context.bindings, (proof,), tuple())
            return

        for fact_predicate in evaluation.index.get(("true", predicate.name), []):
            new_bindings = unify_pattern_with_ground(predicate, fact_predicate, bindings)
            if new_bindings is None:
                continue
            key = FactKey("true", fact_predicate)
            proof = evaluation.origins[key]
            yield EvalContext(new_bindings, (proof,), tuple())

    def status(self, predicate: Predicate, reality_name: str, time: TimeSpec, extra_facts: tuple[Fact, ...] = tuple()) -> tuple[str, Evaluation]:
        evaluation = self.evaluate(reality_name, time, extra_facts)
        true_exists = evaluation.has("true", predicate)
        false_exists = evaluation.has("false", predicate)

        if true_exists and false_exists:
            return "conflict", evaluation
        if true_exists:
            return "true", evaluation
        if false_exists:
            return "false", evaluation
        return "unknown", evaluation

    def find(self, predicate: Predicate, reality_name: str, time: TimeSpec, extra_facts: tuple[Fact, ...] = tuple()) -> tuple[list[Bindings], Evaluation]:
        evaluation = self.evaluate(reality_name, time, extra_facts)
        results: list[Bindings] = []
        query_vars = variables_in(predicate)

        for fact_predicate in evaluation.index.get(("true", predicate.name), []):
            bindings = unify_pattern_with_ground(predicate, fact_predicate, {})
            if bindings is None:
                continue
            filtered = {key: value for key, value in bindings.items() if key in query_vars}
            if filtered not in results:
                results.append(filtered)

        return results, evaluation


# -----------------------------
# Output
# -----------------------------


def print_proof(proof: Proof, depth: int = 0) -> None:
    indent = "  " * depth

    if proof.source.startswith("fact"):
        print(f"{indent}- fact {format_truth_predicate(proof.truth, proof.predicate)} [{proof.source}]")
        return

    if proof.source.startswith("pattern"):
        print(f"{indent}- {proof.source}: {format_predicate(proof.predicate)}")
        for child in proof.children:
            print_proof(child, depth + 1)
        for absent in proof.absent:
            print(f"{indent}  - not {format_predicate(absent)}")
        return

    if proof.source.startswith("rule"):
        print(f"{indent}- inferred {format_truth_predicate(proof.truth, proof.predicate)} by {proof.source}")
        if proof.meaning:
            print(f'{indent}  meaning: "{proof.meaning}"')
        for child in proof.children:
            print_proof(child, depth + 1)
        for absent in proof.absent:
            print(f"{indent}  - not {format_predicate(absent)}")
        return

    print(f"{indent}- {format_truth_predicate(proof.truth, proof.predicate)} [{proof.source}]")


def describe(program: Program, name: str) -> None:
    if name in program.relations:
        relation = program.relations[name]
        print(f"relation {format_relation(relation)}")
        print(f"mode: {'closed' if relation.closed else 'open'}")
        if relation.symmetric:
            print("property: symmetric")
        if relation.transitive:
            print("property: transitive")
        if relation.inverse_of:
            print(f"property: inverseOf {relation.inverse_of}")
        print(f"meaning: {relation.meaning or '<none>'}")
        print()
        return

    if name in program.global_patterns:
        pattern = program.global_patterns[name]
        args = ", ".join(f"{arg.name}: {arg.type_name}" for arg in pattern.args)
        print(f"pattern {pattern.name}({args})")
        print(f"condition: {format_expr(pattern.condition)}")
        print()
        return

    if name in program.global_rules:
        rule = program.global_rules[name]
        args = ", ".join(f"{arg.name}: {arg.type_name}" for arg in rule.variables)
        print(f"rule {rule.name}({args})")
        print(f"meaning: {rule.meaning or '<none>'}")
        print(f"when {format_expr(rule.condition)}")
        for truth, predicate in rule.inferences:
            print(f"infer {format_truth_predicate(truth, predicate)}")
        print()
        return

    for theory in program.theories.values():
        if name in theory.patterns:
            pattern = theory.patterns[name]
            args = ", ".join(f"{arg.name}: {arg.type_name}" for arg in pattern.args)
            print(f"pattern {pattern.name}({args})")
            print(f"condition: {format_expr(pattern.condition)}")
            print()
            return
        if name in theory.rules:
            rule = theory.rules[name]
            args = ", ".join(f"{arg.name}: {arg.type_name}" for arg in rule.variables)
            print(f"rule {rule.name}({args})")
            print(f"meaning: {rule.meaning or '<none>'}")
            print(f"when {format_expr(rule.condition)}")
            for truth, predicate in rule.inferences:
                print(f"infer {format_truth_predicate(truth, predicate)}")
            print()
            return

    if name in program.realities:
        reality = program.realities[name]
        print(f"reality {reality.name}")
        if reality.using:
            print(f"using: {', '.join(reality.using)}")
        else:
            print("using: <none>")
        print(f"facts: {len(reality.facts)}")
        print()
        return

    if name in program.theories:
        theory = program.theories[name]
        print(f"theory {theory.name}")
        print(f"patterns: {len(theory.patterns)}")
        print(f"rules: {len(theory.rules)}")
        print()
        return

    print(f"describe {name}: not found")
    print()


def execute_action(engine: Engine, action: Action, default_reality: str, extra_facts: tuple[Fact, ...] = tuple()) -> None:
    reality_name = action.reality or default_reality

    if action.kind == "query":
        status, _evaluation = engine.status(action.predicate, reality_name, action.time, extra_facts)
        print(f"query {format_predicate(action.predicate)} in {reality_name} [{format_time(action.time)}]: {status}")
        return

    if action.kind == "find":
        results, _evaluation = engine.find(action.predicate, reality_name, action.time, extra_facts)
        print(f"find {format_predicate(action.predicate)} in {reality_name} [{format_time(action.time)}]:")
        if not results:
            print("  no results")
        else:
            for result in results:
                if not result:
                    print("  true")
                else:
                    print("  " + ", ".join(f"{key} = {value}" for key, value in sorted(result.items())))
        print()
        return

    if action.kind == "explain":
        status, evaluation = engine.status(action.predicate, reality_name, action.time, extra_facts)
        print(f"explain {format_predicate(action.predicate)} in {reality_name} [{format_time(action.time)}]:")
        print(status)

        true_key = FactKey("true", action.predicate)
        false_key = FactKey("false", action.predicate)

        if true_key in evaluation.origins:
            print("proof true:")
            print_proof(evaluation.origins[true_key])
        if false_key in evaluation.origins:
            print("proof false:")
            print_proof(evaluation.origins[false_key])
        print()
        return


# -----------------------------
# Main
# -----------------------------


def main() -> None:
    if len(sys.argv) != 2:
        print("usage: axom <file.ax>")
        sys.exit(1)

    try:
        statements = load_statements(sys.argv[1])
        raw_program = build_raw_program(statements)
        program = normalize_program(raw_program)
        engine = Engine(program)

        for name in program.descriptions:
            describe(program, name)

        for action in program.actions:
            execute_action(engine, action, "Main")

        for block in program.assuming_blocks:
            print(f"assuming in {block.base_reality}:")
            for fact in block.assumptions:
                print(f"  {format_truth_predicate(fact.truth, fact.predicate)} [{format_time(fact.time)}]")
            print()
            for action in block.actions:
                execute_action(engine, action, block.base_reality, block.assumptions)

    except AxomError as error:
        print(f"Axom error: {error}")
        sys.exit(1)


if __name__ == "__main__":
    main()
