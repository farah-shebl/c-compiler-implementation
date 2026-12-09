keywords = ["int", "float", "for", "switch", "case", "break", "default"]
identifiers = []
constants = []
operators = ['=', '+', '-', '<', '++', '+=', '-='] #idk if it is correct to write '++', '+=', '-=' here
punctuation = [',', ';', '(', ')', '{', '}', ':']

all_lexemes = []
lexeme_token_map = {}

#Read a line from the file and split it into tokens
#for code_line in code_file:
code_line = "for(int i = 0; i < n; i ++)"
lexemes = code_line.split()
all_lexemes.append(lexemes)
for lexeme in lexemes:
    if lexeme not in lexeme_token_map:
        if lexeme in keywords:
            lexeme_token_map[lexeme] = "keyword"
        elif lexeme in operators:
            lexeme_token_map[lexeme] = "operator"
        elif lexeme in punctuation:
            lexeme_token_map[lexeme] = "punctuation"
        elif lexeme.isdigit():
            lexeme_token_map[lexeme] = "constant"
        else:
            lexeme_token_map[lexeme] = "identifier"

print(lexeme_token_map)  
print(all_lexemes) 