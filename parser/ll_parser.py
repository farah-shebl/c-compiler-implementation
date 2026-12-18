EPS, END = "ε", "$"

GRAMMAR = """
start -> declarations control_structure
declarations -> decl_stmt ; declarations_tail
declarations_tail -> declarations | ε
decl_stmt -> data_type var_list
data_type -> int | float
var_list -> identifier var_init var_tail
var_init -> = expression | ε
var_tail -> , identifier var_init var_tail | ε
control_structure -> for_loop control_more | switch_case control_more
control_more -> control_structure | ε
for_loop -> for ( decl_stmt ; condition ; inc_dec ) { statements }
condition -> operand operator operand
operand -> number | identifier
operator -> == | != | < | <= | > | >=
inc_dec -> identifier inc_dec_rest
inc_dec_rest -> ++ | --
statements -> stmt statements | ε
stmt -> assign_stmt ;
assign_stmt -> identifier assign_op expression
assign_op -> = | += | -= | *= | /=
expression -> term expression_tail
expression_tail -> add_op term expression_tail | ε
add_op -> + | -
term -> factor term_tail
term_tail -> mul_op factor term_tail | ε
mul_op -> * | / | %
factor -> ( expression ) | operand
switch_case -> switch ( identifier ) { cases default_stmt }
cases -> case_stmt cases_tail
cases_tail -> cases | ε
case_stmt -> case constant : statements break ;
constant -> number
default_stmt -> default : statements
"""


# ---------------- LOAD GRAMMAR ----------------

def load_grammar(text):
    prods, order = {}, []

    for line in text.splitlines():
        line = line.strip()

        if "->" not in line:
            continue

        lhs, rhs = (s.strip() for s in line.split("->", 1))

        if lhs not in prods:
            prods[lhs] = []
            order.append(lhs)

        for alt in rhs.split("|"):
            syms = alt.split()
            prods[lhs].append([] if syms == [EPS] else syms)

    return prods, order[0]


# ---------------- FIRST ----------------

def first_of_seq(seq, FIRST, nonterms):
    out = set()

    for sym in seq:
        if sym not in nonterms:
            out.add(sym)
            return out

        out |= FIRST[sym] - {EPS}

        if EPS not in FIRST[sym]:
            return out

    out.add(EPS)
    return out


def compute_first(prods):
    nonterms = set(prods)
    FIRST = {A: set() for A in prods}

    changed = True

    while changed:
        changed = False

        for A, alts in prods.items():
            for alt in alts:
                f = first_of_seq(alt, FIRST, nonterms)

                if not f <= FIRST[A]:
                    FIRST[A] |= f
                    changed = True

    return FIRST


# ---------------- FOLLOW ----------------

def compute_follow(prods, start, FIRST):
    nonterms = set(prods)
    FOLLOW = {A: set() for A in prods}

    FOLLOW[start].add(END)

    changed = True

    while changed:
        changed = False

        for A, alts in prods.items():
            for alt in alts:
                for i, B in enumerate(alt):

                    if B not in nonterms:
                        continue

                    f = first_of_seq(
                        alt[i + 1:], FIRST, nonterms
                    )

                    add = f - {EPS}

                    if EPS in f:
                        add |= FOLLOW[A]

                    if not add <= FOLLOW[B]:
                        FOLLOW[B] |= add
                        changed = True

    return FOLLOW


# ---------------- PARSE TABLE ----------------

def build_table(prods, FIRST, FOLLOW):
    nonterms = set(prods)
    table, conflicts = {}, []

    for A, alts in prods.items():
        for alt in alts:
            f = first_of_seq(alt, FIRST, nonterms)

            lookahead = f - {EPS}

            if EPS in f:
                lookahead |= FOLLOW[A]

            for t in lookahead:
                if (A, t) in table and table[(A, t)] != alt:
                    conflicts.append(
                        (A, t, table[(A, t)], alt)
                    )

                table[(A, t)] = alt

    return table, conflicts


# ---------------- LL(1) PARSER ----------------

def parse(tokens, prods, start, table):
    nonterms = set(prods)

    # Add end marker if the lexer did not provide one.
    tokens = list(tokens)

    if not tokens or tokens[-1][0] != END:
        last_line = tokens[-1][2] if tokens else 1
        last_col = (
            tokens[-1][3] + len(tokens[-1][1])
            if tokens else 1
        )

        tokens.append(
            (END, END, last_line, last_col, "end")
        )

    stack = [END, start]
    pos = 0
    trace = []

    while stack:

        # Display the stack with its top first.
        stack_view = " ".join(reversed(stack))

        top = stack.pop()
        tok = tokens[pos]

        kind, lexeme, line, col = tok[:4]

        # All terminals are matched directly.
        if top not in nonterms:

            if top == kind:
                trace.append((
                    stack_view,
                    kind,
                    f"match {lexeme!r}"
                ))

                if top == END:
                    return True, trace, None

                pos += 1

            else:
                return False, trace, (
                    f"Syntax error at {line}:{col}: "
                    f"expected '{top}' but found '{lexeme}'"
                )

        # Non-terminal: use the parsing table.
        else:
            rule = table.get((top, kind))

            if rule is None:
                expected = sorted(
                    t for (A, t) in table if A == top
                )

                return False, trace, (
                    f"Syntax error at {line}:{col}: "
                    f"unexpected '{lexeme}' while parsing "
                    f"<{top}>; expected one of {expected}"
                )

            rhs_txt = " ".join(rule) if rule else EPS

            trace.append((
                stack_view,
                kind,
                f"{top} -> {rhs_txt}"
            ))

            # Push the production in reverse order.
            if rule:
                stack.extend(reversed(rule))

    return False, trace, "Parser stack emptied unexpectedly"


# ---------------- DISPLAY FIRST / FOLLOW ----------------

def show_first_follow(prods, FIRST, FOLLOW):
    print("\nFIRST / FOLLOW")

    for A in prods:
        print(
            f"  {A:<18} FIRST={sorted(FIRST[A])} "
            f" FOLLOW={sorted(FOLLOW[A])}"
        )


# ---------------- DISPLAY PARSE TRACE ----------------

def show_trace(trace):
    print("\nPARSE TRACE")

    print(
        f"{'#':<4}| {'STACK (top first)':<60} | "
        f"{'LOOKAHEAD':<10} | ACTION"
    )

    print("-" * 110)

    for n, (stk, la, act) in enumerate(trace, 1):

        if len(stk) > 58:
            stk = stk[:55] + "..."

        print(
            f"{n:<4}| {stk:<60} | "
            f"{la:<10} | {act}"
        )


# ---------------- MAIN LL(1) FUNCTION ----------------

def main(tokens, lex_errors=None):

    if lex_errors is None:
        lex_errors = []

    # Stop if lexical errors exist.
    if lex_errors:
        print("\nLEXICAL ERRORS")

        for error in lex_errors:
            print(" ", error)

        print("\nSyntax analysis skipped.")
        return False

    # Load grammar.
    prods, start = load_grammar(GRAMMAR)

    # Calculate FIRST and FOLLOW.
    FIRST = compute_first(prods)
    FOLLOW = compute_follow(prods, start, FIRST)

    # Build parsing table.
    table, conflicts = build_table(
        prods, FIRST, FOLLOW
    )

    show_first_follow(prods, FIRST, FOLLOW)

    # Check whether the grammar is LL(1).
    if conflicts:
        print("\nGrammar is NOT LL(1):")

        for A, t, r1, r2 in conflicts:
            print(
                f"  [{A}, {t}]: "
                f"{' '.join(r1) or EPS} vs "
                f"{' '.join(r2) or EPS}"
            )

        return False

    print("\nGrammar is LL(1) (no table conflicts).")

    # Perform LL(1) parsing.
    ok, trace, error = parse(
        tokens, prods, start, table
    )

    show_trace(trace)

    if ok:
        print("\nRESULT: input ACCEPTED")
    else:
        print(f"\nRESULT: input REJECTED\n{error}")

    return ok

#if __name__ == "__main__":
    #main(lexer.tokens,lexer.lex_errors)
