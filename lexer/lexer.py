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
        while i in range(0, len(chars)):
            if i+1<len(chars): op = chars[i] + chars[i+1]
            if op in operators:
                lexemes.append(op)
                op = ""
                i+=2
                continue
            elif not(chars[i].isspace() or chars[i] in punctuation or chars[i] in operators or chars[i+1] in operators):
                word += chars[i]
            else:
                if word: lexemes.append(word)
                lexemes.append(chars[i])
                word = ""
            if word and chars[i] == '\n': lexemes.append(word)
            i+=1
            
        lexemes = [lexeme for lexeme in lexemes if not lexeme.isspace()]
        curr_type = ""
        for lexeme in lexemes:
            if lexeme in keywords:
                lexeme_token_map[lexeme] = "keyword"
                if lexeme in ["int", "float"]: curr_type = lexeme
            elif lexeme in operators:
                lexeme_token_map[lexeme] = "operator"
            elif lexeme in punctuation:
                lexeme_token_map[lexeme] = "punctuation"
            elif lexeme.isdigit():
                lexeme_token_map[lexeme] = "constant"
                if lexeme not in constants: constants.append(lexeme)
            else:
                lexeme_token_map[lexeme] = "identifier"
                if lexeme not in identifiers: identifiers.append(lexeme)
                if curr_type and curr_type in lexemes: 
                    symbol_table[lexeme] = curr_type 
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