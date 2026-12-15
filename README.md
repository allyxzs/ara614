# ARA 614 · Faturas Automáticas

![Demonstração do ARA 614 — a fita da registradora crescendo](assets/demo.gif)

<p align="center"><img src="assets/logo.svg" width="96" alt="Logo do ARA 614: caixa registradora com fita de papel"></p>

**A registradora antiga que cobra, lembra e concilia — sem sair da sua máquina.**

O ARA 614 faz parte da família **6xx Automação & Integrações**: ele lê suas
faturas e pagamentos em CSV, calcula multa e juros das vencidas, monta a
agenda de lembretes de cobrança e concilia cada pagamento com a fatura
correspondente. Tudo local e privado, só com a biblioteca padrão do Python:
nenhum dado sai da máquina, nenhuma conta é necessária e a demonstração é
100% offline e determinística (é uma simulação rotulada, sem envio real).

![Interface do ARA 614: caixa registradora com teclas redondas e fita de papel](assets/print.png)

## O que ele faz

- **Cobrança com encargos**: fatura aberta e vencida ganha multa de 2% e
  juros de 1% ao mês, pro-rata die (mês de 30 dias), sempre em centavos
  inteiros — nada de erro de ponto flutuante no seu dinheiro.
- **Lembretes programados**: para cada fatura aberta, marcos em −3, 0, +3 e
  +7 dias do vencimento, classificados como devidos, de hoje ou programados.
- **Conciliação de pagamentos**: cada pagamento é classificado como
  conciliado, divergente (com a diferença em centavos), órfão (fatura
  inexistente) ou duplicado, com taxa de conciliação.
- **Segredos mascarados**: e-mails viram `c••••@padaria.example`, cartões
  `••••1234` e tokens `••••9876` em toda saída, UI e log.
- **Envio só com a sua URL**: o comando `enviar-lembretes` só acessa a rede
  se você indicar `--url` do seu webhook (e, opcionalmente, `--token-env`
  com o nome da variável de ambiente do token). Sem URL, nada é enviado.
  Demo, testes e CI nunca acessam a rede.

## Exemplo conferido (demo)

Com os arquivos de [`exemplo/`](exemplo/) e referência em 15/12/2026,
`./bin/ara614 demo` imprime exatamente:

```text
ARA 614 · Faturas Automáticas — referência 2026-12-15 (simulação local, sem envio real)
faturas: 8 · total R$ 13.535,00
recebido: R$ 6.360,00 · em aberto: R$ 7.175,00 · encargos: R$ 59,50 · em aberto atualizado: R$ 7.234,50
vencidas: 2 (R$ 2.480,00) · vence hoje: 1 · a vencer: 2 (R$ 3.850,00)
lembretes devidos: 10 · próximos 7 dias: 6 · próximo: 2026-12-17 F-1004
conciliação: 2/5 (40.0%) · divergentes 1 · órfãos 1 · duplicados 1
```

Detalhes que a fita mostra: a F-1001 (R$ 1.500,00, 10 dias de atraso) vira
R$ 1.535,00 (multa de R$ 30,00 + juros de R$ 5,00); a F-1005 (R$ 980,00, 15
dias) vira R$ 1.004,50. Na conciliação, o pagamento P-03 pagou R$ 50,00 a
menos que a F-1008 (divergente), o P-04 aponta para uma fatura inexistente
(órfão) e o P-05 repete o pagamento da F-1002 (duplicado).

![Gráfico gerado pelo próprio agente](assets/grafico.svg)

## Como rodar

Requer Python 3.10+ (só stdlib, sem `pip install`).

```bash
./bin/ara614 demo                 # demonstração offline determinística
./bin/ara614 analisar --faturas exemplo/faturas.csv --pagamentos exemplo/pagamentos.csv --referencia 2026-12-15
./bin/ara614 lembretes            # agenda -3/0/+3/+7 dias
./bin/ara614 conciliar            # pagamento a pagamento
./bin/ara614 analisar --json      # saída JSON completa
./bin/ara614 grafico              # regenera assets/grafico.svg
./bin/ara614 serve                # interface web em http://127.0.0.1:6140
./bin/ara614 enviar-lembretes --url https://seu-webhook.example/lembretes --token-env MEU_TOKEN
./bin/ara614 --help
```

### Formato dos CSVs

`faturas.csv` — `fatura,cliente,emissao,vencimento,valor_centavos,status,pagamento,email,cartao_final`
(status `aberta` ou `paga`; datas `AAAA-MM-DD`; valor em centavos inteiros).

`pagamentos.csv` — `pagamento,fatura,valor_centavos,data,metodo,cartao_final`.

## Interface web

`./bin/ara614 serve` sobe **somente em `127.0.0.1:6140`** uma caixa
registradora antiga: janela do total em aberto atualizado, teclas redondas
com os totais (total, recebido, aberto, vencidas, encargos) e a fita de
papel ao lado listando faturas, lembretes e conciliação. Cole seu CSV de
faturas na gaveta, escolha a data de referência e aperte “Registrar na
fita” para analisar os seus dados — tudo calculado localmente.

### API JSON local

| Rota | Descrição |
|---|---|
| `GET /` | interface da registradora |
| `GET /api/health` | `{"status":"ok","agente":"ara614","porta":6140}` |
| `GET /api/demo` | análise completa dos dados de `exemplo/` |
| `POST /api/analisar` | corpo `{"faturas_csv": "...", "pagamentos_csv": "...", "referencia": "2026-12-15"}` |

## Testes

```bash
python3 -m unittest discover -s tests -v   # 10 testes, 100% offline
make check                                  # testes + demo + gráfico byte a byte
```

Os testes cobrem encargos, lembretes, conciliação, máscaras, validações de
CSV, CLI (incluindo a recusa de envio sem URL) e o servidor
(health, demo, página e análise via POST).

## Privacidade

Local e privado por construção: sem nuvem, sem CDN, sem telemetria, sem
dependências externas. O servidor escuta só em `127.0.0.1`. A única saída
de rede possível é o `enviar-lembretes` com a URL que **você** indicar —
e mesmo aí os e-mails vão mascarados e o token nunca aparece na saída.

## Licença

MIT — veja [LICENSE](LICENSE). Copyright (c) 2026 allyxzs.
