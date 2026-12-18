
import os
import sys
import io
import contextlib


HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)

if HERE not in sys.path:
    sys.path.insert(0, HERE)



with contextlib.redirect_stdout(io.StringIO()):
    from lexer import lexer
    from parser import lmd, ll_parser, rmd, parse_tree
    from semantic_analyser import semantic


def show_lexer_details():

    print("\n" + "=" * 65)
    print("                    LEXICAL ANALYSIS DETAILS")
    print("=" * 65)

    # LINE COUNT
    print(f"\nTOTAL LINE COUNT: {lexer.line_cnt}")

    # 1. TOKENS TABLE
    print("\n========== TOKENS TABLE ==========")

    print(
        f"{'KIND':<15} | {'LEXEME':<15} | "
        f"{'TYPE':<20} | {'LINE:COL':<10}"
    )
    print("-" * 70)

    for kind, lexeme, line, col, typ in lexer.tokens:
        print(
            f"{kind:<15} | {lexeme:<15} | "
            f"{typ:<20} | {line}:{col}"
        )



    # 3. SYMBOL TABLE
    print("\n========== LEXER SYMBOL TABLE ==========")

    print(
        f"{'IDENTIFIER':<15} | {'TYPE':<12} | "
        f"{'SCOPE':<18} | {'LINE':<6} | {'COL':<6}"
    )
    print("-" * 75)

    if lexer.symbol_table:
        for (name, scope), info in lexer.symbol_table.items():
            print(
                f"{name:<15} | {info['type']:<12} | "
                f"{scope:<18} | {info['line']:<6} | {info['col']:<6}"
            )
    else:
        print("No symbols found.")



    # 5. LEXICAL ERRORS
    print("\n========== LEXICAL ERRORS ==========")

    if lexer.lex_errors:
        print(f"{'NO.':<8} | ERROR")
        print("-" * 65)

        for number, error in enumerate(lexer.lex_errors, 1):
            print(f"{number:<8} | {error}")
    else:
        print("No lexical errors found.")

    print("\n" + "=" * 65)
    print("                 END OF LEXICAL ANALYSIS")
    print("=" * 65)


def check_lexer():

    print("\n========== LEXICAL ANALYSIS ==========")



    if lexer.lex_errors:
        print("\nLEXICAL ANALYSIS: REJECTED")
        return False

    print("\nLEXICAL ANALYSIS: ACCEPTED")
    return True

# ==========================================
# LL(1) PARSER
# ==========================================

def run_ll():

    print("\n========== LL(1) PARSER ==========")

    prods, start = ll_parser.load_grammar(
        ll_parser.GRAMMAR
    )

    first = ll_parser.compute_first(prods)

    follow = ll_parser.compute_follow(
        prods, start, first
    )

    table, conflicts = ll_parser.build_table(
        prods, first, follow
    )

    # Display FIRST and FOLLOW
    ll_parser.show_first_follow(
        prods, first, follow
    )

    if conflicts:
        print("\nGRAMMAR IS NOT LL(1)")

        for A, terminal, rule1, rule2 in conflicts:
            print(
                f"[{A}, {terminal}]: "
                f"{' '.join(rule1)} vs {' '.join(rule2)}"
            )

        return False, "Grammar has LL(1) conflicts."

    print("\nGrammar is LL(1).")

    # Parse input
    accepted, trace, error = ll_parser.parse(
        lexer.tokens, prods, start, table
    )

    # Display detailed parsing steps
    ll_parser.show_trace(trace)

    if accepted:
        print("\nRESULT: INPUT ACCEPTED")
    else:
        print("\nRESULT: INPUT REJECTED")
        print(error)

    return accepted, error


# ==========================================
# PARSE TREE PARSER
# ==========================================

def run_parse_tree():

    print("\n========== PARSE TREE PARSER ==========")

    try:
        tree = parse_tree.parse(lexer.tokens)

        print("\nRESULT: INPUT ACCEPTED")
        print("\nPARSE TREE")
        print("=" * 60)

        parse_tree.print_tree(tree)

        return True, None

    except parse_tree.ParseError as error:

        print("\nRESULT: INPUT REJECTED")
        print(error)

        return False, str(error)


# ==========================================
# LMD PARSER
# ==========================================

def run_lmd():

    print("\n========== LEFTMOST DERIVATION ==========")

    if lmd.conflicts:
        print("LL(1) table conflicts:", lmd.conflicts)
        return False, "LMD grammar has conflicts."

    kinds = [token[0] for token in lexer.tokens]
    lexemes = [token[1] for token in lexer.tokens]

    # This function prints the complete derivation itself.
    accepted = lmd.leftmost_derivation(
        kinds, lexemes
    )

    if accepted:
        return True, None

    return False, "LMD parser rejected the input."


# ==========================================
# RMD PARSER
# ==========================================

def run_rmd():

    print("\n========== RIGHTMOST DERIVATION ==========")

    try:
        steps = rmd.parse(lexer.tokens)

        print("\nRESULT: INPUT ACCEPTED")
        print("\nDERIVATION STEPS")

        rmd.rightmost_derivation(steps)

        return True, None

    except rmd.ParseError as error:

        print("\nRESULT: INPUT REJECTED")
        print(error)

        return False, str(error)

def run_semantic():

    print("\n========== SEMANTIC ANALYSIS ==========")

    analyzer = semantic.SemanticAnalyzer(
        lexer.tokens
    )

    symbols, errors = analyzer.analyze()

    # Symbol table
    print("\nGLOBAL SYMBOL TABLE")
    print("-" * 45)

    if symbols:
        print(f"{'NAME':<15} {'TYPE':<12} {'LINE'}")
        print("-" * 40)

        for name, info in symbols.items():
            print(
                f"{name:<15} "
                f"{info['type']:<12} "
                f"{info['line']}"
            )
    else:
        print("No global variables declared.")

    # Semantic errors
    print("\nSEMANTIC ERRORS")
    print("-" * 45)

    if errors:
        for number, error in enumerate(errors, 1):
            print(f"{number}. {error['message']}")

        print(
            f"\nRESULT: REJECTED - "
            f"{len(errors)} semantic error(s) found."
        )

    else:
        print("No semantic errors found.")
        print("\nRESULT: SEMANTIC ANALYSIS PASSED")



def choose_parser():

    print("\n========== SELECT A PARSER ==========")

    print("1. LL(1) Parser")
    print("2. Parse Tree Parser")
    print("3. Leftmost Derivation (LMD)")
    print("4. Rightmost Derivation (RMD)")

    choice = input("\nChoose a parser (1-4): ").strip()

    parsers = {
        "1": ("LL(1) Parser", run_ll),
        "2": ("Parse Tree Parser", run_parse_tree),
        "3": ("LMD Parser", run_lmd),
        "4": ("RMD Parser", run_rmd)
    }

    if choice not in parsers:
        print("\nInvalid choice.")
        return

    name, parser_function = parsers[choice]

    print(f"\nSelected: {name}")

    # Run only the selected parser
    accepted, error = parser_function()

    if not accepted:

        print("\nSYNTAX ANALYSIS: REJECTED")

        print(
            "\nSemantic analysis skipped because "
            "syntax analysis failed."
        )

        return

    print("\nSYNTAX ANALYSIS: ACCEPTED")

    # Run semantic analysis after syntax acceptance
    run_semantic()



def main():

    print("=" * 55)
    print("                    MINI COMPILER")
    print("=" * 55)

    show_lexer_details()

    if not check_lexer():

        print("\nCompilation stopped due to lexical errors.")
        return

    choose_parser()


if __name__ == "__main__":
    main()
