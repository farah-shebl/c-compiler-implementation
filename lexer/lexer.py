import re
from pathlib import Path


keywords = ["int", "float", "char", "double", "long", "for", "switch", "case", "break", "default"]
identifiers = []
num_constants = []

operators = ['=', '+', '-', '*', '/', '%', '<', '>', '==', '!=', '<=', '>=',
             '++', '--', '+=', '-=', '*=', '/=']
punctuation = [',', ';', '(', ')', '{', '}', ':']
data_types = ["int", "float", "char", "double", "long"]

all_lexemes = []
lexeme_token_map = {}
symbol_table = {}
tokens = []
lex_errors = []

scope_stack = ["global"]
brace_stack = []
for_pending = False

path = Path(__file__).resolve().parent.parent / "data" / "code.txt"

with open(path, "r") as code_file:
    line_cnt = 0
    for code_line in code_file:
        line_cnt += 1
        chars = list(code_line)
        lexemes = []
        cols = []

        word = ""
        word_col = 0
        op = ""
        i = 0
        while i < len(chars):
            if (i+1)<len(chars): op = chars[i] + chars[i+1]
            if op in operators:
                if word:
                    lexemes.append(word)
                    cols.append(word_col)
                lexemes.append(op)
                cols.append(i+1)
                op = ""
                word=""
                i+=2
                continue
            else:
                if not(chars[i].isspace() or chars[i] in punctuation or chars[i] in operators
                       or not (chars[i].isalnum() or chars[i] in "_.")):
                    if not word: word_col = i+1
                    word += chars[i]
                else:
                    if word:
                        lexemes.append(word)
                        cols.append(word_col)
                    lexemes.append(chars[i])
                    cols.append(i+1)
                    word = ""
                i+=1
        if word:
            lexemes.append(word)
            cols.append(word_col)

        keep = [k for k, lexeme in enumerate(lexemes) if not lexeme.isspace()]
        lexemes = [lexemes[k] for k in keep]
        cols = [cols[k] for k in keep]

        curr_type, prev = "", ""
        for lexeme, col in zip(lexemes, cols):
            if lexeme in keywords:
                lexeme_token_map[lexeme] = "keyword"
            elif lexeme in operators:
                lexeme_token_map[lexeme] = "operator"
            elif lexeme in punctuation:
                lexeme_token_map[lexeme] = "punctuation"
            elif re.fullmatch(r"\d+(\.\d+)?", lexeme):
                lexeme_token_map[lexeme] = "numeric constant"
                if lexeme not in num_constants: num_constants.append(lexeme)
            #elif re.fullmatch(r"'[A-Za-z]'", lexeme):
            #    lexeme_token_map[lexeme] = "alphabetical constant"
            #    if lexeme not in alpha_constants: alpha_constants.append(lexeme)
            elif re.fullmatch(r"[A-Za-z_]\w*", lexeme):
                lexeme_token_map[lexeme] = "identifier"
                if lexeme not in identifiers: identifiers.append(lexeme)
            else:
                if lexeme[0].isdigit():
                    msg = f"malformed constant '{lexeme}'"
                elif lexeme[0] == "'":
                    msg = f"invalid character {lexeme}"
                elif len(lexeme) == 1:
                    msg = f"invalid character {lexeme!r}"
                else:
                    msg = f"invalid lexeme '{lexeme}'"
                lex_errors.append(f"Lexical error at {line_cnt}:{col}: {msg}")
                prev = ""
                continue

            if lexeme == "for":
                scope_stack.append(f"for(line {line_cnt})")
                for_pending = True
            elif lexeme == "{":
                brace_stack.append("for" if for_pending else "block")
                for_pending = False
            elif lexeme == "}":
                if brace_stack and brace_stack.pop() == "for" and len(scope_stack) > 1:
                    scope_stack.pop()

            if lexeme in data_types:
                curr_type = curr_type + " " + lexeme if prev in data_types else lexeme   # long long / long double
            elif lexeme == ';': curr_type = ''
            elif curr_type and lexeme_token_map.get(lexeme) == "identifier" and (prev in data_types or prev == ','):
                key = (lexeme, scope_stack[-1])
                if key not in symbol_table:
                    symbol_table[key] = {"type": curr_type, "line": line_cnt, "col": col}

            #kind will be used by the parsers
            typ = lexeme_token_map[lexeme]
            if typ == "identifier":              kind = "identifier"
            elif typ == "numeric constant":      kind = "number"
            #elif typ == "alphabetical constant": kind = "letter_quot"
            else:                                kind = lexeme
            tokens.append((kind, lexeme, line_cnt, col, typ))
            prev = lexeme
            all_lexemes.append(lexeme)

print("LINE COUNT:", line_cnt)
print("\nTOKENS")
print(f"{'TOKEN':<15} | {'LEXEME':<12} | {'LINE:COL':<8}")
print("-" * 40)
for kind, lexeme, line, col, typ in tokens:
    print(f"{typ:<15} | {lexeme:<12} | {line}:{col}")

print("\nMAP")
print(f"{'LEXEME':<15} | {'TOKEN':<15}")
print("-" * 30)
for key,value in lexeme_token_map.items():
    print(f"{key:<15} | {value:<15}")

print ("\nSYMBOL TABLE")
print(f"{'IDENTIFIER':<12} | {'TYPE':<12} | {'SCOPE':<14} | {'LINE':<4} | COL")
print("-" * 55)
for (name, scope), info in symbol_table.items():
    print(f"{name:<12} | {info['type']:<12} | {scope:<14} | {info['line']:<4} | {info['col']}")

print("\nLEXICAL ERRORS")
print(lex_errors if lex_errors else "none")

print("\nALL LEXEMES:\n", all_lexemes)

