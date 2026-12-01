# Como contribuir

O projeto é experimental. Priorize correções verificáveis no motor e melhorias de UX que preservem a rastreabilidade dos resultados.

1. Crie uma branch a partir de `main`: `feat/...`, `fix/...`, `test/...`.
2. Inclua um teste que reproduza o comportamento desejado ou o erro corrigido.
3. Instale `requirements-test.txt` e execute `python -m pytest -q -rs tests`.
4. Abra PR com resumo, limitações e evidências de validação. Interface Qt exige inspeção gráfica real; FTool exige comparação com execução no próprio programa.

**Não** envie normas digitalizadas, apostilas de terceiros, dados de clientes, credenciais, binários de fornecedores nem arquivos DWG proprietários sem autorização.

O projeto adota a [licença MIT](LICENSE). Para catálogos, exemplos de terceiros e dependências, siga as orientações de [licenciamento e procedência](docs/LICENCIAMENTO.md).

## Reproduzir a regressão Qt no Linux

No Ubuntu 24.04 ou 26.04, instale as bibliotecas de execução usadas pelo Qt. O pacote `libegl1` fornece `libEGL.so.1`, exigida pelo Qt mesmo em modo `offscreen`.

```bash
sudo apt-get update
sudo apt-get install -y --no-install-recommends \
  libdbus-1-3 libegl1 libfontconfig1 libgl1 libglib2.0-0t64 libxkbcommon0
```

Use Python 3.12 com suporte ao módulo `venv` e execute os comandos abaixo na raiz do repositório. Para reproduzir a outra versão da matriz do CI, use `python3.10` no primeiro comando.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-test.txt
export QT_QPA_PLATFORM=offscreen
python -c "from PySide6.QtWidgets import QApplication; app = QApplication([]); print(app.platformName())"
python -m compileall -q poe_truss desktop tests
python -m pytest -q -rs tests
```

A inicialização do Qt deve imprimir `offscreen`. Os testes Qt devem rodar sem uma sessão gráfica. Os testes legados de Tk podem ser pulados quando não há um display disponível.

Antes de aceitar um candidato a release, execute o [workflow de regressão](.github/workflows/tests.yml) na branch do candidato e confirme que os dois jobs Linux e o smoke test do executável empacotado no Windows passaram.
