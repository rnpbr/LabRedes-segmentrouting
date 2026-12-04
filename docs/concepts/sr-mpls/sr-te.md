# SR-TE - Traffic Engineering com Segment Routing

> Pré-requisito: [fundamentos de SR-MPLS](./README.md).
> Implementação Cisco: [lab `explicit-policy`](../../../labs/cisco/sr-mpls/sr-te/explicit-policy/) e [lab `pce-dynamic-path`](../../../labs/cisco/sr-mpls/sr-te/pce-dynamic-path/).

## O que e SR-TE

SR-TE e o mecanismo de engenharia de trafego do Segment Routing: o headend impoe uma lista explicita de segmentos (SIDs) que descreve o caminho desejado, ignorando o que o IGP escolheria por custo metrico. Nao ha sinalizacao RSVP-TE nem estado por caminho nos nos intermediarios - cada no apenas encaminha olhando o topo da pilha de labels, exatamente como no encaminhamento SR nativo.

Isso resolve uma limitacao estrutural do IGP: o SPF escolhe um unico criterio (custo), e todo o trafego para um destino segue o mesmo caminho (ou faz ECMP entre caminhos de custo igual). Quando existe uma razao para separar trafego por caminhos diferentes - latencia, afinidade, isolamento de risco -, o IGP sozinho nao tem como expressar isso. SR-TE resolve no plano de controle do headend, sem alterar o IGP nem os nos de transito.

## Conceitos-chave

| Termo | Significado |
|---|---|
| **Headend** | No que origina a SR Policy e impoe a pilha de labels. Unico ponto com conhecimento da policy. |
| **Endpoint** | Endereco IP de destino da policy - tipicamente a loopback de um PE remoto. |
| **Color** | Atributo numerico da policy. Junto com o endpoint, identifica a policy de forma unica. Usado para casar intent (ex: "baixa latencia") com a policy certa. |
| **Candidate path** | Um caminho possivel para a policy, com uma preferencia. A policy usa o de maior preferencia que estiver valido. |
| **Segment list** | Sequencia ordenada de SIDs que descreve um caminho explicito. No plano de dados, vira a pilha de labels MPLS. |
| **Binding-SID** | Label local que representa a policy inteira. Permite que outro no (ou uma rota estatica) empilhe so esse label sem conhecer os segmentos internos. |
| **Waypoint** | No intermediario incluido deliberadamente na segment list para forcar a passagem por ele. |

## Explicit path vs dynamic path

Uma SR Policy pode ter dois tipos de candidate path:

- **Explicit**: a segment list e definida a mao pelo operador, como uma lista fixa de labels. E o que o lab `explicit-policy` usa. Simples de entender e depurar, mas nao se adapta a mudancas de topologia - se um no do caminho cair, a policy fica down ate alguem reconfigurar.
- **Dynamic**: o headend (ou um controlador externo, tipicamente um PCE alimentado por BGP-LS) calcula o caminho com base em um objetivo (menor IGP metric, menor latencia, afinidades a incluir/excluir) e o recalcula quando a topologia muda. O lab `pce-dynamic-path` mostra o caso do controlador externo; ver [PCE](#pce-quem-calcula-e-quem-instala).

Em producao, a maioria dos deployments reais usa dynamic paths ou uma combinacao dos dois (explicit como fallback, dynamic como preferencial). Explicit path e o ponto de entrada didatico porque o resultado e previsivel e facil de conferir na pilha de labels.

## PCE: quem calcula e quem instala

Um PCE (Path Computation Element, RFC 5440) e um calculador de caminhos fora do headend. O headend, no papel de PCC (Path Computation Client), mantem uma sessao PCEP com o PCE e instala o que recebe. A separacao importa por tres motivos: o PCE ve a rede inteira, inclusive mais de um dominio; ele pode aplicar restricoes que exigem visao global, como dois caminhos disjuntos saindo de headends diferentes; e ele pode ser comandado por um sistema externo, que e o que torna um circuito automatizavel.

**De onde vem a topologia.** O PCE monta uma base de engenharia de trafego (TED) a partir do IGP. A forma mais comum e o BGP-LS (RFC 9552): um roteador exporta o LSDB por uma familia BGP propria, com nos, enlaces, prefixos, SIDs e atributos de TE. Em area unica, um alto-falante basta, porque todos tem o mesmo LSDB. Metricas alem do custo IGP precisam ser anunciadas pelo IGP para chegar a TED: a metrica TE e o atraso unidirecional (RFC 7471 no OSPF), este ultimo normalmente medido pelo proprio roteador.

**Quem pede o caminho.** Ha dois modelos:

| Modelo | Quem inicia | Mensagens | Exemplo |
|---|---|---|---|
| PCC-initiated | o headend tem a policy configurada e pede o caminho, ou delega a policy ao PCE | PCReq/PCRep, ou PCRpt com delegacao seguido de PCUpdate | ODN com `dynamic pcep` |
| PCE-initiated | o PCE cria a policy no headend | PCInitiate, depois PCUpdate | um orquestrador pede um circuito ao PCE |

Em ambos, um PCE com estado (stateful, RFC 8231) conhece as policies que controla e recebe do headend um PCRpt a cada mudanca. Um PCE ativo pode alterar o caminho de uma policy delegada a qualquer momento com PCUpdate. A RFC 8281 acrescenta a criacao pelo PCE (PCInitiate), e a RFC 8664 define como a lista de segmentos viaja no PCEP.

**O que sai do calculo.** O PCE roda um CSPF na TED com a metrica pedida e as restricoes, e traduz o caminho em uma lista de SIDs. Um Node-SID e um segmento solto: o pacote segue o IGP do momento ate aquele no. Uma lista feita so de Node-SIDs, por isso, nao falha quando um enlace do caminho cai; ela passa a seguir o IGP entre os nos da lista, e o caminho pode ficar muito pior que o planejado sem que nada alarme. Adj-SIDs fixam o enlace, mas tornam a lista mais longa e fragil. Um PCE completo escolhe a menor lista que reproduz o caminho calculado.

**Quem decide recalcular.** Calcular e uma coisa; perceber que e hora de calcular de novo e outra. PCEs completos, como o SR-PCE do IOS XR usado no lab, recalculam sozinhos os caminhos dinamicos que controlam quando a TED muda, e enviam PCUpdate. PCEs mais simples calculam apenas quando recebem um pedido, e o laco e fechado por um orquestrador. Uma lista explicita nao e recalculada por ninguem, venha ela do roteador ou do PCE: quem a escreveu continua responsavel por ela. E esse laco que transforma um caminho calculado em um circuito dinamico: intencao na rota (Color), caminho no PCE, e alguem observando a rede.

## Como o trafego entra na policy (steering)

Uma SR Policy existir nao basta - precisa de algo que decida qual trafego usar ela. Tres formas:

- **Rota estatica com `sr-policy`**: o metodo usado no lab `explicit-policy`. Simples, mas manual - cada prefixo que deve usar a policy precisa de uma rota estatica dedicada.
- **Automated Steering (Color)**: BGP anuncia o prefixo com uma community de Color. O headend casa o Color do prefixo com o Color de uma SR Policy existente e estiera automaticamente, sem rota estatica por prefixo. E o mecanismo usado em producao para escala, e o usado no lab `pce-dynamic-path`: a policy vem do PCE e a rota da universidade, com cor 100, a encontra sozinha.
- **ODN (On-Demand Nexthop)**: o headend nem tem a policy pre-configurada - a criacao e disparada dinamicamente quando chega o primeiro prefixo com aquele Color, usando um template de politica. Reduz configuracao manual em redes com muitas policies. O template pode calcular o caminho no proprio headend ou pedi-lo a um PCE (`dynamic pcep`); o lab `pce-dynamic-path` mostra o segundo caso. O calculo no headend esta planejado, ver [`roadmap.md`](../../roadmap.md).

## Binding-SID e stitching

O Binding-SID e o que permite compor policies: um headend em um dominio pode empilhar o Binding-SID de uma policy que vive so no dominio seguinte, sem precisar conhecer os segmentos internos daquele dominio. Isso e a base de cenarios inter-dominio (stitching de policies atraves de fronteiras administrativas) - ver [`roadmap.md`](../../roadmap.md), ainda nao coberto por um lab.

## SR-TE vs Flexible Algorithm

Os dois resolvem problemas parecidos (caminho diferente do SPF default) por mecanismos diferentes:

- **SR-TE** opera por policy, no headend, por color+endpoint. Granularidade de fluxo/servico - policies diferentes podem levar trafegos diferentes para o mesmo destino por caminhos diferentes.
- **Flex-Algo** opera no IGP inteiro: todo no do dominio calcula um SPF alternativo com as mesmas restricoes (afinidades, metrica alternativa), e o resultado e um Prefix-SID por algoritmo, valido para qualquer origem. Granularidade de topologia, nao de fluxo.

Na pratica se combinam: Flex-Algo constroi o plano de encaminhamento restrito, e SR-TE pode usar SIDs desse algoritmo dentro de uma segment list. O lab [`flex-algo-anycast`](../../../labs/cisco/sr-mpls/multidominio/flex-algo-anycast/) faz exatamente isso: uma segment list explicita feita de SIDs do algoritmo 128 - ver [conceitos de multidominio](./multidominio.md).
