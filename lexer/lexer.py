import re

keywords = ["int", "float", "for", "switch", "case", "break", "default"]
identifiers = []
constants = []
operators = ['=', '+', '-', '*', '<', '++', '+=', '-=']
punctuation = [',', ';', '(', ')', '{', '}', ':']

all_lexemes = []
lexeme_token_map = {}
symbol_table = {}

with open("c-compiler-implementation/data/code.txt", "r") as code_file:
    line_cnt = 0
    for code_line in code_file:
        line_cnt += 1
        chars = list(code_line)
        lexemes = []

        word = ""
        op = ""
        i = 0
        while i < len(chars):
            if (i+1)<len(chars): op = chars[i] + chars[i+1]
            if op in operators:
                if word: lexemes.append(word)
                lexemes.append(op)
                op = ""
                word=""
                i+=2
                continue
            else:
                if not(chars[i].isspace() or chars[i] in punctuation or chars[i] in operators):
                    word += chars[i]
                else:
                    if word: lexemes.append(word)
                    lexemes.append(chars[i])
                    word = ""
                i+=1
        if word: lexemes.append(word)
            
        lexemes = [lexeme for lexeme in lexemes if not lexeme.isspace()]
        curr_type, prev = "", ""
        for lexeme in lexemes:
            if lexeme in keywords:
                lexeme_token_map[lexeme] = "keyword"
            elif lexeme in operators:
                lexeme_token_map[lexeme] = "operator"
            elif lexeme in punctuation:
                lexeme_token_map[lexeme] = "punctuation"
            elif re.fullmatch(r"\d+(\.\d+)?", lexeme):
                lexeme_token_map[lexeme] = "constant"
                if lexeme not in constants: constants.append(lexeme)
            elif re.fullmatch(r"[A-Za-z_]\w*", lexeme):
                lexeme_token_map[lexeme] = "identifier"
                if lexeme not in identifiers: identifiers.append(lexeme)
            
            if lexeme in ["int", "float"]: curr_type = lexeme
            elif lexeme == ';': curr_type = ''
            elif curr_type and lexeme_token_map[lexeme] == "identifier" and prev in ["int", "float", ',']:
                symbol_table[lexeme] = curr_type
            prev = lexeme
            all_lexemes.append(lexeme)

print("LINE COUNT:", line_cnt)
print("\nMAP")  
print(f"{'LEXEME':<15} | {'TOKEN':<15}")
print("-" * 30)
for key,value in lexeme_token_map.items():
    print(f"{key:<15} | {value:<15}")

print ("\nSYMBOL TABLE")
print(f"{'IDENTIFIER':<15} | {'TYPE':<15}")
print("-" * 30)
for key,value in symbol_table.items():
    print(f"{key:<15} | {value:<15}")

print("\nALL LEXEMES:\n", all_lexemes)