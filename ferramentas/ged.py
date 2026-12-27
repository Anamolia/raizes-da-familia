"""Leitura simples de GEDCOM 5.5.1, sem instalar nada."""
import re

def ler(caminho):
    """Devolve {id: registro}. Cada nó tem t (etiqueta), v (valor) e c (filhos)."""
    recs, pilha = {}, []
    for linha in open(caminho, encoding='utf-8-sig'):
        m = re.match(r'\s*(\d+) (?:@([^@]+)@ )?(\w+) ?(.*)', linha.rstrip('\r\n'))
        if not m: continue
        nv, ident, tag, val = int(m[1]), m[2], m[3], m[4]
        if nv == 0:
            r = {'t': tag, 'v': val, 'c': [], 'id': ident}
            recs[ident or tag] = r; pilha = [r]; continue
        if tag in ('CONC', 'CONT'):
            pilha[nv-1]['v'] += ('\n' if tag == 'CONT' else '') + val; continue
        n = {'t': tag, 'v': val, 'c': []}
        pilha = pilha[:nv]; pilha[-1]['c'].append(n); pilha.append(n)
    return recs

def escrever(recs, caminho):
    out = []
    def no(n, nv, ident=None):
        partes = n['v'].split('\n')
        def linha(nivel, tag, v, idt=None):
            cab = f'{nivel} ' + (f'@{idt}@ ' if idt else '') + tag
            out.append(cab + (' ' + v[:200] if v else '')); v = v[200:]
            while v: out.append(f'{nivel if tag == "CONT" else nivel+1} CONC {v[:200]}'); v = v[200:]
        linha(nv, n['t'], partes[0], ident)
        for p in partes[1:]: linha(nv+1, 'CONT', p)
        for f in n['c']: no(f, nv+1)
    for r in recs.values(): no(r, 0, r.get('id'))
    open(caminho, 'w', encoding='utf-8').write('\n'.join(out) + '\n')

def vals(rec, tag): return [c['v'] for c in rec['c'] if c['t'] == tag]
def refs(rec, tag): return [v.strip('@') for v in vals(rec, tag) if v.startswith('@')]
def nome(rec):
    n = vals(rec, 'NAME')
    return re.sub(r'\s+', ' ', n[0].replace('/', ' ')).strip() if n else '?'

def pais(recs, i):
    """(pai, mãe) de uma pessoa, na primeira família em que ela é filha."""
    for f in refs(recs[i], 'FAMC'):
        if f in recs: return (refs(recs[f], 'HUSB') + [None])[0], (refs(recs[f], 'WIFE') + [None])[0]
    return None, None

def antepassados(recs, raiz):
    """{id: geração}. A raiz é a geração 0."""
    ger, fila = {raiz: 0}, [raiz]
    while fila:
        i = fila.pop(0)
        for p in pais(recs, i):
            if p and p in recs and p not in ger: ger[p] = ger[i]+1; fila.append(p)
    return ger

def ano(texto):
    m = re.search(r'\b(\d{3,4})\b', texto or ''); return int(m[1]) if m else None
