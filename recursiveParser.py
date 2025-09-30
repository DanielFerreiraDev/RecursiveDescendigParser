# -*- coding: utf-8 -*-
"""
Parser recursivo-descendente + AST + modo pânico
Trabalho de Compiladores
"""

from dataclasses import dataclass
from typing import List, Any
import os

# ============================================================
# AST Classes
# ============================================================
class Program:
    def __init__(self, body: List[Any]):
        self.body = body

class Let:
    def __init__(self, lhs, init):
        self.lhs = lhs
        self.init = init

class Assign:
    def __init__(self, target, value):
        self.target = target
        self.value = value

class If:
    def __init__(self, test, then, otherwise=None):
        self.test = test
        self.then = then
        self.otherwise = otherwise

class While:
    def __init__(self, test, body):
        self.test = test
        self.body = body

class Return:
    def __init__(self, value=None):
        self.value = value

class Block:
    def __init__(self, body: List[Any]):
        self.body = body

class Call:
    def __init__(self, callee, args):
        self.callee = callee
        self.args = args

class Index:
    def __init__(self, target, index):
        self.target = target
        self.index = index

class BinOp:
    def __init__(self, op, left, right):
        self.op = op
        self.left = left
        self.right = right

class Var:
    def __init__(self, name):
        self.name = name

class Num:
    def __init__(self, value):
        self.value = value

class Bool:
    def __init__(self, value: bool):
        self.value = value


# ============================================================
# Token (já fornecido no enunciado)
# ============================================================
@dataclass
class Token:
    type: str
    lex: str
    line: int
    col: int


# ============================================================
# Parser
# ============================================================
class Parser:
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens + [Token("EOF", "", 0, 0)]
        self.i = 0
        self.errors = []
        self.sync_tokens = {"SEMI", "EOL", "RBRACE", "EOF"}

    def peek(self):
        return self.tokens[self.i]

    def advance(self):
        tok = self.peek()
        if tok.type != "EOF":
            self.i += 1
        return tok

    def match(self, *types):
        if self.peek().type in types:
            return self.advance()
        return None

    def check(self, ttype):
        return self.peek().type == ttype

    def error(self, token, message):
        self.errors.append(f"  - {message} (encontrado '{token.lex}') @ {token.line}:{token.col}")

    def synchronize(self):
        while self.peek().type not in self.sync_tokens:
            self.advance()
        if self.check("SEMI") or self.check("RBRACE"):
            self.advance()

    def expect(self, ttype, message):
        if self.check(ttype):
            return self.advance()
        tok = self.peek()
        self.error(tok, message)
        self.synchronize()
        return None

    # --------------------------
    # Parsing
    # --------------------------
    def parse_program(self):
        stmts = []
        while not self.check("EOF"):
            stmt = self.parse_statement()
            if stmt:
                stmts.append(stmt)
        return Program(stmts)

    def parse_statement(self):
        tok = self.peek()

        if tok.type == "LET":
            return self.parse_let()
        if tok.type == "IF":
            return self.parse_if()
        if tok.type == "WHILE":
            return self.parse_while()
        if tok.type == "RETURN":
            return self.parse_return()
        if tok.type == "LBRACE":
            return self.parse_block()

        # assign ou expressão
        expr = self.parse_expression()
        if isinstance(expr, Var) and self.check("EQUAL"):
            self.advance()
            rhs = self.parse_expression()
            self.expect("SEMI", "Esperado ';'")
            return Assign(expr, rhs)
        else:
            self.expect("SEMI", "Esperado ';'")
            return expr

    def parse_let(self):
        self.expect("LET", "Esperado 'let'")
        id_tok = self.expect("ID", "Esperado identificador")
        self.expect("EQUAL", "Esperado '='")
        init = self.parse_expression()
        self.expect("SEMI", "Esperado ';'")
        return Let(Var(id_tok.lex if id_tok else "?"), init)

    def parse_if(self):
        self.expect("IF", "Esperado 'if'")
        self.expect("LPAREN", "Esperado '('")
        test = self.parse_expression()
        self.expect("RPAREN", "Esperado ')'")
        then_block = self.parse_block()
        otherwise = None
        if self.match("ELSE"):
            otherwise = self.parse_block()
        return If(test, then_block, otherwise)

    def parse_while(self):
        self.expect("WHILE", "Esperado 'while'")
        self.expect("LPAREN", "Esperado '('")
        test = self.parse_expression()
        self.expect("RPAREN", "Esperado ')'")
        body = self.parse_block()
        return While(test, body)

    def parse_return(self):
        self.expect("RETURN", "Esperado 'return'")
        if not self.check("SEMI"):
            expr = self.parse_expression()
        else:
            expr = None
        self.expect("SEMI", "Esperado ';'")
        return Return(expr)

    def parse_block(self):
        if self.match("LBRACE"):
            body = []
            while not self.check("RBRACE") and not self.check("EOF"):
                stmt = self.parse_statement()
                if stmt:
                    body.append(stmt)
            self.expect("RBRACE", "Esperado '}'")
            return Block(body)
        else:
            stmt = self.parse_statement()
            return Block([stmt]) if stmt else Block([])

    # --------------------------
    # Expressões
    # --------------------------
    def parse_expression(self):
        return self.parse_or()

    def parse_or(self):
        expr = self.parse_and()
        while self.check("OR"):
            op = self.advance()
            right = self.parse_and()
            expr = BinOp(op.lex, expr, right)
        return expr

    def parse_and(self):
        expr = self.parse_equality()
        while self.check("AND"):
            op = self.advance()
            right = self.parse_equality()
            expr = BinOp(op.lex, expr, right)
        return expr

    def parse_equality(self):
        expr = self.parse_relational()
        while self.check("EQ") or self.check("NE"):
            op = self.advance()
            right = self.parse_relational()
            expr = BinOp(op.lex, expr, right)
        return expr

    def parse_relational(self):
        expr = self.parse_add()
        while self.check("LT") or self.check("LE") or self.check("GT") or self.check("GE"):
            op = self.advance()
            right = self.parse_add()
            expr = BinOp(op.lex, expr, right)
        return expr

    def parse_add(self):
        expr = self.parse_mul()
        while self.check("PLUS") or self.check("MINUS"):
            op = self.advance()
            right = self.parse_mul()
            expr = BinOp(op.lex, expr, right)
        return expr

    def parse_mul(self):
        expr = self.parse_postfix()
        while self.check("STAR") or self.check("SLASH"):
            op = self.advance()
            right = self.parse_postfix()
            expr = BinOp(op.lex, expr, right)
        return expr

    def parse_postfix(self):
        expr = self.parse_primary()
        while True:
            if self.match("LPAREN"):
                args = []
                if not self.check("RPAREN"):
                    args.append(self.parse_expression())
                    while self.match("COMMA"):
                        args.append(self.parse_expression())
                self.expect("RPAREN", "Esperado ')'")
                expr = Call(expr, args)
            elif self.match("LBRACK"):
                idx = self.parse_expression()
                self.expect("RBRACK", "Esperado ']'")
                expr = Index(expr, idx)
            else:
                break
        return expr

    def parse_primary(self):
        tok = self.peek()
        if tok.type == "NUM":
            self.advance()
            return Num(tok.lex)
        if tok.type == "ID":
            self.advance()
            return Var(tok.lex)
        if tok.type == "TRUE":
            self.advance()
            return Bool(True)
        if tok.type == "FALSE":
            self.advance()
            return Bool(False)
        if self.match("LPAREN"):
            expr = self.parse_expression()
            self.expect("RPAREN", "Esperado ')'")
            return expr

        # erro
        self.error(tok, "Esperado número, 'true', 'false', identificador, '('")
        self.synchronize()
        self.advance()
        return Num("0")


# ============================================================
# Função de entrada
# ============================================================
def parse(tokens):
    parser = Parser(tokens)
    program = parser.parse_program()
    return program, parser.errors


# ============================================================
# Visualização da AST
# ============================================================

try:
    import matplotlib.pyplot as plt
    HAVE_MPL = True
except Exception:
    HAVE_MPL = False


def node_label(n):
    tname = type(n).__name__
    if tname == "Program": return "Program"
    if tname == "Let":     return "Let"
    if tname == "Assign":  return "Assign"
    if tname == "If":      return "If"
    if tname == "While":   return "While"
    if tname == "Return":  return "Return"
    if tname == "Block":   return "Block"
    if tname == "Call":    return "Call"
    if tname == "Index":   return "Index"
    if tname == "BinOp":   return f"BinOp('{getattr(n, 'op', '?')}')"
    if tname == "Var":     return f"Id({getattr(n, 'name', '?')})"
    if tname == "Num":     return f"Num({getattr(n, 'value', '?')})"
    if tname == "Bool":    return f"Bool({str(n.value).lower()})"
    return tname

def children(n):
    if isinstance(n, Program): return n.body
    if isinstance(n, Let):     return [n.lhs, n.init]
    if isinstance(n, Assign):  return [n.target, n.value]
    if isinstance(n, If):      return [n.test, n.then] + ([n.otherwise] if n.otherwise else [])
    if isinstance(n, While):   return [n.test, n.body]
    if isinstance(n, Return):  return [n.value] if n.value else []
    if isinstance(n, Block):   return n.body
    if isinstance(n, Call):    return [n.callee] + n.args
    if isinstance(n, Index):   return [n.target, n.index]
    if isinstance(n, BinOp):   return [n.left, n.right]
    return []

def _compute_layout(n, x0=0.0, y0=0.0, y_spacing=1.6):
    ch = [c for c in children(n) if c is not None]
    if not ch:
        return ({id(n): (x0, y0)}, 1.0)
    pos, total_w = {}, 0
    widths, subs = [], []
    for c in ch:
        subpos, w = _compute_layout(c, 0, 0, y_spacing)
        pos.update(subpos)
        widths.append(w)
        subs.append(c)
    total_w = sum(widths) + (len(widths)-1)*0.8
    cur_x = x0 - total_w/2.0
    def shift(node, dx, dy):
        x, y = pos[id(node)]
        pos[id(node)] = (x+dx, y+dy)
        for cc in children(node):
            if cc: shift(cc, dx, dy)
    for c, w in zip(subs, widths):
        cx = cur_x + w/2.0
        shift(c, cx, y0-y_spacing)
        cur_x += w+0.8
    pos[id(n)] = (x0, y0)
    return pos, total_w

def draw_tree(root, filename, figsize=(10,7), dpi=160):
    pos, _ = _compute_layout(root, 0.0, 0.0)
    fig, ax = plt.subplots(figsize=figsize)
    ax.set_axis_off()
    def draw_edges(node):
        x, y = pos[id(node)]
        for c in children(node):
            if c:
                xc, yc = pos[id(c)]
                ax.plot([x, xc],[y-0.05,yc+0.05])
                draw_edges(c)
    def draw_nodes(node):
        x, y = pos[id(node)]
        ax.text(x, y, node_label(node), ha="center", va="center",
                bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="black", lw=1), fontsize=10)
        for c in children(node):
            if c: draw_nodes(c)
    draw_edges(root); draw_nodes(root)
    xs = [xy[0] for xy in pos.values()]; ys = [xy[1] for xy in pos.values()]
    pad = 1.2
    ax.set_xlim(min(xs)-pad, max(xs)+pad); ax.set_ylim(min(ys)-pad, max(ys)+pad)
    plt.tight_layout(); os.makedirs("trees", exist_ok=True)
    plt.savefig(filename, dpi=dpi, bbox_inches="tight"); plt.close(fig)


# ============================================================
# Casos de teste
# ============================================================

# VÁLIDOS (5)

tokens1 = [
    # let y = 1 + 3;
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

tokens2 = [
    # 2 * (3 + 4);
    Token("NUM","2",1,1),
    Token("STAR","*",1,3),
    Token("LPAREN","(",1,5),
    Token("NUM","3",1,6),
    Token("PLUS","+",1,8),
    Token("NUM","4",1,10),
    Token("RPAREN",")",1,11),
    Token("SEMI",";",1,12),
    Token("EOL","",1,13)
]
desc2 = "Expressão aritmética com parênteses"

tokens3 = [
    # let x = 5; x / 2
    Token("LET","let",1,1),
    Token("ID","x",1,5),
    Token("EQUAL","=",1,7),
    Token("NUM","5",1,9),
    Token("SEMI",";",1,10),
    Token("ID","x",1,12),
    Token("SLASH","/",1,14),
    Token("NUM","2",1,16),
    Token("EOL","",1,17)
]
desc3 = "Duas instruções na mesma linha (let e depois expressão)"

tokens4 = [
    # if (x < 10 && y != 0) { x = x + 1; } else x = 0;
    Token("IF","if",1,1),
    Token("LPAREN","(",1,3),
    Token("ID","x",1,4),
    Token("LT","<",1,6),
    Token("NUM","10",1,9),
    Token("AND","&&",1,11),
    Token("ID","y",1,14),
    Token("NE","!=",1,16),
    Token("NUM","0",1,19),
    Token("RPAREN",")",1,20),
    Token("LBRACE","{",1,22),
    Token("ID","x",1,24),
    Token("EQUAL","=",1,26),
    Token("ID","x",1,28),
    Token("PLUS","+",1,30),
    Token("NUM","1",1,32),
    Token("SEMI",";",1,33),
    Token("RBRACE","}",1,35),
    Token("ELSE","else",1,37),
    Token("ID","x",1,42),
    Token("EQUAL","=",1,44),
    Token("NUM","0",1,46),
    Token("SEMI",";",1,47),
    Token("EOL","",1,48)
]
desc4 = "if/else com && e !="

tokens5 = [
    # let z = f(a, b)[i] * g();
    Token("LET","let",1,1),
    Token("ID","z",1,5),
    Token("EQUAL","=",1,7),
    Token("ID","f",1,9),
    Token("LPAREN","(",1,10),
    Token("ID","a",1,11),
    Token("COMMA",",",1,12),
    Token("ID","b",1,14),
    Token("RPAREN",")",1,15),
    Token("LBRACK","[",1,16),
    Token("ID","i",1,17),
    Token("RBRACK","]",1,18),
    Token("STAR","*",1,20),
    Token("ID","g",1,22),
    Token("LPAREN","(",1,23),
    Token("RPAREN",")",1,24),
    Token("SEMI",";",1,25),
    Token("EOL","",1,26)
]
desc5 = "Chamada e indexação (sem unário)"

# INVÁLIDOS (6)

tokens6 = [
    # ERRO: faltou '=' após ID -> let z 7;
    Token("LET","let",1,1),
    Token("ID","z",1,5),
    # Token("EQUAL","=",1,7),  # ausente
    Token("NUM","7",1,9),
    Token("SEMI",";",1,10),
    Token("EOL","",1,11)
]
desc6 = "ERRO: faltou '=' na atribuição"

tokens7 = [
    # ERRO: parêntese não fechado -> 1 + (2 * 3;
    Token("NUM","1",1,1),
    Token("PLUS","+",1,3),
    Token("LPAREN","(",1,5),
    Token("NUM","2",1,6),
    Token("STAR","*",1,8),
    Token("NUM","3",1,10),
    # faltou RPAREN
    Token("SEMI",";",1,11),
    Token("EOL","",1,12)
]
desc7 = "ERRO: parêntese aberto sem fechar com ')'"

tokens8 = [
    # ERRO: 'else' sem 'if'
    Token("ELSE","else",1,1),
    Token("ID","x",1,6),
    Token("EQUAL","=",1,8),
    Token("NUM","1",1,10),
    Token("SEMI",";",1,11),
    Token("EOL","",1,12)
]
desc8 = "ERRO: 'else' sem 'if' correspondente"

tokens9 = [
    # ERRO: while com parêntese da condição não fechado
    # while (x < 5 { x = x + 1; }
    Token("WHILE","while",1,1),
    Token("LPAREN","(",1,7),
    Token("ID","x",1,8),
    Token("LT","<",1,10),
    Token("NUM","5",1,12),
    # faltou RPAREN
    Token("LBRACE","{",1,14),
    Token("ID","x",1,16),
    Token("EQUAL","=",1,18),
    Token("ID","x",1,20),
    Token("PLUS","+",1,22),
    Token("NUM","1",1,24),
    Token("SEMI",";",1,25),
    Token("RBRACE","}",1,27),
    Token("EOL","",1,28)
]
desc9 = "ERRO: while sem fechar ')' da condição"

tokens10 = [
    # ERRO: indexador sem ']' -> let a = arr[1 + 2;
    Token("LET","let",1,1),
    Token("ID","a",1,5),
    Token("EQUAL","=",1,7),
    Token("ID","arr",1,9),
    Token("LBRACK","[",1,12),
    Token("NUM","1",1,13),
    Token("PLUS","+",1,15),
    Token("NUM","2",1,17),
    # faltou RBRACK
    Token("SEMI",";",1,18),
    Token("EOL","",1,19)
]
desc10 = "ERRO: indexação sem ']'"

tokens11 = [
    Token("LET","let",1,1),
    Token("ID","a",1,5),
    # Token("EQUAL","=",1,7),  # faltando de propósito
    Token("NUM","1",1,7),
    Token("SEMI",";",1,8),

    Token("ID","x",1,10),
    Token("EQUAL","=",1,12),
    # faltou expressão aqui
    Token("SEMI",";",1,13),

    Token("ID","y",1,15),
    Token("EQUAL","=",1,17),
    Token("NUM","3",1,19),
    Token("SEMI",";",1,20),
    Token("EOL","",1,21),
]
desc11 = "Dois erros, mas parser continua e aceita último stmt válido"

# Runner
program, errors = parse(tokens1)
CASES = [
    ("case1_let_y",            desc1,  tokens1),
    ("case2_expr_paren",       desc2,  tokens2),
    ("case3_two_stmts",        desc3,  tokens3),
    ("case4_if_else_logic",    desc4,  tokens4),
    ("case5_call_index",       desc5,  tokens5),
    ("case6_missing_equal",    desc6,  tokens6),
    ("case7_missing_rparen",   desc7,  tokens7),
    ("case8_lonely_else",      desc8,  tokens8),
    ("case9_while_rparen",     desc9,  tokens9),
    ("case10_missing_rbrack",  desc10, tokens10),
    ("case11_two_errors_same_line", desc11, tokens11),
]

# Exemplo de execução
if __name__ == "__main__":
    print("=== SUÍTE DE TESTES DO PARSER ===")
    for name, desc, toks in CASES:
        print(f"\n>>> {name}\n")
        print("======================================================================")
        print(f"[CASO] {name}")
        program, errors = parse(toks)
        if errors:
            print("[RESULTADO] ERROS SINTÁTICOS")
            for e in errors:
                print(e)
            print("[AST (parcial)]")
        else:
            print("[RESULTADO] OK — AST construída")
            for i, stmt in enumerate(program.body):
                draw_tree(stmt, f"trees/{name}_stmt{i+1}.png")
            print(f"[ÁRVORES] salvas em 'trees/{name}_stmtNN.png'")
