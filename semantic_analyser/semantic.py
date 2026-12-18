
import os
import sys

# Imports and constants
HERE = os.path.dirname(os.path.abspath(__file__))
PARSER_DIR = os.path.join(HERE, "../..", "ll_parser")
sys.path.insert(0, PARSER_DIR)

DATA_TYPES = {"int", "float"}
ASSIGN_OPS = {"=", "+=", "-=", "*=", "/="}
REL_OPS = {"==", "!=", "<", "<=", ">", ">="}
ADD_OPS = {"+", "-"}
MUL_OPS = {"*", "/", "%"}


# Scope class
class Scope:
    def __init__(self, name="global"):
        self.name = name
        self.symbols = {}


# Semantic analyzer
class SemanticAnalyzer:

    def __init__(self, tokens):
        self.tokens = tokens
        self.scopes = [Scope("global")]
        self.global_symbols = {}
        self.errors = []
        self.resolved_types = {}
        self.declaration_indexes = set()

    # Scope management
    def current_scope(self):
        return self.scopes[-1]

    def enter_scope(self, name="block"):
        self.scopes.append(Scope(name))

    def exit_scope(self):
        if len(self.scopes) > 1:
            self.scopes.pop()

    # Variable declarations and lookup
    def declare_variable(self, name, var_type, line, token_index=None):
        scope = self.current_scope()

        if name in scope.symbols:
            previous_line = scope.symbols[name]["line"]
            self.errors.append({
                "kind": "duplicate_declaration",
                "message": (
                    f"Variable '{name}' is already declared in this scope "
                    f"(first declared on line {previous_line})."
                ),
                "line": line,
                "col": self.token_col(token_index) if token_index is not None else 0
            })
            return

        variable = {"type": var_type, "line": line}
        scope.symbols[name] = variable

        if token_index is not None:
            self.declaration_indexes.add(token_index)

        if len(self.scopes) == 1:
            self.global_symbols[name] = variable

    def check_variable(self, name, line, token_index=None):
        for scope in reversed(self.scopes):
            if name in scope.symbols:
                if token_index is not None:
                    self.resolved_types[token_index] = scope.symbols[name]["type"]
                return True

        self.errors.append({
            "kind": "undeclared_variable",
            "message": f"Variable '{name}' is not declared.",
            "line": line,
            "col": self.token_col(token_index) if token_index is not None else 0
        })
        return False

    def type_of(self, token_index):
        return self.resolved_types.get(token_index)

    # Token helpers
    def lex(self, index):
        return self.tokens[index][1] if 0 <= index < len(self.tokens) else None

    def token_kind(self, index):
        return self.tokens[index][0] if 0 <= index < len(self.tokens) else None

    def token_line(self, index):
        return self.tokens[index][2] if 0 <= index < len(self.tokens) else 0

    def token_col(self, index):
        return self.tokens[index][3] if 0 <= index < len(self.tokens) else 0

    def is_identifier(self, index):
        return (
            0 <= index < len(self.tokens)
            and self.token_kind(index) == "identifier"
        )

    def is_number(self, value):
        if value is None:
            return False
        try:
            float(value)
            return True
        except (ValueError, TypeError):
            return False

    def number_type(self, value):
        return "float" if "." in value else "int"

    def get_var_type(self, index):
        return self.type_of(index)

    def add_error(self, category, name, index, detail=""):
        line = self.token_line(index)
        col = self.token_col(index)
        message = f"Semantic error [{category}] '{name}' at {line}:{col}"

        if detail:
            message += f" - {detail}"

        self.errors.append({
            "kind": category,
            "message": message,
            "line": line,
            "col": col
        })

    # Declaration analysis
    def skip_expression(self, index):
        depth = 0

        while index < len(self.tokens):
            lexeme = self.lex(index)

            if lexeme == "(":
                depth += 1
            elif lexeme == ")":
                if depth == 0:
                    break
                depth -= 1
            elif depth == 0 and lexeme in (",", ";"):
                break

            index += 1

        return index

    def analyze_declaration(self, index):
        var_type = self.lex(index)
        index += 1

        while index < len(self.tokens) and self.is_identifier(index):
            name = self.lex(index)
            line = self.token_line(index)

            self.declare_variable(name, var_type, line, index)
            index += 1

            if self.lex(index) == "=":
                index += 1
                start = index
                end = self.skip_expression(index)

                for k in range(start, end):
                    if self.is_identifier(k):
                        self.check_variable(
                            self.lex(k),
                            self.token_line(k),
                            k
                        )

                index = end

            if self.lex(index) == ",":
                index += 1
                continue

            break

        return index

    def check_expression_identifiers(self, start, end):
        for i in range(start, end):
            if self.is_identifier(i):
                self.check_variable(
                    self.lex(i),
                    self.token_line(i),
                    i
                )

    def analyze_for_loop(self, index):
        index += 1

        if index >= len(self.tokens) or self.lex(index) != "(":
            return index

        index += 1
        self.enter_scope("for")

        if index < len(self.tokens) and self.lex(index) in DATA_TYPES:
            index = self.analyze_declaration(index)

        if self.lex(index) == ";":
            index += 1

        condition_start = index

        while index < len(self.tokens) and self.lex(index) != ";":
            index += 1

        self.check_expression_identifiers(condition_start, index)

        if index < len(self.tokens):
            index += 1

        if index < len(self.tokens) and self.is_identifier(index):
            self.check_variable(
                self.lex(index),
                self.token_line(index),
                index
            )
            index += 1

        while index < len(self.tokens) and self.lex(index) != ")":
            index += 1

        if index < len(self.tokens):
            index += 1

        if self.lex(index) == "{":
            index += 1
            index = self.analyze_block(index)

        self.exit_scope()
        return index

    def analyze_block(self, index):
        while index < len(self.tokens):
            lexeme = self.lex(index)

            if lexeme == "}":
                return index + 1

            if lexeme == "for":
                index = self.analyze_for_loop(index)
                continue

            if self.is_identifier(index):
                self.check_variable(
                    lexeme,
                    self.token_line(index),
                    index
                )

            index += 1

        return index

    # Expression type checking

    def combine_types(self, left, right):
        if left is None or right is None:
            return None

        return "float" if "float" in (left, right) else "int"

    def is_compatible(self, target_type, source_type):
        if target_type == source_type:
            return True

        # Allow assigning int values to float variables
        if target_type == "float" and source_type == "int":
            return True

        return False


    def parse_factor(self, pos, end):
        if pos >= end:
            return None, pos

        value = self.lex(pos)

        if value == "(":
            result, next_pos = self.parse_expression(pos + 1, end)
            if next_pos < end and self.lex(next_pos) == ")":
                return result, next_pos + 1
            return None, next_pos

        if self.is_number(value):
            return self.number_type(value), pos + 1

        if self.is_identifier(pos):
            return self.get_var_type(pos), pos + 1

        return None, pos + 1

    def parse_term(self, pos, end):
        left, pos = self.parse_factor(pos, end)

        while pos < end and self.lex(pos) in MUL_OPS:
            operator_index = pos
            operator = self.lex(pos)
            right, next_pos = self.parse_factor(pos + 1, end)

            if next_pos == pos + 1:
                return None, next_pos

            if operator == "%":
                if left is not None and right is not None:
                    if left != "int" or right != "int":
                        self.add_error(
                            "Invalid operator",
                            "%",
                            operator_index,
                            "The modulus operator requires integer operands."
                        )

                left = (
                    "int"
                    if left == "int" and right == "int"
                    else None
                )
            else:
                left = self.combine_types(left, right)

            pos = next_pos

        return left, pos

    def parse_expression(self, pos, end):
        left, pos = self.parse_term(pos, end)

        while pos < end and self.lex(pos) in ADD_OPS:
            right, next_pos = self.parse_term(pos + 1, end)

            if next_pos == pos + 1:
                return None, next_pos

            left = self.combine_types(left, right)
            pos = next_pos

        return left, pos

    def expression_type(self, start, end):
        if start >= end:
            return None

        result, next_pos = self.parse_expression(start, end)
        return result if next_pos == end else None

    def find_expression_end(self, start, stop_tokens):
        depth = 0
        i = start

        while i < len(self.tokens):
            value = self.lex(i)

            if value == "(":
                depth += 1
            elif value == ")":
                if depth == 0:
                    break
                depth -= 1
            elif depth == 0 and value in stop_tokens:
                break

            i += 1

        return i

    # Initialization checking
    def check_initializations(self):
        i = 0

        while i < len(self.tokens):
            if self.lex(i) not in DATA_TYPES:
                i += 1
                continue

            declared_type = self.lex(i)
            i += 1

            while i < len(self.tokens) and self.is_identifier(i):
                declaration_index = i
                variable_name = self.lex(i)
                i += 1

                if self.lex(i) == "=":
                    i += 1
                    end = self.find_expression_end(i, {",", ";"})
                    actual_type = self.expression_type(i, end)

                    if (
                            actual_type is not None
                            and not self.is_compatible(declared_type, actual_type)
                    ):
                        self.add_error(
                            "Type mismatch",
                            variable_name,
                            declaration_index,
                            f"Cannot initialize {declared_type} with {actual_type}."
                        )

                    i = end

                if self.lex(i) == ",":
                    i += 1
                    continue

                break

            if self.lex(i) == ";":
                i += 1

    # Assignment checking
    def check_assignments(self):
        for i in range(len(self.tokens) - 1):
            if not self.is_identifier(i):
                continue

            if i in self.declaration_indexes:
                continue

            operator = self.lex(i + 1)

            if operator not in ASSIGN_OPS:
                continue

            left_type = self.get_var_type(i)

            if left_type is None:
                continue

            end = self.find_expression_end(
                i + 2,
                {";", ",", ")", "break"}
            )

            right_type = self.expression_type(i + 2, end)

            if right_type is None:
                continue

            result_type = (
                right_type
                if operator == "="
                else self.combine_types(left_type, right_type)
            )

            if (
                    result_type is not None
                    and not self.is_compatible(left_type, result_type)
            ):
                self.add_error(
                    "Type mismatch",
                    self.lex(i),
                    i,
                    f"Cannot assign {result_type} to {left_type}."
                )

    # For-loop condition checking
    def get_operand_type(self, index):
        value = self.lex(index)

        if self.is_number(value):
            return self.number_type(value)

        if self.is_identifier(index):
            return self.get_var_type(index)

        return None

    def check_for_conditions(self):
        for i in range(len(self.tokens)):
            if self.lex(i) != "for" or self.lex(i + 1) != "(":
                continue

            first_semicolon = None
            second_semicolon = None
            depth = 0
            j = i + 2

            while j < len(self.tokens):
                value = self.lex(j)

                if value == "(":
                    depth += 1
                elif value == ")":
                    if depth == 0:
                        break
                    depth -= 1
                elif value == ";" and depth == 0:
                    if first_semicolon is None:
                        first_semicolon = j
                    else:
                        second_semicolon = j
                        break

                j += 1

            if first_semicolon is None or second_semicolon is None:
                continue

            start = first_semicolon + 1
            end = second_semicolon

            if end - start != 3:
                continue

            left_type = self.get_operand_type(start)
            operator = self.lex(start + 1)
            right_type = self.get_operand_type(start + 2)

            if operator not in REL_OPS:
                continue

            if left_type not in DATA_TYPES and left_type is not None:
                self.add_error(
                    "Invalid condition",
                    self.lex(start),
                    start,
                    "For-loop conditions require numeric operands."
                )

            if right_type not in DATA_TYPES and right_type is not None:
                self.add_error(
                    "Invalid condition",
                    self.lex(start + 2),
                    start + 2,
                    "For-loop conditions require numeric operands."
                )

    # Switch checking
    def check_switches(self):
        for i in range(len(self.tokens)):
            if self.lex(i) != "switch":
                continue

            if self.lex(i + 1) != "(" or not self.is_identifier(i + 2):
                continue

            variable_index = i + 2
            variable_type = self.get_var_type(variable_index)

            if variable_type is not None and variable_type != "int":
                self.add_error(
                    "Invalid switch type",
                    self.lex(variable_index),
                    variable_index,
                    "Switch variables must have integer type."
                )

            j = variable_index + 1

            while j < len(self.tokens) and self.lex(j) != "{":
                j += 1

            if j >= len(self.tokens):
                continue

            depth = 1
            j += 1
            seen_cases = {}

            while j < len(self.tokens) and depth > 0:
                value = self.lex(j)

                if value == "{":
                    depth += 1
                elif value == "}":
                    depth -= 1
                elif depth == 1 and value == "case":
                    case_index = j + 1
                    case_value = self.lex(case_index)

                    if self.is_number(case_value):
                        if "." in case_value:
                            self.add_error(
                                "Invalid case",
                                case_value,
                                case_index,
                                "Case labels must be integers."
                            )
                        else:
                            numeric_value = int(case_value)

                            if numeric_value in seen_cases:
                                self.add_error(
                                    "Duplicate case",
                                    case_value,
                                    case_index,
                                    "This case value already exists in the switch."
                                )
                            else:
                                seen_cases[numeric_value] = case_index

                j += 1

    # Main semantic analysis
    def analyze(self):
        index = 0

        # Part 1: declarations, scopes, and variable usage
        while index < len(self.tokens):
            lexeme = self.lex(index)

            if lexeme in DATA_TYPES:
                index = self.analyze_declaration(index)
                continue

            if lexeme == "for":
                index = self.analyze_for_loop(index)
                continue

            if lexeme == "switch":
                index += 1

                while index < len(self.tokens) and self.lex(index) != "(":
                    index += 1

                if index < len(self.tokens):
                    index += 1

                if index < len(self.tokens) and self.is_identifier(index):
                    self.check_variable(
                        self.lex(index),
                        self.token_line(index),
                        index
                    )
                    index += 1

                continue

            if self.is_identifier(index):
                self.check_variable(
                    lexeme,
                    self.token_line(index),
                    index
                )

            index += 1

        # Part 2: type and control-structure checks
        self.check_initializations()
        self.check_assignments()
        self.check_for_conditions()
        self.check_switches()

        self.errors.sort(
            key=lambda error: (
                error["line"],
                error.get("col", 0)
            )
        )

        return self.global_symbols, self.errors



