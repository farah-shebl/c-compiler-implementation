import sys
import os
import io
import contextlib

from lexer import lexer

tokens = lexer.tokens
lex_errors = lexer.lex_errors
EPS = "ε"


def parse_grammar(text):
    rules, order = {}, []
    for line in text.strip().splitlines():
        line = line.strip()
        if not line or "->" not in line:
            continue
        lhs, rhs = line.split("->", 1)
        lhs = lhs.strip()
        if lhs not in rules:
            rules[lhs] = []
            order.append(lhs)
        for alt in rhs.split("|"):
            symbols = alt.split()
            rules[lhs].append([] if symbols == [EPS] else symbols)
    return rules, order


GRAMMAR_TEXT = """
start             -> declarations control_structure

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
default_stmt      -> default : statements
"""

rules, order = parse_grammar(GRAMMAR_TEXT)

START = order[0]
nonterminals = set(rules)


def first_of_seq(seq, first):
    result = set()
    for sym in seq:
        if sym not in nonterminals:
            result.add(sym)
            return result
        result |= first[sym] - {EPS}
        if EPS not in first[sym]:
            return result
    result.add(EPS)
    return result


def compute_first():
    first = {nt: set() for nt in nonterminals}
    changed = True
    while changed:
        changed = False
        for nt, prods in rules.items():
            for prod in prods:
                f = first_of_seq(prod, first)
                if not f <= first[nt]:
                    first[nt] |= f
                    changed = True
    return first


def compute_follow(first):
    follow = {nt: set() for nt in nonterminals}
    follow[START].add("$")
    changed = True
    while changed:
        changed = False
        for nt, prods in rules.items():
            for prod in prods:
                for idx, sym in enumerate(prod):
                    if sym not in nonterminals:
                        continue
                    f = first_of_seq(prod[idx + 1:], first)
                    new = f - {EPS}
                    if EPS in f:
                        new |= follow[nt]
                    if not new <= follow[sym]:
                        follow[sym] |= new
                        changed = True
    return follow


first = compute_first()
follow = compute_follow(first)

table = {}
conflicts = []
for nt, prods in rules.items():
    for prod in prods:
        f = first_of_seq(prod, first)
        lookahead = (f - {EPS}) | (follow[nt] if EPS in f else set())
        for t in lookahead:
            if (nt, t) in table and table[(nt, t)] != prod:
                conflicts.append((nt, t))
            table[(nt, t)] = prod


# tokens that get their own derivation step, e.g. identifier -> n
VALUE_TOKENS = {"identifier", "number"}


def leftmost_derivation(kinds, lexemes):
    kinds = kinds + ["$"]
    stack = ["$", START]
    pos = 0
    consumed = []
    step = 0

    def form():
        rest = stack[:0:-1]
        i = 0
        # show the real value of the terminals at the left of what remains
        while (i < len(rest) and pos + i < len(lexemes)
               and rest[i] not in nonterminals and rest[i] not in VALUE_TOKENS
               and rest[i] == kinds[pos + i]):
            rest[i] = lexemes[pos + i]
            i += 1
        return " ".join(consumed + rest) or EPS

    print(f"{'STEP':<5} | {'PRODUCTION':<45} | SENTENTIAL FORM")
    print("-" * 110)
    print(f"{step:<5} | {'(start)':<45} | {form()}")

    while stack[-1] != "$":
        top = stack[-1]
        look = kinds[pos]
        if top in nonterminals:
            prod = table.get((top, look))
            if prod is None:
                expected = sorted(t for (n, t) in table if n == top)
                print(f"\nSyntax error: unexpected '{look}' while expanding '{top}'. "
                      f"Expected one of: {expected}")
                return False
            stack.pop()
            for sym in reversed(prod):
                stack.append(sym)
            step += 1
            rhs = " ".join(prod) if prod else EPS
            print(f"{step:<5} | {top + ' -> ' + rhs:<45} | {form()}")
        else:
            if top == look:
                stack.pop()
                value = lexemes[pos]
                consumed.append(value)
                pos += 1
                if top in VALUE_TOKENS:
                    step += 1
                    print(f"{step:<5} | {top + ' -> ' + value:<45} | {form()}")
            else:
                print(f"\nSyntax error: expected '{top}' but found '{look}'")
                return False

    if kinds[pos] != "$":
        print(f"\nSyntax error: extra input starting at '{kinds[pos]}'")
        return False
    print("\nInput accepted (derivation complete).")
    return True


#if __name__ == "__main__":
    #if lex_errors:
        #print("Lexical errors found, fix them first:")
        #print("\n".join(lex_errors))
        #sys.exit(1)
    #if conflicts:
        #print("LL(1) conflicts:", conflicts)
    #kinds = [t[0] for t in tokens]      # token kind
    #lexemes = [t[1] for t in tokens]    # real value
    #leftmost_derivation(kinds, lexemes)
