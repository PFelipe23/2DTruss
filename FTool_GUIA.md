# Benchmarks de análise linear no FTool — 2DTruss v0.1

Os três casos foram executados no Windows com o [FTool Educacional 3.00 Lisboa](verification/ftool/versao-ftool.jpg), distribuído pelo Tecgraf/PUC-Rio. Os arquivos `.ftl` são editáveis e os `.pos` são as saídas originais da análise. A conferência cobre a resposta elástica linear de treliças planas nos três casos abaixo. [Manual da versão 3.00](https://www.tecgraf.puc-rio.br/ftp_pub/users/lfm/ftoolman300-en.pdf)

## Tolerâncias do protocolo

Os limites absolutos e relativos foram definidos antes da execução externa e mantidos na comparação. Uma linha passa se `|2DTruss − FTool|` for menor ou igual ao maior entre a tolerância absoluta e a relativa multiplicada pela maior magnitude dos dois valores.

| Grandeza | Tolerância absoluta | Tolerância relativa |
|---|---:|---:|
| Esforço normal N | 0,01 kN | 0,10% |
| Reações RX e RY | 0,01 kN | 0,10% |
| Deslocamentos UX e UY | 0,02 mm | 0,50% |

Registre a causa de qualquer desvio fora da faixa ou abra uma regressão reproduzível com os projetos, o `.pos` e as linhas divergentes.

## Projetos e resultados

| Caso | Projeto 2DTruss | Evidências do FTool | Componentes aprovados |
|---|---|---|---:|
| A02 · Triângulo sob 10 kN | [JSON](examples/FTool_A02_trelica_triangular.json) · `F10` | [FTL](verification/ftool/A02/A02.ftl) · [POS](verification/ftool/A02/A02.pos) · [CSV](verification/ftool/A02/FTool_CONFRONTO_COMPLETO.csv) · [diagrama](verification/ftool/A02/diagrama.jpg) | 13/13 |
| B01 · Pratt sob gravidade | [JSON](examples/cobertura_duas_aguas.json) · `S_GRAV` | [FTL](verification/ftool/B01/B01.ftl) · [POS](verification/ftool/B01/B01.pos) · [CSV](verification/ftool/B01/FTool_CONFRONTO_COMPLETO.csv) · [diagrama](verification/ftool/B01/diagrama.jpg) | 137/137 |
| B02 · Pratt sob sucção assimétrica | [JSON](examples/FTool_B02_succao_assimetrica.json) · `W_UP_LEFT` | [FTL](verification/ftool/B02/B02.ftl) · [POS](verification/ftool/B02/B02.pos) · [CSV](verification/ftool/B02/FTool_CONFRONTO_COMPLETO.csv) · [diagrama](verification/ftool/B02/diagrama.jpg) | 137/137 |

As tabelas incluem N de cada barra, UX/UY de cada nó e RX/RY dos apoios, inclusive os zeros. Os maiores desvios absolutos foram 0,00006419 kN em N, 0,00000916 kN em reação e 0,00047694 mm em deslocamento. A resolução decimal do `.pos` afeta os últimos algarismos dos deslocamentos e das forças de extremidade usadas para recompor as reações.

### A02 · Equilíbrio e trabalho virtual

Os nós são A(0; 0), B(4; 0) e C(2; 1,5), em metros. Todas as barras têm área de 10 cm² e E = 200 GPa. A restringe X e Y, B restringe Y e a força em C é de 10 kN para baixo.

O equilíbrio de momentos em A dá `4 R_BY − 2 × 10 = 0`. O equilíbrio das forças dá `R_AY = R_BY = 5 kN` e `R_AX = 0`. No nó C, o seno da inclinação das diagonais é `1,5/2,5 = 0,6`, portanto `N_AC = N_BC = −25/3 kN`. O equilíbrio horizontal no nó A dá `N_AB = 20/3 kN`.

No sistema virtual, uma carga unitária de 1 N para baixo em C produz esforços `n_i = N_i / 10.000`, com `N_i` em newtons. A soma `Σ N_i n_i L_i / (EA)` dá `+0,2625 mm` no sentido da carga virtual, ou `UY(C) = −0,2625 mm` no eixo global. O POS do FTool forneceu `UY(C) = −0,2625 mm`, `UX(C) = +0,06667 mm` e `UX(B) = +0,1333 mm`. A liberdade em X no apoio B permite os deslocamentos horizontais. A reação horizontal recomposta difere de zero por 0,000006 kN devido ao arredondamento dos esforços de extremidade.

### B01 e B02 · Cobertura de duas águas

Os dois modelos usam a mesma Pratt de 16 m e 16 painéis, altura de 1,10 m nos apoios, elevação de cumeeira de 1,20 m e espaçamento de 5 m entre pórticos. As áreas correspondem ao total de cada seção, inclusive as seções duplas do projeto. Em B01, as forças nodais de `S_GRAV` já incluem o peso próprio das barras e as demais parcelas da combinação.

Em B02, a sucção de 30 kgf/m² atua somente na água esquerda e na normal externa. Com `1 kgf = 10 N`, a intensidade é 0,30 kN/m². A força total aplicada é `0,30 × 5 × (−1,20; 8,00) = (−1,80; +12,00) kN`. O FTool retorna `RX(B00) = +1,80 kN`, `RY(B00) = −8,80875 kN` e `RY(B16) = −3,19125 kN`, em equilíbrio com as forças aplicadas. A pressão de referência serve ao benchmark de análise linear.

## Reproduzir a comparação

1. Exporte as entradas do 2DTruss na raiz do repositório. `nodes.csv` traz as coordenadas em m e as forças nodais em kN. `members.csv` traz a conectividade e as áreas em cm². Use E do projeto JSON em MPa e os vínculos de `supports.json`.

   ```powershell
   python -m poe_truss.cli ftool examples/FTool_A02_trelica_triangular.json --case F10 --out output/verification/ftool/A02
   python -m poe_truss.cli ftool examples/cobertura_duas_aguas.json --case S_GRAV --out output/verification/ftool/B01
   python -m poe_truss.cli ftool examples/FTool_B02_succao_assimetrica.json --case W_UP_LEFT --out output/verification/ftool/B02
   ```

2. Copie o `.ftl` arquivado para um local gravável, abra-o no FTool e confira as entradas exportadas. Cada barra usa uma seção genérica com a mesma área e com liberação de rotação em ambas as pontas. O FTool elimina os graus de liberdade rotacionais desconectados no modelo articulado. Aplique apenas as componentes nodais FX e FY exportadas. O peso próprio já presente em `S_GRAV` entra uma única vez pela via nodal.
3. Habilite **Options → Save analysis result neutral file**. Acione **Axial force** para calcular e gravar o `.pos` junto ao `.ftl`. Os eixos globais são +X à direita e +Y para cima. No bloco `SIGMA_XX` do POS, o esforço normal em kN é o valor da ponta final ou o oposto do valor da ponta inicial. A convenção é tração positiva e compressão negativa. UX/UY no POS vêm em metros. Para obter RX/RY, projete as forças de extremidade nos eixos globais, some-as no nó e subtraia a carga nodal aplicada. A reação em uma direção livre é zero.
4. Gere o CSV completo a partir do `.pos` e execute `compare`. O conversor confere nós, barras, áreas, E, apoios, liberações e cargas antes de preencher os resultados. As tolerâncias dessa conferência de entradas acomodam a precisão de gravação do POS e são independentes dos limites de comparação acima. Repita com `B01` e `B02` ou omita `--pos` para usar a saída arquivada.

   ```powershell
   python -m verification.ftool_benchmarks A02 --pos output/verification/ftool/A02/A02.pos -o output/verification/ftool/A02/confronto.csv
   python -m poe_truss.cli compare output/verification/ftool/A02/confronto.csv -o output/verification/ftool/A02/comparacao.json
   ```

O CSV emitido por `poe_truss.cli ftool` é um modelo de preenchimento e começa com `valor_FTOOL_PREENCHER` em branco. Para preenchimento manual, use os valores efetivamente gerados pelo FTool, inclusive zeros. `compare` avalia as linhas presentes no CSV e termina com erro antes de gravar um novo relatório quando encontra um resultado vazio ou inválido. Com todos os dados presentes, o relatório registra o erro e a aprovação por linha. O código de saída é 0 para aprovação de todas as linhas ou 2 para qualquer desvio fora da tolerância.
