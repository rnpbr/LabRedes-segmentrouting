# SR-TE: caminho dinâmico calculado por um PCE

> Pré-requisitos: [conceitos de SR-TE](../../../../../docs/concepts/sr-mpls/sr-te.md), [lab explicit-policy](../explicit-policy/), [base Cisco](../../00-base/) e [ambiente XRd](../../../setup.md).

## O que este lab demonstra

O lab [explicit-policy](../explicit-policy/) resolveu a videoconferência entre
Fortaleza e Rio de Janeiro escrevendo à mão, no PoP-CE, a lista
`[16300, 16350, 16400]`: BA, MG, RJ. Funciona, mas a lista é estática. Se um
enlace do caminho cair, ninguém a recalcula; se o atraso de um enlace mudar,
ninguém percebe.

Este lab mantém a mesma rede (os mesmos cinco PoPs, custos e SIDs) e tira a
lista das mãos do operador. Um sexto XRd faz o papel de controlador: o SR-PCE,
o PCE que vem no próprio IOS XR. Ele aprende a topologia por BGP-LS, inclusive
o atraso de cada enlace, calcula o caminho de menor atraso e o entrega aos
headends por PCEP. Quando a rede muda, ele recalcula sozinho.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./images/topology-pce-dynamic-path-escuro.svg">
  <img alt="Os cinco PoPs do explicit-policy em OSPF área 0, com o caminho IGP CE-SP-RJ (custo 20, 40 ms) e o de menor atraso CE-BA-MG-RJ (custo 38, 26 ms); um sexto XRd no papel de SR-PCE fica atrás de pop-sp, recebe BGP-LS de pop-sp e fala PCEP com pop-ce e pop-rj; uma universidade em cada ponta" src="./images/topology-pce-dynamic-path.svg">
</picture>

O lab percorre seis ideias:

1. **A topologia sobe.** O OSPF anuncia custo e atraso de cada enlace; pop-sp
   exporta o LSDB por BGP-LS; o PCE monta sua base de topologia (TED).
2. **O caminho desce.** O roteador não tem nenhuma SR Policy configurada. O
   PCE cria a policy por PCInitiate e troca o caminho por PCUpdate.
3. **A intenção viaja na rota.** A rota BGP de cada universidade leva a cor 100
   ("baixa latência"); o headend encaminha a rota pela policy de mesma cor sem
   rota estática.
4. **Uma lista explícita não cai: ela piora.** Depois de um corte de enlace, a
   lista do explicit-policy continua entregando pacotes, por um caminho de 76 ms
   em vez de 26 ms. Uma lista explícita é de quem a escreveu, mesmo quando foi
   o PCE que a entregou.
5. **Um caminho dinâmico acompanha a rede.** Com o cálculo nas mãos do PCE, um
   corte, um reparo ou uma mudança de atraso viram um caminho novo sem nenhum
   pedido.
6. **O roteador também pode pedir.** Com ODN, a rota de cor 100 faz o próprio
   headend criar a policy e delegar o cálculo ao PCE.

## O que este lab não demonstra

- **Não mostra o algoritmo.** O SR-PCE é parte do IOS XR: o lab mostra o que
  entra (a topologia), o que sai (a lista) e quando, mas não o código do CSPF.
- **Não usa restrições.** O SR-PCE aceita afinidade, disjunção e limites de
  métrica; o lab usa só a métrica. Restrições são o próximo passo do
  [roadmap](../../../../../docs/roadmap.md).
- **O atraso não é medido.** O XRd Control Plane não tem plano de dados para
  medir atraso; cada enlace anuncia um valor estático
  (`performance-measurement ... advertise-delay`). Os milissegundos do lab são
  os do cenário didático do explicit-policy, não medições da Rede Ipê.
- **Não mede convergência.** No XRd Control Plane as sessões BFD não sobem, e os
  tempos do lab são dominados pelos timers do OSPF e do SR-TE. São tempos de
  plano de controle em contêineres, sem valor como referência de SLA.
- **Não testa interoperabilidade.** PCE e headends são o mesmo software, na
  mesma versão. PCEP entre fabricantes diferentes é outro assunto.

## Conceitos aplicados

- **PCE e PCC (RFC 5440).** O PCE calcula caminhos; o PCC, aqui o headend,
  instala o que recebe. Os dois conversam por PCEP, sobre TCP 4189.
- **PCE ativo e com estado (RFC 8231, RFC 8281).** O PCE conhece as policies
  que controla, cria novas (PCInitiate) e altera as existentes (PCUpdate). O PCC
  reporta cada mudança de estado (PCRpt) e delega a policy ao PCE.
- **Delegação (RFC 8231).** Uma policy criada pelo headend pode ser entregue ao
  PCE, que passa a ter o direito de alterá-la. É o que o ODN com `dynamic pcep`
  faz.
- **BGP-LS (RFC 9552).** Família BGP que transporta o LSDB do IGP: nós, enlaces,
  prefixos, SIDs e atributos de TE. Um único alto-falante basta em área única.
- **Atraso como métrica (RFC 7471).** Extensão de TE do OSPF que anuncia o
  atraso unidirecional de cada enlace. É o que permite pedir "menor atraso" em
  vez de "menor custo".
- **CSPF e compressão da lista.** O PCE roda um SPF na TED com a métrica pedida
  e devolve a menor lista de SIDs que reproduz o caminho. Onde o IGP já leva o
  pacote pelo caminho certo, um único Node-SID basta.
- **Automated Steering e ODN (RFC 9256).** Uma rota BGP com Color Extended
  Community `C` e next hop `E` é encaminhada pela SR Policy `(C, E)` se ela
  existir; se não existir, segue o IGP. Com ODN, a chegada da rota cria a
  policy a partir de um template.
- **Segmento solto.** Um Node-SID diz "chegue a este nó pelo menor caminho IGP
  de agora", não "use este enlace". É por isso que uma lista velha não cai.

## Topologia

| Nó | Papel | Loopback0 | SID index | Label | Gerência |
|---|---|---|---:|---:|---|
| `pop-ce` | headend (PCC), PE da univ-ce | `10.0.0.1/32` | 100 | `16100` | `172.20.27.11` |
| `pop-sp` | hub IGP, alto-falante BGP-LS | `10.0.0.2/32` | 200 | `16200` | `172.20.27.12` |
| `pop-ba` | trânsito | `10.0.0.3/32` | 300 | `16300` | `172.20.27.13` |
| `pop-mg` | trânsito | `10.0.0.4/32` | 350 | `16350` | `172.20.27.14` |
| `pop-rj` | headend (PCC), PE da univ-rj | `10.0.0.5/32` | 400 | `16400` | `172.20.27.15` |
| `pce` | SR-PCE (XRd), sem IGP | `192.0.2.11` | - | - | `172.20.27.21` |
| `univ-ce` | universidade em Fortaleza | `198.51.100.10/24` | - | - | `172.20.27.31` |
| `univ-rj` | universidade no Rio | `203.0.113.10/24` | - | - | `172.20.27.32` |

Loopbacks, SIDs e custos são os do explicit-policy. A SRGB é `16000-23999` em
todos os roteadores; label = `16000 + índice`.

| Enlace | Interfaces | Prefixo | Endereços | Custo | Atraso |
|---|---|---|---|---:|---:|
| `pop-ce`-`pop-sp` | Gi0/0/0/0 / Gi0/0/0/0 | `192.0.2.0/31` | `.0` / `.1` | 10 | 30 ms |
| `pop-ce`-`pop-ba` | Gi0/0/0/1 / Gi0/0/0/0 | `192.0.2.2/31` | `.2` / `.3` | 20 | 8 ms |
| `pop-sp`-`pop-rj` | Gi0/0/0/1 / Gi0/0/0/0 | `192.0.2.4/31` | `.4` / `.5` | 10 | 10 ms |
| `pop-ba`-`pop-mg` | Gi0/0/0/1 / Gi0/0/0/0 | `192.0.2.6/31` | `.6` / `.7` | 8 | 8 ms |
| `pop-mg`-`pop-rj` | Gi0/0/0/1 / Gi0/0/0/1 | `192.0.2.8/31` | `.8` / `.9` | 10 | 10 ms |
| `pop-sp`-`pce` | Gi0/0/0/2 / Gi0/0/0/0 | `192.0.2.10/31` | `.10` / `.11` | passiva | - |
| `univ-ce`-`pop-ce` | eth1 / Gi0/0/0/2 | `198.51.100.0/24` | `.10` / `.1` | - | - |
| `pop-rj`-`univ-rj` | Gi0/0/0/2 / eth1 | `203.0.113.0/24` | `.1` / `.10` | - | - |

| Caminho CE → RJ | Custo IGP | Atraso |
|---|---:|---:|
| CE-SP-RJ (o que o OSPF escolhe) | 20 | 40 ms |
| CE-BA-MG-RJ (o de menor atraso) | 38 | 26 ms |

### Sessões

| Sessão | Entre | Para quê |
|---|---|---|
| iBGP link-state (AS 65000) | `pop-sp` `192.0.2.10` - `pce` `192.0.2.11` | topologia do OSPF para a TED |
| PCEP | `pop-ce` `10.0.0.1` - `pce` `192.0.2.11` | policies CE → RJ |
| PCEP | `pop-rj` `10.0.0.5` - `pce` `192.0.2.11` | policies RJ → CE |
| iBGP IPv4 unicast (AS 65000) | `pop-ce` - `pop-rj`, entre loopbacks | rotas das universidades, com cor 100 |

O controlador fica em banda, atrás de `pop-sp`: o `/31` do enlace SP-PCE entra
no OSPF como interface passiva, e o `pce` alcança as loopbacks dos headends por
rota estática via `192.0.2.10`. O `pce` não roda OSPF: tudo o que ele sabe da
rede chega pelo BGP-LS.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./images/diagram-laco-controle-escuro.svg">
  <img alt="Seis etapas: OSPF com atraso por enlace, BGP-LS em pop-sp, BGP no XRd do PCE, SR-PCE com CSPF, PCEP até pop-ce e a rota BGP de cor 100 encaminhada pela policy; o pedido vem da configuração do PCE (PCInitiate) ou do headend por ODN; uma realimentação mostra que, quando a topologia ou o atraso mudam, o SR-PCE recalcula sozinho os caminhos dinâmicos" src="./images/diagram-laco-controle.svg">
</picture>

## Deploy

```bash
git clone https://github.com/rnpbr/LabRedes-segmentrouting.git
cd LabRedes-segmentrouting/labs/cisco/sr-mpls/sr-te/pce-dynamic-path
sudo clab deploy -t lab.clab.yml
```

Nenhuma imagem extra: o PCE usa a mesma imagem XRd dos roteadores. São seis XRd
e dois clientes Alpine. Na execução de referência, cada XRd ocupou cerca de
2,1 GB de RAM: reserve 13 GB. Os clientes instalam `traceroute` no deploy, então
o host precisa de internet, como no lab `bgp-lu`.

Acesso por SSH, usuário `clab`, senha `clab@123`: `ssh clab@172.20.27.11` para
`pop-ce`, `ssh clab@172.20.27.21` para o PCE, e assim por diante (tabela acima).

```bash
# Derrubar o lab
sudo clab destroy -t lab.clab.yml --cleanup
```

### Quando o lab está pronto

O XR leva alguns minutos para subir, e cada camada depende da anterior. Na
execução de referência, as quatro condições abaixo fecharam juntas 122 s depois
do início do deploy. No `pce`:

```text
show pce ipv4 topology summary    ! Links Total: 10 e "PCEP allowed: yes"
show pce ipv4 peer detail         ! 10.0.0.1 e 10.0.0.5 em "State: Up"
```

e, em `pop-ce`, `show bgp ipv4 unicast 203.0.113.0/24` com `Color:100`.

## Progressão em estágios

`configs/` é o estado inicial de todos os estágios. Ao contrário do `bgp-lu`,
os estágios daqui não removem configuração: a rede sobe completa, e quem avança
é o PCE. Os estágios 1 a 3 só observam; do 4 ao 7, cada passo é uma mudança na
configuração do PCE ou na rede; o 8 passa a iniciativa aos headends.

As mudanças de configuração deste roteiro são feitas no XR, em `configure`,
terminadas com `commit`.

### Estágio 1 - o mesmo backbone, agora com atraso anunciado

Em relação ao explicit-policy, cada roteador ganhou três blocos:

```text
! atraso estatico por enlace, em microssegundos
performance-measurement
 interface GigabitEthernet0/0/0/0
  delay-measurement
   advertise-delay 30000
!
! enlaces de core no MPLS-TE: so para o OSPF anunciar os atributos de TE
! no formato classico (RFC 3630/7471). Nao ha RSVP.
mpls traffic-eng
 interface GigabitEthernet0/0/0/0
 interface GigabitEthernet0/0/0/1
!
router ospf 1
 area 0
  mpls traffic-eng
 mpls traffic-eng router-id Loopback0
```

e as interfaces de core usam `hello-interval 1` e `dead-interval 3`, porque no
XRd Control Plane as sessões BFD não sobem, e um corte de enlace levaria 40 s
para chegar à TED com os timers padrão.

```text
show ospf neighbor
show ospf database opaque-area self-originate
```

Aceite: dois vizinhos `FULL` em cada roteador; o atraso de cada enlace aparece
duas vezes. Uma vez no LSA de TE clássico (Opaque Type 1), outra no ASLA do
Extended Link LSA (Opaque Type 8). Em `pop-ce`:

```text
  Opaque Type: 1
  ...
      Link ID : 10.0.0.2
      ...
      Unidir Link Delay : 30000 micro sec, Anomalous: no
```

**Por que `mpls traffic-eng` sem RSVP.** Sem ele, o XR 7.10 anuncia o atraso
apenas dentro do sub-TLV ASLA (RFC 8920), e o BGP-LS o exporta também dentro do
ASLA (RFC 9294). O SR-PCE 7.10.2 não usa esse atraso. Num teste com as
interfaces fora do MPLS-TE, o BGP-LS que chegou ao PCE trazia, no ASLA de
CE-BA, `Link Delay: 8000 us`, e a topologia do PCE mostrava
`Latency 20 microseconds`: o valor da métrica TE. Nada falha nem alarma; o
pedido de menor atraso passa a calcular, em silêncio, o caminho de menor
métrica. Com as interfaces no MPLS-TE, o OSPF anuncia também o Link TLV
clássico, e o atraso chega ao PCE.

### Estágio 2 - a topologia chega ao controlador

`pop-sp` exporta o LSDB OSPF por BGP-LS:

```text
router ospf 1
 distribute link-state throttle 2
!
router bgp 65000
 address-family link-state link-state
 neighbor 192.0.2.11
  remote-as 65000
  address-family link-state link-state
```

O `pce` recebe o BGP-LS com a mesma família, e o SR-PCE usa os NLRIs como
topologia, sem nenhuma outra configuração:

```text
router bgp 65000
 address-family link-state link-state
 neighbor 192.0.2.10
  remote-as 65000
  address-family link-state link-state
!
pce
 address ipv4 192.0.2.11
 timers
  init-verify-startup 30
```

No `pce`:

```text
show bgp link-state link-state summary
show pce ipv4 topology summary
show pce ipv4 topology 10.0.0.1
```

Aceite: sessão BGP-LS com 31 NLRIs (5 nós, 10 enlaces unidirecionais e 16
prefixos); a topologia com cinco nós e dez enlaces, cada um com IGP, TE e
latência. O trecho de `pop-ce`, na execução de referência:

```text
Node 5
  TE router ID: 10.0.0.1
  Host name: pop-ce
  ...
      Prefix 10.0.0.1, label 16100 (regular), Algorithm: 0, ...
  SRGB INFO:
    OSPF router ID: 10.0.0.1 area ID: 0 ASN: 65000
      SRGB Start: 16000 Size: 8000
  ...
  Link[0]: local address 192.0.2.0, remote address 192.0.2.1
    Remote node:
      TE router ID: 10.0.0.2
      Host name: pop-sp
    Metric: IGP 10, TE 10, Latency 30000 microseconds
    Adj SID: 24001 (unprotected)

  Link[1]: local address 192.0.2.2, remote address 192.0.2.3
    Remote node:
      TE router ID: 10.0.0.3
      Host name: pop-ba
    Metric: IGP 20, TE 20, Latency 8000 microseconds
    Adj SID: 24000 (unprotected)
```

O número do nó e os Adj-SIDs são alocados dinamicamente e mudam entre
execuções; os Prefix-SIDs e as métricas, não.

Três linhas da configuração merecem explicação:

- **`init-verify-startup 30` no PCE.** Depois do boot, o SR-PCE só aceita
  sessões PCEP quando a topologia estiver estável por este tempo. O padrão é
  180 s; com cinco nós, 30 s bastam.
- **`throttle 2` em pop-sp.** O BGP-LS espera 2 s e entrega as mudanças do LSDB
  de uma vez. O motivo aparece no estágio 7.
- **`distribute link-state` em `pop-ce` e `pop-rj`.** Não alimenta o PCE: ele
  alimenta a base de topologia local do SR-TE no headend. Sem ela, o XR adia em
  até 60 s a ativação das policies que chegam do PCE, com o trace
  `Topology update is not complete`.

### Estágio 3 - sessões PCEP e o serviço sem policy

Em `pop-ce` (e simetricamente em `pop-rj`):

```text
segment-routing
 traffic-eng
  timers
   init-verify-startup 30
  pcc
   source-address ipv4 10.0.0.1
   pce address ipv4 192.0.2.11
   report-all
```

O `init-verify-startup` reduz de 120 para 30 s a espera do SR-TE pela
convergência da topologia após o boot; sem ele, a primeira policy enviada logo
depois do deploy fica inativa por até dois minutos.

```text
show pce ipv4 peer detail                              ! no pce
show segment-routing traffic-eng pcc ipv4 peer detail  ! em pop-ce
show bgp ipv4 unicast 203.0.113.0/24
show segment-routing traffic-eng policy
```

```bash
docker exec clab-sr-te-pce-dynamic-path-univ-ce traceroute -e -n 203.0.113.10
```

Aceite: no `pce`, os peers `10.0.0.1` e `10.0.0.5` em `State: Up`, com
`Capabilities: Stateful, Segment-Routing, Update, Instantiation`; em `pop-ce`, o
peer `192.0.2.11` em `State up`; a rota `203.0.113.0/24` com
`Extended community: Color:100` e next hop `10.0.0.5`; nenhuma SR Policy;
traceroute por SP, com o label `16400` no segundo salto.

A cor é posta pelo PE que origina a rota da universidade, na saída:

```text
route-policy UNIV_EXPORT_COR_100
 if destination in UNIV_LOCAL then
  set extcommunity color COLOR_100
  pass
 else
  drop
 endif
end-policy
```

Sem policy de cor 100 para `10.0.0.5`, a rota segue o IGP. É o comportamento
desejado: até o controlador programar o circuito, o tráfego é best-effort.

### Estágio 4 - a lista do explicit-policy, agora vinda do controlador

No `pce`:

```text
pce
 segment-routing
  traffic-eng
   segment-list name BA-MG-RJ
    index 10 mpls label 16300
    index 20 mpls label 16350
    index 30 mpls label 16400
   !
   peer ipv4 10.0.0.1
    policy CE-RJ-BAIXA-LATENCIA
     color 100 end-point ipv4 10.0.0.5
     candidate-paths
      preference 100
       explicit segment-list BA-MG-RJ
```

`peer ipv4 10.0.0.1` diz em qual headend a policy nasce: o PCE envia um
PCInitiate pela sessão PCEP de `pop-ce`. Em `pop-ce`:

```text
show segment-routing traffic-eng policy color 100
show running-config segment-routing
show cef 203.0.113.0/24
```

e, no `pce`, `show pce lsp detail`.

Aceite: em `pop-ce`, candidate path `Preference: 100 (PCEP) (active)`,
`Dynamic (pce 192.0.2.11) (valid)`, a lista `16300, 16350, 16400` e um Binding
SID; a configuração de `segment-routing` **sem** nenhuma policy; a rota de cor
100 resolvida pelo BSID; traceroute de `univ-ce` por BA e MG.

```text
traceroute to 203.0.113.10
 1  198.51.100.1
 2  192.0.2.3 <MPLS:L=16350,E=0,S=0,T=1/L=16400,E=0,S=1,T=1>
 3  192.0.2.7 <MPLS:L=16400,E=0,S=1,T=1>
 4  192.0.2.9
 5  203.0.113.10
```

Na execução de referência, a policy ficou ativa 1 s depois do `commit` no PCE,
e o CEF passou a resolver a rota pelo BSID 2 s depois:
`via local-label 24003`, com o BGP mostrando `10.0.0.5 C:100 (bsid:24003)`. Dê
esses segundos antes do traceroute. O BSID é alocado dinamicamente; compare com
o da sua policy.

Dois detalhes:

- **"Dynamic" no headend.** Para o headend, todo caminho que vem do PCE é
  `Dynamic (pce 192.0.2.11)`, mesmo uma lista explícita. Quem sabe que ela é
  explícita é o PCE.
- **`16300` não aparece no traceroute.** `pop-ba` é vizinho de `pop-ce`, e o
  PHP retira o primeiro label antes do envio. É a mesma pilha do
  explicit-policy. O que mudou foi a origem: a policy não está na configuração
  do roteador, e removê-la ou trocá-la é uma operação no PCE.

No `pce`, o LSP aparece com `PLSP-ID 0x1, flags: D:1 ... C:1`: delegado ao PCE
(`D`) e criado por ele (`C`).

### Estágio 5 - uma lista explícita diante de um corte

Simule o corte da fibra BA-MG derrubando um lado do veth:

```bash
sudo ip netns exec clab-sr-te-pce-dynamic-path-pop-ba ip link set Gi0-0-0-1 down
```

Em cerca de 5 s (3 s de dead interval e 2 s de `throttle`), a topologia do PCE
passa de 10 para 8 enlaces. A policy não muda:

```text
show pce ipv4 topology summary     ! Links Total: 8
show pce lsp detail                ! mesma lista, 16300 16350 16400
```

```bash
docker exec clab-sr-te-pce-dynamic-path-univ-ce traceroute -e -n 203.0.113.10
```

```text
traceroute to 203.0.113.10
 1  198.51.100.1
 2  192.0.2.3 <MPLS:L=16350,E=0,S=0,T=1/L=16400,E=0,S=1,T=1>     pop-ba
 3  192.0.2.2 <MPLS:L=16350,E=0,S=0,T=1/L=16400,E=0,S=1,T=2>     pop-ce de novo
 4  192.0.2.1 <MPLS:L=16350,E=0,S=0,T=1/L=16400,E=0,S=1,T=3>     pop-sp
 5  192.0.2.5 <MPLS:L=16350,E=0,S=0,T=1/L=16400,E=0,S=1,T=4>     pop-rj
 6  192.0.2.8 <MPLS:L=16400,E=0,S=1,T=1>                         pop-mg
 7  192.0.2.9                                                    pop-rj de novo
 8  203.0.113.10
```

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./images/diagram-caminho-velho-escuro.svg">
  <img alt="Três momentos do circuito CE para RJ: antes do corte, a lista explícita 16300 16350 16400 segue CE, BA, MG, RJ em 26 ms; depois do corte BA-MG, a mesma lista leva o pacote de BA de volta a CE, por SP e RJ até MG e de novo a RJ, 76 ms; com caminho dinâmico, o SR-PCE recalcula sozinho e envia a lista 16400, que segue CE, SP, RJ em 40 ms" src="./images/diagram-caminho-velho.svg">
</picture>

O ping continua respondendo, e nenhum alarme de policy dispara. Na execução de
referência, a perda ficou nos cerca de 2,5 s que o OSPF levou para perceber o
corte; depois disso, tudo chegou. Cada Node-SID ainda existe, e cada nó
encaminha para o próximo pelo IGP do momento: `pop-ba` não alcança mais
`pop-mg` diretamente e devolve o pacote a `pop-ce`. O "circuito de baixa
latência" passou a ser o pior caminho da rede, 76 ms contra 40 ms do caminho
IGP. É o caso mais perigoso de uma lista explícita: ela não falha, ela degrada
em silêncio.

O PCE viu o corte, e chegou a reavaliar o LSP: o `Computed Time` de
`show pce lsp detail` mudou para o instante do corte. Mas um caminho explícito
é dado, não calculado, e a lista saiu igual. Restaure o enlace antes de seguir:

```bash
sudo ip netns exec clab-sr-te-pce-dynamic-path-pop-ba ip link set Gi0-0-0-1 up
```

### Estágio 6 - o PCE calcula

Acrescente à mesma policy um candidate path dinâmico, com preferência maior que
a do explícito:

```text
pce
 segment-routing
  traffic-eng
   peer ipv4 10.0.0.1
    policy CE-RJ-BAIXA-LATENCIA
     candidate-paths
      preference 200
       dynamic mpls
        metric
         type igp
```

Entre os candidate paths de uma policy, vale o de maior preferência
(RFC 9256). Quem escolhe, numa policy criada pelo PCE, é o próprio PCE: ele não
cria um segundo LSP, e sim atualiza o que já existe, por PCUpdate. Em `pop-ce`,
a policy passa a mostrar só `Preference: 200 (PCEP) (active)`, com o mesmo
PLSP-ID e o mesmo BSID. Retire então o explícito, que não é mais usado:

```text
pce
 segment-routing
  traffic-eng
   peer ipv4 10.0.0.1
    policy CE-RJ-BAIXA-LATENCIA
     candidate-paths
      no preference 100
```

e troque a métrica do caminho dinâmico para atraso:

```text
pce
 segment-routing
  traffic-eng
   peer ipv4 10.0.0.1
    policy CE-RJ-BAIXA-LATENCIA
     candidate-paths
      preference 200
       dynamic mpls
        metric
         type latency
```

Para a volta, uma policy no outro headend:

```text
pce
 segment-routing
  traffic-eng
   peer ipv4 10.0.0.5
    policy RJ-CE-BAIXA-LATENCIA
     color 100 end-point ipv4 10.0.0.1
     candidate-paths
      preference 100
       dynamic mpls
        metric
         type latency
```

| Pedido | Lista calculada | Caminho | Atraso somado |
|---|---|---|---:|
| CE → RJ, `type igp` | `16400` | CE-SP-RJ | 40 ms |
| CE → RJ, `type latency` | `16350, 16400` | CE-BA-MG-RJ | 26 ms |
| RJ → CE, `type latency` | `16300, 16100` | RJ-MG-BA-CE | 26 ms |

Aceite: a métrica `igp` reproduz o caminho do OSPF; a métrica `latency` chega,
sozinha, ao caminho que o explicit-policy escreveu à mão, com
`Path Accumulated Metric: 26000`; a volta usa o mesmo trecho no sentido oposto.
Nenhum ping se perde nas três trocas.

Três detalhes merecem atenção:

- **A lista é comprimida.** O caminho é o do explicit-policy, mas a lista tem
  dois SIDs, não três. Para ir de CE a MG, o IGP já passa por BA (custo 28
  contra 30 por SP e RJ); `16350` basta, e `16300` seria redundante. Da mesma
  forma, o caminho IGP vira um só SID, `16400`.
- **PCUpdate e make-before-break.** Cada troca é um PCUpdate do mesmo LSP. O
  PLSP-ID não muda; o LSP-ID sobe a cada troca, porque o XR instala a lista
  nova, espera o `install-delay` (10 s por padrão) e só então move o tráfego.
  O BSID permanece, e o steering da rota de cor 100 não precisa ser refeito.
- **Trocar `explicit` por `dynamic` no mesmo candidate path também funciona,
  mas não é hitless.** O SR-PCE remove o LSP e cria outro, com PLSP-ID e BSID
  novos; numa execução preliminar, isso custou cerca de 3 s de perda. Mudar de
  explícito para dinâmico por preferência evita o corte.

### Estágio 7 - o PCE acompanha a rede

Repita o corte do estágio 5, agora com os dois caminhos dinâmicos:

```bash
sudo ip netns exec clab-sr-te-pce-dynamic-path-pop-ba ip link set Gi0-0-0-1 down
```

Ninguém pede nada. O PCE recalcula as duas policies e envia PCUpdate:

| Momento, a partir do corte | O que acontece em `pop-ce` |
|---|---|
| 0 a 2,2 s | perda: o OSPF ainda não percebeu o corte |
| 2,2 s | o IGP converge; a lista antiga volta a entregar, em U por BA |
| 3,1 s | o headend reinstala a lista antiga pelo novo caminho IGP |
| 4,6 s | a topologia do PCE perde o enlace; o PCE envia `16400` |
| 13 s | entra a lista antiga reinstalada: sai por SP, mas ainda passa por MG |
| 23 s | entra a lista do PCE: CE-SP-RJ, 40 ms |

Os tempos são os da execução de referência; `pop-rj` seguiu o mesmo desenho,
com `16100`. Os dois passos de 10 s são o make-before-break do headend: cada
lista nova é instalada, espera o `install-delay` e só então recebe o tráfego, e
uma troca espera a anterior terminar. O primeiro passo não vem do PCE: o
primeiro SID da lista, `16350`, mudou de próximo salto no IGP, e o headend
reinstala a mesma lista por conta própria. A lista do PCE, que chega 1,5 s
depois, fica na fila.

Restaure o enlace e acompanhe a volta ao caminho de 26 ms, também sem pedido:

```bash
sudo ip netns exec clab-sr-te-pce-dynamic-path-pop-ba ip link set Gi0-0-0-1 up
```

A volta é mais simples: nenhum SID muda de próximo salto, a lista do PCE chega
em 3 a 4 s e entra em uso 10 s depois, sem perda.

Por fim, sem derrubar nada, mude só o atraso anunciado de CE-BA de 8 para
40 ms, como se a fibra tivesse sido redirecionada por uma rota mais longa:

```text
! em pop-ce                              ! em pop-ba
performance-measurement                  performance-measurement
 interface GigabitEthernet0/0/0/1         interface GigabitEthernet0/0/0/0
  delay-measurement                        delay-measurement
   advertise-delay 40000                    advertise-delay 40000
```

Os dois lados, porque cada sentido do enlace tem seu próprio atraso anunciado.
Com CE-BA em 40 ms, o caminho por BA e MG passa a somar 58 ms, e as duas
policies vão para SP, 40 ms, sem nenhum enlace cair: cerca de 3 s depois do
`commit` o PCE envia as listas novas, e 13 s depois o tráfego já está em SP,
sem perda. Para voltar, repita com `advertise-delay 8000`.

Aceite: depois de cada evento, as listas mudam sem nenhuma configuração nova;
o traceroute segue SP depois do corte e da mudança de atraso, e BA-MG depois do
reparo; nenhuma perda além dos segundos de detecção do corte.

**Por que `throttle 2` em pop-sp.** Sem ele, o corte custa mais 10 s de perda,
entre 12 e 22 s depois do corte. A causa é um instante de topologia incoerente:
por menos de um segundo, o BGP-LS entrega ao PCE o enlace de BA para MG já
retirado do IGP, mas ainda com os atributos de TE:
`Metric: IGP 4294967295, TE 8, Latency 8000`. O PCE calcula a menor latência
por esse enlace e, como o IGP não o atravessa mais, codifica o trecho com o
Adj-SID de BA para MG (24001, naquela execução): o headend recebe
`{24001, 16400}` rumo a BA. A lista certa chega em seguida, mas o
make-before-break serializa as trocas: a lista errada é instalada primeiro e
carrega o tráfego por 10 s, até um enlace que não existe mais. Com `throttle 2`, o BGP-LS entrega a retirada completa de uma vez,
e o PCE nunca vê o estado intermediário. A lição vale para qualquer PCE: ele só
calcula tão bem quanto a topologia que recebe, e uma topologia em transição
produz um caminho errado com toda a convicção.

### Estágio 8 - o headend pede

Até aqui, o PCE criou as policies. Com ODN, a iniciativa é do headend: a
chegada de uma rota com cor 100 cria a policy, e o cálculo é delegado ao PCE.
Retire as policies do PCE:

```text
pce
 segment-routing
  traffic-eng
   no peer ipv4 10.0.0.1
   no peer ipv4 10.0.0.5
```

O PCE remove cada policy com um PCInitiate de flag R (remover), e o tráfego
volta ao IGP. Em `pop-ce` e `pop-rj`:

```text
segment-routing
 traffic-eng
  on-demand color 100
   dynamic
    pcep
    !
    metric
     type latency
```

```text
show segment-routing traffic-eng policy color 100 detail   ! em pop-ce
show pce lsp detail                                        ! no pce
show pce ipv4 peer detail
```

Aceite: em `pop-ce`, uma policy `srte_c_100_ep_10.0.0.5` com o candidate path
`Preference: 100 (BGP ODN) (active)`, nome simbólico
`bgp_c_100_ep_10.0.0.5_discr_100` e `Dynamic (pce 192.0.2.11) (valid)`, lista
`16350, 16400`; no `pce`, o LSP com `flags: D:1 ... C:0`, delegado mas não
criado por ele; traceroute de volta por BA e MG nos dois sentidos. Na execução
de referência, a policy subiu meio segundo depois do `commit` do template.

O XR 7.10 também cria um candidate path `Preference: 200 (BGP ODN)`, inativo e
em `shutdown`; o ativo é o de preferência 100, delegado ao PCE. Nos contadores
do PCE, `Request messages` continua em zero: o XR não usa PCReq. Ele reporta a
policy nova por PCRpt, sem caminho e com a delegação ligada, e o PCE responde
com PCUpdate.

Repita o corte e o reparo do estágio 7: o PCE recalcula as policies delegadas
do mesmo jeito que as que ele criou.

## Verificação

| Onde | Comando | O que confirmar |
|---|---|---|
| roteadores | `show ospf neighbor` | `FULL` em toda interface de core |
| `pce` | `show bgp link-state link-state summary` | sessão com `192.0.2.10`, 31 NLRIs |
| `pce` | `show pce ipv4 topology summary` | 5 nós, 10 enlaces, `PCEP allowed: yes` |
| `pce` | `show pce ipv4 topology` | IGP, TE e latência em cada enlace |
| `pce` | `show pce ipv4 peer detail` | `10.0.0.1` e `10.0.0.5` em `State: Up` |
| `pce` | `show pce lsp detail` | lista calculada, PLSP-ID, flags `D` e `C` |
| `pop-ce` | `show segment-routing traffic-eng policy color 100` | candidate path ativo, SIDs, BSID |
| `pop-ce` | `show segment-routing traffic-eng forwarding policy color 100` | pilha de labels e interface de saída |
| `pop-ce` | `show bgp ipv4 unicast 203.0.113.0/24` | `Color:100`, next hop `10.0.0.5` |
| `pop-ce` | `show cef 203.0.113.0/24` | resolvida pelo BSID da policy |
| `univ-ce` | `traceroute -e -n 203.0.113.10` | pilha MPLS do caminho pedido |

Cada evidência responde a uma pergunta. A topologia do PCE mostra o que ele sabe
da rede; `show pce lsp detail`, o que ele calculou e o que o headend reportou;
a policy no XR, o que foi instalado; o forwarding e o CEF, por onde a rota de
cor 100 sai; e o traceroute, por onde o pacote passou. Uma policy ativa não
prova que o tráfego a usa, e uma lista certa no PCE não prova que é ela que
está ativa no headend: o estágio 7 mostrou uma lista errada ativa por 10 s
enquanto o PCE já mostrava a certa.

O que a execução de referência observou, com os tempos medidos, está em
[`validacao.md`](./validacao.md).

## Documentos deste lab

| Documento | Para que serve |
|---|---|
| [Conceitos de SR-TE](../../../../../docs/concepts/sr-mpls/sr-te.md) | Policy, candidate path, steering, PCE |
| [`validacao.md`](./validacao.md) | O que a execução de referência confirmou, e o que não |
| [`configs/`](./configs/) | Configurações dos cinco PoPs e do PCE |
| [`images/gerar-figuras.py`](./images/gerar-figuras.py) | Gera as três figuras, claras e escuras |

## Referências

- RFC 5440 - *Path Computation Element (PCE) Communication Protocol (PCEP)*: <https://www.rfc-editor.org/rfc/rfc5440.html>
- RFC 8231 - *PCEP Extensions for Stateful PCE*: <https://www.rfc-editor.org/rfc/rfc8231.html>
- RFC 8281 - *PCEP Extensions for PCE-Initiated LSP Setup in a Stateful PCE Model*: <https://www.rfc-editor.org/rfc/rfc8281.html>
- RFC 8664 - *PCEP Extensions for Segment Routing*: <https://www.rfc-editor.org/rfc/rfc8664.html>
- RFC 9256 - *Segment Routing Policy Architecture*: <https://www.rfc-editor.org/rfc/rfc9256.html>
- RFC 9552 - *Distribution of Link-State and Traffic Engineering Information Using BGP*: <https://www.rfc-editor.org/rfc/rfc9552.html>
- RFC 7471 - *OSPF Traffic Engineering (TE) Metric Extensions*: <https://www.rfc-editor.org/rfc/rfc7471.html>
- RFC 8920 - *OSPF Application-Specific Link Attributes*: <https://www.rfc-editor.org/rfc/rfc8920.html>
- RFC 9294 - *Application-Specific Link Attributes Advertisement Using BGP-LS*: <https://www.rfc-editor.org/rfc/rfc9294.html>
- [Containerlab - Cisco XRd kind](https://containerlab.dev/manual/kinds/xrd/)
