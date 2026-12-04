# SR-TE no IOS-XR

Implementações Cisco dos mecanismos apresentados no documento conceitual de
[SR-TE](../../../../docs/concepts/sr-mpls/sr-te.md).

## Laboratórios

- [Explicit policy](./explicit-policy/): segment list escrita à mão no headend.
- [PCE dynamic path](./pce-dynamic-path/): o mesmo circuito calculado por um
  PCE (um XRd no papel de SR-PCE) a partir da topologia recebida por BGP-LS, com
  métrica de atraso, entregue por PCEP, recalculado pelo próprio PCE quando a
  rede muda e, por fim, pedido pelo headend com ODN.

A fonte editável da topologia está em
[`diagrams/sr-te-rede-ipe-topology.drawio`](./diagrams/sr-te-rede-ipe-topology.drawio).
