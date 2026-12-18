
import sys
from pathlib import Path
from lexer import lexer

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

CFG = """start             -> declarations control_structure

declarations      -> decl_stmt ; declarations_tail
declarations_tail -> declarations | ε
decl_stmt         -> data_type var_list
data_type         -> int | float
var_list          -> identifier var_init var_tail
var_init          -> = expression | ε
var_tail          -> , identifier var_init var_tail | ε

control_structure -> for_loop control_more | switch_case control_more
control_more      -> control_structure | ε

for_loop          -> for ( decl_stmt ; condition ; inc_dec ) { statements }

condition         -> operand operator operand
operand           -> number | identifier
operator          -> == | != | < | <= | > | >=

inc_dec           -> identifier inc_dec_rest
inc_dec_rest      -> ++ | --

statements        -> stmt statements | ε
stmt              -> assign_stmt ;
assign_stmt       -> identifier assign_op expression
assign_op         -> = | += | -= | *= | /=

expression        -> term expression_tail
expression_tail   -> add_op term expression_tail | ε
add_op            -> + | -
term              -> factor term_tail
term_tail         -> mul_op factor term_tail | ε
mul_op            -> * | / | %
factor            -> ( expression ) | operand

switch_case       -> switch ( identifier ) { cases default_stmt }
cases             -> case_stmt cases_tail
cases_tail        -> cases | ε
case_stmt         -> case constant : statements break ;
constant          -> number
default_stmt      -> default : statements"""


EPS = "ε"


def load_grammar(text):
    grammar = {}

    for line in text.splitlines():
        if "->" in line:
            left, right = line.split("->", 1)

            grammar[left.strip()] = [
                alt.split() if alt.strip() != EPS else []
                for alt in right.split("|")
            ]

    return grammar


GRAMMAR = load_grammar(CFG)
START = next(iter(GRAMMAR))


class ParseError(Exception):
    pass


def get_kind(token):
    return token[0]


def get_lexeme(token):
    return token[1]


def matches(symbol, token):
    kind = get_kind(token)
    lexeme = get_lexeme(token)

    if symbol == "identifier":
        return kind == "identifier"

    if symbol == "number":
        return kind in ("number", "numeric constant")

    return lexeme == symbol


def parse(token_list):
    # Remove an existing end marker
    token_list = [
        token for token in token_list
        if get_lexeme(token) != "$"
    ]

    failures = {}
    memo = {}

    def derive(symbol, pos):

        # Terminal
        if symbol not in GRAMMAR:

            if pos < len(token_list) and matches(
                symbol, token_list[pos]
            ):
                children = None

                if symbol in ("identifier", "number"):
                    children = [[get_lexeme(token_list[pos]), None]]

                return {pos + 1: [symbol, children]}

            failures.setdefault(pos, set()).add(symbol)
            return {}

        # Non-terminal
        if (symbol, pos) not in memo:

            results = {}

            for right in GRAMMAR[symbol]:

                partial = {pos: []}

                for part in right:

                    longer = {}

                    for middle, children in partial.items():

                        for end, node in derive(part, middle).items():

                            longer[end] = children + [node]

                    partial = longer

                for end, children in partial.items():
                    results[end] = [symbol, children]

            memo[symbol, pos] = results

        return memo[symbol, pos]

    results = derive(START, 0)

    # Complete parse
    if len(token_list) in results:
        return results[len(token_list)]

    # Syntax error
    for end in results:
        failures.setdefault(end, set()).add("end of input")

    pos = max(failures)

    if pos < len(token_list):
        token = token_list[pos]
        found = f"'{get_lexeme(token)}'"
        line, col = token[2], token[3]

    else:
        found = "end of input"

        if token_list:
            last = token_list[-1]
            line = last[2]
            col = last[3] + len(str(last[1]))
        else:
            line, col = 1, 1

    message = (
        f"Syntax error at {line}:{col}: unexpected {found}\n"
        f"Expected: {'  '.join(sorted(failures[pos]))}"
    )

    if pos > 0:
        previous = token_list[pos - 1]

        message += (
            f"\nPrevious token: '{get_lexeme(previous)}' "
            f"at {previous[2]}:{previous[3]}"
        )

    raise ParseError(message)


def print_tree(node, prefix="", last=True, root=True):

    symbol, children = node

    if root:
        print(symbol)
    else:
        branch = "└── " if last else "├── "
        print(prefix + branch + symbol)

    if children is None:
        return

    if not children:
        new_node = ("ε", None)
        print_tree(
            new_node,
            prefix + ("" if root else ("    " if last else "│   ")),
            True,
            False
        )
        return

    for i, child in enumerate(children):

        extension = "" if root else (
            "    " if last else "│   "
        )

        print_tree(
            child,
            prefix + extension,
            i == len(children) - 1,
            False
        )


def main(token_list, errors):

    print("\n" + "=" * 60)
    print("Parse Tree Parser")
    print("=" * 60)

    if errors:
        print("RESULT: REJECTED (fix the lexical errors first)")

        for error in errors:
            print(error)

        return

    try:
        tree = parse(token_list)

    except ParseError as error:
        print("RESULT: REJECTED")
        print(error)
        return

    print("RESULT: ACCEPTED")
    print("\nPARSE TREE")
    print("=" * 60)

    print_tree(tree)


#if __name__ == "__main__":
    #main(lexer.tokens, lexer.lex_errors)
