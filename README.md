# Raízes da família

Transforma a árvore genealógica da sua família (um arquivo GED) em um aplicativo com mapa, árvore, linha do tempo e links para os documentos. Também gera uma imagem da árvore.

Vem com uma pesquisa de verdade como exemplo: 185 antepassados e 81 fontes, do Rio Grande do Sul aos Açores, ao interior de São Paulo e ao Hunsrück, na Alemanha.

![Tela do aplicativo, com o mapa das viagens da família](exemplo/tela.png)

## Ver o exemplo

Precisa de Python 3 e de internet, para carregar as letras e a biblioteca do mapa.

```bash
git clone https://github.com/Anamolia/raizes-da-familia
cd raizes-da-familia
python3 -m http.server 8000 -d docs
```

Abra http://localhost:8000. A árvore em imagem está em [docs/arvore.svg](docs/arvore.svg).

## Usar com a sua família

1. Exporte o GED do programa ou site onde está a sua árvore. Quase todos têm essa opção: Gramps, MyHeritage, Ancestry, Geneanet, webtrees.
2. Rode:

   ```bash
   python3 ferramentas/gerar.py minha.ged minha-familia
   python3 -m http.server 8000 -d minha-familia
   ```

   Sem configuração, já funcionam a árvore, a linha do tempo, os documentos e a imagem. O programa também avisa quando uma data não faz sentido ou quando falta fonte.
3. Para ter o mapa, copie `exemplo/config.json` para `minha.json`, troque o conteúdo e rode:

   ```bash
   python3 ferramentas/gerar.py minha.ged minha.json minha-familia
   ```

   No fim, ele lista os lugares que ainda não têm ponto no mapa.

### O que vai no config.json

Todos os campos são opcionais.

| Campo | O que é |
|---|---|
| `raiz` | Código da pessoa central no GED, como `I1`. Sem ele, vale a primeira do arquivo |
| `titulo` | Nome que aparece no topo |
| `ramos` | Nome dos quatro ramos: `r1` pai do pai, `r2` mãe do pai, `r3` pai da mãe, `r4` mãe da mãe |
| `lugares` | `"codigo": [nome, latitude, longitude, observação, busca no Google Maps]` |
| `procura_lugar` | `[trecho do lugar no GED, codigo]`. Vale o primeiro que combinar |
| `viagens` | Linhas no mapa: `n` nome terminado em ano, `r` ramo, `p` caminho, `q` pessoa, `t` texto, `h` se for hipótese |
| `vistas` | Botões de zoom: `caixa` é `[oeste, sul, leste, norte]` |
| `falta` | O que falta descobrir: `[título, situação, próximo passo, [pessoas], link]` |
| `familysearch` | Código de cada pessoa no FamilySearch |

### Marcar o que não tem prova

Se a nota da pessoa ou do casal no GED começar com `A confirmar`, ela aparece tracejada na árvore e com um aviso no painel.

## Antes de publicar a sua árvore

Data de nascimento e nome da mãe de gente viva servem para golpe. Gere primeiro uma cópia limpa:

```bash
python3 ferramentas/publicar.py minha.ged publica.ged --raiz I1 --ocultar 2 --proibidos "Nome de um tio,Outro nome"
```

Ela fica só com a linha direta e tira nome, datas e fontes de você, dos seus pais e dos seus avós. Leia o resultado mesmo assim. O exemplo deste projeto passou por isso.

## Fazer a pesquisa

- [Como pesquisar](guia/como-pesquisar.md): o método usado aqui, com truques de busca no FamilySearch
- [Pesquisar com o Claude ou outra IA](guia/pesquisar-com-ia.md): instruções prontas para copiar
- [Achados e pendências do exemplo](exemplo/PESQUISA.md): útil para quem tem família em Triunfo, São Jerônimo, Montenegro ou Sorocaba
- [Modelo de ficha](modelos/ficha.md)

## O que tem em cada pasta

| Pasta | Conteúdo |
|---|---|
| `ferramentas` | `gerar.py`, `publicar.py` e a leitura do GED. Só usam o que já vem no Python |
| `modelo` | A página do aplicativo e os contornos dos mapas |
| `exemplo` | O GED, a configuração e o resumo da pesquisa |
| `docs` | O exemplo já gerado |

## Achou um erro ou um parente?

Abra uma issue com o link do documento. Correção com prova é muito bem-vinda. Não envie dados de pessoas vivas.

## Créditos

- O jeito de organizar fontes e níveis de confiança veio de [autoresearch-genealogy](https://github.com/mattprusak/autoresearch-genealogy) e [genealogia-brasil](https://github.com/jotage0410/genealogia-brasil), ambos MIT.
- A ideia de buscar por número de filme veio de [genealogia-skill-do-felipe](https://github.com/pelifether/genealogia-skill-do-felipe).
- Mapas: [Natural Earth](https://www.naturalearthdata.com), domínio público, e limites de municípios do IBGE. Desenho do mapa: [D3](https://d3js.org).
- Feito com ajuda do Claude, da Anthropic. As leituras de documentos antigos podem ter erros: confira a imagem antes de usar.

O código usa a licença [MIT](LICENSE). Nenhuma imagem de documento foi copiada: há só os links, que pedem uma conta gratuita no FamilySearch.
