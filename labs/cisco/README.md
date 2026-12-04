> Uso interno, material em desenvolvimento.

# Laboratórios Cisco IOS-XR

Implementações de Segment Routing executadas em Containerlab com Cisco XRd. Os
cenários usam a temática da Rede Ipê.

## Preparação

1. Instale os componentes comuns descritos em [`docs/setup.md`](../../docs/setup.md).
2. Prepare a imagem e o host conforme o [`setup.md`](./setup.md) do Cisco XRd.
3. Consulte a [base SR-MPLS no IOS-XR](./sr-mpls/00-base/README.md).

## Laboratórios

### TI-LFA

Leia primeiro os [conceitos de TI-LFA](../../docs/concepts/sr-mpls/ti-lfa.md).
Os cinco labs formam uma sequência e cada um assume o anterior.

| Lab | O que mostra | Nós |
|---|---|---:|
| [zero-segment](./sr-mpls/ti-lfa/00-zero-segment/) | PQ-node vizinho direto do PLR, nenhum label extra | 4 |
| [single-segment](./sr-mpls/ti-lfa/01-single-segment/) | PQ-node no P-space estendido, um label extra | 6 |
| [double-segment](./sr-mpls/ti-lfa/02-double-segment/) | P-space e Q-space disjuntos, Adj-SID como ponte | 6 |
| [node-srlg-protection](./sr-mpls/ti-lfa/03-node-srlg-protection/) | Tiebreakers de proteção de nó e de SRLG | 6 |
| [microloop-avoidance](./sr-mpls/ti-lfa/04-microloop-avoidance/) | SID-list temporária durante a reconvergência | 6 |

### SR-TE

| Lab | O que mostra | Nós |
|---|---|---:|
| [explicit-policy](./sr-mpls/sr-te/explicit-policy/) | Segment list estática forçando um caminho de menor latência | 5 |
| [pce-dynamic-path](./sr-mpls/sr-te/pce-dynamic-path/) | O mesmo caminho calculado por um PCE (SR-PCE em XRd) via BGP-LS e PCEP, com métrica de atraso, reotimização e ODN | 6 + 2 |

Conceitos: [SR-TE e SR Policy](../../docs/concepts/sr-mpls/sr-te.md).

No `pce-dynamic-path`, o sexto XRd é o controlador (SR-PCE), e os dois nós
adicionais são clientes Alpine. Nenhuma imagem extra: o PCE usa a mesma imagem
dos roteadores.

### Inter-AS

| Lab | O que mostra | Nós |
|---|---|---:|
| [bgp-lu](./sr-mpls/inter-as/bgp-lu/) | BGP-LU entre domínios SR, recursão de next hop, TI-LFA e EPE | 8 + 2 |

Conceitos: [transporte Inter-AS](../../docs/concepts/sr-mpls/inter-as.md).

Os dois nós adicionais do `bgp-lu` são clientes Alpine. Esse cenário requer
aproximadamente 12 GB de RAM e oito CPUs.

### Multidomínio

| Lab | O que mostra | Nós |
|---|---|---:|
| [flex-algo-anycast](./sr-mpls/multidominio/flex-algo-anycast/) | Três domínios OSPF sem redistribuição, Flex-Algo 128 e SIDs anycast de borda numa SR Policy explícita, e o buraco negro do anycast | 10 |

Conceitos: [multidomínio, Flex-Algo e SID anycast](../../docs/concepts/sr-mpls/multidominio.md).

É o maior cenário: dez roteadores XRd, cerca de 22 GB de RAM medidos.

## Executar um cenário

Cada lab contém todos os arquivos necessários:

```text
<lab>/
├── README.md
├── lab.clab.yml
├── configs/
└── images/
```

Exemplo:

```bash
cd labs/cisco/sr-mpls/ti-lfa/00-zero-segment
sudo clab deploy -t lab.clab.yml
```

O [roadmap](../../docs/roadmap.md) apresenta os cenários concluídos e planejados.
