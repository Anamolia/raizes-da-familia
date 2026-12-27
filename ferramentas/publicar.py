#!/usr/bin/env python3
"""Prepara uma cópia do GED que pode ser mostrada a qualquer pessoa.

  python3 ferramentas/publicar.py minha.ged publica.ged --raiz I8 --ocultar 2

- Fica só a linha direta: a pessoa central e os antepassados dela.
- As gerações 0 até N (--ocultar) perdem nome, datas, lugares, notas e fontes.
- Fontes citadas só por quem foi ocultado saem. Tire outras com --sem-fontes S1,S2.
- --proibidos "Nome1,Nome2" confere se algum desses nomes ainda aparece.
Leia o resultado antes de publicar. O programa ajuda, mas não substitui os seus olhos.
"""
import argparse, re, sys
from datetime import date
import ged

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument('entrada'); p.add_argument('saida')
p.add_argument('--raiz', required=True, help='id da pessoa central, por exemplo I1')
p.add_argument('--ocultar', type=int, default=2, help='última geração sem nome (2 = até os avós)')
p.add_argument('--sem-fontes', default=''); p.add_argument('--proibidos', default='')
a = p.parse_args()
R = ged.ler(a.entrada); ger = ged.antepassados(R, a.raiz); fora = set(filter(None, a.sem_fontes.split(',')))
rotulo = {a.raiz: 'Pessoa central'}
def rotular(i, texto):
    for q, s in zip(ged.pais(R, i), texto):
        if q: rotulo[q] = s
rotular(a.raiz, ('Pai', 'Mãe'))
for i, s in zip(ged.pais(R, a.raiz), ('paterno', 'materno')):
    if i: rotular(i, ('Avô '+s, 'Avó '+s[:-1]+'a'))
SEXO = lambda r: [c for c in r['c'] if c['t'] == 'SEX']
novo = {'HEAD': {'t': 'HEAD', 'v': '', 'id': None, 'c': [
    {'t': 'SOUR', 'v': 'raizes-da-familia', 'c': []},
    {'t': 'GEDC', 'v': '', 'c': [{'t': 'VERS', 'v': '5.5.1', 'c': []}, {'t': 'FORM', 'v': 'LINEAGE-LINKED', 'c': []}]},
    {'t': 'CHAR', 'v': 'UTF-8', 'c': []}, {'t': 'SUBM', 'v': '@SUBM@', 'c': []}]},
    'SUBM': {'t': 'SUBM', 'v': '', 'id': 'SUBM', 'c': [{'t': 'NAME', 'v': 'Anônimo', 'c': []}]}}
def limpar(n):
    n['c'] = [c for c in n['c'] if not (c['t'] == 'SOUR' and c['v'].strip('@') in fora)]
    for c in n['c']: limpar(c)
oculto = {i for i, g in ger.items() if g <= a.ocultar}
for i, g in ger.items():
    r = R[i]; fams = {f for f in ged.refs(r, 'FAMS') if any(c in ger for c in ged.refs(R[f], 'CHIL'))}
    r['c'] = [c for c in r['c'] if c['t'] != 'FAMS' or c['v'].strip('@') in fams]
    if i in oculto:
        r['c'] = [{'t': 'NAME', 'v': rotulo.get(i, f'Pessoa da {g}ª geração')+' //', 'c': []}] + SEXO(r) + [{'t': c['t'], 'v': c['v'], 'c': []} for c in r['c'] if c['t'] in ('FAMC', 'FAMS')]
    limpar(r); novo[i] = r
usadas = {f for i in ger for t in ('FAMC', 'FAMS') for f in ged.refs(novo[i], t)}
for f in usadas:
    r = R[f]; casal = ged.refs(r, 'HUSB') + ged.refs(r, 'WIFE'); esconde = any(c in oculto for c in casal)
    r['c'] = [c for c in r['c'] if (c['t'] in ('HUSB', 'WIFE') and c['v'].strip('@') in ger) or (c['t'] == 'CHIL' and c['v'].strip('@') in ger) or (c['t'] not in ('HUSB', 'WIFE', 'CHIL') and not esconde)]
    limpar(r); novo[f] = r
citadas = set()
def colher(n):
    if n['t'] == 'SOUR' and n['v'].startswith('@'): citadas.add(n['v'].strip('@'))
    for c in n['c']: colher(c)
for r in list(novo.values()): colher(r)
for i, r in R.items():
    if r['t'] == 'SOUR' and i in citadas: novo[i] = r
novo['TRLR'] = {'t': 'TRLR', 'v': '', 'c': [], 'id': None}
ged.escrever(novo, a.saida)
texto = open(a.saida, encoding='utf-8').read(); aviso = 0
for n in filter(None, (x.strip() for x in a.proibidos.split(','))):
    for l in texto.splitlines():
        if re.search(rf'\b{re.escape(n)}\b', l): print(f'AVISO "{n}":', l); aviso = 1
for i in ger:
    if i in oculto: continue
    b = next((ged.ano(ged.vals(c, 'DATE')[0]) for c in novo[i]['c'] if c['t'] == 'BIRT' and ged.vals(c, 'DATE')), None)
    if b and b > date.today().year-110 and not any(c['t'] == 'DEAT' for c in novo[i]['c']): print('AVISO: pode estar viva:', ged.nome(novo[i])); aviso = 1
print(f'{len(ger)} pessoas, {len(oculto)} sem nome, {len(citadas)} fontes. Saída: {a.saida}'); sys.exit(aviso)
