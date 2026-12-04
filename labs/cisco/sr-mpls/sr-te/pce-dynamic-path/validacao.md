# Validação do lab pce-dynamic-path

> Documento de apoio ao [lab `pce-dynamic-path`](./README.md): o que a execução
> de referência efetivamente confirmou, e o que ela não autoriza concluir.

## Três níveis independentes

1. **estático:** coerência entre topologia, configs e documentação;
2. **plano de controle:** estado observado no IOS XR dos headends e do PCE;
3. **data plane:** encaminhamento de pacotes entre as universidades.

Uma verificação em um nível não é promovida automaticamente ao seguinte. Uma
lista certa em `show pce lsp detail` é plano de controle; só o forwarding do
headend, o CEF e o tráfego dizem por onde o pacote passou.

## Ambiente da execução de referência

| Item | Valor |
|---|---|
| Data | 30 de novembro de 2026 |
| Host | Linux 6.12, 12 CPUs, 125 GiB RAM |
| Containerlab | 0.82.0 |
| Roteadores e PCE | 6 XRd Control Plane 7.10.2 (`ios-xr/xrd-control-plane:7.10.2`, `sha256:d1b376fe...`) |
| Clientes | 2 Alpine Linux 3.20 |
| Memória | cerca de 2,1 GB por XRd |

A execução de referência foi feita do zero (`destroy --cleanup`, `deploy`) com
os arquivos deste diretório, por um roteiro automatizado que aplica as mesmas
configurações dos estágios do README. Uma execução anterior, no mesmo dia,
revelou os dois problemas descritos em "Achados" e foi interrompida; a de
referência já tem as duas correções.

## Conferência estática

Antes de qualquer deploy, vale conferir à mão:

- 8 enlaces e 8 nós no `.clab.yml`;
- loopbacks, SIDs e custos iguais aos do `explicit-policy`;
- custos OSPF e `advertise-delay` declarados **nos dois lados** de cada enlace;
- `mpls traffic-eng` nas duas interfaces de core de cada roteador;
- `distribute link-state` em `pop-ce` e `pop-rj`, e
  `distribute link-state throttle 2` em `pop-sp`;
- nenhuma `policy` em `segment-routing traffic-eng` nos `.cfg`, nem no `pce.cfg`;
- a cor 100 aplicada só na exportação da rede de cliente de cada PE;
- o ASN 65000 igual no BGP dos roteadores e do PCE.

Atraso declarado em um lado só não quebra o OSPF, mas torna o circuito
assimétrico: o CSPF usa o atraso anunciado pelo nó de saída de cada enlace.

## Plano de controle e data plane

| Verificação | Estado |
|---|---|
| Deploy dos 8 contêineres | aprovado |
| Lab pronto (topologia, PCEP, cor 100) | aprovado, 122 s após o início do deploy |
| OSPF `FULL` e atraso no LSA de TE clássico e no ASLA | aprovado |
| Sessão BGP-LS `pop-sp`-`pce` | aprovado, 31 NLRIs |
| Topologia do PCE com 5 nós e 10 enlaces com IGP, TE e latência | aprovado |
| Duas sessões PCEP com `Stateful, Segment-Routing, Update, Instantiation` | aprovado |
| Rota de cor 100 sem policy segue o IGP | aprovado |
| PCInitiate explícito ativo e com steering pelo BSID | aprovado |
| Lista explícita mantida após o corte, com desvio em U | aprovado |
| Explícito → dinâmico por preferência, sem perda | aprovado |
| PCUpdate `igp` → `latency`, sem perda | aprovado |
| Circuito RJ → CE por PCInitiate dinâmico | aprovado |
| Recálculo pelo PCE: corte, reparo, mudança de atraso | aprovado |
| ODN com `dynamic pcep`, delegado ao PCE | aprovado |
| Recálculo de policies delegadas: corte e reparo | aprovado |
| Perda de tráfego além da detecção do corte | nenhuma |

### Resultados observados

**Topologia.** A sessão BGP-LS recebeu 31 NLRIs: 5 nós, 10 enlaces
unidirecionais e 16 prefixos. `show pce ipv4 topology` mostrou os cinco nós com
`SRGB Start: 16000 Size: 8000` e o Prefix-SID de cada loopback, e os dez
enlaces com `Metric: IGP x, TE y, Latency z microseconds`, com os atrasos da
tabela do roteiro.

**Linha de base.** Com as duas sessões PCEP de pé e nenhuma policy, a rota
`203.0.113.0/24` chegou a `pop-ce` com `Color:100` e seguiu o IGP:

```text
 1  198.51.100.1
 2  192.0.2.1 <MPLS:L=16400,E=0,S=1,T=1>
 3  192.0.2.5
 4  203.0.113.10
```

**PCInitiate explícito.** `commit` no PCE às 00:15:08.230 (relógio do XR);
policy `up` em `pop-ce` às 00:15:09.310, com `Preference: 100 (PCEP) (active)`,
`Dynamic (pce 192.0.2.11) (valid)` e `Binding SID: 24003`; CEF de
`203.0.113.0/24` atualizado para `via local-label 24003` às 00:15:11.310. A
configuração de `segment-routing` de `pop-ce` continuou sem nenhuma policy. No
PCE, o LSP apareceu com `PLSP-ID 0x1, flags: D:1 S:0 R:0 A:1 O:2 C:1`.

```text
 1  198.51.100.1
 2  192.0.2.3 <MPLS:L=16350,E=0,S=0,T=1/L=16400,E=0,S=1,T=1>
 3  192.0.2.7 <MPLS:L=16400,E=0,S=1,T=1>
 4  192.0.2.9
 5  203.0.113.10
```

**Lista explícita diante do corte.** Com o veth de `pop-ba` derrubado, a
topologia do PCE passou de 10 para 8 enlaces em cerca de 5 s, e o
`Computed Time` do LSP mudou 4,6 s depois do corte, mas a lista continuou
`16300, 16350, 16400`. Perda de 2,6 s nos dois sentidos, até o OSPF convergir;
depois disso, o tráfego seguiu o desvio em U:

```text
 1  198.51.100.1
 2  192.0.2.3 <MPLS:L=16350,E=0,S=0,T=1/L=16400,E=0,S=1,T=1>    pop-ba
 3  192.0.2.2 <MPLS:L=16350,E=0,S=0,T=1/L=16400,E=0,S=1,T=2>    pop-ce
 4  192.0.2.1 <MPLS:L=16350,E=0,S=0,T=1/L=16400,E=0,S=1,T=3>    pop-sp
 5  192.0.2.5 <MPLS:L=16350,E=0,S=0,T=1/L=16400,E=0,S=1,T=4>    pop-rj
 6  192.0.2.8 <MPLS:L=16400,E=0,S=1,T=1>                        pop-mg
 7  192.0.2.9                                                   pop-rj
 8  203.0.113.10
```

Somando os atrasos anunciados, o desvio vale 76 ms, contra 26 ms antes do
corte e 40 ms do caminho IGP.

**Explícito → dinâmico.** O candidate path `preference 200` com `type igp` não
criou um segundo LSP: o PCE atualizou o LSP existente (PLSP-ID 1, BSID 24003)
por PCUpdate, e `pop-ce` passou a mostrar só `Preference: 200 (PCEP) (active)`
com a lista `16400`. Retirar a `preference 100` não gerou nenhuma mensagem para
o headend. 550 pings a 100 ms em cada sentido durante as duas mudanças: 0% de
perda. Até aqui, um único PCInitiate.

**PCUpdate `igp` → `latency`.** A lista passou a `16350, 16400`, com
`Path Accumulated Metric: 26000`, no mesmo PLSP-ID e BSID; o LSP-ID subiu. O
forwarding de `pop-ce` mostrou as duas listas por 10 s (`install-delay`) antes
da troca. 400 pings a 100 ms em cada sentido: 0% de perda.

**Sentido de volta.** `RJ-CE-BAIXA-LATENCIA` com `16300, 16100`, ativa 1 s
depois do `commit`:

```text
 1  203.0.113.1
 2  192.0.2.8 <MPLS:L=16300,E=0,S=0,T=1/L=16100,E=0,S=1,T=1>
 3  192.0.2.6 <MPLS:L=16100,E=0,S=1,T=1>
 4  192.0.2.2
 5  198.51.100.10
```

**Recálculo pelo PCE.** Tempos medidos a partir do evento, por um monitor que
consultava o forwarding dos headends e a topologia do PCE a cada cerca de
0,6 s, e por pings a 100 ms nos dois sentidos:

| Evento | Topologia do PCE | Lista nova no headend | Lista do PCE em uso | Perda |
|---|---:|---:|---:|---|
| corte BA-MG | 4,6 s | 13,1 s | 23,0 s | 2,2 s, só na detecção |
| reparo BA-MG | 3,3 s | 3,1 a 4,0 s | 13,0 a 14,1 s | nenhuma |
| CE-BA de 8 para 40 ms | - | 3,1 s | 12,9 s | nenhuma |
| CE-BA de 40 para 8 ms | - | 3,3 s | 12,9 s | não medida |
| corte BA-MG, com ODN | 5,3 s | 12,6 s | 22,4 s | 2,1 s, só na detecção |
| reparo BA-MG, com ODN | 2,8 s | 2,6 a 3,5 s | 12,6 a 13,5 s | nenhuma |

Nos cortes, o headend reinstalou a lista antiga pelo novo caminho IGP 3,1 s
depois do corte, porque o primeiro SID mudou de próximo salto; a lista do PCE
esperou o `install-delay` dessa reinstalação. Entre 13 s e 23 s, o tráfego
saiu por SP com a lista antiga (CE-SP-RJ-MG-RJ). Depois do corte, o traceroute
seguiu CE-SP-RJ com `16400`; na volta, RJ-SP-CE com `16100`:

```text
 1  198.51.100.1                         1  203.0.113.1
 2  192.0.2.1 <MPLS:L=16400,...>         2  192.0.2.4 <MPLS:L=16100,...>
 3  192.0.2.5                            3  192.0.2.0
 4  203.0.113.10                         4  198.51.100.10
```

Com CE-BA em 40 ms, a topologia do PCE mostrou
`Metric: IGP 20, TE 20, Latency 40000 microseconds`, e as duas policies foram
para SP sem nenhum enlace cair.

**ODN.** `commit` do template às 00:22:13.411; policy `up` às 00:22:13.964. Em
`pop-ce`, `Preference: 100 (BGP ODN) (active)`, nome simbólico
`bgp_c_100_ep_10.0.0.5_discr_100`, lista `16350, 16400`, BSID 24007, e um
segundo candidate path `Preference: 200 (BGP ODN) (inactive) (shutdown)`. No
PCE, `flags: D:1 S:0 R:0 A:1 O:2 C:0`. Os contadores de `Request messages`
ficaram em zero nos dois peers durante toda a execução.

**Contadores PCEP ao final.** Peer `10.0.0.1`: 2 PCInitiate (criação e
remoção), 11 PCUpdate, 43 PCRpt, 0 PCErr. Peer `10.0.0.5`: 2 PCInitiate, 8
PCUpdate, 36 PCRpt, 0 PCErr.

## Achados

### Atraso dentro do ASLA não chega ao CSPF

Num teste com o lab no ar, `mpls traffic-eng` foi retirado dos cinco
roteadores. O BGP-LS que chegou ao PCE continuou trazendo o atraso, agora só no
ASLA (`ASLA: sabm: (4, 0x40000000)`, `Link Delay: 8000 us` em CE-BA). A
topologia do PCE passou a mostrar, para os enlaces sem o LSA de TE clássico,
latência igual à métrica TE: `Metric: IGP 20, TE 20, Latency 20 microseconds`
em CE-BA, `Latency 8` em BA-MG, `Latency 10` em MG-RJ. Nenhum erro ou aviso.
Por isso as configs mantêm `mpls traffic-eng` sem RSVP.

### Enlace meio retirado na topologia do PCE

Sem `throttle` no `distribute link-state` de `pop-sp`, todo corte BA-MG com
caminhos dinâmicos ativos custou 10 s de perda além da detecção, nos dois
sentidos. Em três repetições medidas com ping a 100 ms: perda de 2,1 a 3 s no
corte e outra de 9,9 a 10 s, começando entre 12 e 13 s depois dele; com os dois lados do veth
derrubados ao mesmo tempo, o resultado foi o mesmo.

A sequência, observada com consultas a cada 0,5 s ao PCE e a `pop-ce`:

1. cerca de 2,4 s depois do corte, a topologia do PCE mostrou o enlace de BA
   para MG com `Metric: IGP 4294967295, TE 8, Latency 8000 microseconds`:
   retirado do IGP, mas ainda com atributos de TE;
2. o PCE calculou a menor latência por esse enlace e codificou o trecho com o
   Adj-SID de BA para MG; `pop-ce` recebeu a lista e a instalou como
   `Label Stack (Top -> Bottom): { 24001, 16400 }` rumo a `pop-ba`;
3. menos de um segundo depois, o enlace saiu da topologia e o PCE enviou
   `16400`;
4. o make-before-break de `pop-ce` serializou as trocas: a lista com o Adj-SID
   entrou em uso depois do `install-delay` e carregou o tráfego por 10 s, até a
   lista certa terminar o seu `install-delay`.

Durante esses 10 s, `show pce lsp detail` já mostrava a lista certa. Com
`distribute link-state throttle 2`, o PCE recebeu a retirada completa de uma
vez, e nenhum dos três cortes seguintes com caminhos dinâmicos perdeu tráfego
além da detecção.

### Trocar o tipo do candidate path recria o LSP

Na execução interrompida, a troca de `explicit segment-list` por
`dynamic mpls` dentro do mesmo `preference 100` fez o PCE remover o LSP e criar
outro: PLSP-ID de 1 para 2, BSID de 24003 para 24004, 3 PCInitiate no
contador. 250 pings a 200 ms: 15 sem resposta e 5 erros, cerca de 3 s de
interrupção. O roteiro passou a usar a troca por preferência, que não perdeu
nenhum pacote.

### Linha `grpc port 9339` rejeitada no boot

Os seis XRd registram `%MGBL-CONFIGCLI-3-BATCH_CONFIG_FAIL : 1 config(s)
failed during startup`. A linha rejeitada é `port 9339` do bloco `grpc`, que
vem do bloco base do containerlab e existe em todos os labs do repositório. O
resto do bloco `grpc` é aplicado, e o lab não usa gRPC. Não afeta nenhum
resultado deste documento.

## Critério para labels e tempos

Os Prefix-SIDs `16100`-`16400` derivam de índices configurados e são estáveis.
Os BSIDs, os Adj-SIDs, os LSP-IDs e os labels locais das policies são
dinâmicos: correlacione apenas saídas da mesma execução.

Os tempos são de plano de controle em contêineres e dependem de quatro timers:
o dead interval de 3 s do OSPF, o `throttle` de 2 s do BGP-LS em `pop-sp`, e o
`install-delay` e o `cleanup-delay` de 10 s do SR-TE no headend. Eles explicam
a ordem de grandeza observada, não um desempenho que se possa esperar de uma
rede de produção.

## Limitações conhecidas

- O atraso é um valor estático anunciado, não uma medição. O lab mostra o PCE
  reagindo a uma mudança do valor anunciado, não a uma degradação real.
- Sem BFD no XRd Control Plane, a detecção de falha depende dos timers do OSPF.
- O corte é simulado derrubando um veth; a perda de portadora e a falha de um
  transceptor não foram testadas.
- O monitor de forwarding consultava os headends a cada cerca de 0,6 s; os
  tempos da tabela têm essa resolução.
- Nenhum teste de carga: os pings provam alcance e caminho, não capacidade.

## Ao publicar uma nova execução

- registre a data, a versão do Containerlab e o ID da imagem do XRd;
- se mudar a versão do XRd, repita os dois testes de "Achados": o atraso só no
  ASLA e o corte sem `throttle`;
- não edite uma saída para fazê-la coincidir com o resultado esperado;
- confira o forwarding do headend e o CEF antes do traceroute;
- nunca converta ping sem resposta em prova de encaminhamento.
