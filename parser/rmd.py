import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lexer.lexer import tokens, lex_errors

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
            grammar[left.strip()] = [[s for s in alt.split() if s != EPS]
                                     for alt in right.split("|")]
    return grammar


GRAMMAR = load_grammar(CFG)
START = next(iter(GRAMMAR))


class ParseError(Exception):
    pass


def parse(token_list):
    kinds = [token[0] for token in token_list]
    failures = {}
    memo = {}

    def derive(symbol, pos):

        if symbol not in GRAMMAR:
            if pos < len(kinds) and kinds[pos] == symbol:

                if symbol in ("identifier", "number"):
                    return {pos + 1: [(symbol, token_list[pos][1])]}
                return {pos + 1: []}
            failures.setdefault(pos, set()).add(symbol)
            return {}

        if (symbol, pos) not in memo:
            results = {}
            for right in GRAMMAR[symbol]:
                partial = {pos: []}
                for part in right:
                    longer = {}
                    for middle, steps in partial.items():
                        for end, part_steps in derive(part, middle).items():
                            longer[end] = part_steps + steps
                    partial = longer
                for end, steps in partial.items():
                    results[end] = [(symbol, right)] + steps
            memo[symbol, pos] = results
        return memo[symbol, pos]

    results = derive(START, 0)
    if len(kinds) in results:
        return results[len(kinds)]

    for end in results:
        failures.setdefault(end, set()).add("end of input")

    pos = max(failures)
    if pos < len(token_list):
        _, lexeme, line, col, _ = token_list[pos]
        found = f"'{lexeme}'"
    else:
        found, line, col = "end of input", 1, 1
        if token_list:
            _, lexeme, line, col, _ = token_list[-1]
            col += len(lexeme)
    message = (f"Syntax error at {line}:{col}: unexpected {found}\n"
               f"Expected: {'  '.join(sorted(failures[pos]))}")
    if pos > 0:
        _, before, b_line, b_col, _ = token_list[pos - 1]
        message += f"\nPrevious token: '{before}' at {b_line}:{b_col}"
    raise ParseError(message)


def rightmost_derivation(steps):
    left = [START]
    done = []
    print(START)
    for symbol, replacement in steps:
        while left[-1] != symbol:
            done.insert(0, left.pop())
        left.pop()
        if isinstance(replacement, str):
            done.insert(0, replacement)
        else:
            left.extend(replacement)
        print(f"=> {' '.join(left + done)}")


def main():
    print("\n" + "=" * 60)
    print("Right-Most Derivation")
    print("=" * 60)

    if lex_errors:
        print("RESULT: REJECTED (fix the lexical errors first)")
        for error in lex_errors:
            print(error)
        return

    try:
        steps = parse(tokens)
    except ParseError as error:
        print("RESULT: REJECTED")
        print(error)
        return

    print("RESULT: ACCEPTED, the token stream is syntactically legal\n")
    rightmost_derivation(steps)


#if __name__ == "__main__":
    #main()
