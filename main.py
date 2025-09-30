from .recursiveParser import parse 


@dataclass
class Token:
    type: str
    lex: str
    line: int
    col: int

# exemplo do primeiro caso:
tokens1 = [
    Token("LET","let",1,1),
    Token("ID","y",1,5),
    Token("EQUAL","=",1,7),
    Token("NUM","1",1,9),
    Token("PLUS","+",1,11),
    Token("NUM","3",1,13),
    Token("SEMI",";",1,14),
    Token("EOL","",1,15)
]
desc1 = "Atribuição simples com soma"

program, errors = parse(tokens1)
print(errors)