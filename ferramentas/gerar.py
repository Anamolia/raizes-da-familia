#!/usr/bin/env python3
"""Gera o aplicativo e a imagem da árvore a partir de um GED.

  python3 ferramentas/gerar.py exemplo/familia.ged exemplo/config.json docs

Só usa o que já vem no Python. O config.json é opcional: sem ele, a árvore, a linha do
tempo e os documentos funcionam, e o mapa fica vazio até você cadastrar os lugares.
"""
import json, re, shutil, sys
from html import escape
from pathlib import Path
import ged

if len(sys.argv) < 3: sys.exit(__doc__)
AQUI = Path(__file__).resolve().parent.parent
entrada = sys.argv[1]; cfg = json.load(open(sys.argv[2], encoding='utf-8')) if len(sys.argv) > 3 else {}
saida = Path(sys.argv[-1]); saida.mkdir(parents=True, exist_ok=True)
R = ged.ler(entrada)
raiz = cfg.get('raiz') or next(i for i, r in R.items() if r['t'] == 'INDI')
MES = dict(zip('JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC'.split(), 'janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro'.split()))
MOD = {'ABT': 'cerca de ', 'EST': 'cerca de ', 'CAL': 'cerca de ', 'BEF': 'antes de ', 'AFT': 'depois de ', 'FROM': 'desde ', 'TO': 'até '}
def data(d):
    y = ged.ano(d)
    if not y: return '', None
    m = re.match(r'BET (.+) AND (.+)', d)
    if m: return f'entre {data(m[1])[0]} e {data(m[2])[0]}', y
    w = d.split(); pre = MOD.get(w[0], '')
    if w[0] in MOD: w = w[1:]
    if len(w) == 3 and w[1] in MES: t = ('1º' if w[0] == '1' else w[0]) + f' de {MES[w[1]]} de {w[2]}'
    elif len(w) == 2 and w[0] in MES: t = f'{MES[w[0]]} de {w[1]}'
    else: t = ' '.join(w)
    return pre + t, y
def lugar(p):
    for trecho, ident in cfg.get('procura_lugar', []):
        if trecho in p: return ident
def curto(p):
    for s in cfg.get('encurtar_lugar', []):
        if p.endswith(s) and len(p) > len(s): return p[:-len(s)]
    return p
NOMES = {'BIRT': 'Nascimento', 'CHR': 'Batismo', 'BAPM': 'Batismo', 'DEAT': 'Morte', 'BURI': 'Sepultamento', 'EMIG': 'Saída', 'IMMI': 'Chegada', 'OCCU': 'Profissão', 'RESI': 'Residência', 'MARR': 'Casamento', **cfg.get('nomes_eventos', {})}
semlugar, paises = {}, set()
def evento(n):
    g = lambda k: (ged.vals(n, k) + [''])[0]
    d, y = data(g('DATE')); pl = g('PLAC'); r = {'k': 'CHR' if n['t'] == 'BAPM' else n['t'], 't': NOMES[n['t']]}
    if d: r.update(d=d, y=y)
    if d.startswith(('antes', 'até')): r['a'] = 1
    if pl:
        r['l'] = curto(pl); paises.add(pl.split(',')[-1].strip()); q = lugar(pl)
        if q: r['p'] = q
        else: semlugar[pl] = semlugar.get(pl, 0) + 1
    s = ged.refs(n, 'SOUR')
    if s: r['s'] = s
    if g('NOTE'): r['n'] = g('NOTE')
    if n['t'] == 'OCCU': r['l'] = n['v'] + (' · ' + curto(pl) if pl else '')
    return r
def hipotese(i):
    """Hipótese: a nota da pessoa, ou a da família em que é pai ou mãe, começa com 'A confirmar'."""
    n = [x for x in ged.vals(R[i], 'NOTE')] + [x for f in ged.refs(R[i], 'FAMS') if f in R for x in ged.vals(R[f], 'NOTE')]
    return [x for x in n if x.startswith('A confirmar')]
P = {}
def andar(i, g, cam, filho):
    if i in P:
        if filho not in P[i]['f']: P[i]['f'].append(filho)
    else:
        r = R[i]; nomes = [re.sub(r'\s+', ' ', v.replace('/', ' ')).strip() for v in ged.vals(r, 'NAME')] or ['?']
        ev = [evento(c) for c in r['c'] if c['t'] in NOMES and c['t'] != 'MARR' and (c['c'] or c['t'] == 'OCCU')]
        for f in ged.refs(r, 'FAMS'):
            for m in R.get(f, {'c': []})['c']:
                if m['t'] == 'MARR' and m['c']:
                    x = evento(m); o = [z for z in ged.refs(R[f], 'HUSB') + ged.refs(R[f], 'WIFE') if z != i]; x['w'] = o[0] if o else ''; ev.append(x)
        hip = hipotese(i); notas = [x for x in ged.vals(r, 'NOTE') if x not in hip]
        s = ged.refs(r, 'SOUR') + [z for x in ev for z in x.get('s', [])] + [z for c in r['c'] if c['t'] == 'NAME' for z in ged.refs(c, 'SOUR')]
        pai, mae = ged.pais(R, i); num = lambda z: int(re.sub(r'\D', '', z) or 0)
        ramo = 'voce' if len(cam) < 2 else {'PP': 'r1', 'PM': 'r2', 'MP': 'r3', 'MM': 'r4'}[cam[:2]]
        P[i] = dict(id=i, nome=cfg.get('nomes', {}).get(i, nomes[0]), outros=nomes[1:], sexo=(ged.vals(r, 'SEX') + ['U'])[0], g=g, r=ramo, pai=pai, mae=mae,
                    f=[filho] if filho else [], ev=ev, nt=hip + notas + cfg.get('notas', {}).get(i, []), s=sorted(set(s), key=num), fs=cfg.get('familysearch', {}).get(i, ''), hip=bool(hip))
    for q, l in zip(ged.pais(R, i), 'PM'):
        if q and q in R: andar(q, g+1, cam+l, i)
andar(raiz, 0, '', None)
for p in P.values():        # o nascimento dos filhos ajuda a situar os pais no mapa
    for c in p['f']:
        e = next((e for e in P[c]['ev'] if e['k'] in ('BIRT', 'CHR') and 'p' in e), None)
        if e and P[c]['g'] > 0:
            x = {k: v for k, v in e.items() if k != 'n'}
            p['ev'].append({**x, 'k': 'FILHO', 't': ('Nasce ' if e['k'] == 'BIRT' else 'Batismo d') + ('o filho ' if P[c]['sexo'] == 'M' else 'a filha ') + P[c]['nome'].split()[0]})
for p in P.values(): p['ev'].sort(key=lambda e: (e.get('y') or 9999, {'BIRT': 0, 'CHR': 1, 'DEAT': 8, 'BURI': 9}.get(e['k'], 4)))
usadas = {s for p in P.values() for s in p['s']}; F = []
for i, r in R.items():
    if r['t'] != 'SOUR' or i not in usadas: continue
    nota = ' '.join(ged.vals(r, 'NOTE')); m = re.match(r'Leitura: (.*?)\. Referência: (.*?)\.?$', nota); url = re.search(r'https?://\S+', ' '.join(ged.vals(r, 'PUBL')) + ' ' + nota)
    F.append(dict(id=i, t=(ged.vals(r, 'TITL') + ['sem título'])[0], l=m[1] if m else '', r=m[2] if m else nota, u=url[0] if url else ''))
maior = max(p['g'] for p in P.values()); anos = [e['y'] for p in P.values() for e in p['ev'] if e.get('y')] or [1800]
R4 = {k: cfg.get('ramos', {}).get(k) or next((p['nome'].split()[-1] for p in P.values() if p['g'] == 2 and p['r'] == k), k) for k in ('r1', 'r2', 'r3', 'r4') if any(p['r'] == k for p in P.values())}
def grava(n, x):
    (saida/n).write_text('[\n' + ',\n'.join(json.dumps(y, ensure_ascii=False) for y in x) + '\n]' if isinstance(x, list) else json.dumps(x, ensure_ascii=False, indent=1), encoding='utf-8')
grava('pessoas.json', list(P.values())); grava('fontes.json', F)
lug = {k: v for k, v in cfg.get('lugares', {}).items()}
grava('config.json', dict(titulo=cfg.get('titulo', 'Raízes da família'), raiz=raiz, ramos=R4, geracoes=maior, paises=len(paises), de=min(anos)//10*10, ate=max(anos)//10*10+10, inicio=cfg.get('inicio', min(anos)),
      lugares=lug, referencias=cfg.get('referencias', []), viagens=[v for v in cfg.get('viagens', []) if v['q'] in P], sites=cfg.get('sites', []),
      falta=[f for f in cfg.get('falta', []) if all(i in P for i in f[3])], vistas=cfg.get('vistas', [])))
for n in ('index.html', 'geo.json'): shutil.copy(AQUI/'modelo'/n, saida/n)

# ---------- imagem da árvore
def curta(p):
    b = next((e for k in ('BIRT', 'CHR') for e in p['ev'] if e['k'] == k and e.get('y')), None); d = next((e for e in p['ev'] if e['k'] == 'DEAT' and e.get('y') and not e.get('a')), None)
    m = next((e for e in p['ev'] if e['k'] == 'MARR' and e.get('y')), None); t = lambda e: ('c. ' if e['d'].startswith('cerca') else '') + str(e['y'])
    o = next((e['l'].split(',')[0] for e in p['ev'] if e.get('l') and e['k'] in ('BIRT', 'CHR', 'MARR', 'DEAT')), '')
    return ' · '.join(x for x in ((f'{t(b)} – {t(d)}' if b and d else 'n. '+t(b) if b else 'm. '+t(d) if d else 'casou em '+t(m) if m else ''), o) if x)
def desenha(limite, arquivo):
    LC, AC, VX, LI, X0, Y0 = 292, 58, 44, 70, 40, 230; cor = {'voce': ('#333', '#fff'), 'r1': ('#1f5fa8', '#e8f0fa'), 'r2': ('#2c7a4b', '#e7f4ec'), 'r3': ('#b4551a', '#fcefe4'), 'r4': ('#7a3f98', '#f4ebf8')}
    nos, n = [], [0]
    def pos(i, g, filho):
        p = P[i]; rep = filho and p['f'][0] != filho; q = [x for x in (p['pai'], p['mae']) if x in P]; corta = g >= limite and q
        f = [] if rep or corta else [pos(x, g+1, i) for x in q]
        y = sum(k['y'] for k in f)/len(f) if f else n[0]
        if not f: n[0] += 1
        if g == 2: n[0] += .4
        k = dict(p=p, g=g, y=y, f=f, x='◆ repetido, ver acima' if rep else curta(p) + (' ▸' if corta else '')); nos.append(k); return k
    pos(raiz, 0, None); G = max(k['g'] for k in nos); W = X0*2+(G+1)*LC+G*VX; H = int(Y0+n[0]*LI+70)
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Inter, DejaVu Sans, Arial, sans-serif"><rect width="100%" height="100%" fill="#fbfaf7"/>']
    t = lambda x, y, s, z, c='#222', w=400, a='start': o.append(f'<text x="{x}" y="{y}" font-size="{z}" fill="{c}" font-weight="{w}" text-anchor="{a}">{escape(s)}</text>')
    t(X0, 68, cfg.get('titulo', 'Raízes da família'), 44, w=700); t(X0, 104, 'Cada coluna para a direita volta uma geração. Em cada par, o pai está em cima e a mãe embaixo.', 20, '#555'); x = X0
    for k, nm in R4.items(): o.append(f'<rect x="{x}" y="126" width="22" height="22" rx="5" fill="{cor[k][0]}"/>'); t(x+32, 143, nm, 18); x += 60+len(nm)*10
    o.append(f'<rect x="{x}" y="126" width="34" height="22" rx="5" fill="#fff" stroke="#777" stroke-width="2" stroke-dasharray="5 4"/>'); t(x+44, 143, 'ligação a confirmar      ▸ continua no aplicativo', 18)
    for g in range(G+1): x = X0+g*(LC+VX); o.append(f'<rect x="{x}" y="166" width="{LC}" height="36" rx="8" fill="#ece8df"/>'); t(x+LC/2, 190, (['Você', 'Pais', 'Avós', 'Bisavós', 'Trisavós'] + [f'{j}ª geração' for j in range(5, 99)])[g], 18, '#444', 700, 'middle')
    xy = lambda k: (X0+k['g']*(LC+VX), Y0+k['y']*LI)
    for k in nos:
        x, y = xy(k)
        for f in k['f']: a, b = xy(f); o.append(f'<path d="M{x+LC} {y+AC/2}h{VX/2}V{b+AC/2}H{a}" fill="none" stroke="{cor[f["p"]["r"]][0]}" stroke-width="2.2" opacity=".75"' + (' stroke-dasharray="6 5"' if f['p']['hip'] else '') + '/>')
    for k in nos:
        x, y = xy(k); p = k['p']; a, b = cor[p['r']]; b = '#ffd84d' if p['id'] == raiz else '#fff' if p['hip'] else b; nm = p['nome'] if len(p['nome']) < 32 else p['nome'][:30] + '…'
        o.append(f'<rect x="{x}" y="{y}" width="{LC}" height="{AC}" rx="9" fill="{b}" stroke="{a}" stroke-width="2"' + (' stroke-dasharray="6 5"' if p['hip'] else '') + '/>'); t(x+13, y+(25 if k['x'] else 35), nm, 16, '#1a1a1a', 700)
        if k['x']: t(x+13, y+46, k['x'][:38], 14.5, '#555')
    o.append('</svg>'); (saida/arquivo).write_text('\n'.join(o), encoding='utf-8')
desenha(cfg.get('geracoes_na_imagem', 10), 'arvore.svg')

# ---------- conferência
avisos = []
for i, p in P.items():
    ano = lambda q, k: next((e['y'] for e in P[q]['ev'] if e['k'] == k and e.get('y')), None)
    for c in p['f']:
        a, b = ano(i, 'BIRT'), ano(c, 'BIRT')
        if a and b and not 13 <= b-a <= 70: avisos.append(f'{p["nome"]} teria {b-a} anos no nascimento de {P[c]["nome"]}')
    a, b = ano(i, 'BIRT'), ano(i, 'DEAT')
    if a and b and not 0 <= b-a <= 110: avisos.append(f'{p["nome"]}: nasceu em {a} e morreu em {b}')
    if not p['s'] and p['g'] > cfg.get('ocultas', 0): avisos.append(f'{p["nome"]}: sem nenhuma fonte')
print(f'{len(P)-1} antepassados, {maior} gerações, {sum(p["hip"] for p in P.values())} a confirmar, {len(F)} fontes. Aberto em {saida}/index.html')
for a in avisos: print('CONFERIR:', a)
if semlugar: print('Lugares sem ponto no mapa:', *sorted(semlugar), sep='\n  ')
