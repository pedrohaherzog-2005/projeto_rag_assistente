"""Verifica a forma da citação. O suporte semântico exige leitura."""
import re

def verificar(texto,itens):
    if 'evidência insuficiente' in texto.casefold():
        return 'Abstenção do modelo. Confira os trechos antes de concluir.'
    citados=set(re.findall(r'\[([0-9.]+)\]',texto))
    validos={r['id'] for r in itens}
    if not citados or citados-validos:
        return 'Saída não validada. Há citação ausente ou externa ao contexto.'
    return 'IDs presentes. Compare cada afirmação com os trechos indicados.'
